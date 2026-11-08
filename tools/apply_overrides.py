# -*- coding: utf-8 -*-
"""人工数据覆盖层（在基础导入之后、同一事务内重放）。

设计原则：
1. 不手工改库——所有人工修正写进 `data/overrides/*.csv`，每次导入重放，天然幂等；
2. 每行必须带 `source` / `recorded_at`，答辩时可追溯"这条数据哪来的"；
3. 任何一行失败就抛错并回滚整个导入，不静默跳过。

文件与先后顺序（apply_all 内固定）：
  move_new.csv            新增技能
  sprite_new.csv          新增精灵（依赖 family/type）
  sprite_patch.csv        修正精灵字段（种族值、属性、身体区间、图鉴号…）
  sprite_move_patch.csv    增删学习面（add/remove）
  egg_range_patch.csv      增删蛋区间（add/remove）
  evolution_override.csv   进化条件（append/replace/insert）

用法：被 tools/import_all.py 自动调用；也可单独跑：
  py -3.12 -X utf8 tools/apply_overrides.py [--db roco] [--dry-run]
"""
from __future__ import annotations

import argparse
import csv
import io
import os
import sys
from decimal import Decimal

import pymysql

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OVERRIDES = os.path.join(ROOT, 'data', 'overrides')

CATEGORIES = ('physical', 'magic', 'status', 'defense')
METHODS = ('level', 'stone', 'pool')


def _rows(path: str) -> list[dict]:
    if not os.path.exists(path):
        return []
    with io.open(path, encoding='utf-8-sig', newline='') as f:
        return [{k.strip(): (v or '').strip() for k, v in row.items() if k} for row in csv.DictReader(f)]


def _need(row: dict, *cols: str) -> None:
    for c in cols:
        if not row.get(c):
            raise ValueError('缺少必填列 %s：%r' % (c, row))


def _dec(v: str) -> Decimal:
    return Decimal(v)


def _apply_sprite_delete(cur, rows: list[dict]) -> int:
    """删除精灵（默认只允许删 stat_total=0 的占位；确需删除有数据的需 force=1）。"""
    for i, r in enumerate(rows, 1):
        _need(r, 'sprite_id')
        sid = int(r['sprite_id'])
        cur.execute('SELECT stat_total FROM sprite WHERE id = %s', (sid,))
        hit = cur.fetchone()
        if not hit:
            raise ValueError('sprite_delete 第 %d 行：sprite %s 不存在' % (i, sid))
        if int(hit['stat_total']) != 0 and r.get('force') != '1':
            raise ValueError('sprite_delete 第 %d 行：sprite %s 的 stat_total=%s，拒绝删除（确需删除请 force=1）'
                             % (i, sid, hit['stat_total']))
        for sql, params in (
            ('DELETE FROM sprite_move WHERE sprite_id = %s', (sid,)),
            ('DELETE FROM evolution WHERE from_sprite_id = %s OR to_sprite_id = %s', (sid, sid)),
            ('DELETE FROM sprite_egg_range WHERE sprite_id = %s', (sid,)),
            ('DELETE FROM egg_case WHERE hatched_sprite_id = %s', (sid,)),
        ):
            cur.execute(sql, params)
        cur.execute('DELETE FROM sprite WHERE id = %s', (sid,))
        if cur.rowcount != 1:
            raise ValueError('sprite_delete 第 %d 行：删除 sprite %s 影响 %d 行' % (i, sid, cur.rowcount))
    return len(rows)


def _apply_move_new(cur, rows: list[dict]) -> int:
    sql = ('INSERT INTO move (id,name,type_id,category,cost,power,effect_desc) '
           'VALUES (%s,%s,%s,%s,%s,%s,%s)')
    for i, r in enumerate(rows, 1):
        _need(r, 'id', 'name', 'type_id', 'category')
        if r['category'] not in CATEGORIES:
            raise ValueError('move_new 第 %d 行 category 非法：%s' % (i, r['category']))
        cur.execute(sql, (int(r['id']), r['name'], int(r['type_id']), r['category'],
                          int(r['cost'] or 0), int(r['power']) if r['power'] else None,
                          r['effect_desc'] or ''))
    return len(rows)


