"""多技能关系除法、差集和证据批查。"""

from __future__ import annotations

import json
from typing import Annotated, Any, Literal, Self

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator
from sqlalchemy import text

from .analysis import (
    IDENTITY,
    STATS,
    TYPE_JOINS,
    LeaderScope,
    Metric,
    SessionDep,
    Specimen,
    SpriteId,
    specimen,
)

router = APIRouter(prefix="/api/moves", tags=["技能组合"])
Element = Annotated[int, Field(ge=1, le=18)]
Score = Annotated[int, Field(ge=0, le=65535)]
LearnScope = Literal["all", "native", "level", "stone", "pool"]


class Filters(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    type_ids: list[Element] = Field(default_factory=list, max_length=2)
    type_mode: Literal["any", "all"] = "any"
    leader_scope: LeaderScope = "all"
    learn_scope: LearnScope = "all"
    stat_min: Score | None = None
    stat_max: Score | None = None
    stat_floors: dict[Metric, Score] = Field(default_factory=dict)
    page: int = Field(default=1, ge=1, le=1000000)
    size: int = Field(default=24, ge=1, le=100)

    @model_validator(mode="after")
    def valid_limits(self) -> Self:
        if len(set(self.type_ids)) != len(self.type_ids):
            raise ValueError("属性不能重复")
        if (
            self.stat_min is not None
            and self.stat_max is not None
            and self.stat_min > self.stat_max
        ):
            raise ValueError("种族值下限不能高于上限")
        if "stat_total" in self.stat_floors:
            raise ValueError("请使用 stat_min 限制总和")
        return self


class Combination(Filters):
    include_move_ids: list[SpriteId] = Field(default_factory=list, max_length=8)
    exclude_move_ids: list[SpriteId] = Field(default_factory=list, max_length=8)
    match_mode: Literal["all", "any", "at_least"] = "all"
    min_matches: int | None = None

    @field_validator("include_move_ids", "exclude_move_ids", mode="before")
    @classmethod
    def distinct(cls, value: Any) -> Any:
        if isinstance(value, list) and all(type(i) is int for i in value):
            return list(dict.fromkeys(value))
        return value

    @model_validator(mode="after")
    def valid_choice(self) -> Self:
        if not self.include_move_ids and not self.exclude_move_ids:
            raise ValueError("请指定包含或排除技能")
        if set(self.include_move_ids) & set(self.exclude_move_ids):
            raise ValueError("不能同时包含和排除同一技能")
        if self.match_mode == "at_least":
            if self.min_matches is None or not (
                1 <= self.min_matches <= len(self.include_move_ids)
            ):
                raise ValueError("至少命中数需在 1 和所选技能数之间")
        elif self.min_matches is not None:
            raise ValueError("只有部分匹配可以指定至少命中数")
        return self


class Lesson(BaseModel):
    method: str
    level: int | None


class SkillMatch(BaseModel):
    move_id: int
    name: str
    sources: list[Lesson]


class CombinationItem(Specimen):
    hits: int
    skills: list[SkillMatch]


class CombinationPage(BaseModel):
    items: list[CombinationItem]
    total: int
    page: int
    size: int


def methods(scope: LearnScope) -> str:
    return {
        "all": "TRUE",
        "native": "sm.learn_method IN ('level','pool')",
        "level": "sm.learn_method='level'",
        "pool": "sm.learn_method='pool'",
        "stone": "sm.learn_method='stone'",
    }[scope]


def restrictions(filters: Filters, params: dict[str, Any]) -> str:
    clauses = ["s.implemented=1"]
    if filters.leader_scope != "all":
        clauses.append("s.is_leader_form=:leader")
        params["leader"] = int(filters.leader_scope == "leader")
    if filters.type_ids:
        checks = []
        for i, t in enumerate(filters.type_ids):
            checks.append(f":t{i} IN(s.attr1_id,s.attr2_id)")
            params[f"t{i}"] = t
        clauses.append(
            "(" + (" AND " if filters.type_mode == "all" else " OR ").join(checks) + ")"
        )
    if (
        filters.stat_min is not None
        or filters.stat_max is not None
        or filters.stat_floors
    ):
        clauses.append("s.stat_total>0")
    for key, op in [("stat_min", ">="), ("stat_max", "<=")]:
        if getattr(filters, key) is not None:
            clauses.append(f"s.stat_total{op}:{key}")
            params[key] = getattr(filters, key)
    for stat in STATS:
        if stat in filters.stat_floors:
            params[stat] = filters.stat_floors[stat]
            clauses.append(f"s.{stat}>=:{stat}")
    return " AND ".join(clauses)


def relation(param: str) -> str:
    return f"JSON_TABLE(:{param},'$[*]' COLUMNS(seq FOR ORDINALITY, id INT UNSIGNED PATH '$'))"


@router.post("/search-combination", summary="多技能全部、任意、至少 K 个与排除查询")
def combination(payload: Combination, db: SessionDep) -> CombinationPage:
    include = payload.include_move_ids
    exclude = payload.exclude_move_ids
    if db.execute(
        text(f"SELECT COUNT(*) FROM {relation('ids')} wanted JOIN move m USING(id)"),
        {"ids": json.dumps(include + exclude)},
    ).scalar_one() != len(include) + len(exclude):
        raise HTTPException(422, "技能编号不存在")
    k = {"all": len(include), "at_least": payload.min_matches, "any": 1}[
        payload.match_mode
    ]
    params = {
        "inc": json.dumps(include),
        "exc": json.dumps(exclude),
        "threshold": k,
        "size": payload.size,
        "offset": (payload.page - 1) * payload.size,
    }
    where = restrictions(payload, params)
    method = methods(payload.learn_scope)
    if exclude:
        where += f""" AND NOT EXISTS (
            SELECT 1 FROM sprite_move sm JOIN {relation("exc")} forbidden ON forbidden.id=sm.move_id
            WHERE sm.sprite_id=s.id AND {method})"""
    matched = (
        f"""JOIN (
        SELECT sm.sprite_id,COUNT(DISTINCT sm.move_id) AS hits
        FROM {relation("inc")} wanted JOIN sprite_move sm ON sm.move_id=wanted.id
        WHERE {method} GROUP BY sm.sprite_id HAVING COUNT(DISTINCT sm.move_id)>=:threshold
    ) h ON h.sprite_id=s.id"""
        if include
        else ""
    )
    sql = f"""WITH matches AS (
        SELECT s.id,s.stat_total,{"h.hits" if include else "0"} AS hits
        FROM sprite s {matched} WHERE {where}
    ), section AS (
        SELECT *,COUNT(*) OVER() AS population FROM matches
        ORDER BY hits DESC,stat_total DESC,id LIMIT :size OFFSET :offset
    )
    SELECT {IDENTITY},p.hits,p.population FROM section p JOIN sprite s ON p.id=s.id
    {TYPE_JOINS} ORDER BY hits DESC,p.stat_total DESC,p.id"""
    rows = db.execute(text(sql), params).mappings().all()
    items = {r.id: CombinationItem(**specimen(r), hits=r.hits, skills=[]) for r in rows}
    total = rows[0].population if rows else 0
    if not rows and payload.page > 1:
        total = db.execute(
            text(f"SELECT COUNT(*) FROM sprite s {matched} WHERE {where}"), params
        ).scalar_one()
    if items and include:
        evidence = f"""SELECT page.id AS sid,m.id AS mid,m.name,sm.learn_method,sm.learn_level
            FROM {relation("page")} page CROSS JOIN {relation("inc")} wanted
            JOIN move m ON m.id=wanted.id
            LEFT JOIN sprite_move sm ON sm.sprite_id=page.id AND sm.move_id=m.id AND {method}
            ORDER BY page.seq,wanted.seq,sm.learn_method"""
        for row in db.execute(
            text(evidence), {"inc": params["inc"], "page": json.dumps(list(items))}
        ).mappings():
            skills = items[row.sid].skills
            if not skills or skills[-1].move_id != row.mid:
                skills.append(SkillMatch(move_id=row.mid, name=row.name, sources=[]))
            if row.learn_method:
                skills[-1].sources.append(
                    Lesson(method=row.learn_method, level=row.learn_level)
                )
    return CombinationPage(
        total=total, page=payload.page, size=payload.size, items=list(items.values())
    )
