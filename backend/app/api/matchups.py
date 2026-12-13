"""属性矩阵、双属性防守分析和可学习攻击技能反查。所有入口共用版本检查。"""

from __future__ import annotations

import hashlib
from datetime import date
from typing import Any, Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import text

from .analysis import IDENTITY, SessionDep, Specimen, SpriteId, specimen
from .combinations import Element, Filters, Lesson, methods, restrictions

router = APIRouter(prefix="/api", tags=["属性研究"])


class Rule(BaseModel):
    id: int
    version_label: str
    verified_at: date
    source_ref: str
    source_sha256: str


class Status(BaseModel):
    rule: Rule | None
    snapshot: str = "4f685ac · 2026-05-25"
    message: str = ""


class Cell(BaseModel):
    attack_type_id: int
    defense_type_id: int
    multiplier: float


class Matrix(Status):
    cells: list[Cell] = Field(default_factory=list)


class Relation(BaseModel):
    attack_type_id: Element
    defense_type_id: Element
    relation: Literal["weak", "resist", "neutral"]


class Snapshot(BaseModel):
    snapshot: str = "4f685ac · 2026-05-25"
    source: str = "https://github.com/aoe-top/rocom.aoe.top/blob/4f685ac567cd6465b5a2aaeb2b9f5a705c0e92b5/public/data/types.json"
    cells: list[Relation]


# 原文件指纹和入库后的有序关系指纹分别校验，防止其他候选版本混入。
SNAPSHOT_SQL = """
SELECT m.attack_type_id, m.defense_type_id,
    CASE m.multiplier WHEN 2 THEN 'weak' WHEN 0.5 THEN 'resist' WHEN 1 THEN 'neutral' END AS relation
FROM type_rule_set r JOIN type_matchup m ON m.rule_set_id=r.id
WHERE r.version_label='4f685ac-20260525-candidate' AND r.status='pending'
  AND r.source_sha256='5219075a737a88342ef7bd1deae434d7fbb761a023d40907da61e50924a1806d'
ORDER BY m.attack_type_id, m.defense_type_id
"""
# 1..18 攻击行 × 1..18 防守列，顺序编码为 2（克制）、1（中性）、0（抵抗）。
RELATION_DIGEST = "4bd0d695abaaffdbb0afeda89ace643919478e850eb4574d967dfa1420cc8105"


@router.get("/types/snapshot", summary="课设快照的单属性关系，不含正式服倍率")
def snapshot(db: SessionDep) -> Snapshot:
    rows = db.execute(text(SNAPSHOT_SQL)).mappings().all()
    codes = {"weak": "2", "neutral": "1", "resist": "0"}
    sequence = "".join(codes.get(row.relation, "?") for row in rows)
    if (
        len(rows) != 324
        or hashlib.sha256(sequence.encode()).hexdigest() != RELATION_DIGEST
    ):
        raise HTTPException(409, "课设属性快照缺失、已停用或与原始记录不符")
    return Snapshot(cells=[Relation(**row) for row in rows])


class Effect(BaseModel):
    attack_type_id: int
    primary: float
    secondary: float | None
    multiplier: float
    group: str


class Defense(Status):
    defense_type_ids: list[int]
    effects: list[Effect] = Field(default_factory=list)


class CounterQuery(Filters):
    target_id: SpriteId
    attack_type_id: Element | None = None


class Evidence(BaseModel):
    move_id: int
    name: str
    category: str
    type_id: int
    multiplier: float
    power: int | None
    condition: str | None
    sources: list[Lesson]


class Attacker(Specimen):
    best_multiplier: float
    skill_count: int
    skills: list[Evidence]


class Counters(Status):
    total: int = 0
    page: int
    size: int
    items: list[Attacker] = Field(default_factory=list)


VERIFIED = """SELECT id,version_label,verified_at,source_ref,source_sha256
    FROM type_rule_set r
    WHERE status='verified' AND verified_at<=CURRENT_DATE()
      AND (SELECT COUNT(*) FROM type_matchup m
        JOIN type a ON a.id=m.attack_type_id AND a.is_filterable=1
        JOIN type d ON d.id=m.defense_type_id AND d.is_filterable=1
        WHERE m.rule_set_id=r.id)=324"""


