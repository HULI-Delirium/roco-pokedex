# -*- coding: utf-8 -*-
"""元数据接口（P7 已实现）。"""
from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..db import get_db
from ..models import Type
from ..schemas import TypeOut

router = APIRouter(prefix='/api/meta', tags=['meta'])


@router.get('/types', response_model=list[TypeOut], summary='属性列表（按固定顺序，排除 19/20）')
def list_types(db: Session = Depends(get_db)) -> list[TypeOut]:
    rows = db.execute(
        select(Type).where(Type.is_filterable == 1).order_by(Type.sort_order)
    ).scalars().all()
    return [TypeOut(id=r.id, name=r.name, name_en=r.name_en, sort_order=r.sort_order) for r in rows]
