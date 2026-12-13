"""在原库中增量创建缺失的分析对象。绝不执行完整 schema.sql。"""

from __future__ import annotations

import argparse
import re
from pathlib import Path

from dotenv import dotenv_values
from sqlalchemy import create_engine, inspect
from sqlalchemy.engine import Engine

ROOT = Path(__file__).resolve().parents[1]
OBJECTS = {
    "type_rule_set": (
        "TABLE",
        "id version_label source_ref source_sha256 verified_at status dual_weak_multiplier dual_resist_multiplier mixed_multiplier",
    ),
    "type_matchup": ("TABLE", "rule_set_id attack_type_id defense_type_id multiplier"),
    "v_sprite_stat_valid": (
        "VIEW",
        "id hp phy_atk phy_def mag_atk mag_def spd stat_total is_leader_form",
    ),
    "v_sprite_type_member": ("VIEW", "sprite_id type_id"),
}


def database(name: str) -> Engine:
    config = dotenv_values(ROOT / ".env")
    url = config["ROCO_DB_TEST_URL" if name == "roco_test" else "ROCO_DB_URL"]
    if not url or name not in {"roco", "roco_test"}:
        raise ValueError("缺少目标库配置")
    engine = create_engine(url)
    if engine.url.database != name or engine.url.host not in {
        "localhost",
        "127.0.0.1",
        "::1",
    }:
        raise ValueError("仅允许指定的本地项目库")
    return engine


def upgrade(engine: Engine, apply: bool) -> None:
    schema = (ROOT / "db/schema.sql").read_text(encoding="utf-8")
    with engine.connect() as conn:
        db = inspect(conn)
        views = set(db.get_view_names())
        tables = set(db.get_table_names())
        if (
            not {"sprite", "type", "sprite_move", "evolution", "move", "family"}
            <= tables
        ):
            raise ValueError("请先在空库完成基础初始化")
        missing = {}
        for name, (kind, cols) in OBJECTS.items():
            if name in tables | views:
                if (name in views) != (kind == "VIEW") or [
                    col["name"] for col in db.get_columns(name)
                ] != cols.split():
                    raise ValueError(f"同名对象结构冲突，停止升级 {name}")
                print("保留", name)
                continue
            (statement,) = re.findall(
                rf"^CREATE {kind} {name}\b[^;]*;", schema, re.MULTILINE
            )
            missing[name] = statement
        for name, sql in missing.items():
            print("新增" if apply else "计划新增", name)
            if apply:
                conn.exec_driver_sql(sql)
        conn.commit()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", choices=["roco", "roco_test"], required=True)
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    upgrade(database(args.db), args.apply)