def _display(base: str, form: str | None) -> str:
    if form and form not in ('default', '首领形态'):
        return '%s（%s）' % (base, form)
    return base


def _family_id(cur, r: dict) -> int:
    if r.get('family_id'):
        return int(r['family_id'])
    _need(r, 'family_name')
    cur.execute('SELECT id FROM family WHERE name = %s ORDER BY id LIMIT 1', (r['family_name'],))
    hit = cur.fetchone()
    if hit:
        return int(hit['id'])
    cur.execute('INSERT INTO family (name) VALUES (%s)', (r['family_name'],))
    return int(cur.lastrowid)


def _apply_sprite_new(cur, rows: list[dict]) -> int:
    sql = ('INSERT INTO sprite (id,name,base_name,form_name,display_name,family_id,attr1_id,attr2_id,'
           'hp,phy_atk,phy_def,mag_atk,mag_def,spd,body_weight_min,body_weight_max,'
           'body_height_min,body_height_max,handbook_no,is_leader_form,implemented) '
           'VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)')
    for i, r in enumerate(rows, 1):
        _need(r, 'id', 'name', 'base_name', 'attr1_id')
        form = r.get('form_name') or None
        cur.execute('SELECT 1 FROM sprite WHERE id = %s', (int(r['id']),))
        if cur.fetchone():
            raise ValueError('sprite_new 第 %d 行：id %s 已存在，改数据请用 sprite_patch' % (i, r['id']))
        cur.execute(sql, (
            int(r['id']), r['name'], r['base_name'], form,
            r.get('display_name') or _display(r['base_name'], form),
            _family_id(cur, r), int(r['attr1_id']),
            int(r['attr2_id']) if r.get('attr2_id') else None,
            int(r['hp']), int(r['phy_atk']), int(r['phy_def']),
            int(r['mag_atk']), int(r['mag_def']), int(r['spd']),
            _dec(r['body_weight_min']), _dec(r['body_weight_max']),
            _dec(r['body_height_min']), _dec(r['body_height_max']),
            int(r['handbook_no']) if r.get('handbook_no') else None,
            int(r.get('is_leader_form') or 0), int(r.get('implemented') if r.get('implemented') != '' else 1),
        ))
    return len(rows)


PATCH_FIELDS = {
    'base_name': str, 'display_name': str, 'attr1_id': int, 'attr2_id': int,
    'hp': int, 'phy_atk': int, 'phy_def': int, 'mag_atk': int, 'mag_def': int, 'spd': int,
    'body_weight_min': Decimal, 'body_weight_max': Decimal,
    'body_height_min': Decimal, 'body_height_max': Decimal,
    'handbook_no': int, 'implemented': int, 'is_leader_form': int,
    'random_egg_ok': int,
}


def _apply_sprite_patch(cur, rows: list[dict]) -> int:
    n = 0
    for i, r in enumerate(rows, 1):
        _need(r, 'sprite_id')
        sid = int(r['sprite_id'])
        sets, vals = [], []
        for col, typ in PATCH_FIELDS.items():
            val = r.get(col)
            if val is None or val == '':
                continue
            sets.append('%s = %%s' % col)
            vals.append(int(val) if typ is int else typ(val))
        if not sets:
            raise ValueError('sprite_patch 第 %d 行（id=%s）没有任何要改的列' % (i, sid))
        cur.execute('SELECT base_name, form_name FROM sprite WHERE id = %s', (sid,))
        cur_row = cur.fetchone()
        if not cur_row:
            raise ValueError('sprite_patch 第 %d 行：sprite %s 不存在' % (i, sid))
        if r.get('base_name') and not r.get('display_name'):
            base = r['base_name'] or cur_row['base_name']
            sets.append('display_name = %s')
            vals.append(_display(base, cur_row['form_name']))
        cur.execute('UPDATE sprite SET %s WHERE id = %%s' % ', '.join(sets), vals + [sid])
        if cur.rowcount != 1:
            raise ValueError('sprite_patch 第 %d 行：更新影响 %d 行' % (i, cur.rowcount))
        n += 1
    return n


