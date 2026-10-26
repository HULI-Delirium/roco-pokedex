# -*- coding: utf-8 -*-
"""P3 勘察脚本：Q-A ~ Q-G 的口径统计 + 计数核对。只打印结论性数字，不打印原始 JSON。

用法（在项目根目录）：
    py -3.12 -X utf8 tools/probe_p3.py                # 全部
    py -3.12 -X utf8 tools/probe_p3.py QA QB          # 只跑指定小节
    py -3.12 -X utf8 tools/probe_p3.py --list         # 列出小节

数据前提：data/upstream/public/data（git sparse-checkout，commit 4f685ac）。
输出即 docs/02-data-dictionary.md 的"可复现命令"，每个数字都能在这里找到。
"""
from __future__ import annotations

import glob
import io
import json
import os
import sys
from collections import Counter, defaultdict

ROOT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data', 'upstream', 'public', 'data')

_cache: dict[str, object] = {}


def jload(rel: str):
    p = os.path.join(ROOT, rel)
    if p not in _cache:
        with io.open(p, encoding='utf-8') as f:
            _cache[p] = json.load(f)
    return _cache[p]


def binrows(name: str) -> list[dict]:
    d = jload(os.path.join('BinData', name + '.json'))
    rows = d.get('RocoDataRows', d)
    return list(rows.values()) if isinstance(rows, dict) else rows


def table_rows(rel: str) -> list[dict]:
    d = jload(rel)
    if isinstance(d, list):
        return d
    rows = d.get('RocoDataRows', d)
    return list(rows.values()) if isinstance(rows, dict) else rows


def pets_all() -> dict[int, dict]:
    out: dict[int, dict] = {}
    for f in glob.glob(os.path.join(ROOT, 'pets', '*.json')):
        d = json.load(io.open(f, encoding='utf-8'))
        out[int(d['id'])] = d
    return out


_pets: dict[int, dict] | None = None


def pets() -> dict[int, dict]:
    global _pets
    if _pets is None:
        _pets = pets_all()
    return _pets


def pb() -> dict[int, dict]:
    return {int(r['id']): r for r in binrows('PETBASE_CONF')}


def zh_name(pid: int) -> str:
    p = pets().get(pid)
    if p:
        return p['localized']['zh']['name']
    return (pb().get(pid) or {}).get('name', '')


def hr(t: str) -> None:
    print('\n' + '=' * 10 + ' ' + t + ' ' + '=' * 10)


def section_counts() -> None:
    hr('C 计数核对')
    print('pets=%d PETBASE=%d PET_EGG=%d EVOLUTION=%d HANDBOOK=%d LEVEL_SKILL=%d SKILL=%d PET_CONF=%d' % (
        len(pets()), len(pb()), len(binrows('PET_EGG_CONF')), len(binrows('PET_EVOLUTION_CONF')),
        len(binrows('PET_HANDBOOK')), len(binrows('LEVEL_SKILL_CONF')), len(binrows('SKILL_CONF')),
        len(binrows('PET_CONF'))))
    print('Pets.json=%d moves.json=%d types.json=%d' % (
        len(table_rows('Pets.json')), len(table_rows('moves.json')), len(table_rows('types.json'))))
    print('BinData 文件数=%d' % len([f for f in os.listdir(os.path.join(ROOT, 'BinData')) if f.endswith('.json')]))
    b = {int(r['id']) for r in binrows('PETBASE_CONF')}
    t = {int(r['id']) for r in table_rows('tables/PETBASE_CONF.json')}
    print('PETBASE BinData==tables: %s (diff=%d)' % (b == t, len(b ^ t)))


