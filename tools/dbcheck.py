# -*- coding: utf-8 -*-
"""导入后体检：各表行数 + 执行 db/verify.sql + 中文抽样 + 蛋区间 QC 摘要。

用法：py -3.12 -X utf8 tools/dbcheck.py [--db roco]
退出码：0 = 断言/孤儿全为 0；1 = 有异常。
"""
from __future__ import annotations

import argparse
import io
import os
import sys

import pymysql

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
from import_all import connect  # noqa: E402  复用 .env 解析

TABLES = ('type', 'family', 'sprite', 'move', 'evolution', 'sprite_move', 'sprite_egg_range', 'egg_case', 'type_rule_set', 'type_matchup')


def run_verify(cur) -> bool:
    path = os.path.join(ROOT, 'db', 'verify.sql')
    with io.open(path, encoding='utf-8') as f:
        sql = f.read()
    ok = True
    for stmt in [s.strip() for s in sql.split(';') if s.strip()]:
        cur.execute(stmt)
        rows = cur.fetchall()
        if not rows:
            continue
        cols = list(rows[0].keys())
        print(' | '.join(cols))
        for r in rows:
            vals = [str(r[c]) for c in cols]
            line = ' | '.join(vals)
            print(line)
            if 'violations' in cols and int(r['violations']) != 0:
                ok = False
            if 'orphans' in cols and int(r['orphans']) != 0:
                ok = False
        print()
    return ok


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('--db', default='roco')
    args = ap.parse_args(argv)

    conn = connect(args.db)
    cur = conn.cursor()
    try:
        print('== 库 %s ==' % args.db)
        for t in TABLES:
            cur.execute('SELECT COUNT(*) AS c FROM %s' % t)
            print('  %-16s %d' % (t, cur.fetchone()['c']))
        print('\n== db/verify.sql ==')
        ok = run_verify(cur)

        print('== 中文抽样（防乱码）==')
        samples = [
            ("精灵", "SELECT s.id, s.display_name, t1.name AS attr1, t2.name AS attr2, s.stat_total "
                     "FROM sprite s JOIN type t1 ON t1.id = s.attr1_id "
                     "LEFT JOIN type t2 ON t2.id = s.attr2_id "
                     "WHERE s.display_name LIKE '%%治愈兔%%' ORDER BY s.id LIMIT 3"),
            ("技能", "SELECT id, name, type_id, cost, power FROM move WHERE name = '偷袭'"),
            ("学习面", "SELECT sm.sprite_id, s.display_name, sm.learn_method, sm.learn_level "
                       "FROM sprite_move sm JOIN sprite s ON s.id = sm.sprite_id "
                       "WHERE sm.move_id = 7020490 ORDER BY sm.learn_method, s.id LIMIT 5"),
        ]
        for label, sql in samples:
            cur.execute(sql)
            rows = cur.fetchall()
            print('  [%s] %d 行' % (label, len(rows)))
            for r in rows:
                print('    ' + ' | '.join(str(v) for v in r.values()))

        print('\n== 蛋区间 QC ==')
        cur.execute(
            "SELECT SUM(ABS(r.weight_min / s.body_weight_min / 0.35 - 1) <= 0.01 "
            "       AND ABS(r.weight_max / s.body_weight_max / 0.40 - 1) <= 0.01) AS ok_cnt, "
            "       SUM(NOT (ABS(r.weight_min / s.body_weight_min / 0.35 - 1) <= 0.01 "
            "       AND ABS(r.weight_max / s.body_weight_max / 0.40 - 1) <= 0.01)) AS suspect_cnt, "
            "       COUNT(*) AS total FROM sprite_egg_range r JOIN sprite s ON s.id = r.sprite_id")
        q = cur.fetchone()
        print('  总数=%s ; 比值合格=%s ; 可疑=%s' % (q['total'], q['ok_cnt'], q['suspect_cnt']))

        print('\n== 三枚实蛋回归（SQL 复算）==')
        cur.execute(
            "SELECT c.weight_kg, c.size_cm, r.sprite_id, r.weight_min, r.weight_max, "
            "       ROUND((c.weight_kg - r.weight_min) / (r.weight_max - r.weight_min), 5) AS t, "
            "       ROUND(s.body_weight_min + (c.weight_kg - r.weight_min) / (r.weight_max - r.weight_min) "
            "             * (s.body_weight_max - s.body_weight_min), 3) AS body_kg, "
            "       CASE WHEN (c.weight_kg - r.weight_min) / (r.weight_max - r.weight_min) >= 0.98 THEN 'big' "
            "            WHEN (c.weight_kg - r.weight_min) / (r.weight_max - r.weight_min) <= 0.02 THEN 'small' "
            "            ELSE 'none' END AS medal_calc, c.expected_medal "
            "FROM egg_case c JOIN sprite_egg_range r ON r.sprite_id = c.hatched_sprite_id "
            "JOIN sprite s ON s.id = r.sprite_id ORDER BY c.id")
        for r in cur.fetchall():
            print('  蛋 %s kg / %s cm -> sprite %s t=%s body=%s medal=%s (期望 %s)' % (
                r['weight_kg'], r['size_cm'], r['sprite_id'], r['t'], r['body_kg'], r['medal_calc'], r['expected_medal']))
        return 0 if ok else 1
    finally:
        cur.close()
        conn.close()


if __name__ == '__main__':
    raise SystemExit(main(sys.argv[1:]))
