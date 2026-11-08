# -*- coding: utf-8 -*-
"""D-026 随机蛋候选：双区间命中、距中点排序、无概率、明牌蛋指定物种。"""
from __future__ import annotations

import pytest
from sqlalchemy import text

from app.db import engine

FAMILY = 910001
# B 区间更窄，但中点与 A 相同；A 用更小的 id 之外还要验证“按中点而不是 id 排序”
SEEDS = [
    # id,    base,     wmin, wmax, hmin, hmax, body_w_min, body_w_max, body_h_min, body_h_max
    (910001, 'b-narrow', 520.0, 580.0, 1.2, 1.8, 10.0, 20.0, 20.0, 40.0),
    (910002, 'a-wide',   500.0, 600.0, 1.0, 2.0, 10.0, 20.0, 20.0, 40.0),
    (910003, 'c-shift',  560.0, 600.0, 1.0, 2.0, 10.0, 20.0, 20.0, 40.0),
]


def _clean(conn):
    conn.execute(text('DELETE FROM sprite_egg_range WHERE sprite_id IN (910001,910002,910003)'))
    conn.execute(text('DELETE FROM sprite WHERE id IN (910001,910002,910003)'))
    conn.execute(text('DELETE FROM family WHERE id = 910001'))


def _seed(conn, sid, base, wmin, wmax, hmin, hmax, bwmin, bwmax, bhmin, bhmax):
    conn.execute(text(
        'INSERT INTO sprite (id,name,base_name,form_name,display_name,family_id,attr1_id,attr2_id,'
        'hp,phy_atk,phy_def,mag_atk,mag_def,spd,body_weight_min,body_weight_max,'
        'body_height_min,body_height_max,handbook_no,is_leader_form,implemented) '
        "VALUES (:id,:base,:base,NULL,:base,:fam,6,NULL,"
        '60,60,60,60,60,60,:bwmin,:bwmax,:bhmin,:bhmax,NULL,0,1)'),
        dict(id=sid, base=base, fam=FAMILY, bwmin=bwmin, bwmax=bwmax, bhmin=bhmin, bhmax=bhmax))
    conn.execute(text(
        'INSERT INTO sprite_egg_range (sprite_id,variant_id,weight_min,weight_max,'
        'height_min,height_max,hatch_seconds) VALUES (:id,:vid,:wmin,:wmax,:hmin,:hmax,28800)'),
        dict(id=sid, vid=sid * 100 + 1, wmin=wmin, wmax=wmax, hmin=hmin, hmax=hmax))


@pytest.fixture(scope='module', autouse=True)
def seed():
    with engine.begin() as conn:
        _clean(conn)
        conn.execute(text("INSERT INTO family (id, name) VALUES (910001, '测试家族')"))
        for row in SEEDS:
            _seed(conn, *row)
    yield
    with engine.begin() as conn:
        _clean(conn)


def test_dual_interval_and_area_order(client):
    # 540/1.5：A 面积 100（宽区间），B 面积 36（窄区间），B 先；C 的重量区间不含 540
    body = client.post('/api/egg/candidates', json={'weight_kg': 540, 'size_cm': 1.5}).json()
    ids = [c['sprite_id'] for c in body['candidates']]
    assert ids[:2] == [910001, 910002]
    assert body['candidates'][0]['egg_area'] == pytest.approx(36.0)
    assert 910003 not in ids
    assert body['candidates'][0]['is_best'] is True
    assert body['candidates'][1]['is_best'] is False
    assert body['total'] == len(ids) == 2


def test_random_egg_pool_flag(client):
    with engine.begin() as conn:
        conn.execute(text('UPDATE sprite SET random_egg_ok = 0 WHERE id = 910002'))
    try:
        body = client.post('/api/egg/candidates', json={'weight_kg': 540, 'size_cm': 1.5}).json()
        assert 910002 not in [c['sprite_id'] for c in body['candidates']]
    finally:
        with engine.begin() as conn:
            conn.execute(text('UPDATE sprite SET random_egg_ok = 1 WHERE id = 910002'))


def test_boundary_inclusive(client):
    body = client.post('/api/egg/candidates', json={'weight_kg': 520, 'size_cm': 1.2}).json()
    ids = [c['sprite_id'] for c in body['candidates']]
    assert 910001 in ids and 910002 in ids


def test_outside_empty(client):
    body = client.post('/api/egg/candidates', json={'weight_kg': 5, 'size_cm': 90}).json()
    assert body['candidates'] == []
    assert body['total'] == 0


def test_no_probability_field(client):
    body = client.post('/api/egg/candidates', json={'weight_kg': 540, 'size_cm': 1.5}).json()
    assert 'prob_model' not in body['candidates'][0]
    assert all(len(a) > 0 for a in body['assumptions'])


def test_known_species_solve(client):
    body = client.post('/api/egg/solve',
                       json={'weight_kg': 540, 'size_cm': 1.5, 'sprite_id': 910002}).json()
    assert [c['sprite_id'] for c in body['candidates']] == [910002]
    top = body['candidates'][0]
    assert top['t_pct'] == pytest.approx(40.0, abs=0.01)
    assert top['medal'] is None
    assert top['predicted_body']['weight_kg'] == pytest.approx(14.0, abs=0.01)


def test_known_species_out_of_range(client):
    body = client.post('/api/egg/solve',
                       json={'weight_kg': 540, 'size_cm': 1.5, 'sprite_id': 910003}).json()
    assert body['candidates'] == []


@pytest.mark.parametrize('payload', [
    {'weight_kg': 0, 'size_cm': 1.5},
    {'weight_kg': 540, 'size_cm': -1},
])
def test_candidates_invalid_422(client, payload):
    resp = client.post('/api/egg/candidates', json=payload)
    assert resp.status_code == 422
    assert resp.json()['code'] == 'VALIDATION_ERROR'
