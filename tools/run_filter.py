# -*- coding: utf-8 -*-
"""在命令行跑 db/queries/sprite_filter.sql（手动验收 / EXPLAIN 用）。

用法：
    py -3.12 -X utf8 tools/run_filter.py --sel1 3 --sel2 2          # 火+草
    py -3.12 -X utf8 tools/run_filter.py --sel1 3                   # 只选火（D-008 特例）
    py -3.12 -X utf8 tools/run_filter.py --sel1 3 --sel2 2 --explain
    py -3.12 -X utf8 tools/run_filter.py --kw 治愈兔 --db roco
"""
from __future__ import annotations

import argparse
import io
import os
import sys

from sqlalchemy import create_engine, text

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load_env() -> dict[str, str]:
    env = {}
    with io.open(os.path.join(ROOT, '.env'), encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith('#') and '=' in line:
                k, v = line.split('=', 1)
                env[k.strip()] = v.strip()
    return env


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('--sel1', type=int, default=None)
    ap.add_argument('--sel2', type=int, default=None)
    ap.add_argument('--kw', default=None)
    ap.add_argument('--impl', type=int, default=None, choices=[0, 1])
    ap.add_argument('--db', default=None)
    ap.add_argument('--explain', action='store_true')
    ap.add_argument('--limit', type=int, default=12)
    args = ap.parse_args(argv)

    env = load_env()
    url = env['ROCO_DB_URL'] if not args.db else 'mysql+pymysql://%s:%s@%s:%s/%s?charset=utf8mb4' % (
        env['ROCO_DB_USER'], env['ROCO_DB_PASSWORD'], env['ROCO_DB_HOST'], env['ROCO_DB_PORT'], args.db)

    sql = io.open(os.path.join(ROOT, 'db', 'queries', 'sprite_filter.sql'), encoding='utf-8').read()
    params = {
        'sel1': args.sel1,
        'sel2': args.sel2,
        'kw_like': ('%' + args.kw + '%') if args.kw else None,
        'kw_raw': args.kw,
        'impl': args.impl,
    }

    engine = create_engine(url)
    with engine.connect() as conn:
        if args.explain:
            for r in conn.execute(text('EXPLAIN ' + sql), params).mappings():
                print(' | '.join('%s=%s' % (k, v) for k, v in r.items()))
            return 0

        rows = conn.execute(text(sql + ' LIMIT :limit'), dict(params, limit=args.limit)).mappings().all()
        print('id\tdisplay_name\tattr1\tattr2\ttier\tgrp')
        for r in rows:
            print('%s\t%s\t%s\t%s\t%s\t%s' % (
                r['id'], r['display_name'], r['attr1_name'], r['attr2_name'], r['tier'], r['grp']))
        print('(%d rows)' % len(rows))
    return 0


if __name__ == '__main__':
    raise SystemExit(main(sys.argv[1:]))