def section_qa() -> None:
    hr('Q-A 形态显示名')
    P = pets()
    print('pets.form=="default": %d/%d' % (sum(1 for p in P.values() if p.get('form') == 'default'), len(P)))
    forms = [r.get('form') for r in pb().values() if str(r.get('form') or '').strip()]
    print('PETBASE.form 非空: %d/%d ; 去重=%d' % (len(forms), len(pb()), len(set(forms))))
    print('form 取值 top8:', Counter(forms).most_common(8))
    disp = {}
    for pid in P:
        base = zh_name(pid)
        f = str((pb().get(pid) or {}).get('form') or '').strip()
        # 2026-10-26 拍板：form 为空或"首领形态"时不拼后缀（首领形态是标签）
        disp[pid] = '%s（%s）' % (base, f) if f and f != '首领形态' else base
    dup = Counter(disp.values())
    print('拼名规则: 空/首领形态→不拼，其余→基础名（form）')
    print('拼名 1065 条 ; 重名显示名=%d 个 / 涉及=%d 条' % (sum(1 for v in dup.values() if v > 1), sum(v for v in dup.values() if v > 1)))
    print('重名 top5:', [(k, v) for k, v in dup.most_common(5) if v > 1])
    print('最长显示名=%d 字' % max(len(v) for v in disp.values()))
    print('含括号的 form: %d ; form==基础名: %d ; form=="首领形态": %d' % (
        sum(1 for f in forms if '（' in f or '(' in f), sum(1 for pid in P if str((pb().get(pid) or {}).get('form') or '') == zh_name(pid)),
        forms.count('首领形态')))
    print('5 条对照:', [(pid, zh_name(pid), (pb().get(pid) or {}).get('form'), disp[pid]) for pid in list(P)[:3]] +
          [(pid, zh_name(pid), (pb().get(pid) or {}).get('form'), disp[pid]) for pid in P if (pb().get(pid) or {}).get('form')][:2])
    print('中文名重复=%d ; 英文名重复=%d' % (
        sum(1 for v in Counter(zh_name(pid) for pid in P).values() if v > 1),
        sum(1 for v in Counter(p['name'] for p in P.values()).values() if v > 1)))


def section_qb() -> None:
    hr('Q-B 家族口径')
    P = pets()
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

    for pid, p in P.items():
        find(pid)
        for st in (p.get('evolution_tree') or {}).get('stages') or []:
            for m in st.get('monsters') or []:
                union(pid, int(m['id']))
    groups: dict[int, list[int]] = defaultdict(list)
    for pid in P:
        groups[find(pid)].append(pid)
    sizes = Counter(len(v) for v in groups.values())
    print('pets.evolution_tree 并查集: 家族=%d ; 单成员=%d ; 最大=%d ; 成员分布 top6=%s' % (
        len(groups), sizes[1], max(sizes), sizes.most_common(6)))
    chains = {int(r['id']): [int(c['petbase_id']) for c in r.get('evolution_chain') or []] for r in binrows('PET_EVOLUTION_CONF')}
    union_ids = set().union(*chains.values())
    print('PET_EVOLUTION_CONF: 链=%d ; 成员并集=%d ; 覆盖 sprite=%d/1065' % (
        len(chains), len(union_ids), len(union_ids & set(P))))
    for pid in (3001, 3002, 3288, 4005):
        mine = set()
        for st in (P[pid].get('evolution_tree') or {}).get('stages') or []:
            for m in st.get('monsters') or []:
                mine.add(int(m['id']))
        hit = [k for k, ids in chains.items() if pid in ids]
        print('  %d(%s) tree=%s ; chain=%s=%s' % (pid, zh_name(pid), sorted(mine), hit, chains[hit[0]] if hit else []))


