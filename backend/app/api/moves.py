# -*- coding: utf-8 -*-
"""技能接口：搜索 + 反查可学精灵（EXISTS 半连接，避免 JOIN 重复行）。"""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import text
from sqlalchemy.orm import Session

from ..db import get_db
from ..schemas import LearnerItem, LearnersOut, MoveItem, MovePage, TypeRef

MOVE_INFO_SQL = """
SELECT m.id, m.name, m.category, m.cost, m.power, m.effect_desc,
       t.id AS type_id, t.name AS type_name
FROM move m JOIN type t ON t.id = m.type_id
WHERE m.id = :id
"""

# EXISTS 半连接：同一精灵若既有 level 又有 pool/stone，也不会产生重复行
LEARNERS_SQL = """
SELECT s.id, s.display_name, f.name AS family_name, s.handbook_no,
       (SELECT MIN(x.learn_level) FROM sprite_move x
        WHERE x.sprite_id = s.id AND x.move_id = :mid AND x.learn_method = 'level') AS learn_level
FROM sprite s
JOIN family f ON f.id = s.family_id
JOIN type t1 ON t1.id = s.attr1_id
WHERE s.implemented = 1
  AND EXISTS (SELECT 1 FROM sprite_move sm
              WHERE sm.sprite_id = s.id AND sm.move_id = :mid AND sm.learn_method IN ({methods}))
ORDER BY s.family_id, t1.sort_order, (s.handbook_no IS NULL), s.handbook_no, s.id
"""

router = APIRouter(prefix='/api/moves', tags=['moves'])


def _move_item(row) -> MoveItem:
    return MoveItem(id=row['id'], name=row['name'], type=TypeRef(id=row['type_id'], name=row['type_name']),
                    category=row['category'], cost=row['cost'], power=row['power'],
                    effect_desc=row['effect_desc'])


@router.get('', response_model=MovePage, summary='技能搜索（P9）')
def list_moves(
    keyword: str | None = Query(default=None, description='技能名模糊匹配'),
    page: int = Query(default=1, ge=1),
    size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
) -> MovePage:
    like = ('%' + keyword + '%') if keyword else None
    total = db.execute(
        text('SELECT COUNT(*) FROM move WHERE (:kw IS NULL OR name LIKE :kw)'), {'kw': like}
    ).scalar_one()
    rows = db.execute(
        text('SELECT m.id, m.name, m.category, m.cost, m.power, m.effect_desc, '
             't.id AS type_id, t.name AS type_name '
             'FROM move m JOIN type t ON t.id = m.type_id '
             'WHERE (:kw IS NULL OR m.name LIKE :kw) ORDER BY m.id LIMIT :limit OFFSET :offset'),
        {'kw': like, 'limit': size, 'offset': (page - 1) * size},
    ).mappings().all()
    return MovePage(items=[_move_item(r) for r in rows], total=total, page=page, size=size)


@router.get('/{move_id}/learners', response_model=LearnersOut, summary='技能反查可学精灵（P9，EXISTS）')
def move_learners(move_id: int, db: Session = Depends(get_db)) -> LearnersOut:
    row = db.execute(text(MOVE_INFO_SQL), {'id': move_id}).mappings().first()
    if row is None:
        raise HTTPException(status_code=404, detail='技能不存在：%s' % move_id)

    self_rows = db.execute(
        text(LEARNERS_SQL.format(methods="'level','pool'")), {'mid': move_id}
    ).mappings().all()
    stone_rows = db.execute(
        text(LEARNERS_SQL.format(methods="'stone'")), {'mid': move_id}
    ).mappings().all()

    def item(r):
        return LearnerItem(sprite_id=r['id'], display_name=r['display_name'], family=r['family_name'],
                           handbook_no=r['handbook_no'], level=r['learn_level'])

    return LearnersOut(move=_move_item(row), self_=[item(r) for r in self_rows],
                       stone=[item(r) for r in stone_rows])
