"""研究室隔离测试，使用测试库中的临时事务，完成后整笔回滚。"""

from collections.abc import Iterator
from pathlib import Path

import pytest
from app.db import SessionLocal, get_db
from app.main import app
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.orm import Session

# 上游课设数据不入库（见 docs/12 §3），缺少时跳过依赖它的事务内核对，而不是报错。
UPSTREAM_TYPES = (
    Path(__file__).resolve().parents[2] / "data/upstream/public/data/types.json"
)
requires_upstream = pytest.mark.skipif(
    not UPSTREAM_TYPES.is_file(),
    reason="需要 data/upstream/public/data/types.json（获取方式见 docs/12 §3）",
)


@pytest.fixture()
def lab() -> Iterator[Session]:
    with SessionLocal() as db:
        assert db.scalar(text("SELECT DATABASE()")) == "roco_test"
        db.execute(
            text("INSERT INTO family(id,name) VALUES(91001,'测试甲'),(91002,'测试乙')")
        )
        db.execute(
            text("""INSERT INTO sprite
        (id,name,base_name,display_name,family_id,attr1_id,attr2_id,hp,phy_atk,phy_def,mag_atk,mag_def,spd,
        body_weight_min,body_weight_max,body_height_min,body_height_max,is_leader_form,implemented)
        VALUES (:id,'lab','样本','样本',:family,4,:attr,:hp,:atk,0,0,0,0,1,1,1,1,:leader,:visible)"""),
            [
                {
                    "id": 91000 + i,
                    "hp": hp,
                    "atk": atk,
                    "leader": leader,
                    "visible": int(i != 7),
                    "attr": 5 if i in (1, 3) else None,
                    "family": 91002 if i == 6 else 91001,
                }
                for i, (hp, atk, leader) in enumerate(
                    [
                        (100, 3, 0),
                        (101, 2, 0),
                        (85, 1, 0),
                        (301, 1, 1),
                        (0, 0, 1),
                        (77, 1, 0),
                        (450, 2, 0),
                    ],
                    1,
                )
            ],
        )
        app.dependency_overrides[get_db] = lambda: db
        try:
            yield db
        finally:
            app.dependency_overrides.pop(get_db)
            db.rollback()


def test_comparison(client: TestClient, lab: Session) -> None:
    data = client.get(
        "/api/analysis/compare", params={"ids": [91001, 91003, 91002]}
    ).json()
    assert data["scale"] == 350
    assert [i["ranking"] for i in data["items"]] == [2, 3, 2]
    assert data["items"][1]["delta"]["total"] == -17
    assert data["items"][2]["delta"]["hp"] == 1
    empty = client.get("/api/analysis/compare", params={"ids": [91005, 91001]}).json()[
        "items"
    ]
    assert empty[0]["ranking"] is None and empty[1]["delta"] is None
    for ids, status in [
        ([91001, 91001], 422),
        ([91007], 404),
        ([1, 2, 3, 4], 422),
        ([], 422),
    ]:
        assert (
            client.get("/api/analysis/compare", params={"ids": ids}).status_code
            == status
        )


def test_ranking_pages(client: TestClient, lab: Session) -> None:
    url = "/api/analysis/rankings"
    pages = [client.get(url, params={"page": i, "size": 1}).json() for i in range(1, 6)]
    assert [p["items"][0]["ranking"] for p in pages[:4]] == [1, 1, 2, 3]
    assert pages[-1]["items"] == [] and pages[-1]["total"] == 4
    assert pages[0]["average"] == 92.5
    assert client.get(url + "?type_id=5").json()["total"] == 2
    assert client.get(url + "?type_id=1").json()["total"] == 0
    assert client.get(url + "?leader_scope=leader").json()["total"] == 1
    assert client.get(url + "?metric=hp&leader_scope=all").json()["highest"] == 301
    for query in ["metric=1", "type_id=19", "leader_scope=xx", "page=0"]:
        assert client.get(url + "?" + query).status_code == 422


def test_forest(client: TestClient, lab: Session) -> None:
    lab.execute(
        text(
            "INSERT INTO evolution VALUES(91001,91002,'等级'),(91001,91003,NULL),(91003,91004,'条件')"
        )
    )
    tree = client.get("/api/sprites/91003/evolution-tree").json()
    assert tree["roots"] == [91001, 91005] and len(tree["nodes"]) == 5

    def route(a: int, b: int) -> dict:
        return client.get(
            "/api/evolution/path", params={"from_id": a, "to_id": b}
        ).json()

    assert route(91001, 91004)["steps"] == 2
    assert route(91003, 91003)["steps"] == 0
    assert route(91003, 91004)["nodes"][0]["condition"] is None
    assert "逆向" in route(91004, 91003)["reason"]
    assert "分支" in route(91002, 91003)["reason"]
    assert "独立" in route(91001, 91005)["reason"]
    assert "其他家族" in route(91001, 91006)["reason"]
    assert route(91001, 91007)["code"] == "NOT_FOUND"
    assert len(client.get("/api/sprites/91006/evolution-tree").json()["nodes"]) == 1


