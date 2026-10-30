# -*- coding: utf-8 -*-
"""契约测试：meta/types 真查询；业务接口 501；入参非法 422。"""
from __future__ import annotations


def test_meta_types(client):
    resp = client.get('/api/meta/types')
    assert resp.status_code == 200
    items = resp.json()
    assert len(items) == 18                      # 20 条属性中排除 19 首领 / 20 未知
    assert items[0] == {'id': 4, 'name': '水', 'name_en': 'Water', 'sort_order': 1}
    assert [i['sort_order'] for i in items] == sorted(i['sort_order'] for i in items)


def test_sprites_contract(client):
    resp = client.get('/api/sprites', params={'keyword': '治愈兔', 'page': 1, 'size': 5})
    assert resp.status_code == 200
    body = resp.json()
    assert set(body) == {'items', 'total', 'page', 'size', 'groups'}
    assert body['page'] == 1 and body['size'] == 5


def test_egg_solve_contract(client):
    resp = client.post('/api/egg/solve', json={'weight_kg': 19.618, 'size_cm': 33})
    assert resp.status_code == 200
    body = resp.json()
    assert set(body) == {'input', 'assumptions', 'candidates'}
    assert len(body['assumptions']) == 3


def test_egg_solve_validation(client):
    resp = client.post('/api/egg/solve', json={'weight_kg': -1, 'size_cm': 33})
    assert resp.status_code == 422
    body = resp.json()
    assert body['code'] == 'VALIDATION_ERROR'
    assert body['detail']


def test_unknown_route_404(client):
    resp = client.get('/api/nope')
    assert resp.status_code == 404
    assert resp.json()['code'] == 'NOT_FOUND'
