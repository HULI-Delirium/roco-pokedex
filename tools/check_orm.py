# -*- coding: utf-8 -*-
"""比对 ORM 模型与 information_schema：列名 / 可空性 / 列数。

用法：py -3.12 -X utf8 tools/check_orm.py [--db roco]
退出码：0 = 无差异；1 = 有差异（打印差异表）。
"""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'backend'))


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('--db', default=None)
    args = ap.parse_args(argv)

    if args.db:
        # 用同一个 .env 拼一个指向指定库的 URL
        env = {}
        with open(ROOT / '.env', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith('#') and '=' in line:
                    k, v = line.split('=', 1)
                    env[k.strip()] = v.strip()
        os.environ['ROCO_DB_URL'] = 'mysql+pymysql://%s:%s@%s:%s/%s?charset=utf8mb4' % (
            env['ROCO_DB_USER'], env['ROCO_DB_PASSWORD'], env['ROCO_DB_HOST'], env['ROCO_DB_PORT'], args.db)

    from sqlalchemy import create_engine, inspect

    from app.config import get_settings
    from app.models import Base

    engine = create_engine(get_settings().roco_db_url)
    insp = inspect(engine)
    diffs: list[str] = []
    total_cols = 0
    for table in Base.metadata.sorted_tables:
        if table.name not in insp.get_table_names():
            diffs.append('[缺表] %s' % table.name)
            continue
        db_cols = {c['name']: bool(c['nullable']) for c in insp.get_columns(table.name)}
        orm_cols = {c.name: bool(c.nullable) for c in table.columns}
        total_cols += len(db_cols)
        for name in sorted(set(orm_cols) - set(db_cols)):
            diffs.append('[ORM 多列] %s.%s' % (table.name, name))
        for name in sorted(set(db_cols) - set(orm_cols)):
            diffs.append('[ORM 少列] %s.%s' % (table.name, name))
        for name in sorted(set(db_cols) & set(orm_cols)):
            if db_cols[name] != orm_cols[name]:
                diffs.append('[可空性] %s.%s db=%s orm=%s' % (table.name, name, db_cols[name], orm_cols[name]))
        print('%-18s 列=%2d  OK' % (table.name, len(db_cols)))

    print('\n表数=%d ; 列总数=%d ; 差异=%d' % (len(Base.metadata.sorted_tables), total_cols, len(diffs)))
    for d in diffs:
        print('  ' + d)
    return 0 if not diffs else 1


if __name__ == '__main__':
    raise SystemExit(main(sys.argv[1:]))
