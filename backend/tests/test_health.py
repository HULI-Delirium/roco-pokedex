# -*- coding: utf-8 -*-
"""健康检查：连真库（roco_test），断言 db=ok。"""
from __future__ import annotations


def test_health_ok(client):
    resp = client.get('/health')
    assert resp.status_code == 200
    body = resp.json()
    assert body['status'] == 'ok'
    assert body['db'] == 'ok'
    assert body['version']
