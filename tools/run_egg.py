# -*- coding: utf-8 -*-
"""命令行跑 db/queries/egg_solve.sql（手动验收 / EXPLAIN）。

用法：
    py -3.12 -X utf8 tools/run_egg.py --w 19.618 --h 33
    py -3.12 -X utf8 tools/run_egg.py --w 19.618 --h 33 --explain
"""
from __future__ import annotations

import argparse
import io
import os
import sys
from decimal import Decimal

from sqlalchemy import create_engine, text

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SQL = io.open(os.path.join(ROOT, 'db', 'queries', 'egg_solve.sql'), encoding='utf-8').read()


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
    ap.add_argument('--w', type=str, required=True)
    ap.add_argument('--h', type=str, required=True)
    ap.add_argument('--sid', type=int, default=None, help='明牌蛋：已知物种 id')
    ap.add_argument('--db', default=None)
    ap.add_argument('--explain', action='store_true')
    args = ap.parse_args(argv)

    env = load_env()
    url = env['ROCO_DB_URL'] if not args.db else 'mysql+pymysql://%s:%s@%s:%s/%s?charset=utf8mb4' % (
        env['ROCO_DB_USER'], env['ROCO_DB_PASSWORD'], env['ROCO_DB_HOST'], env['ROCO_DB_PORT'], args.db)
    params = {'w': Decimal(args.w), 'h': Decimal(args.h), 'sid': args.sid}

    engine = create_engine(url)
    with engine.connect() as conn:
        if args.explain:
            for r in conn.execute(text('EXPLAIN ' + SQL), params).mappings():
                print(' | '.join('%s=%s' % (k, v) for k, v in r.items()))
            return 0
        rows = conn.execute(text(SQL), params).mappings().all()
        print('sprite_id\tdisplay_name\tt\tt_pct\tbody_kg\tresidual\tmedal\tprob')
        for r in rows[:10]:
            print('%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s' % (
                r['sprite_id'], r['display_name'], r['t'], r['t_pct'],
                r['predicted_body_weight'], r['residual_cm'], r['medal'], r['prob_model']))
        print('(%d candidates)' % len(rows))
        print('prob_sum=%.4f' % sum(float(r['prob_model']) for r in rows))
    return 0


if __name__ == '__main__':
    raise SystemExit(main(sys.argv[1:]))
