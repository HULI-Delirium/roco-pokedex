# -*- coding: utf-8 -*-
"""P10 蛋反解：三枚实蛋回归 + 区间外空候选 + 非法输入 422 + 概率归一。"""
from __future__ import annotations

import pytest
from sqlalchemy import text

from app.db import engine


def _clean(conn):
    conn.execute(text('DELETE FROM sprite_egg_range WHERE sprite_id = 3014'))
    conn.execute(text('DELETE FROM sprite WHERE id = 3014'))
    conn.execute(text('DELETE FROM family WHERE id = 900003'))


@pytest.fixture(scope='module', autouse=True)
def seed_3014():
    with engine.begin() as conn:
        _clean(conn)
        conn.execute(text("INSERT INTO family (id, name) VALUES (900003, '阿米亚特家族')"))
        conn.execute(text(
            'INSERT INTO sprite (id,name,base_name,form_name,display_name,family_id,attr1_id,attr2_id,'
            'hp,phy_atk,phy_def,mag_atk,mag_def,spd,body_weight_min,body_weight_max,'
            'body_height_min,body_height_max,handbook_no,is_leader_form,implemented) '
            "VALUES (3014,'amiyate','阿米亚特',NULL,'阿米亚特',900003,6,NULL,"
            '60,60,60,60,60,60,38.500,49.200,57.0,79.0,NULL,0,1)'))
        conn.execute(text(
            'INSERT INTO sprite_egg_range (sprite_id,variant_id,weight_min,weight_max,'
            'height_min,height_max,hatch_seconds) VALUES (3014,3014001,13.475,19.680,24,33,28800)'))
    yield
    with engine.begin() as conn:
        _clean(conn)


CASES = [
    (19.577, 0.98340, 49.022),
    (19.618, 0.99001, 49.093),
    (19.678, 0.99968, 49.197),
]


@pytest.mark.parametrize('weight,t_expect,body_expect', CASES)
def test_three_eggs(client, weight, t_expect, body_expect):
    resp = client.post('/api/egg/solve', json={'weight_kg': weight, 'size_cm': 33})
    assert resp.status_code == 200
    body = resp.json()
    assert len(body['assumptions']) == 3
    top = body['candidates'][0]
    assert top['sprite_id'] == 3014
    assert abs(top['t'] - t_expect) <= 0.0005
    assert abs(top['predicted_body']['weight_kg'] - body_expect) <= 0.02
    assert top['medal'] == 'big'
    assert top['residual_cm'] <= 0.6
    assert top['size_ok'] is True
    assert top['egg_range_kg'] == [13.475, 19.68]
    assert top['egg_range_cm'] == [24.0, 33.0]


def test_prob_normalized(client):
    body = client.post('/api/egg/solve', json={'weight_kg': 19.618, 'size_cm': 33}).json()
    total = sum(c['prob_model'] for c in body['candidates'])
    assert abs(total - 1.0) <= 0.001
    assert all(0 <= c['prob_model'] <= 1 for c in body['candidates'])


def test_out_of_range_empty(client):
    resp = client.post('/api/egg/solve', json={'weight_kg': 500.0, 'size_cm': 10})
    assert resp.status_code == 200
    assert resp.json()['candidates'] == []


@pytest.mark.parametrize('payload', [
    {'weight_kg': 0, 'size_cm': 33},
    {'weight_kg': -1, 'size_cm': 33},
    {'weight_kg': 1e6, 'size_cm': 33},
    {'weight_kg': 19.618, 'size_cm': 0},
])
def test_invalid_input_422(client, payload):
    resp = client.post('/api/egg/solve', json=payload)
    assert resp.status_code == 422
    assert resp.json()['code'] == 'VALIDATION_ERROR'
