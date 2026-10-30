# -*- coding: utf-8 -*-
"""P8 属性分层筛选：6 条手造数据 + SQL 顺序断言 + API 分组断言。

数据（roco_test，测试后清理）：
  A 900001 火+草   B 900002 纯火   C 900003 纯草
  D 900004 火+水   E 900005 草+地   F 900006 水+地（应被排除）
属性 id：草=2 火=3 水=4 地=6
"""
from __future__ import annotations

import pytest
from sqlalchemy import text

from app.api.sprites import FILTER_SQL
from app.db import engine

ROWS = [
    # id, name, display, attr1, attr2
    (900001, 'test_a', '测试A', 3, 2),
    (900002, 'test_b', '测试B', 3, None),
    (900003, 'test_c', '测试C', 2, None),
    (900004, 'test_d', '测试D', 3, 4),
    (900005, 'test_e', '测试E', 2, 6),
    (900006, 'test_f', '测试F', 4, 6),
]


@pytest.fixture(scope='module', autouse=True)
def seed_test_sprites():
    with engine.begin() as conn:
        conn.execute(text('DELETE FROM sprite WHERE id BETWEEN 900001 AND 900006'))
        conn.execute(text("DELETE FROM family WHERE id = 900001"))
        conn.execute(text("INSERT INTO family (id, name) VALUES (900001, '测试家族')"))
        for sid, name, display, a1, a2 in ROWS:
            conn.execute(text(
                'INSERT INTO sprite (id,name,base_name,form_name,display_name,family_id,attr1_id,attr2_id,'
                'hp,phy_atk,phy_def,mag_atk,mag_def,spd,body_weight_min,body_weight_max,'
                'body_height_min,body_height_max,handbook_no,is_leader_form,implemented) '
                'VALUES (:id,:name,:display,NULL,:display,900001,:a1,:a2,'
                '60,60,60,60,60,60,3.620,4.600,53.0,75.0,NULL,0,1)'
            ), {'id': sid, 'name': name, 'display': display, 'a1': a1, 'a2': a2})
    yield
    with engine.begin() as conn:
        conn.execute(text('DELETE FROM sprite WHERE id BETWEEN 900001 AND 900006'))
        conn.execute(text('DELETE FROM family WHERE id = 900001'))


def _query(sel1, sel2):
    params = {'sel1': sel1, 'sel2': sel2, 'kw_like': None, 'kw_raw': None, 'impl': None}
    with engine.connect() as conn:
        rows = conn.execute(text(FILTER_SQL), params).mappings().all()
    return [(r['id'], r['tier'], r['grp']) for r in rows if str(r['id']).startswith('9000')]


def test_pair_order():
    # 选(火,草) → A,B,C,D,E（F 不出现）
    assert _query(3, 2) == [(900001, 1, 1), (900002, 2, 1), (900003, 2, 2), (900004, 3, 1), (900005, 3, 2)]


def test_single_order():
    # 选(火,NULL) → A,B,D（D-008 特例：双属性含选中且另一属性序在后 → 纯属性 → 另一属性序在前）
    assert _query(3, None) == [(900001, 1, 1), (900002, 2, 1), (900004, 3, 1)]


def test_api_grouped_order(client):
    resp = client.get('/api/sprites', params={'attr1': 3, 'attr2': 2})
    assert resp.status_code == 200
    body = resp.json()
    assert body['total'] == 5
    assert [i['id'] for i in body['items']] == [900001, 900002, 900003, 900004, 900005]
    assert body['groups'] == [{'tier': 1, 'count': 1}, {'tier': 2, 'count': 2}, {'tier': 3, 'count': 2}]
    first = body['items'][0]
    assert first['attr1'] == {'id': 3, 'name': '火'} and first['attr2'] == {'id': 2, 'name': '草'}


def test_api_rejects_same_attr(client):
    resp = client.get('/api/sprites', params={'attr1': 3, 'attr2': 3})
    assert resp.status_code == 400
    assert resp.json()['code'] == 'BAD_REQUEST'
