"""以真实 FastAPI 路由和 MySQL 对账。默认开发库只读，--isolated 额外使用空测试库的回滚事务。"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from math import ceil
from pathlib import Path
from time import perf_counter
from typing import Any

from analysis_test_db import isolated
from fastapi.testclient import TestClient
from sqlalchemy import event, text
from sqlalchemy.orm import Session
from upgrade_analysis import ROOT, database

sys.path.insert(0, str(ROOT / "backend"))
from app.api.analysis import STATS
from app.db import get_db
from app.main import app

MOVES = [7020490, 7020620, 7021110]
EXCLUDE = [7020970]
COMBO = "moves/search-combination"
RANK = "analysis/rankings"
COMPARE = "analysis/compare?ids=3001&ids=3002&ids=3003"
PARTIAL = {"include_move_ids": MOVES, "match_mode": "at_least", "min_matches": 2}
SAMPLE = {**PARTIAL, "exclude_move_ids": EXCLUDE}
COUNTERS = "analysis/counters"
CASES = [
    ("快照关系", "types/snapshot", None, 150),
    ("首页", "sprites?size=24", None, 0),
    ("比较", COMPARE, None, 150),
    ("默认榜", RANK, None, 200),
    ("属性榜", RANK + "?leader_scope=all&type_id=4", None, 200),
    ("家族", "sprites/3307/evolution-tree", None, 200),
    ("路径", "evolution/path?from_id=3307&to_id=5050", None, 200),
    ("部分排除", COMBO, SAMPLE, 300),
    ("全部", COMBO, {"include_move_ids": MOVES}, 300),
    ("任意", COMBO, {"include_move_ids": MOVES, "match_mode": "any"}, 300),
    ("仅排除", COMBO, {"exclude_move_ids": EXCLUDE}, 300),
    ("冷门", COMBO, {"include_move_ids": [7020841]}, 300),
    ("空结果", COMBO, {**SAMPLE, "stat_min": 5000}, 300),
    ("末页外", COMBO, {**SAMPLE, "page": 100}, 300),
    (
        "复合条件",
        COMBO,
        {
            **PARTIAL,
            "type_ids": [2, 4],
            "stat_min": 300,
            "stat_floors": {"hp": 60},
            "learn_scope": "native",
        },
        300,
    ),
]
ISOLATED = [
    ("矩阵", "types/matrix", None, 150),
    (
        "双属性",
        "types/effectiveness?attack_type_id=2&defense_type_id=5&second_type_id=6",
        None,
        150,
    ),
    ("弱点", "sprites/3451/matchups", None, 150),
    ("候选", COUNTERS, {"target_id": 3451}, 400),
]


def call(client: TestClient, path: str, payload: dict | None = None) -> dict:
    resp = (
        client.get("/api/" + path)
        if payload is None
        else client.post("/api/" + path, json=payload)
    )
    resp.raise_for_status()
    return resp.json()


def public(client: TestClient, db: Session) -> None:
    counts = [
        call(client, RANK + "?leader_scope=" + s)["total"]
        for s in ["normal", "leader", "all"]
    ]
    assert counts == [532, 53, 585]
    assert [s["stat_total"] for s in call(client, COMPARE)["items"]] == [370, 372, 368]
    assert call(client, "analysis/compare?ids=3014")["items"][0]["stat_total"] == 360
    assert call(client, "analysis/compare?ids=4005")["items"][0]["ranking"] is None
    water = call(client, RANK + "?leader_scope=all&type_id=4")
    assert water["total"] == 67
    assert [(s["id"], s["score"], s["ranking"]) for s in water["items"][:3]] == [
        (3660, 683, 1),
        (3743, 683, 1),
        (5010, 667, 2),
    ]
    for metric in STATS:
        url = RANK + f"?leader_scope=all&metric={metric}&size=100&page="
        rows = [s for p in range(1, 7) for s in call(client, url + str(p))["items"]]
        truth = db.execute(
            text(
                f"SELECT id,{metric} FROM sprite WHERE implemented=1 AND stat_total>0 ORDER BY {metric} DESC,id"
            )
        ).all()
        unique: dict[int, int] = {}
        assert len(rows) == len(truth) == 585
        for s, (sid, value) in zip(rows, truth, strict=True):
            assert (s["id"], s["score"], s["ranking"]) == (
                sid,
                value,
                unique.setdefault(value, len(unique) + 1),
            )
    print("PASS 7 metrics × 585 rankings", counts, "water 683/683/667")
    visible = db.execute(
        text("SELECT id,family_id FROM sprite WHERE implemented=1")
    ).all()
    reference = set(
        db.execute(
            text("""SELECT e.from_sprite_id,e.to_sprite_id,e.evolve_condition FROM evolution e
        JOIN sprite a ON a.id=e.from_sprite_id JOIN sprite b ON b.id=e.to_sprite_id WHERE a.implemented AND b.implemented""")
        ).all()
    )
    edges = set()
    ids = set()
    roots = multi = 0
    for sid in {fam: i for i, fam in visible}.values():
        tree = call(client, f"sprites/{sid}/evolution-tree")
        roots += len(tree["roots"])
        multi += int(len(tree["roots"]) > 1)
        for n in tree["nodes"]:
            ids.add(n["id"])
            if n["parent_id"]:
                edges.add((n["parent_id"], n["id"], n["condition"]))
    assert reference == edges and len(edges) == 369
    assert ids == {i for i, _ in visible} and (roots, multi) == (236, 21)
    assert sum(a == 3307 for a, _, _ in edges) == 6
    assert [
        n["id"] for n in call(client, "evolution/path?from_id=3307&to_id=5050")["nodes"]
    ] == [3307, 3451, 5050]
    assert not call(client, "evolution/path?from_id=5050&to_id=3307")["reachable"]
    print("PASS 203 families, 605 nodes, 369 edges, 236 roots, 21 multi-root")
    base = {"include_move_ids": MOVES, "match_mode": "any"}
    hist = Counter(
        s["hits"]
        for p in range(1, 5)
        for s in call(client, COMBO, {**base, "size": 100, "page": p})["items"]
    )
    assert hist == {1: 195, 2: 110, 3: 61}
    assert [
        call(client, COMBO, p)["total"]
        for p in [
            base,
            {"include_move_ids": MOVES},
            PARTIAL,
            SAMPLE,
            {"exclude_move_ids": EXCLUDE},
        ]
    ] == [366, 61, 171, 73, 433]
    learners = call(client, "moves/7020490/learners")
    assert [len(learners[k]) for k in ("self", "stone")] == [16, 105]
    print("PASS skill totals 366/61/171/73/433, histogram", hist, "single 16/105")
    for _, path, payload, _ in ISOLATED:
        result = call(client, path, payload)
        assert result["rule"] is None and not any(
            result.get(k) for k in ("cells", "effects", "items")
        )
    print("PASS no unverified data exposed")


def evidence(client: TestClient, db: Session) -> None:
    factors = call(client, "sprites/3451/matchups")["effects"]
    assert len(factors) == 18
    attack = {f["attack_type_id"]: f["multiplier"] for f in factors}
    assert attack[2] == 3
    truth = {
        (sid, mid, method, level)
        for sid, mid, method, level, t in db.execute(
            text("""
      SELECT sm.sprite_id,sm.move_id,sm.learn_method,sm.learn_level,m.type_id
      FROM sprite_move sm JOIN move m ON m.id=sm.move_id JOIN sprite s ON s.id=sm.sprite_id
      WHERE s.implemented AND m.category IN ('physical','magic') AND m.id<>7060220""")
        )
        if attack.get(t, 0) > 1
    }
    recorded = set()
    candidates = set()
    for page in range(1, 6):
        result = call(client, COUNTERS, {"target_id": 3451, "page": page, "size": 100})
        for s in result["items"]:
            assert s["id"] not in candidates
            candidates.add(s["id"])
            assert (
                s["skill_count"]
                == len({m["move_id"] for m in s["skills"]})
                == len(s["skills"])
            )
            assert s["best_multiplier"] == max(m["multiplier"] for m in s["skills"])
            for m in s["skills"]:
                assert m["sources"] and m["multiplier"] == attack[m["type_id"]]
                assert m["power"] is not None or m["condition"]
                for src in m["sources"]:
                    recorded.add((s["id"], m["move_id"], src["method"], src["level"]))
    assert recorded == truth and len(candidates) == 474
    print(
        "PASS target 3451,",
        len(candidates),
        "candidates,",
        len(recorded),
        "learning records verified",
    )


def benchmark(client: TestClient, db: Session, cases: list, output: Path) -> None:
    log = []
    conn = db.connection()
    for label, path, payload, budget in cases:
        calls: list[tuple[str, dict]] = []

        def capture(
            _c: Any,
            _cur: Any,
            sql: str,
            params: dict,
            _ctx: Any,
            _multi: bool,
            records: list = calls,
        ) -> None:
            records.append((sql, params))

        timings = []
        event.listen(conn, "before_cursor_execute", capture)
        for i in range(36):
            start = perf_counter()
            result = call(client, path, payload)
            timings.append((perf_counter() - start) * 1000)
            if not i:
                event.remove(conn, "before_cursor_execute", capture)
        p95 = sorted(timings[6:])[ceil(0.95 * 30) - 1]
        count = len(
            next(
                result[k] for k in ["items", "nodes", "effects", "cells"] if k in result
            )
        )
        summary = f"{label} 首次 {timings[0]:.2f} ms | P95 {p95:.2f} ms | SQL {len(calls)} | 返回 {count} | 总数 {result.get('total', count)} | 目标 {budget or '参考'}"
        print(summary)
        log.append(
            summary + "\n" + path + " " + json.dumps(payload, ensure_ascii=False)
        )
        for sql, args in calls:
            log.extend([sql, json.dumps(args, ensure_ascii=False, default=str)])
            first_line = next(
                line.strip()
                for line in sql.splitlines()
                if line.strip() and not line.strip().startswith("--")
            )
            assert first_line.upper().startswith(("SELECT", "WITH")), first_line
            for row in conn.exec_driver_sql("EXPLAIN " + sql, args).mappings():
                log.append(
                    " | ".join(
                        str(row[k]) for k in ["table", "type", "key", "rows", "Extra"]
                    )
                )
            log.append(
                conn.exec_driver_sql("EXPLAIN ANALYZE " + sql, args).scalar_one()
            )
    output.write_text("\n".join(log), encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--isolated", action="store_true")
    parser.add_argument("--plans", type=Path, help="保存执行计划并采样")
    args = parser.parse_args()
    if args.plans:
        args.plans.mkdir(exist_ok=True, parents=True)
    with TestClient(app) as api:
        try:
            with Session(database("roco")) as db:
                db.execute(text("START TRANSACTION READ ONLY"))
                app.dependency_overrides[get_db] = lambda: db
                if args.plans:
                    benchmark(api, db, CASES, args.plans / "public.txt")
                public(api, db)
            if args.isolated:
                with isolated() as testing:
                    app.dependency_overrides[get_db] = lambda: testing
                    if args.plans:
                        benchmark(api, testing, ISOLATED, args.plans / "isolated.txt")
                    evidence(api, testing)
        finally:
            app.dependency_overrides.pop(get_db)


if __name__ == "__main__":
    main()