def rule(db: SessionDep) -> Rule | None:
    row = db.execute(text(VERIFIED)).mappings().first()
    return Rule(**row) if row else None


PENDING = "当前正式服的完整属性规则暂未核验，暂不提供倍率与进攻候选。"


@router.get("/types/matrix", summary="已核验的攻击行、防守列矩阵")
def matrix(db: SessionDep) -> Matrix:
    version = rule(db)
    if not version:
        return Matrix(rule=None, message=PENDING)
    rows = db.execute(
        text("""SELECT attack_type_id,defense_type_id,multiplier
        FROM type_matchup WHERE rule_set_id=:rid ORDER BY attack_type_id,defense_type_id"""),
        {"rid": version.id},
    )
    return Matrix(rule=version, cells=[Cell(**r) for r in rows.mappings()])


# targets 可由单次请求或离线全组合对账提供，双重关系由同版规则决定。
EFFECTS = """
, factors AS (
    SELECT x.d1,x.d2,a.attack_type_id,a.multiplier AS first_factor,b.multiplier AS second_factor,
        CASE WHEN x.d2 IS NULL THEN a.multiplier
             WHEN b.multiplier IS NULL THEN NULL
             WHEN a.multiplier>1 AND b.multiplier>1 THEN r.dual_weak_multiplier
             WHEN a.multiplier<1 AND b.multiplier<1 THEN r.dual_resist_multiplier
             WHEN a.multiplier=1 THEN b.multiplier
             WHEN b.multiplier=1 THEN a.multiplier
             ELSE r.mixed_multiplier END AS multiplier,
        CASE WHEN a.multiplier>1 AND b.multiplier>1 THEN '双重弱点'
             WHEN a.multiplier<1 AND b.multiplier<1 THEN '双重抗性' END AS double_group
    FROM targets x JOIN type_rule_set r ON r.id=:rid
    JOIN type_matchup a ON a.rule_set_id=r.id AND a.defense_type_id=x.d1
    LEFT JOIN type_matchup b ON b.rule_set_id=r.id AND b.attack_type_id=a.attack_type_id AND b.defense_type_id=x.d2
)
"""
ONE_TARGET = "WITH targets AS (SELECT :d1 AS d1,:d2 AS d2)" + EFFECTS


def defenses(
    db: SessionDep, d1: int, d2: int | None, attack: int | None = None
) -> Defense:
    if d1 == d2:
        raise HTTPException(422, "防守属性不能重复")
    version = rule(db)
    ids = [d1, d2] if d2 else [d1]
    if not version:
        return Defense(rule=None, defense_type_ids=ids, message=PENDING)
    rows = (
        db.execute(
            text(
                ONE_TARGET
                + """
        SELECT *,COALESCE(double_group,CASE WHEN multiplier>1 THEN '普通弱点'
            WHEN multiplier<1 THEN '普通抗性' ELSE '中性' END) AS category
        FROM factors WHERE (:attack IS NULL OR attack_type_id=:attack)
        ORDER BY multiplier DESC,attack_type_id"""
            ),
            {"rid": version.id, "d1": d1, "d2": d2, "attack": attack},
        )
        .mappings()
        .all()
    )
    if len(rows) != (1 if attack else 18) or any(r.multiplier is None for r in rows):
        raise HTTPException(409, "属性矩阵不完整")
    return Defense(
        rule=version,
        defense_type_ids=ids,
        effects=[
            Effect(
                attack_type_id=r.attack_type_id,
                primary=r.first_factor,
                secondary=r.second_factor,
                multiplier=r.multiplier,
                group=r.category,
            )
            for r in rows
        ],
    )


@router.get("/types/effectiveness", summary="一次攻击对单属性或双属性的基础倍率")
def effectiveness(
    db: SessionDep,
    attack_type_id: Element,
    defense_type_id: Element,
    second_type_id: Element | None = None,
) -> Defense:
    return defenses(db, defense_type_id, second_type_id, attack_type_id)


