# -*- coding: utf-8 -*-
"""蛋反解接口（P10 / D-026）。

两个口径：
- POST /api/egg/candidates：随机蛋（无父母信息），双区间命中 + 距中点排序，不给概率；
- POST /api/egg/solve：已有模型（t / 成体预测 / 奖牌），可传 sprite_id 指定明牌物种。
"""
from __future__ import annotations

from decimal import Decimal
from pathlib import Path

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy import text
from sqlalchemy.orm import Session

from ..db import get_db
from ..schemas import (
    EggCandidate,
    EggCandidateHit,
    EggCandidatesOut,
    EggInput,
    EggSolveOut,
    PredictedBody,
    TypeRef,
)

ROOT = Path(__file__).resolve().parents[3]
SOLVE_SQL = (ROOT / 'db' / 'queries' / 'egg_solve.sql').read_text(encoding='utf-8')
CANDIDATES_SQL = (ROOT / 'db' / 'queries' / 'egg_candidates.sql').read_text(encoding='utf-8')

KNOWN_ASSUMPTIONS = [
    '明牌蛋（已知物种）：孵化无随机数，蛋的体型百分比 = 出生精灵的体型百分比',
    '体型百分比 t 由体重唯一确定，尺寸是按 t 派生后被取整的',
    '成体与奖牌均由 t 推出；各候选种族等先验、t 在区间内均匀',
]
RANDOM_ASSUMPTIONS = [
    '随机蛋（无父母信息）：蛋重与蛋尺寸在该物种区间内随机生成',
    '候选 = 蛋重、蛋尺寸同时落在该物种的两个区间内',
    '排序 = 两个区间的面积（蛋重区间×尺寸区间）越小越靠前——区间越窄越“具体”；面积相同再比重心距离；',
    '蛋尺寸不能推断个体成体大小或奖牌；成体区间只表示该物种的范围',
]

router = APIRouter(prefix='/api/egg', tags=['egg'])


class EggSolveIn(BaseModel):
    weight_kg: float = Field(gt=0, le=1000, description='蛋重 kg')
    size_cm: float = Field(gt=0, le=1000, description='蛋尺寸 cm')
    sprite_id: int | None = Field(default=None, description='明牌蛋：已知物种 id；不传则全库候选')


class EggCandidatesIn(BaseModel):
    weight_kg: float = Field(gt=0, le=1000, description='蛋重 kg')
    size_cm: float = Field(gt=0, le=1000, description='蛋尺寸 cm')
    limit: int = Field(default=50, ge=1, le=200, description='返回候选上限')


@router.post('/candidates', response_model=EggCandidatesOut, summary='随机蛋候选（D-026）')
def candidates(payload: EggCandidatesIn, db: Session = Depends(get_db)) -> EggCandidatesOut:
    params = {
        'w': Decimal(str(payload.weight_kg)),
        'h': Decimal(str(payload.size_cm)),
        'lim': payload.limit,
    }
    rows = db.execute(text(CANDIDATES_SQL), params).mappings().all()

    items = []
    for i, r in enumerate(rows):
        types = [TypeRef(id=r['attr1_id'], name=r['attr1_name'])]
        if r['attr2_id'] is not None:
            types.append(TypeRef(id=r['attr2_id'], name=r['attr2_name']))
        items.append(EggCandidateHit(
            sprite_id=r['sprite_id'],
            display_name=r['display_name'],
            types=types,
            egg_range_kg=[float(r['weight_min']), float(r['weight_max'])],
            egg_range_cm=[float(r['height_min']), float(r['height_max'])],
            body_range_kg=[float(r['body_weight_min']), float(r['body_weight_max'])],
            body_range_cm=[float(r['body_height_min']), float(r['body_height_max'])],
            egg_area=float(r['egg_area']),
            mid_dist=float(r['mid_dist']),
            quality=r['quality'],
            is_best=(i == 0),
        ))

    return EggCandidatesOut(
        input=EggInput(weight_kg=payload.weight_kg, size_cm=payload.size_cm),
        assumptions=RANDOM_ASSUMPTIONS,
        total=len(items),
        candidates=items,
    )


@router.post('/solve', response_model=EggSolveOut, summary='蛋反解（明牌蛋模型）')
def solve(payload: EggSolveIn, db: Session = Depends(get_db)) -> EggSolveOut:
    params = {
        'w': Decimal(str(payload.weight_kg)),
        'h': Decimal(str(payload.size_cm)),
        'sid': payload.sprite_id,
    }
    rows = db.execute(text(SOLVE_SQL), params).mappings().all()

    candidates = [
        EggCandidate(
            sprite_id=r['sprite_id'],
            display_name=r['display_name'],
            t=float(r['t']),
            t_pct=float(r['t_pct']),
            egg_range_kg=[float(r['weight_min']), float(r['weight_max'])],
            egg_range_cm=[float(r['height_min']), float(r['height_max'])],
            predicted_body=PredictedBody(weight_kg=float(r['predicted_body_weight']),
                                         height_cm=float(r['predicted_body_height'])),
            residual_cm=float(r['residual_cm']),
            tolerance_cm=float(r['tolerance_cm']),
            size_ok=bool(r['size_ok']),
            medal=r['medal'],
            prob_model=float(r['prob_model']),
        )
        for r in rows
    ]
    return EggSolveOut(
        input=EggInput(weight_kg=payload.weight_kg, size_cm=payload.size_cm),
        assumptions=KNOWN_ASSUMPTIONS,
        candidates=candidates,
    )
