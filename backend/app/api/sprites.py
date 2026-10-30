# -*- coding: utf-8 -*-
"""精灵接口：P8 实现图鉴筛选（属性分层排序），详情仍留给 P9。"""
from __future__ import annotations

import io
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import text
from sqlalchemy.orm import Session

from ..db import get_db
from ..schemas import SpriteItem, SpritePage, TierGroup, TypeRef

ROOT = Path(__file__).resolve().parents[3]
FILTER_SQL = (ROOT / 'db' / 'queries' / 'sprite_filter.sql').read_text(encoding='utf-8')

router = APIRouter(prefix='/api/sprites', tags=['sprites'])


def _params(attr1: int | None, attr2: int | None, keyword: str | None, implemented: bool | None) -> dict:
    return {
        'sel1': attr1,
        'sel2': attr2,
        'kw_like': ('%' + keyword + '%') if keyword else None,
        'kw_raw': keyword or None,
        'impl': None if implemented is None else int(implemented),
    }


@router.get('', response_model=SpritePage, summary='图鉴筛选（属性分层排序，P8）')
def list_sprites(
    keyword: str | None = Query(default=None, description='名字 / 英文 slug / 图鉴编号'),
    attr1: int | None = Query(default=None, description='第一属性 id（types.json 空间）'),
    attr2: int | None = Query(default=None, description='第二属性 id；不传即单选（D-008 特例）'),
    implemented: bool | None = Query(default=None, description='只看已实装；不传=全部'),
    page: int = Query(default=1, ge=1),
    size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
) -> SpritePage:
    if attr2 is not None and attr1 is None:
        raise HTTPException(status_code=400, detail='attr2 必须与 attr1 一起使用')
    if attr1 is not None and attr2 is not None and attr1 == attr2:
        raise HTTPException(status_code=400, detail='attr1 与 attr2 不能相同')

    params = _params(attr1, attr2, keyword, implemented)

    total = db.execute(text('SELECT COUNT(*) FROM (%s) AS g' % FILTER_SQL), params).scalar_one()
    rows = db.execute(
        text(FILTER_SQL + ' LIMIT :limit OFFSET :offset'),
        dict(params, limit=size, offset=(page - 1) * size),
    ).mappings().all()

    groups = [
        TierGroup(tier=int(r['tier']), count=int(r['cnt']))
        for r in db.execute(
            text('SELECT tier, COUNT(*) AS cnt FROM (%s) AS g GROUP BY tier ORDER BY tier' % FILTER_SQL),
            params,
        ).mappings()
    ]

    items = [
        SpriteItem(
            id=r['id'],
            display_name=r['display_name'],
            attr1=TypeRef(id=r['attr1_id'], name=r['attr1_name']),
            attr2=TypeRef(id=r['attr2_id'], name=r['attr2_name']) if r['attr2_id'] is not None else None,
            stat_total=r['stat_total'],
            implemented=bool(r['implemented']),
            tier=r['tier'],
            grp=r['grp'],
        )
        for r in rows
    ]
    return SpritePage(items=items, total=total, page=page, size=size, groups=groups)


@router.get('/{sprite_id}', summary='精灵详情（P9 实现）')
def get_sprite(sprite_id: int):
    raise HTTPException(status_code=501, detail='P9 实现：详情 + 学习面 + 成体奖牌阈值')