def section_qc() -> None:
    hr('Q-C 学习面')
    P = pets()
    lvl = {int(r['id']): r for r in binrows('LEVEL_SKILL_CONF')}
    print('LEVEL_SKILL=%d ; ∩sprite=%d ; 仅表=%d ; 仅sprite=%d' % (
        len(lvl), len(set(lvl) & set(P)), len(set(lvl) - set(P)), len(set(P) - set(lvl))))
    print('level[]=%d ; machine=%d' % (sum(len(r.get('level') or []) for r in lvl.values()),
                                        sum(len(r.get('machine_skill_group') or []) for r in lvl.values())))
    pool = {int(m['id']) for p in P.values() for m in p.get('move_pool') or []}
    stone = {int(m['id']) for p in P.values() for m in p.get('move_stones') or []}
    lid = {int(e['param']) for r in lvl.values() for e in r.get('level') or []}
    mid = {int(m['machine_skill_id']) for r in lvl.values() for m in r.get('machine_skill_group') or []}
    print('pool=%d stone=%d ; level⊆pool=%s ; machine⊆stone=%s' % (
        len(pool), len(stone), lid <= pool, mid <= stone))
    with_pool = {pid for pid, p in P.items() if p.get('move_pool')}
    gap = with_pool - set(lvl)
    print('有 move_pool 无 LEVEL_SKILL=%d (已实装 %d)' % (len(gap), sum(1 for pid in gap if P[pid].get('implemented'))))
    blood = [r[c] for r in lvl.values() for c in r if c.startswith('blood_skill_') and c != 'blood_skill_level_point' and r[c]]
    print('血脉技能非空=%d ; 去重=%d ; legendary 非空=%d' % (
        len(blood), len(set(blood)), sum(1 for r in lvl.values() if r.get('legendary_skill'))))


def section_qd() -> None:
    hr('Q-D PET_CONF')
    rows = binrows('PET_CONF')
    bases = Counter(int(r['base_id']) for r in rows if r.get('base_id') is not None)
    print('行=%d ; base_id 去重=%d ; 缺 base_id=%d ; ⊆PETBASE=%s ; PETBASE 未被引用=%d' % (
        len(rows), len(bases), sum(1 for r in rows if not r.get('base_id')), set(bases) <= set(pb()), len(set(pb()) - set(bases))))
    print('每 base 行数 top5:', bases.most_common(5))


def section_qe() -> None:
    hr('Q-E 图鉴编号')
    pbid = [r.get('pictorial_book_id') for r in pb().values()]
    print('pictorial_book_id 非空=%d/%d ; 去重=%d ; 重复号 top5=%s' % (
        sum(1 for x in pbid if x is not None), len(pbid), len({x for x in pbid if x is not None}),
        [(k, v) for k, v in Counter(x for x in pbid if x is not None).most_common(5) if v > 1]))
    pfs = [r.get('petfree_sort') for r in pb().values() if r.get('petfree_sort') is not None]
    print('petfree_sort 非空=%d ; 去重值=%d（是排序桶，不是编号）' % (len(pfs), len(set(pfs))))
    hb = set()
    for r in binrows('PET_HANDBOOK'):
        for g in r.get('include_petbase_id') or []:
            for i in g.get('petbase_id') or []:
                hb.add(int(i))
    print('PET_HANDBOOK 覆盖 petbase=%d ; 覆盖 sprite=%d/1065' % (len(hb), len(hb & set(pets()))))


