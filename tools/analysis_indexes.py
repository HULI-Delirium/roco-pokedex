"""在 roco_test 私有临时副本中比较索引，保留原表索引，关闭连接即释放。"""

from __future__ import annotations

from collections.abc import Sequence
from statistics import median
from time import perf_counter
from typing import Any

from sqlalchemy.engine import Connection
from upgrade_analysis import database

CASES = [
    (
        "sprite",
        "implemented,is_leader_form,stat_total DESC,id",
        """SELECT id,stat_total,DENSE_RANK() OVER (ORDER BY stat_total DESC) AS ranking
    FROM idx_probe_sprite WHERE implemented=1 AND is_leader_form=0 AND stat_total>0
    ORDER BY stat_total DESC,id LIMIT 24""",
    ),
    (
        "sprite_move",
        "move_id,learn_method,sprite_id,learn_level",
        """SELECT sprite_id,COUNT(DISTINCT move_id) AS hits
    FROM idx_probe_sprite_move WHERE move_id IN (7020490,7020620,7021110)
    GROUP BY sprite_id HAVING COUNT(DISTINCT move_id)>=2""",
    ),
]


def measure(conn: Connection, sql: str) -> Sequence[Any]:
    print(sql)
    for plan in conn.exec_driver_sql("EXPLAIN " + sql).mappings():
        print(
            " | ".join(str(plan[k]) for k in ("table", "type", "key", "rows", "Extra"))
        )
    print(conn.exec_driver_sql("EXPLAIN ANALYZE " + sql).scalar_one())
    times = []
    for _ in range(35):
        start = perf_counter()
        rows = conn.exec_driver_sql(sql).all()
        times.append((perf_counter() - start) * 1000)
    print("结果", len(rows), "行，中位数", round(median(times[5:]), 3), "ms")
    return sorted(rows)


def main() -> None:
    test = database("roco_test")
    with database("roco").connect() as src, test.connect() as conn:
        src.exec_driver_sql("START TRANSACTION READ ONLY")
        for table, columns, sql in CASES:
            name = "idx_probe_" + table
            conn.exec_driver_sql(f"CREATE TEMPORARY TABLE {name} LIKE {table}")
            fields = ",".join(
                r[0]
                for r in src.exec_driver_sql(f"SHOW COLUMNS FROM {table}")
                if r[0] != "stat_total"
            )
            for batch in src.exec_driver_sql(
                f"SELECT {fields} FROM {table}"
            ).partitions(500):
                conn.exec_driver_sql(
                    f"INSERT INTO {name} ({fields}) VALUES ({','.join(['%s'] * len(batch[0]))})",
                    [tuple(r) for r in batch],
                )
            before = measure(conn, sql)
            conn.exec_driver_sql(
                f"ALTER TABLE {name} ADD INDEX idx_candidate ({columns})"
            )
            after = measure(conn, sql)
            assert before == after
    test.dispose()


if __name__ == "__main__":
    main()
