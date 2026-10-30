# -*- coding: utf-8 -*-
"""配置：只从环境变量 / .env 读取（D-004），缺 ROCO_DB_URL 直接启动失败。"""
from __future__ import annotations

from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=str(ROOT / '.env'), env_file_encoding='utf-8', extra='ignore')

    roco_env: str = 'dev'
    roco_db_url: str            # 必填：没有默认值，缺了直接 ValidationError
    roco_db_user: str = ''
    roco_db_name: str = ''


def get_settings() -> Settings:
    return Settings()  # type: ignore[call-arg]
