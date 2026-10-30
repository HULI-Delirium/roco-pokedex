# -*- coding: utf-8 -*-
"""pytest 夹具：强制指向 roco_test（真实库，不 mock）。"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'backend'))


def _load_env() -> dict[str, str]:
    env: dict[str, str] = {}
    with open(ROOT / '.env', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith('#') and '=' in line:
                k, v = line.split('=', 1)
                env[k.strip()] = v.strip()
    return env


os.environ['ROCO_DB_URL'] = _load_env()['ROCO_DB_TEST_URL']

from app.main import app  # noqa: E402


@pytest.fixture(scope='session')
def client() -> TestClient:
    return TestClient(app)
