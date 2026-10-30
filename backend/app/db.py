# -*- coding: utf-8 -*-
"""数据库连接：同步 SQLAlchemy 2.x + PyMySQL。

连接池参数（课设规模，1065 精灵 / 2 万学习面）：
- pool_size=5 / max_overflow=5：单机 FastAPI 默认线程池足够，超出会排队而不是打爆 MySQL；
- pool_pre_ping=True：MySQL 8h 空闲断连后自动重连，避免隔夜演示时第一条查询报错；
- pool_recycle=3600：小于 MySQL wait_timeout，主动回收。
"""
from __future__ import annotations

from collections.abc import Iterator

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from .config import get_settings

settings = get_settings()

engine = create_engine(
    settings.roco_db_url,
    pool_pre_ping=True,
    pool_size=5,
    max_overflow=5,
    pool_recycle=3600,
    future=True,
)

SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def get_db() -> Iterator[Session]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
