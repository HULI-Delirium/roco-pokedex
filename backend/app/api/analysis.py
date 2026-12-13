"""研究室。窗口在请求 ID 筛选之前计算，缺失数值不参加排名或差值计算。"""

from __future__ import annotations

import json
from typing import Annotated, Any, Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import text
from sqlalchemy.orm import Session

from ..db import get_db
from ..schemas import StatBlock, TypeRef

router = APIRouter(prefix="/api/analysis", tags=["研究室"])
SessionDep = Annotated[Session, Depends(get_db)]
SpriteId = Annotated[int, Field(gt=0, le=4294967295)]
Metric = Literal["stat_total", "hp", "phy_atk", "phy_def", "mag_atk", "mag_def", "spd"]
LeaderScope = Literal["normal", "leader", "all"]
STATS = ("hp", "phy_atk", "phy_def", "mag_atk", "mag_def", "spd", "stat_total")


class Specimen(BaseModel):
    id: int
    name: str
    display_name: str
    is_leader_form: bool
    types: list[TypeRef]
    stat_total: int


class ComparisonItem(Specimen):
    stats: StatBlock
    delta: StatBlock | None
    ranking: int | None


class Comparison(BaseModel):
    items: list[ComparisonItem]
    scale: int
    total: int


def specimen(row: Any) -> dict[str, Any]:
    return {
        "id": row.id,
        "name": row.name,
        "display_name": row.display_name,
        "stat_total": row.stat_total,
        "is_leader_form": bool(row.is_leader_form),
        "types": [TypeRef(id=row.attr1_id, name=row.first_name)]
        + ([TypeRef(id=row.attr2_id, name=row.second_name)] if row.attr2_id else []),
    }


DETAILS = """s.name,s.display_name,s.is_leader_form,s.stat_total,
    s.attr1_id,t1.name first_name,s.attr2_id,t2.name second_name"""
IDENTITY = "s.id," + DETAILS
TYPE_JOINS = (
    """JOIN type t1 ON t1.id=s.attr1_id LEFT JOIN type t2 ON t2.id=s.attr2_id"""
)
DELTAS = ", ".join(
    f"IF(s.stat_total=0 OR base.stat_total=0,NULL,CAST(s.{key} AS SIGNED)-CAST(base.{key} AS SIGNED)) AS diff_{key}"
    for key in STATS
)
COMPARE_SQL = f"""
WITH ranked AS (
    SELECT id,DENSE_RANK() OVER (ORDER BY stat_total DESC) AS ranking
    FROM v_sprite_stat_valid
), limits AS (
    SELECT COUNT(*) AS population,
      GREATEST(300,COALESCE(CEIL(MAX(GREATEST(hp,phy_atk,phy_def,mag_atk,mag_def,spd))/50)*50,0)) AS scale
    FROM v_sprite_stat_valid
)
SELECT {IDENTITY},s.hp,s.phy_atk,s.phy_def,s.mag_atk,s.mag_def,s.spd,
       ranked.ranking,limits.population,limits.scale,{DELTAS}
FROM JSON_TABLE(:ids,'$[*]' COLUMNS(pos FOR ORDINALITY, sid INT UNSIGNED PATH '$')) selected
JOIN sprite s ON s.id=selected.sid AND s.implemented=1
JOIN sprite base ON base.id=:base
{TYPE_JOINS}
CROSS JOIN limits
LEFT JOIN ranked ON ranked.id=s.id
ORDER BY selected.pos
"""


def block(row: Any, prefix: str = "") -> StatBlock:
    return StatBlock(
        **{
            ("total" if key == "stat_total" else key): row[prefix + key]
            for key in STATS
        }
    )


@router.get("/compare", summary="按给定顺序比较精灵，以首只为基准，名次来自完整合并榜")
def compare(
    ids: Annotated[list[SpriteId], Query(min_length=1, max_length=3)], db: SessionDep
) -> Comparison:
    if len(ids) != len(set(ids)):
        raise HTTPException(422, "对比精灵不能重复")
    rows = (
        db.execute(text(COMPARE_SQL), {"ids": json.dumps(ids), "base": ids[0]})
        .mappings()
        .all()
    )
    if len(rows) != len(ids):
        raise HTTPException(404, "精灵不存在或尚未实装")
    return Comparison(
        items=[
            ComparisonItem(
                **specimen(r),
                stats=block(r),
                ranking=r.ranking,
                delta=block(r, "diff_") if r.diff_stat_total is not None else None,
            )
            for r in rows
        ],
        total=rows[0].population,
        scale=rows[0].scale,
    )


class RankedItem(Specimen):
    ranking: int
    score: int


class RankingPage(BaseModel):
    items: list[RankedItem]
    total: int
    page: int
    size: int
    average: float | None
    highest: int | None
    lowest: int | None


def scope_filter(scope: LeaderScope, alias: str = "s") -> str:
    if scope == "all":
        return "TRUE"
    return f"{alias}.is_leader_form=" + ("1" if scope == "leader" else "0")


@router.get("/rankings", summary="七项种族值分类榜，先限定范围，再并列排名，最后分页")
def rankings(
    db: SessionDep,
    metric: Metric = "stat_total",
    leader_scope: LeaderScope = "normal",
    type_id: Annotated[int, Query(ge=1, le=18)] | None = None,
    page: Annotated[int, Query(ge=1, le=1000000)] = 1,
    size: Annotated[int, Query(ge=1, le=100)] = 24,
) -> RankingPage:
    if metric not in STATS:
        raise HTTPException(422, "未知排名指标")
    member = (
        "JOIN v_sprite_type_member t ON t.sprite_id=v.id AND t.type_id=:type_id"
        if type_id
        else ""
    )
    sql = f"""
    WITH ranked AS (
      SELECT v.id,v.{metric} AS score,DENSE_RANK() OVER(ORDER BY v.{metric} DESC) AS ranking
      FROM v_sprite_stat_valid v {member}
      WHERE {scope_filter(leader_scope, "v")}
    ), summary AS (
      SELECT COUNT(*) AS population,ROUND(AVG(score),2) AS mean_score,MAX(score) AS highest,MIN(score) AS lowest
      FROM ranked
    ), section AS (
      SELECT * FROM ranked ORDER BY score DESC,id LIMIT :size OFFSET :offset
    )
    SELECT summary.*,p.ranking,p.score,{IDENTITY}
    FROM summary LEFT JOIN section p ON TRUE
    LEFT JOIN sprite s ON s.id=p.id
    LEFT JOIN type t1 ON t1.id=s.attr1_id LEFT JOIN type t2 ON t2.id=s.attr2_id
    ORDER BY p.score DESC,p.id
    """
    rows = (
        db.execute(
            text(sql), {"type_id": type_id, "offset": (page - 1) * size, "size": size}
        )
        .mappings()
        .all()
    )
    summary = rows[0]
    return RankingPage(
        page=page,
        size=size,
        total=summary.population,
        average=summary.mean_score,
        highest=summary.highest,
        lowest=summary.lowest,
        items=[
            RankedItem(**specimen(r), ranking=r.ranking, score=r.score)
            for r in rows
            if r.id is not None
        ],
    )
