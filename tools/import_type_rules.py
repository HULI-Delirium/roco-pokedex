"""导入课设候选矩阵。只新增 pending 版本，重复运行只读核对，禁止覆盖。"""

from __future__ import annotations

import argparse
import hashlib
import json
from decimal import Decimal

from sqlalchemy.engine import Connection
from upgrade_analysis import ROOT, database

LABEL = "4f685ac-20260525-candidate"
SOURCE = "data/upstream/public/data/types.json"
EVIDENCE = (
    SOURCE
    + " | https://loyshowdown.com/app/articles/54192c55-0c93-4cd4-926c-027174b807d5 | https://wiki.biligame.com/nrc/克制计算器"
)
SHA = "5219075a737a88342ef7bd1deae434d7fbb761a023d40907da61e50924a1806d"


def candidate(conn: Connection) -> list[tuple[int, int, Decimal]]:
    raw = (ROOT / SOURCE).read_bytes()
    if hashlib.sha256(raw).hexdigest() != SHA:
        raise ValueError("类型数据快照不匹配，须重新核验")
    records = json.loads(raw)
    elements = {item["id"]: item for item in records if item["name"] != "Leader"}
    names = dict(
        conn.exec_driver_sql("SELECT name_en,id FROM type WHERE is_filterable=1").all()
    )
    if (
        len(records) != 19
        or set(elements) != set(range(1, 19))
        or names != {r["name"]: i for i, r in elements.items()}
    ):
        raise ValueError("属性字典不匹配")
    cells = []
    for defender, row in elements.items():
        weak, resist = row["vulnerable_to"], row["resistant_to"]
        attacks = set(weak + resist)
        if len(attacks) != len(weak) + len(resist) or attacks - names.keys():
            raise ValueError("存在重复、冲突或未知属性")
        for name, attacker in names.items():
            cells.append(
                (
                    attacker,
                    defender,
                    Decimal("2" if name in weak else "0.5" if name in resist else "1"),
                )
            )
    return sorted(cells)


def import_pending(conn: Connection) -> None:
    cells = candidate(conn)
    row = (
        conn.exec_driver_sql(
            "SELECT * FROM type_rule_set WHERE version_label=%s FOR UPDATE", (LABEL,)
        )
        .mappings()
        .first()
    )
    if row:
        if row.source_sha256 != SHA or (
            row.dual_weak_multiplier,
            row.dual_resist_multiplier,
            row.mixed_multiplier,
        ) != (3, Decimal(".25"), 1):
            raise ValueError("已有版本与源不符，停止")
        version = row.id
    else:
        version = conn.exec_driver_sql(
            """INSERT INTO type_rule_set
        (version_label,source_ref,source_sha256,dual_weak_multiplier,dual_resist_multiplier,mixed_multiplier)
        VALUES (%s,%s,%s,3,0.25,1)""",
            (LABEL, EVIDENCE, SHA),
        ).lastrowid
        conn.exec_driver_sql(
            "INSERT INTO type_matchup VALUES (%s,%s,%s,%s)",
            [(version, *cell) for cell in cells],
        )
    stored = conn.exec_driver_sql(
        """SELECT attack_type_id,defense_type_id,multiplier FROM type_matchup
      WHERE rule_set_id=%s ORDER BY attack_type_id,defense_type_id""",
        (version,),
    ).all()
    if cells != stored or len(stored) != 324:
        raise ValueError("属性矩阵逐格对账失败")
    print(
        LABEL,
        "保留" if row else "新增 pending",
        f"源 18×18，数据库 {len(stored)}，逐格一致",
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", required=True, choices=["roco", "roco_test"])
    with database(parser.parse_args().db).begin() as conn:
        import_pending(conn)
