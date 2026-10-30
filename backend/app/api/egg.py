# -*- coding: utf-8 -*-
"""蛋反解接口：P7 只冻契约（P10 实现）。

契约要点（详见 docs/05-api.md）：
- 入参 weight_kg > 0、size_cm > 0，非法值 422；
- 返回必须带 assumptions（三条假设）与 residual_cm，不许只给百分比；
- 只使用 v_egg_range_qc.quality='ok' 的区间（D-018 B 口径）。
"""
from __future__ import annotations

from pydantic import BaseModel, Field

from fastapi import APIRouter, HTTPException

router = APIRouter(prefix='/api/egg', tags=['egg'])


class EggSolveIn(BaseModel):
    weight_kg: float = Field(gt=0, description='蛋重 kg（实测，保留 3 位小数）')
    size_cm: float = Field(gt=0, description='蛋尺寸 cm')


@router.post('/solve', summary='蛋反解（P10 实现）')
def solve(payload: EggSolveIn):
    raise HTTPException(status_code=501, detail='P10 实现：t 反解 + 成体预测 + 奖牌 + 残差')
