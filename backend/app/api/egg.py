# -*- coding: utf-8 -*-
"""蛋反解接口（P10）：单条 SQL 完成 t / 成体预测 / 奖牌 / 残差 / 概率归一。"""
from __future__ import annotations

from decimal import Decimal
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import text
from sqlalchemy.orm import Session

from ..db import get_db
from ..schemas import EggCandidate, EggInput, EggSolveOut, PredictedBody

ROOT = Path(__file__).resolve().parents[3]
SOLVE_SQL = (ROOT / 'db' / 'queries' / 'egg_solve.sql').read_text(encoding='utf-8')

ASSUMPTIONS = [
    '孵化无随机数：蛋的体型百分比 = 出生精灵的体型百分比',
    '体型百分比 t 由体重唯一确定，尺寸是按 t 派生后被取整的',
    '各候选种族等先验、t 在区间内均匀（正态仅作对照）',
]

router = APIRouter(prefix='/api/egg', tags=['egg'])


class EggSolveIn(BaseModel):
    weight_kg: float = Field(gt=0, le=1000, description='蛋重 kg')
    size_cm: float = Field(gt=0, le=1000, description='蛋尺寸 cm')


@router.post('/solve', response_model=EggSolveOut, summary='蛋反解（P10）')
def solve(payload: EggSolveIn, db: Session = Depends(get_db)) -> EggSolveOut:
    params = {'w': Decimal(str(payload.weight_kg)), 'h': Decimal(str(payload.size_cm))}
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
        assumptions=ASSUMPTIONS,
        candidates=candidates,
    )
