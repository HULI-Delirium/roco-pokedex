# -*- coding: utf-8 -*-
"""技能接口：P7 只冻契约，业务逻辑 501。"""
from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query

router = APIRouter(prefix='/api/moves', tags=['moves'])


@router.get('', summary='技能搜索（P9 实现）')
def list_moves(keyword: str | None = Query(default=None), page: int = Query(default=1, ge=1),
               size: int = Query(default=20, ge=1, le=100)):
    raise HTTPException(status_code=501, detail='P9 实现：按名称模糊搜索')


@router.get('/{move_id}/learners', summary='技能反查可学精灵（P9 实现）')
def move_learners(move_id: int):
    raise HTTPException(status_code=501, detail='P9 实现：EXISTS 半连接，{self, stone}')
