# -*- coding: utf-8 -*-
"""精灵接口：P8 图鉴筛选 + P9 详情（固定 3 次查询，无 N+1）。"""
from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import text
from sqlalchemy.orm import Session

from ..db import get_db
from ..schemas import (EvolutionEdge, EvolutionOut, FamilyRef, LevelMove, MedalBlock, MoveGroups,
                       MoveItem, SpriteDetail, SpriteItem, SpritePage, StatBlock, TierGroup, TypeRef)

ROOT = Path(__file__).resolve().parents[3]
FILTER_SQL = (ROOT / 'db' / 'queries' / 'sprite_filter.sql').read_text(encoding='utf-8')

SPRITE_SQL = """
SELECT s.id, s.name, s.base_name, s.form_name, s.display_name, s.family_id,
       s.attr1_id, s.attr2_id, s.hp, s.phy_atk, s.phy_def, s.mag_atk, s.mag_def, s.spd,
       s.stat_total, s.handbook_no, s.is_leader_form, s.implemented,
       f.name AS family_name, t1.name AS attr1_name, t2.name AS attr2_name,
       v.big_min, v.small_max
FROM sprite s
JOIN family f ON f.id = s.family_id
JOIN type t1 ON t1.id = s.attr1_id
LEFT JOIN type t2 ON t2.id = s.attr2_id
LEFT JOIN v_medal_threshold v ON v.sprite_id = s.id
WHERE s.id = :id
"""

EVO_SQL = """
SELECT e.from_sprite_id AS src, e.to_sprite_id AS dst, e.evolve_condition,
       s.display_name
FROM evolution e
JOIN sprite s ON s.id = CASE WHEN e.from_sprite_id = :id THEN e.to_sprite_id ELSE e.from_sprite_id END
WHERE (e.from_sprite_id = :id OR e.to_sprite_id = :id)
  AND s.implemented = 1            -- 未实装暂不展示（D-020）
ORDER BY e.from_sprite_id, e.to_sprite_id
"""

MOVES_SQL = """
SELECT sm.learn_method, sm.learn_level,
       m.id, m.name, m.category, m.cost, m.power, m.effect_desc,
       t.id AS type_id, t.name AS type_name
FROM sprite_move sm
JOIN move m ON m.id = sm.move_id
JOIN type t ON t.id = m.type_id
WHERE sm.sprite_id = :id
ORDER BY FIELD(sm.learn_method, 'level', 'stone', 'pool'), IFNULL(sm.learn_level, 999), m.id
"""

router = APIRouter(prefix='/api/sprites', tags=['sprites'])


def _params(attr1: int | None, attr2: int | None, keyword: str | None) -> dict:
    # 未实装精灵不进入产品（D-020）：固定 impl=1
    return {
        'sel1': attr1,
        'sel2': attr2,
        'kw_like': ('%' + keyword + '%') if keyword else None,
        'kw_raw': keyword or None,
        'impl': 1,
    }


@router.get('', response_model=SpritePage, summary='图鉴筛选（属性分层排序，P8）')
def list_sprites(
    keyword: str | None = Query(default=None, description='名字 / 英文 slug / 图鉴编号'),
    attr1: int | None = Query(default=None, description='第一属性 id（types.json 空间）'),
    attr2: int | None = Query(default=None, description='第二属性 id；不传即单选（D-008 特例）'),
    page: int = Query(default=1, ge=1),
    size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
) -> SpritePage:
    if attr2 is not None and attr1 is None:
        raise HTTPException(status_code=400, detail='attr2 必须与 attr1 一起使用')
    if attr1 is not None and attr2 is not None and attr1 == attr2:
        raise HTTPException(status_code=400, detail='attr1 与 attr2 不能相同')

    params = _params(attr1, attr2, keyword)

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
            name=r['name'],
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


@router.get('/{sprite_id}', response_model=SpriteDetail, summary='精灵详情（P9，固定 3 次查询）')
def get_sprite(sprite_id: int, db: Session = Depends(get_db)) -> SpriteDetail:
    row = db.execute(text(SPRITE_SQL), {'id': sprite_id}).mappings().first()
    if row is None:
        raise HTTPException(status_code=404, detail='精灵不存在：%s' % sprite_id)
    if not row['implemented']:
        raise HTTPException(status_code=404, detail='精灵尚未实装：%s（D-020 暂不展示）' % sprite_id)

    evo_rows = db.execute(text(EVO_SQL), {'id': sprite_id}).mappings().all()
    evolves_from = [EvolutionEdge(id=r['src'], display_name=r['display_name'], condition=r['evolve_condition'])
                    for r in evo_rows if r['dst'] == sprite_id]
    evolves_to = [EvolutionEdge(id=r['dst'], display_name=r['display_name'], condition=r['evolve_condition'])
                  for r in evo_rows if r['src'] == sprite_id]

    moves = {'level': [], 'stone': [], 'pool': []}
    for r in db.execute(text(MOVES_SQL), {'id': sprite_id}).mappings():
        item = dict(
            id=r['id'], name=r['name'], type=TypeRef(id=r['type_id'], name=r['type_name']),
            category=r['category'], cost=r['cost'], power=r['power'], effect_desc=r['effect_desc'],
        )
        if r['learn_method'] == 'level':
            moves['level'].append(LevelMove(**item, level=r['learn_level']))
        else:
            moves[r['learn_method']].append(MoveItem(**item))

    types = [TypeRef(id=row['attr1_id'], name=row['attr1_name'])]
    if row['attr2_id'] is not None:
        types.append(TypeRef(id=row['attr2_id'], name=row['attr2_name']))

    return SpriteDetail(
        id=row['id'], name=row['name'], display_name=row['display_name'], base_name=row['base_name'], form_name=row['form_name'],
        types=types,
        stats=StatBlock(hp=row['hp'], phy_atk=row['phy_atk'], phy_def=row['phy_def'], mag_atk=row['mag_atk'],
                        mag_def=row['mag_def'], spd=row['spd'], total=row['stat_total']),
        family=FamilyRef(id=row['family_id'], name=row['family_name']),
        evolution=EvolutionOut(from_=evolves_from, to=evolves_to),
        moves=MoveGroups(level=moves['level'], stone=moves['stone'], pool=moves['pool']),
        medal=MedalBlock(big_min=float(row['big_min']) if row['big_min'] is not None else None,
                         small_max=float(row['small_max']) if row['small_max'] is not None else None),
        handbook_no=row['handbook_no'],
        is_leader_form=bool(row['is_leader_form']),
        implemented=bool(row['implemented']),
    )
