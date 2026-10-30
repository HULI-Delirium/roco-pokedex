# -*- coding: utf-8 -*-
"""JSON → MySQL 导入（v1.3，一条命令跑完，可重复执行，带对账）。

用法（项目根目录）：
    py -3.12 -X utf8 tools/import_all.py                # 导入 .env 里的 ROCO_DB_NAME
    py -3.12 -X utf8 tools/import_all.py --db roco_test # 指定库
    py -3.12 -X utf8 tools/import_all.py --dry-run      # 只构建数据集并打印对账，不写库

前提：目标库已执行 db/schema.sql 与 db/seed/type_order.sql。
幂等：单事务内「按子表→父表 DELETE，再按父表→子表 INSERT」，重复执行行数不变。
"""
from __future__ import annotations

import argparse
import glob
import io
import json
import os
import sys
import time
from collections import Counter, defaultdict
from datetime import datetime
from decimal import Decimal

import pymysql

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, 'data', 'upstream', 'public', 'data')
BATCH = 1000

CATEGORY = {
    'Physical Attack': 'physical',
    'Magic Attack': 'magic',
    'Status': 'status',
    'Defense': 'defense',
}


# ---------------------------------------------------------------- 基础设施
def load_env(path: str = '.env') -> dict[str, str]:
    env: dict[str, str] = {}
    with io.open(os.path.join(ROOT, path), encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith('#') or '=' not in line:
                continue
            k, v = line.split('=', 1)
            env[k.strip()] = v.strip()
    return env


def connect(db: str | None) -> pymysql.connections.Connection:
    env = load_env()
    return pymysql.connect(
        host=env.get('ROCO_DB_HOST', '127.0.0.1'),
        port=int(env.get('ROCO_DB_PORT', '3306')),
        user=env.get('ROCO_DB_USER', 'roco'),
        password=env.get('ROCO_DB_PASSWORD', ''),
        database=db or env.get('ROCO_DB_NAME', 'roco'),
        charset='utf8mb4',
        autocommit=False,
        cursorclass=pymysql.cursors.DictCursor,
    )


def jload(rel: str):
    with io.open(os.path.join(DATA, rel), encoding='utf-8') as f:
        return json.load(f)


def binrows(name: str) -> list[dict]:
    d = jload(os.path.join('BinData', name + '.json'))
    rows = d.get('RocoDataRows', d)
    return list(rows.values()) if isinstance(rows, dict) else rows


def kg(grams: int | None) -> Decimal | None:
    return None if grams is None else (Decimal(int(grams)) / Decimal(1000)).quantize(Decimal('0.001'))


def cm(v) -> Decimal | None:
    return None if v is None else Decimal(str(v)).quantize(Decimal('0.1'))


def zh(p: dict) -> str:
    return p['localized']['zh']['name']


# ---------------------------------------------------------------- 数据集
def build_dataset() -> dict[str, list[tuple]]:
    t0 = time.time()
    pets: dict[int, dict] = {}
    for f in glob.glob(os.path.join(DATA, 'pets', '*.json')):
        with io.open(f, encoding='utf-8') as fh:
            d = json.load(fh)
        pets[int(d['id'])] = d

    pb = {int(r['id']): r for r in binrows('PETBASE_CONF')}
    lvl = {int(r['id']): r for r in binrows('LEVEL_SKILL_CONF')}

    # ---- family：evolution_tree 并查集
    parent: dict[int, int] = {}

    def find(x: int) -> int:
        parent.setdefault(x, x)
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a: int, b: int) -> None:
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[rb] = ra

    for pid, p in pets.items():
        find(pid)
        for st in (p.get('evolution_tree') or {}).get('stages') or []:
            for m in st.get('monsters') or []:
                union(pid, int(m['id']))
    groups: dict[int, list[int]] = defaultdict(list)
    for pid in pets:
        groups[find(pid)].append(pid)

    # ---- sprite 基础字段（family_id 后填）
    sprite_rows: list[list] = []
    for pid in sorted(pets):
        p = pets[pid]
        base = zh(p)
        form = str((pb.get(pid) or {}).get('form') or '').strip()
        form = None if form in ('', 'default') else form
        display = base if (form is None or form == '首领形态') else '%s（%s）' % (base, form)
        b = pb[pid]
        st = p['sub_type']
        sprite_rows.append([
            pid, p['name'], base, form, display, find(pid),
            int(p['main_type']['id']), int(st['id']) if st else None,
            int(p['base_hp']), int(p['base_phy_atk']), int(p['base_phy_def']),
            int(p['base_mag_atk']), int(p['base_mag_def']), int(p['base_spd']),
            kg(b['weight_low']), kg(b['weight_high']), cm(b['height_low']), cm(b['height_high']),
            b.get('pictorial_book_id'), 1 if p.get('is_leader_form') else 0,
            1 if p.get('implemented') else 0,
        ])

    ordered_roots = sorted(groups, key=lambda r: min(groups[r]))
    family_ids = {root: i for i, root in enumerate(ordered_roots, start=1)}
    family_root = {root: min(g) for root, g in groups.items()}
    family_rows = []
    for root in ordered_roots:
        root_pid = family_root[root]
        display = sprite_rows[[r[0] for r in sprite_rows].index(root_pid)][4]
        family_rows.append([family_ids[root], '%s家族' % display])
    fid_of_sprite = {pid: family_ids[find(pid)] for pid in pets}
    for r in sprite_rows:
        r[5] = fid_of_sprite[r[0]]
    family_rows.sort()

    # ---- move / sprite_move
    move_map: dict[int, dict] = {}
    for p in pets.values():
        for m in (p.get('move_pool') or []) + (p.get('move_stones') or []):
            move_map[int(m['id'])] = m
    move_rows = []
    for mid in sorted(move_map):
        m = move_map[mid]
        move_rows.append([
            mid, m.get('name'), int(m['move_type']['id']),
            CATEGORY.get(m.get('move_category'), 'status'),
            int(m.get('energy_cost') or 0),
            int(m['power']) if m.get('power') is not None else None,
            ((m.get('localized') or {}).get('zh', {}).get('description') or m.get('description') or '')[:255],
        ])

    sm: dict[tuple, tuple] = {}
    for pid, r in lvl.items():
        if pid not in pets:
            continue
        for e in r.get('level') or []:
            sm[(pid, int(e['param']), 'level')] = (pid, int(e['param']), 'level', int(e['level_point']))
        for g in r.get('machine_skill_group') or []:
            sm[(pid, int(g['machine_skill_id']), 'stone')] = (pid, int(g['machine_skill_id']), 'stone', None)
    for pid, p in pets.items():
        if pid in lvl or not p.get('move_pool'):
            continue
        for m in p['move_pool']:
            sm[(pid, int(m['id']), 'pool')] = (pid, int(m['id']), 'pool', None)
    sm_rows = [sm[k] for k in sorted(sm)]

    # ---- evolution
    evo_rows = []
    for pid in sorted(pets):
        p = pets[pid]
        frm = p.get('evolves_from_id')
        if frm is None:
            continue
        conds = []
        for st in (p.get('evolution_tree') or {}).get('stages') or []:
            for m in st.get('monsters') or []:
                if int(m['id']) == pid:
                    conds = m.get('evolution_conditions') or []
        # 正式服已取消进化材料：丢掉“消耗 …”与“需准备…材料…”，只保留等级与特殊要求（D-021）
        conds = [c for c in conds
                 if not c.startswith('消耗')
                 and not (c.startswith('需准备') and '材料' in c)]
        evo_rows.append([int(frm), pid, '；'.join(conds) if conds else None])

    # ---- sprite_egg_range（B 口径：前缀命中，比值只作 QC）
    range_rows = []
    seen = set()
    for pid in sorted(pets):
        p = pets[pid]
        variants = (p.get('breeding') or {}).get('variants') or []
        own: dict[tuple, dict] = {}
        for v in variants:
            vid = int(v['id'])
            if not (vid // 1000 == pid or vid // 10000 == pid):
                continue
            key = (int(v['weight_low']), int(v['weight_high']), int(v['height_low']), int(v['height_high']))
            # 优先保留 7 位 id（DIV 1000 命中）
            if key not in own or (vid // 1000 == pid and own[key]['id'] // 1000 != pid):
                own[key] = v
        for key, v in sorted(own.items()):
            if (pid,) + key in seen:
                continue
            seen.add((pid,) + key)
            range_rows.append([
                pid, int(v['id']), kg(v['weight_low']), kg(v['weight_high']),
                cm(v['height_low']), cm(v['height_high']), v.get('hatch_data'),
            ])

    # ---- egg_case（3 条实测，手写）
    case_rows = [
        (Decimal('19.577'), Decimal('33.0'), 3014, 'big', '2026-10-27 实蛋#1', '2026-10-27'),
        (Decimal('19.618'), Decimal('33.0'), 3014, 'big', '2026-10-27 实蛋#2', '2026-10-27'),
        (Decimal('19.678'), Decimal('33.0'), 3014, 'big', '2026-10-27 实蛋#3', '2026-10-27'),
    ]

    print('构建完成：%.1fs' % (time.time() - t0))
    return {
        'sprite': sprite_rows, 'family': family_rows, 'move': move_rows,
        'evolution': evo_rows, 'sprite_move': sm_rows,
        'sprite_egg_range': range_rows, 'egg_case': case_rows,
    }


# ---------------------------------------------------------------- 写库
def batch_executemany(cur, sql: str, rows: list, label: str) -> int:
    n = 0
    for i in range(0, len(rows), BATCH):
        chunk = rows[i:i + BATCH]
        try:
            cur.executemany(sql, chunk)
        except Exception as e:  # noqa: BLE001
            print('  [FAIL] %s 第 %d 批：%s' % (label, i // BATCH + 1, e))
            raise
        n += len(chunk)
    return n


def import_all(conn, ds: dict[str, list], dry_run: bool = False) -> dict[str, int]:
    if dry_run:
        return {k: len(v) for k, v in ds.items()}
    cur = conn.cursor()
    cur.execute('SET FOREIGN_KEY_CHECKS = 1')
    try:
        for t in ('egg_case', 'sprite_egg_range', 'sprite_move', 'evolution', 'move', 'sprite', 'family'):
            cur.execute('DELETE FROM %s' % t)
        n = {}
        n['family'] = batch_executemany(cur, 'INSERT INTO family (id,name) VALUES (%s,%s)', ds['family'], 'family')
        n['sprite'] = batch_executemany(
            cur,
            'INSERT INTO sprite (id,name,base_name,form_name,display_name,family_id,attr1_id,attr2_id,'
            'hp,phy_atk,phy_def,mag_atk,mag_def,spd,body_weight_min,body_weight_max,'
            'body_height_min,body_height_max,handbook_no,is_leader_form,implemented) '
            'VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)', ds['sprite'], 'sprite')
        n['move'] = batch_executemany(
            cur, 'INSERT INTO move (id,name,type_id,category,cost,power,effect_desc) '
                 'VALUES (%s,%s,%s,%s,%s,%s,%s)', ds['move'], 'move')
        n['evolution'] = batch_executemany(
            cur, 'INSERT INTO evolution (from_sprite_id,to_sprite_id,evolve_condition) VALUES (%s,%s,%s)',
            ds['evolution'], 'evolution')
        n['sprite_move'] = batch_executemany(
            cur, 'INSERT INTO sprite_move (sprite_id,move_id,learn_method,learn_level) VALUES (%s,%s,%s,%s)',
            ds['sprite_move'], 'sprite_move')
        n['sprite_egg_range'] = batch_executemany(
            cur, 'INSERT INTO sprite_egg_range (sprite_id,variant_id,weight_min,weight_max,'
                 'height_min,height_max,hatch_seconds) VALUES (%s,%s,%s,%s,%s,%s,%s)',
            ds['sprite_egg_range'], 'sprite_egg_range')
        n['egg_case'] = batch_executemany(
            cur, 'INSERT INTO egg_case (weight_kg,size_cm,hatched_sprite_id,expected_medal,note,recorded_at) '
                 'VALUES (%s,%s,%s,%s,%s,%s)', ds['egg_case'], 'egg_case')

        # 人工覆盖层（D-021/D-022）：同事务重放，失败则整批回滚
        from apply_overrides import apply_all as apply_overrides_all
        n['overrides'] = apply_overrides_all(conn)
        conn.commit()
        return n
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close()


def qc_report(conn) -> None:
    cur = conn.cursor()
    cur.execute(
        'SELECT r.sprite_id, r.variant_id, s.display_name, r.weight_min, r.weight_max, '
        '       s.body_weight_min, s.body_weight_max, '
        '       ROUND(r.weight_min / s.body_weight_min / 0.35, 3) AS r_min, '
        '       ROUND(r.weight_max / s.body_weight_max / 0.40, 3) AS r_max '
        'FROM sprite_egg_range r JOIN sprite s ON s.id = r.sprite_id')
    rows = cur.fetchall()
    ok = [r for r in rows if abs(float(r['r_min']) - 1) <= 0.01 and abs(float(r['r_max']) - 1) <= 0.01]
    sus = [r for r in rows if not (abs(float(r['r_min']) - 1) <= 0.01 and abs(float(r['r_max']) - 1) <= 0.01)]
    print('\n蛋区间 QC：总数=%d ; 比值合格=%d ; 可疑=%d' % (len(rows), len(ok), len(sus)))
    for r in sus[:10]:
        print('  可疑 sprite=%s %s variant=%s 区间 %s–%s kg ; 比值 (%.3f, %.3f)' % (
            r['sprite_id'], r['display_name'], r['variant_id'], r['weight_min'], r['weight_max'],
            r['r_min'], r['r_max']))
    cur.close()


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('--db', default=None)
    ap.add_argument('--dry-run', action='store_true')
    args = ap.parse_args(argv)

    ds = build_dataset()
    print('\n源计数：', {k: len(v) for k, v in ds.items()})
    if args.dry_run:
        return 0

    conn = connect(args.db)
    try:
        t0 = time.time()
        n = import_all(conn, ds)
        print('\n入库行数：', {k: v for k, v in n.items() if k != 'overrides'})
        if n.get('overrides'):
            print('人工覆盖层：', n['overrides'])
        cur = conn.cursor()
        print('\n表行数：')
        for t in ('type', 'family', 'sprite', 'move', 'evolution', 'sprite_move', 'sprite_egg_range', 'egg_case'):
            cur.execute('SELECT COUNT(*) AS c FROM %s' % t)
            print('  %-16s %d' % (t, cur.fetchone()['c']))
        cur.close()
        qc_report(conn)
        print('\n总耗时 %.1fs' % (time.time() - t0))
    finally:
        conn.close()
    return 0


if __name__ == '__main__':
    raise SystemExit(main(sys.argv[1:]))