def _apply_sprite_move_patch(cur, rows: list[dict]) -> int:
    for i, r in enumerate(rows, 1):
        _need(r, 'op', 'sprite_id', 'move_id', 'learn_method')
        op, sid, mid, method = r['op'], int(r['sprite_id']), int(r['move_id']), r['learn_method']
        if op not in ('add', 'remove'):
            raise ValueError('sprite_move_patch 第 %d 行 op 必须是 add/remove：%s' % (i, op))
        if method not in METHODS:
            raise ValueError('sprite_move_patch 第 %d 行 learn_method 非法：%s' % (i, method))
        if op == 'remove':
            cur.execute('DELETE FROM sprite_move WHERE sprite_id=%s AND move_id=%s AND learn_method=%s',
                        (sid, mid, method))
        else:
            level = int(r['learn_level']) if r.get('learn_level') else None
            cur.execute('DELETE FROM sprite_move WHERE sprite_id=%s AND move_id=%s AND learn_method=%s',
                        (sid, mid, method))
            cur.execute('INSERT INTO sprite_move (sprite_id,move_id,learn_method,learn_level) '
                        'VALUES (%s,%s,%s,%s)', (sid, mid, method, level))
    return len(rows)


def _apply_egg_patch(cur, rows: list[dict]) -> int:
    for i, r in enumerate(rows, 1):
        _need(r, 'op', 'sprite_id', 'variant_id')
        op = r['op']
        if op not in ('add', 'remove'):
            raise ValueError('egg_range_patch 第 %d 行 op 必须是 add/remove：%s' % (i, op))
        if op == 'remove':
            cur.execute('DELETE FROM sprite_egg_range WHERE variant_id = %s', (int(r['variant_id']),))
            continue
        _need(r, 'weight_min', 'weight_max', 'height_min', 'height_max')
        cur.execute('DELETE FROM sprite_egg_range WHERE variant_id = %s', (int(r['variant_id']),))
        cur.execute('INSERT INTO sprite_egg_range (sprite_id,variant_id,weight_min,weight_max,'
                    'height_min,height_max,hatch_seconds) VALUES (%s,%s,%s,%s,%s,%s,%s)',
                    (int(r['sprite_id']), int(r['variant_id']), _dec(r['weight_min']), _dec(r['weight_max']),
                     _dec(r['height_min']), _dec(r['height_max']),
                     int(r['hatch_seconds']) if r.get('hatch_seconds') else None))
    return len(rows)


def _apply_evolution_rules(cur, rows: list[dict]) -> int:
    """批量文本规则：对整列 evolve_condition 做正则替换（MySQL REGEXP_REPLACE，回溯引用用 $1）。"""
    for i, r in enumerate(rows, 1):
        _need(r, 'pattern', 'replacement')
        try:
            cur.execute(
                "UPDATE evolution SET evolve_condition = REGEXP_REPLACE(evolve_condition, %s, %s) "
                "WHERE evolve_condition IS NOT NULL AND evolve_condition REGEXP %s",
                (r['pattern'], r['replacement'], r['pattern']))
        except Exception as e:  # noqa: BLE001
            raise ValueError('evolution_rule 第 %d 行正则执行失败：%s' % (i, e)) from e
    return len(rows)