@pytest.mark.parametrize(
    "edge", ["(91002,91001,NULL)", "(91003,91002,NULL)", "(91006,91001,NULL)"]
)
def test_invalid_forest(client: TestClient, lab: Session, edge: str) -> None:
    lab.execute(text("INSERT INTO evolution VALUES(91001,91002,NULL)," + edge))
    assert client.get("/api/sprites/91001/evolution-tree").status_code == 409
    assert (
        client.get("/api/evolution/path?from_id=91001&to_id=91002").status_code == 409
    )


def test_combo(client: TestClient, lab: Session) -> None:
    lab.execute(
        text("""INSERT INTO move VALUES(97001,'重复',4,'magic',2,70,''),
        (97002,'重复',5,'status',1,NULL,''),(97003,'排除',5,'defense',2,NULL,'')""")
    )
    lab.execute(
        text("""INSERT INTO sprite_move VALUES
        (91001,97001,'level',8),(91001,97001,'stone',NULL),(91001,97002,'pool',NULL),
        (91001,97003,'stone',NULL),(91002,97001,'pool',NULL),(91005,97001,'pool',NULL)""")
    )
    url = "/api/moves/search-combination"
    include = [97001, 97002, 97001]

    def request(**values: object) -> dict:
        r = client.post(url, json={"include_move_ids": include, **values})
        assert r.status_code == 200, r.text
        return r.json()

    result = request()
    assert result["total"] == 1 and result["items"][0]["hits"] == 2
    assert len(result["items"][0]["skills"][0]["sources"]) == 2
    assert request(match_mode="any")["total"] == 3
    assert request(match_mode="at_least", min_matches=1, stat_min=0)["total"] == 2
    assert (
        request(type_ids=[4, 5], type_mode="all", stat_floors={"hp": 101})["total"] == 0
    )
    assert request(learn_scope="native", exclude_move_ids=[97003])["total"] == 1
    assert request(exclude_move_ids=[97003])["total"] == 0
    assert request(include_move_ids=[], exclude_move_ids=[97003])["total"] == 5
    assert request(match_mode="any", size=1, page=9)["total"] == 3
    for payload in [
        {},
        {"include_move_ids": [97001], "exclude_move_ids": [97001]},
        {"exclude_move_ids": [97004]},
        {"include_move_ids": include, "match_mode": "at_least", "min_matches": 3},
        {"include_move_ids": include, "type_ids": [19]},
        {"include_move_ids": include, "stat_min": 2, "stat_max": 1},
    ]:
        assert client.post(url, json=payload).status_code == 422


def test_rule_unavailable(client: TestClient, lab: Session) -> None:
    for path in [
        "types/matrix",
        "sprites/91001/matchups",
        "types/effectiveness?attack_type_id=2&defense_type_id=4",
    ]:
        body = client.get("/api/" + path).json()
        assert body["rule"] is None and not (body.get("effects") or body.get("cells"))
    assert (
        client.post("/api/analysis/counters", json={"target_id": 91001}).json()["items"]
        == []
    )
    assert (
        client.get(
            "/api/types/effectiveness?attack_type_id=20&defense_type_id=4"
        ).status_code
        == 422
    )
    assert (
        client.get(
            "/api/types/effectiveness?attack_type_id=2&defense_type_id=4&second_type_id=4"
        ).status_code
        == 422
    )


@requires_upstream
def test_candidate_calculations(client: TestClient, lab: Session) -> None:
    import sys
    from pathlib import Path

    from app.api.matchups import EFFECTS
    from sqlalchemy.exc import IntegrityError, OperationalError

    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
    from analysis_test_db import verified_fixture

    rid = verified_fixture(lab)
    cells = client.get("/api/types/matrix").json()["cells"]
    assert len(cells) == 324
    lookup = {
        (cell["attack_type_id"], cell["defense_type_id"]): cell["multiplier"]
        for cell in cells
    }
    assert lookup[3, 2] == 2 and lookup[2, 3] == 0.5
    batch = (
        """WITH targets AS (
      SELECT a.id AS d1,b.id AS d2 FROM type a JOIN type b ON a.id<>b.id
        WHERE a.is_filterable=1 AND b.is_filterable=1
      UNION ALL SELECT id,NULL FROM type WHERE is_filterable=1
    )"""
        + EFFECTS
        + " SELECT attack_type_id,d1,d2,multiplier FROM factors"
    )
    results = {
        (a, b, c): float(m) for a, b, c, m in lab.execute(text(batch), {"rid": rid})
    }
    assert len(results) == 5832
    count = 0
    for (a, b, c), value in results.items():
        if c is not None:
            assert results[a, c, b] == value
            if b > c:
                continue
        x = lookup[a, b]
        y = lookup[a, c] if c else 1
        expected = {
            (2, 2): 3,
            (0.5, 0.5): 0.25,
            (0.5, 2): 1,
            (1, 2): 2,
            (0.5, 1): 0.5,
            (1, 1): 1,
        }[tuple(sorted((x, y)))]
        assert value == expected
        count += 1
    assert count == 3078
    with pytest.raises(IntegrityError, match="1062"):
        lab.execute(text("INSERT INTO type_matchup VALUES (:id,1,1,1)"), {"id": rid})
    with pytest.raises(IntegrityError, match="1452"):
        lab.execute(
            text("INSERT INTO type_matchup VALUES (:id,1,1,1)"), {"id": rid + 1}
        )
    for values in ["19,1,1", "1,20,1"]:
        with pytest.raises(OperationalError, match="3819.*chk_element_ids"):
            lab.execute(
                text(f"INSERT INTO type_matchup VALUES (:id,{values})"), {"id": rid}
            )
    for value in [0, 3]:
        with pytest.raises(OperationalError, match="3819.*chk_matchup_value"):
            lab.execute(
                text("UPDATE type_matchup SET multiplier=:m WHERE rule_set_id=:id"),
                {"id": rid, "m": value},
            )
    lab.execute(
        text(
            "DELETE FROM type_matchup WHERE rule_set_id=:id AND attack_type_id=1 AND defense_type_id=2"
        ),
        {"id": rid},
    )
    assert client.get("/api/types/matrix").json()["rule"] is None


