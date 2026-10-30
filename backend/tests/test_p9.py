# -*- coding: utf-8 -*-
"""P9 详情与技能反查：形态不串数据、三组学习面、EXISTS 名单。"""
from __future__ import annotations

import pytest
from sqlalchemy import text

from app.db import engine


def _clean(conn):
    conn.execute(text('DELETE FROM evolution WHERE from_sprite_id IN (900101, 900102)'))
    conn.execute(text('DELETE FROM sprite_move WHERE sprite_id IN (900101, 900102)'))
    conn.execute(text('DELETE FROM sprite WHERE id IN (900101, 900102)'))
    conn.execute(text('DELETE FROM family WHERE id = 900002'))
    conn.execute(text('DELETE FROM move WHERE id = 900001'))


@pytest.fixture(scope='module', autouse=True)
def seed_data():
    with engine.begin() as conn:
        _clean(conn)
        conn.execute(text("INSERT INTO family (id, name) VALUES (900002, '丢丢家族')"))
        for sid, form, display, slug in (
            (900101, None, '丢丢', 'diudiu'),
            (900102, '火山附近的样子', '丢丢（火山附近的样子）', 'diudiu_huoshan'),
        ):
            conn.execute(text(
                'INSERT INTO sprite (id,name,base_name,form_name,display_name,family_id,attr1_id,attr2_id,'
                'hp,phy_atk,phy_def,mag_atk,mag_def,spd,body_weight_min,body_weight_max,'
                'body_height_min,body_height_max,handbook_no,is_leader_form,implemented) '
                'VALUES (:id,:name,:base,:form,:display,900002,2,6,'
                '60,60,60,60,60,60,3.620,4.600,53.0,75.0,7,0,1)'
            ), {'id': sid, 'name': slug, 'base': '丢丢', 'form': form, 'display': display})
        conn.execute(text(
            "INSERT INTO move (id,name,type_id,category,cost,power,effect_desc) "
            "VALUES (900001,'测试技能',3,'physical',1,10,'测试用')"))
        conn.execute(text(
            "INSERT INTO sprite_move (sprite_id,move_id,learn_method,learn_level) VALUES "
            "(900101,900001,'level',5),(900102,900001,'stone',NULL)"))
        conn.execute(text(
            "INSERT INTO evolution (from_sprite_id,to_sprite_id,evolve_condition) "
            "VALUES (900101,900102,'等级达到 16 级')"))
    yield
    with engine.begin() as conn:
        _clean(conn)


def test_detail_two_forms_isolated(client):
    a = client.get('/api/sprites/900101').json()
    b = client.get('/api/sprites/900102').json()
    assert a['display_name'] == '丢丢' and a['form_name'] is None
    assert b['display_name'] == '丢丢（火山附近的样子）' and b['form_name'] == '火山附近的样子'
    assert [m['id'] for m in a['moves']['level']] == [900001] and a['moves']['stone'] == []
    assert b['moves']['level'] == [] and [m['id'] for m in b['moves']['stone']] == [900001]
    assert a['stats']['total'] == 360
    assert a['medal']['big_min'] == 4.58 and a['medal']['small_max'] == 3.64


def test_detail_evolution_and_404(client):
    a = client.get('/api/sprites/900101').json()
    assert a['evolution']['to'][0]['id'] == 900102
    assert a['evolution']['to'][0]['condition'] == '等级达到 16 级'
    assert a['evolution']['from'] == []
    assert client.get('/api/sprites/999999').status_code == 404


def test_learners_exists(client):
    body = client.get('/api/moves/900001/learners').json()
    assert body['move']['name'] == '测试技能'
    assert [i['sprite_id'] for i in body['self']] == [900101]
    assert body['self'][0]['level'] == 5
    assert [i['sprite_id'] for i in body['stone']] == [900102]
    assert client.get('/api/moves/999999/learners').status_code == 404


def test_move_search(client):
    body = client.get('/api/moves', params={'keyword': '测试'}).json()
    assert body['total'] >= 1
    assert body['items'][0]['id'] == 900001
