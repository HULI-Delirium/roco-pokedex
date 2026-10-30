# -*- coding: utf-8 -*-
"""FastAPI 入口：统一错误体、健康检查、路由挂载。

启动（项目根目录）：
    py -3.12 -m uvicorn app.main:app --app-dir backend --reload --port 8000
"""
from __future__ import annotations

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy import text
from starlette.exceptions import HTTPException as StarletteHTTPException

from .api import egg, meta, moves, sprites
from .db import SessionLocal
from .schemas import Health

VERSION = '0.1.0'

app = FastAPI(
    title='洛克王国：世界 · 精灵数据平台 API',
    version=VERSION,
    description='图鉴筛选 / 属性分层 / 蛋反解 / 技能学习面。P7 冻结契约，业务接口暂返回 501。',
)

STATUS_CODE_MAP = {
    400: 'BAD_REQUEST',
    404: 'NOT_FOUND',
    422: 'VALIDATION_ERROR',
    501: 'NOT_IMPLEMENTED',
    500: 'INTERNAL_ERROR',
}


@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(_: Request, exc: StarletteHTTPException) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_code,
        content={'code': STATUS_CODE_MAP.get(exc.status_code, 'HTTP_ERROR'),
                 'message': str(exc.detail), 'detail': None},
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(_: Request, exc: RequestValidationError) -> JSONResponse:
    return JSONResponse(
        status_code=422,
        content={'code': 'VALIDATION_ERROR', 'message': '参数校验失败',
                 'detail': [{'loc': e.get('loc'), 'msg': e.get('msg')} for e in exc.errors()]},
    )


@app.exception_handler(Exception)
async def unhandled_exception_handler(_: Request, exc: Exception) -> JSONResponse:
    # 不漏堆栈；真实排查看服务端日志
    return JSONResponse(status_code=500, content={'code': 'INTERNAL_ERROR', 'message': '服务内部错误',
                                                  'detail': type(exc).__name__})


@app.get('/health', response_model=Health, tags=['meta'], summary='健康检查（真连一次库）')
def health() -> Health:
    db_ok = 'ok'
    try:
        with SessionLocal() as session:
            session.execute(text('SELECT 1'))
    except Exception:  # noqa: BLE001
        db_ok = 'down'
    return Health(status='ok', db=db_ok, version=VERSION)


app.include_router(meta.router)
app.include_router(sprites.router)
app.include_router(moves.router)
app.include_router(egg.router)
