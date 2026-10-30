# -*- coding: utf-8 -*-
"""D-020：未实装精灵不进入产品（列表 / 详情 / 反查 / 蛋反解）。"""
from __future__ import annotations

import pytest
from sqlalchemy import text

from app.db import engine


def _clean(conn):
    conn.execute(text('DELETE FROM sprite_egg_range WHERE sprite_id IN (900201, 900202)'))
    conn.execute(text('DELETE FROM sprite_move WHERE sprite_id IN (900201, 900202)'))
    conn.execute(text('DELETE FROM evolution WHERE from_sprite_id IN (900201, 900202)'))
    conn.execute(text('DELETE FROM sprite WHERE id IN (900201, 900202)'))
    conn.execute(text('DELETE FROM family WHERE id = 900004'))
    conn.execute(text('DELETE FROM move WHERE id = 900002'))


@pytest.fixture(scope='module', autouse=True)
def seed_scope():
    with engine.begin() as conn:
        _clean(conn)
        conn.execute(text("INSERT INTO family (id, name) VALUES (900004, '范围测试家族')"))
        for sid, slug, impl in ((900201, 'scope_a', 1), (900202, 'scope_b', 0)):
            conn.execute(text(
                'INSERT INTO sprite (id,name,base_name,form_name,display_name,family_id,attr1_id,attr2_id,'
                'hp,phy_atk,phy_def,mag_atk,mag_def,spd,body_weight_min,body_weight_max,'
                'body_height_min,body_height_max,handbook_no,is_leader_form,implemented) '
                'VALUES (:id,:name,:name,NULL,:name,900004,3,2,'
                '60,60,60,60,60,60,3.620,4.600,53.0,75.0,NULL,0,:impl)'
            ), {'id': sid, 'name': slug, 'impl': impl})
        conn.execute(text(
            "INSERT INTO move (id,name,type_id,category,cost,power,effect_desc) "
            "VALUES (900002,'范围测试技能',3,'physical',1,10,'测试')"))
        conn.execute(text(
            "INSERT INTO sprite_move (sprite_id,move_id,learn_method,learn_level) VALUES "
            "(900201,900002,'level',5),(900202,900002,'level',5)"))
        # 只有未实装的那只有蛋区间：用来验证蛋反解也会排除
        conn.execute(text(
            'INSERT INTO sprite_egg_range (sprite_id,variant_id,weight_min,weight_max,'
            'height_min,height_max,hatch_seconds) VALUES (900202,900202001,100.000,120.000,20,30,3600)'))
    yield
    with engine.begin() as conn:
        _clean(conn)


def test_list_excludes_unimplemented(client):
    body = client.get('/api/sprites', params={'attr1': 3, 'attr2': 2, 'size': 100}).json()
    ids = [i['id'] for i in body['items']]
    assert 900201 in ids
    assert 900202 not in ids


def test_detail_404_for_unimplemented(client):
    assert client.get('/api/sprites/900201').status_code == 200
    resp = client.get('/api/sprites/900202')
    assert resp.status_code == 404
    assert '尚未实装' in resp.json()['message']


def test_learners_excludes_unimplemented(client):
    body = client.get('/api/moves/900002/learners').json()
    assert [i['sprite_id'] for i in body['self']] == [900201]


def test_egg_excludes_unimplemented(client):
    # 100–120 kg 的区间只挂在未实装精灵上 → 不应出现候选
    body = client.post('/api/egg/solve', json={'weight_kg': 110, 'size_cm': 25}).json()
    assert body['candidates'] == []
