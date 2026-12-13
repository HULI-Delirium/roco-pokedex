"""仅供隔离测试。复制当前项目数据至空测试库的单一事务，退出时一律回滚。"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager

from import_type_rules import LABEL, import_pending
from sqlalchemy import text
from sqlalchemy.orm import Session
from upgrade_analysis import database


def verified_fixture(db: Session) -> int:
    if db.scalar(text("SELECT DATABASE()")) != "roco_test":
        raise RuntimeError("隔离测试只能在 roco_test 运行")
    import_pending(db.connection())
    rid = db.execute(
        text("SELECT id FROM type_rule_set WHERE version_label=:label"),
        {"label": LABEL},
    ).scalar_one()
    db.execute(
        text("""UPDATE type_rule_set SET status='verified',verified_at=CURRENT_DATE(),
        version_label='隔离测试 · 候选规则（非正式服）' WHERE id=:id AND status='pending'"""),
        {"id": rid},
    )
    return int(rid)


@contextmanager
def isolated() -> Iterator[Session]:
    tables = [
        "family",
        "sprite",
        "evolution",
        "move",
        "sprite_move",
        "sprite_egg_range",
    ]
    with database("roco").connect() as source, Session(database("roco_test")) as db:
        source.exec_driver_sql("START TRANSACTION READ ONLY")
        if db.scalar(text("SELECT DATABASE()")) != "roco_test":
            raise RuntimeError("测试库配置异常")
        for name in [*tables, "type_rule_set", "type_matchup"]:
            if db.scalar(text(f"SELECT COUNT(*) FROM {name}")):
                raise RuntimeError(f"测试表 {name} 非空，停止，未清空任何数据")
        try:
            for name in tables:
                cols = [
                    r[0]
                    for r in source.exec_driver_sql(f"SHOW COLUMNS FROM {name}")
                    if r[0] != "stat_total"
                ]
                selected = ",".join(cols)
                rows = source.exec_driver_sql(f"SELECT {selected} FROM {name}")
                for batch in rows.partitions(500):
                    db.connection().exec_driver_sql(
                        f"INSERT INTO {name} ({selected}) VALUES ({','.join(['%s'] * len(cols))})",
                        [tuple(r) for r in batch],
                    )
            verified_fixture(db)
            yield db
        finally:
            db.rollback()