def test_depth_limit(client: TestClient, lab: Session) -> None:
    lab.execute(
        text("""INSERT INTO sprite
        (id,name,base_name,display_name,family_id,attr1_id,hp,phy_atk,phy_def,mag_atk,mag_def,spd,
        body_weight_min,body_weight_max,body_height_min,body_height_max)
        VALUES (:id,'chain','长链','长链',91001,1,1,1,1,1,1,1,1,1,1,1)"""),
        [{"id": n} for n in range(92000, 92034)],
    )
    lab.execute(
        text("INSERT INTO evolution VALUES (:a,:b,NULL)"),
        [{"a": n, "b": n + 1} for n in range(92000, 92032)],
    )
    assert (
        client.get("/api/evolution/path?from_id=92000&to_id=92032").json()["steps"]
        == 32
    )
    lab.execute(text("INSERT INTO evolution VALUES(92032,92033,NULL)"))
    assert client.get("/api/sprites/92000/evolution-tree").status_code == 409


@requires_upstream
def test_counter_sources(client: TestClient, lab: Session) -> None:
    import sys
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
    from analysis_test_db import verified_fixture

    verified_fixture(lab)
    lab.execute(
        text("""INSERT INTO move VALUES
       (7060220,'天光',2,'magic',2,95,'系别随天气变化'),
       (7130150,'虫击',2,'physical',2,90,'条件抵抗'),
       (97011,'条件威力',2,'magic',1,NULL,'体重影响威力'),
       (97012,'状态',2,'status',1,NULL,''),(97013,'防御',2,'defense',1,NULL,'')""")
    )
    lab.execute(
        text("""INSERT INTO sprite_move VALUES(91002,7060220,'stone',NULL),
       (91002,7130150,'level',10),(91002,7130150,'stone',NULL),(91002,97011,'pool',NULL),
       (91003,97012,'stone',NULL),(91003,97013,'stone',NULL)""")
    )
    url = "/api/analysis/counters"
    result = client.post(url, json={"target_id": 91001}).json()
    assert result["total"] == 1
    item = result["items"][0]
    assert item["id"] == 91002 and item["skill_count"] == 2
    moves = {m["move_id"]: m for m in item["skills"]}
    assert (
        len(moves[7130150]["sources"]) == 2
        and moves[7130150]["condition"] == "条件抵抗"
    )
    assert moves[97011]["power"] is None and moves[97011]["condition"] == "体重影响威力"
    assert (
        client.post(url, json={"target_id": 91001, "learn_scope": "stone"}).json()[
            "items"
        ][0]["skill_count"]
        == 1
    )
    assert (
        client.post(url, json={"target_id": 91001, "attack_type_id": 3}).json()["total"]
        == 0
    )


@requires_upstream
def test_snapshot_relations(client: TestClient, lab: Session) -> None:
    import sys
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
    from import_type_rules import candidate, import_pending

    path = "/api/types/snapshot"
    assert client.get(path).status_code == 409
    import_pending(lab.connection())
    response = client.get(path).json()
    assert set(response) == {"snapshot", "source", "cells"}
    assert "4f685ac" in response["source"]
    assert response["cells"] == [
        {
            "attack_type_id": a,
            "defense_type_id": d,
            "relation": {2: "weak", 1: "neutral", 0.5: "resist"}[value],
        }
        for a, d, value in candidate(lab.connection())
    ]
    assert len(response["cells"]) == 324
    assert not client.get("/api/types/matrix").json()["cells"]
    assert not client.get("/api/sprites/91001/matchups").json()["effects"]
    assert not client.post("/api/analysis/counters", json={"target_id": 91001}).json()[
        "items"
    ]
    lab.execute(
        text(
            "UPDATE type_matchup SET multiplier=1 WHERE attack_type_id=3 AND defense_type_id=2"
        )
    )
    assert client.get(path).status_code == 409
