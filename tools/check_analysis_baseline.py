"""课设快照 4f685ac 的只读检查。对账和执行计划，不发布任何规则。"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

from sqlalchemy.engine import Connection

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
from app.db import engine

SNAPSHOT_HASH = "5219075a737a88342ef7bd1deae434d7fbb761a023d40907da61e50924a1806d"
CHECKS = {
    "精灵、可见家族、双属性、非首领、有效首领、全零、单项超过150": (
        """SELECT COUNT(*), COUNT(DISTINCT family_id), SUM(attr2_id IS NOT NULL),
                  SUM(NOT is_leader_form), SUM(is_leader_form AND stat_total>0),
                  SUM(stat_total=0), SUM(GREATEST(hp,phy_atk,phy_def,mag_atk,mag_def,spd)>150)
           FROM sprite WHERE implemented=1""",
        (605, 203, 287, 532, 53, 20, 39),
    ),
    "六项最大值": (
        """SELECT MAX(hp), MAX(phy_atk), MAX(phy_def), MAX(mag_atk), MAX(mag_def), MAX(spd)
           FROM sprite WHERE implemented=1""",
        (290, 200, 183, 192, 183, 150),
    ),
    "可见学习关系、去重后的精灵技能对": (
        """SELECT COUNT(*), COUNT(DISTINCT sm.sprite_id,sm.move_id)
           FROM sprite_move sm JOIN sprite s ON sm.sprite_id=s.id WHERE s.implemented=1""",
        (17394, 17369),
    ),
    "可见进化边、缺条件、跨家族": (
        """SELECT COUNT(*), SUM(e.evolve_condition IS NULL OR e.evolve_condition=''),
                  SUM(a.family_id<>b.family_id)
           FROM evolution e JOIN sprite a ON a.id=e.from_sprite_id
           JOIN sprite b ON b.id=e.to_sprite_id WHERE a.implemented=1 AND b.implemented=1""",
        (369, 69, 0),
    ),
}


def check_source(conn: Connection) -> None:
    raw = (ROOT / "data/upstream/public/data/types.json").read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    print("types.json SHA-256", digest)
    rows = json.loads(raw)
    types = dict(
        conn.exec_driver_sql("SELECT id,name_en FROM type WHERE is_filterable=1").all()
    )
    if (
        len(rows) != 19
        or len(types) != 18
        or {t["id"]: t["name"] for t in rows if t["name"] != "Leader"} != types
    ):
        raise ValueError("原始属性与库中可筛选属性不一致")
    names = set(types.values())
    weak = resist = 0
    for row in rows:
        if row["id"] not in types:
            continue
        attacks = row["vulnerable_to"] + row["resistant_to"]
        if len(set(attacks)) != len(attacks) or set(attacks) - names:
            raise ValueError(f"克制数据存在重复、冲突或未知属性，防守方 {row['name']}")
        weak += len(row["vulnerable_to"])
        resist += len(row["resistant_to"])
    counts = (weak, resist, len(types) ** 2 - weak - resist)
    print("候选关系（克制、抵抗、中性）", counts)
    if counts != (50, 63, 211) or digest != SNAPSHOT_HASH:
        raise ValueError("上游快照变化，请重新核实证据")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--explain", action="store_true", help="附 MySQL 估算与真实执行计划"
    )
    args = parser.parse_args()
    valid = True
    with engine.connect() as conn:
        conn.exec_driver_sql("START TRANSACTION READ ONLY")
        print("库与版本", conn.exec_driver_sql("SELECT DATABASE(),VERSION()").one())
        check_source(conn)
        for label, (query, expected) in CHECKS.items():
            actual = tuple(
                int(value or 0) for value in conn.exec_driver_sql(query).one()
            )
            print("PASS" if actual == expected else "FAIL", label, actual)
            valid &= actual == expected
            if args.explain:
                for plan in conn.exec_driver_sql("EXPLAIN " + query).mappings():
                    print(
                        {
                            key: plan[key]
                            for key in ("table", "type", "key", "rows", "Extra")
                        }
                    )
                print(conn.exec_driver_sql("EXPLAIN ANALYZE " + query).scalar_one())
        conn.rollback()
    return 0 if valid else 1


if __name__ == "__main__":
    raise SystemExit(main())
