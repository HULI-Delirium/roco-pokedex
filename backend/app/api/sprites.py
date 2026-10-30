# -*- coding: utf-8 -*-
"""精灵相关接口：P7 只冻契约，业务逻辑 501（P8/P9 实现）。"""
from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query

router = APIRouter(prefix='/api/sprites', tags=['sprites'])


@router.get('', summary='图鉴筛选（P8 实现）')
def list_sprites(
    keyword: str | None = Query(default=None, description='名字 / 英文 slug / 图鉴编号'),
    attr1: int | None = Query(default=None, description='第一属性 id（types.json 空间）'),
    attr2: int | None = Query(default=None, description='第二属性 id'),
    implemented: bool | None = Query(default=None, description='只看已实装；不传=全部'),
    page: int = Query(default=1, ge=1),
    size: int = Query(default=20, ge=1, le=100),
):
    raise HTTPException(status_code=501, detail='P8 实现：属性分层排序（D-008）')


@router.get('/{sprite_id}', summary='精灵详情（P9 实现）')
def get_sprite(sprite_id: int):
    raise HTTPException(status_code=501, detail='P9 实现：详情 + 学习面 + 成体奖牌阈值')