def _apply_evolution(cur, rows: list[dict]) -> int:
    for i, r in enumerate(rows, 1):
        _need(r, 'to_sprite_id', 'mode')
        to_id = int(r['to_sprite_id'])
        mode, cond = r['mode'], (r.get('condition') or '')
        if mode == 'insert':
            _need(r, 'from_sprite_id')
            cur.execute('INSERT INTO evolution (from_sprite_id,to_sprite_id,evolve_condition) VALUES (%s,%s,%s)',
                        (int(r['from_sprite_id']), to_id, cond or None))
            continue
        if mode == 'delete':
            _need(r, 'from_sprite_id')
            cur.execute('DELETE FROM evolution WHERE from_sprite_id = %s AND to_sprite_id = %s',
                        (int(r['from_sprite_id']), to_id))
            if cur.rowcount < 1:
                raise ValueError('evolution_override 第 %d 行：边 %s→%s 不存在' % (i, r['from_sprite_id'], to_id))
            continue
        _need(r, 'condition')
        if mode not in ('append', 'replace'):
            raise ValueError('evolution_override 第 %d 行 mode 必须是 append/replace/insert/delete' % i)
        if mode == 'append':
            cur.execute("UPDATE evolution SET evolve_condition = CASE WHEN evolve_condition IS NULL "
                        "OR evolve_condition = '' THEN %s ELSE CONCAT(evolve_condition, '；', %s) END "
                        "WHERE to_sprite_id = %s", (cond, cond, to_id))
        else:
            cur.execute('UPDATE evolution SET evolve_condition = %s WHERE to_sprite_id = %s', (cond, to_id))
        if cur.rowcount < 1:
            raise ValueError('evolution_override 第 %d 行：to_sprite_id=%s 没有进化边（新增请用 mode=insert）'
                             % (i, to_id))
    return len(rows)


def apply_all(conn, override_dir: str = OVERRIDES, verbose: bool = True) -> dict[str, int]:
    """在已有 base 数据的连接上重放覆盖层（不 commit，由调用方统一提交）。"""
    cur = conn.cursor(pymysql.cursors.DictCursor)
    plan = [
        ('sprite_delete', 'sprite_delete.csv', _apply_sprite_delete),
        ('move_new', 'move_new.csv', _apply_move_new),
        ('sprite_new', 'sprite_new.csv', _apply_sprite_new),
        ('sprite_patch', 'sprite_patch.csv', _apply_sprite_patch),
        ('sprite_move_patch', 'sprite_move_patch.csv', _apply_sprite_move_patch),
        ('egg_range_patch', 'egg_range_patch.csv', _apply_egg_patch),
        ('evolution_rule', 'evolution_rule.csv', _apply_evolution_rules),
        ('evolution_override', 'evolution_override.csv', _apply_evolution),
    ]
    counts: dict[str, int] = {}
    for label, fname, fn in plan:
        rows = _rows(os.path.join(override_dir, fname))
        for j, row in enumerate(rows, 1):
            try:
                _need(row, 'source', 'recorded_at')   # 人工数据必须可追溯
            except ValueError as e:
                raise RuntimeError('覆盖层 %s 第 %d 行：%s' % (fname, j, e)) from e
        try:
            counts[label] = fn(cur, rows) if rows else 0
        except Exception as e:  # noqa: BLE001
            raise RuntimeError('覆盖层 %s 失败：%s' % (fname, e)) from e
        if verbose and counts[label]:
            print('  覆盖层 %-20s %d 行' % (fname, counts[label]))
    return counts


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('--db', default=None)
    ap.add_argument('--dir', default=OVERRIDES)
    args = ap.parse_args(argv)

    sys.path.insert(0, os.path.join(ROOT, 'tools'))
    from import_all import connect

    conn = connect(args.db)
    try:
        counts = apply_all(conn, args.dir)
    finally:
        conn.rollback()
        conn.close()
    print('覆盖层统计：', counts, '（本命令不提交，仅校验）')
    return 0


if __name__ == '__main__':
    raise SystemExit(main(sys.argv[1:]))