def target_types(db: SessionDep, sprite_id: int) -> tuple[int, int | None]:
    row = db.execute(
        text("SELECT attr1_id,attr2_id FROM sprite WHERE implemented=1 AND id=:id"),
        {"id": sprite_id},
    ).first()
    if not row:
        raise HTTPException(404, "目标不存在或尚未实装")
    if row[0] not in range(1, 19) or (
        row[1] is not None and row[1] not in range(1, 19)
    ):
        raise HTTPException(409, "目标没有完整的元素属性")
    return row[0], row[1]


@router.get(
    "/sprites/{sprite_id}/matchups", summary="目标精灵对 18 种技能属性的弱点与抗性"
)
def matchups(sprite_id: SpriteId, db: SessionDep) -> Defense:
    return defenses(db, *target_types(db, sprite_id))


# 快照 4f685ac 对应 move.effect_desc。天光随天气改变系别，虫击和草虫冲击可能忽略抵抗。
OVERRIDES = {7060220: "variable_type", 7130150: "conditional", 7130350: "conditional"}


@router.post(
    "/analysis/counters", summary="按实际可学习的物攻或魔攻技能反查基础属性进攻候选"
)
def counters(payload: CounterQuery, db: SessionDep) -> Counters:
    d1, d2 = target_types(db, payload.target_id)
    version = rule(db)
    result = Counters(rule=version, page=payload.page, size=payload.size)
    if not version:
        result.message = PENDING
        return result
    params: dict[str, Any] = {
        "rid": version.id,
        "d1": d1,
        "d2": d2,
        "attack": payload.attack_type_id,
        "size": payload.size,
        "offset": (payload.page - 1) * payload.size,
    }
    where = restrictions(payload, params)
    variable = ",".join(str(k) for k, v in OVERRIDES.items() if v == "variable_type")
    sql = (
        ONE_TARGET
        + f"""
    , evidence AS (
        SELECT s.id AS sid,m.id AS mid,f.multiplier,sm.learn_method,sm.learn_level
        FROM factors f
        JOIN move m ON m.type_id=f.attack_type_id AND m.category IN ('physical','magic')
        JOIN sprite_move sm ON sm.move_id=m.id
        JOIN sprite s ON s.id=sm.sprite_id
        WHERE f.multiplier>1 AND m.id NOT IN ({variable}) AND (:attack IS NULL OR f.attack_type_id=:attack)
        AND {methods(payload.learn_scope)} AND {where}
    ), eligible AS (
        SELECT sid,MAX(multiplier) AS best,COUNT(DISTINCT mid) AS skill_count
        FROM evidence GROUP BY sid
    ), section AS (
        SELECT * FROM eligible ORDER BY best DESC,skill_count DESC,sid LIMIT :size OFFSET :offset
    )
    SELECT summary.population,p.best,p.skill_count,{IDENTITY},
        m.id AS mid,m.name AS move_name,m.type_id,m.category,m.power,m.effect_desc,
        e.multiplier,e.learn_method,e.learn_level
    FROM (SELECT COUNT(*) AS population FROM eligible) summary
    LEFT JOIN section p ON TRUE LEFT JOIN sprite s ON s.id=p.sid
    LEFT JOIN type t1 ON t1.id=s.attr1_id LEFT JOIN type t2 ON t2.id=s.attr2_id
    LEFT JOIN evidence e ON e.sid=p.sid LEFT JOIN move m ON m.id=e.mid
    ORDER BY p.best DESC,p.skill_count DESC,p.sid,e.multiplier DESC,e.mid,e.learn_method"""
    )
    rows = db.execute(text(sql), params).mappings()
    items: dict[int, Attacker] = {}
    for r in rows:
        result.total = r.population
        if r.id is None:
            continue
        if r.id not in items:
            items[r.id] = Attacker(
                **specimen(r),
                best_multiplier=r.best,
                skill_count=r.skill_count,
                skills=[],
            )
        skills = items[r.id].skills
        if not skills or skills[-1].move_id != r.mid:
            hint = r.effect_desc if (r.power is None or r.mid in OVERRIDES) else None
            skills.append(
                Evidence(
                    move_id=r.mid,
                    name=r.move_name,
                    category=r.category,
                    type_id=r.type_id,
                    multiplier=r.multiplier,
                    power=r.power,
                    condition=hint,
                    sources=[],
                )
            )
        skills[-1].sources.append(Lesson(method=r.learn_method, level=r.learn_level))
    result.items = list(items.values())
    return result