def section_qf() -> None:
    hr('Q-F 蛋区间对齐')
    P = pets()
    egg = {int(r['pet_id']): r for r in binrows('PET_EGG_CONF')}
    bp = {pid: int(p['breeding']['pet_id']) for pid, p in P.items() if (p.get('breeding') or {}).get('pet_id')}
    print('pets 有 breeding.pet_id=%d/%d ; 命中 PET_EGG=%d ; PET_EGG 未被引用=%d' % (
        len(bp), len(P), sum(1 for v in bp.values() if v in egg), len(set(egg) - set(bp.values()))))
    print('//1000 公式成立=%d/%d' % (sum(1 for pid, v in bp.items() if v // 1000 == pid), len(bp)))
    same = sum(1 for pid, v in bp.items() if egg.get(v, {}).get('name') == zh_name(pid))
    print('breeding.pet_id 对应的 egg.name == sprite 名: %d/%d' % (same, len(bp)))
    print('反例:', [(pid, zh_name(pid), egg[v].get('name')) for pid, v in list(bp.items()) if egg.get(v, {}).get('name') != zh_name(pid)][:3])
    names = Counter(zh_name(pid) for pid in P)
    egg_names = {r.get('name') for r in egg.values()}
    hit_rows = sum(1 for r in egg.values() if r.get('name') in names)
    covered = sum(1 for pid in P if zh_name(pid) in egg_names)
    print('egg.name 精确命中精灵名: %d/1623 行 ; 覆盖精灵=%d/1065' % (hit_rows, covered))
    print('蛋重 vs 成体体重（克）:')
    for pid in (3001, 3002, 3004):
        e = egg.get(bp.get(pid, -1), {})
        b = pb()[pid]
        print('  %d %s: egg %s..%s g / %s..%s cm ; PETBASE %s..%s g / %s..%s cm' % (
            pid, zh_name(pid), e.get('weight_low'), e.get('weight_high'), e.get('height_low'), e.get('height_high'),
            b.get('weight_low'), b.get('weight_high'), b.get('height_low'), b.get('height_high')))


def section_qg() -> None:
    hr('Q-G 技能 id 空间')
    skill = {int(r['id']): r for r in binrows('SKILL_CONF')}
    seg = Counter('2xxxxx' if 200000 <= i < 1000000 else ('7xxxxxx' if i < 8000000 else 'other') for i in skill)
    print('SKILL_CONF=%d ; 分段=%s ; min=%d max=%d' % (len(skill), dict(seg), min(skill), max(skill)))
    P = pets()
    ids = {int(m['id']) for p in P.values() for m in (p.get('move_pool') or []) + (p.get('move_stones') or [])}
    print('pets 技能并集=%d ; 命中 SKILL_CONF=%d (%.1f%%)' % (len(ids), len(ids & set(skill)), 100.0 * len(ids & set(skill)) / len(ids)))
    mv = table_rows('moves.json')
    print('moves.json=%d ; id 范围 %d..%d ; 与 SKILL_CONF 交集=%d' % (
        len(mv), min(int(m['id']) for m in mv), max(int(m['id']) for m in mv), len({int(m['id']) for m in mv} & set(skill))))
    psi = jload('PetSkillIndex.json')
    print('PetSkillIndex entries=%d skills=%d ; skills∩SKILL=%d ; ∩pets技能=%d' % (
        len(psi.get('entries') or []), len(psi.get('skills') or []),
        len({int(s['id']) for s in psi.get('skills') or []} & set(skill)),
        len({int(s['id']) for s in psi.get('skills') or []} & ids)))


def section_qt() -> None:
    hr('Q-T tables/ 与 BinData/ 是否等价')

    def rowof(rel: str) -> dict:
        d = jload(rel)
        r = d.get('RocoDataRows', d) if isinstance(d, dict) else d
        return r if isinstance(r, dict) else {str(i): v for i, v in enumerate(r)}

    names = sorted(f[:-5] for f in os.listdir(os.path.join(ROOT, 'tables')) if f.endswith('.json'))
    same = 0
    for name in names:
        a = rowof(os.path.join('tables', name + '.json'))
        b = rowof(os.path.join('BinData', name + '.json'))
        ok = a == b
        same += ok
        print('  %-28s tables=%-5d bin=%-5d content_equal=%s' % (name, len(a), len(b), ok))
    print('tables/ 文件=%d ; 与 BinData 完全相同=%d' % (len(names), same))


def section_qi() -> None:
    hr('Q-I 建表细节核对')
    P = pets()
    moves: dict[int, dict] = {}
    for p in P.values():
        for m in (p.get('move_pool') or []) + (p.get('move_stones') or []):
            moves[int(m['id'])] = m
    descs = [((m.get('localized') or {}).get('zh', {}).get('description') or m.get('description') or '') for m in moves.values()]
    print('技能=%d ; 描述最长=%d 字 ; 空描述=%d ; 技能名最长=%d 字' % (
        len(moves), max(len(d) for d in descs), sum(1 for d in descs if not d), max(len(m.get('name') or '') for m in moves.values())))
    print('分类计数:', dict(Counter(m.get('move_category') for m in moves.values())))
    print('属性 id 范围:', min(m['move_type']['id'] for m in moves.values()), '-', max(m['move_type']['id'] for m in moves.values()))

    lvl = {int(r['id']): r for r in binrows('LEVEL_SKILL_CONF')}
    dup_lv = sum(sum(v - 1 for v in Counter(int(e['param']) for e in r.get('level') or []).values() if v > 1) for r in lvl.values())
    dup_ms = sum(sum(v - 1 for v in Counter(int(m['machine_skill_id']) for m in r.get('machine_skill_group') or []).values() if v > 1) for r in lvl.values())
    print('同精灵同技能重复: level=%d ; machine=%d' % (dup_lv, dup_ms))

    cond = 0
    edges = 0
    maxlen = 0
    for p in P.values():
        frm = p.get('evolves_from_id')
        if frm is None:
            continue
        edges += 1
        cs = []
        for st in (p.get('evolution_tree') or {}).get('stages') or []:
            for m in st.get('monsters') or []:
                if int(m['id']) == int(p['id']):
                    cs = m.get('evolution_conditions') or []
        if cs:
            cond += 1
            maxlen = max(maxlen, len('；'.join(cs)))
    print('进化边=%d ; 有条件=%d ; 无条件=%d ; 条件最长=%d 字' % (edges, cond, edges - cond, maxlen))

    attr = binrows('ATTRIBUTE_CONF')
    print('ATTRIBUTE_CONF=%d ; 字段=%s' % (len(attr), sorted(attr[0].keys())))


def section_qj() -> None:
    hr('Q-J 家族/进化补充')
    P = pets()
    roots = sum(1 for p in P.values() if p.get('evolves_from_id') is None)
    print('无 evolves_from_id（链根）=%d ; 有=%d' % (roots, len(P) - roots))
    print('主类型分布:', dict(sorted(Counter(p['main_type']['id'] for p in P.values()).items())))
    print('副类型分布:', dict(sorted(Counter(p['sub_type']['id'] for p in P.values() if p.get('sub_type')).items())))


def section_qh() -> None:
    hr('Q-H 奖牌 / 实装 / 赛季')
    P = pets()
    print('implemented=True: %d ; False: %d' % (sum(1 for p in P.values() if p.get('implemented')), sum(1 for p in P.values() if not p.get('implemented'))))
    print('sub_type 非空: %d ; is_leader_form=True: %d' % (sum(1 for p in P.values() if p.get('sub_type')), sum(1 for p in P.values() if p.get('is_leader_form'))))
    print('main_type id=20 的精灵: %s' % [pid for pid, p in P.items() if p['main_type']['id'] == 20])
    med = binrows('MEDAL_CONF')
    m1 = next(r for r in med if r.get('id') == 1001)
    m2 = next(r for r in med if r.get('id') == 1002)
    print('MEDAL 1001=%r desc=%r' % (m1.get('name'), m1.get('desc')))
    print('MEDAL 1002=%r desc=%r' % (m2.get('name'), m2.get('desc')))
    season = binrows('SEASON_CONF')
    tips = binrows('SEASON_TIPS_NEW_PET_CONF')
    print('SEASON_CONF=%d 条（%s）; SEASON_TIPS_NEW_PET_CONF=%d 条, new_pet=%d 个' % (
        len(season), [r.get('s_title') for r in season], len(tips), len(tips[0].get('new_pet') or [])))


SECTIONS = {
    'C': section_counts,
    'QA': section_qa,
    'QB': section_qb,
    'QC': section_qc,
    'QD': section_qd,
    'QE': section_qe,
    'QF': section_qf,
    'QG': section_qg,
    'QH': section_qh,
    'QI': section_qi,
    'QJ': section_qj,
    'QT': section_qt,
}


def main(argv: list[str]) -> int:
    if not os.path.isdir(ROOT):
        print('数据目录不存在：%s' % ROOT, file=sys.stderr)
        return 2
    if '--list' in argv:
        print('小节: ' + ' '.join(SECTIONS))
        return 0
    want = [a.upper() for a in argv if not a.startswith('-')] or list(SECTIONS)
    for name in want:
        fn = SECTIONS.get(name)
        if fn is None:
            print('未知小节: %s（--list 查看）' % name, file=sys.stderr)
            return 2
        fn()
    return 0


if __name__ == '__main__':
    raise SystemExit(main(sys.argv[1:]))
