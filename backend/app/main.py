# -*- coding: utf-8 -*-
"""FastAPI 入口：统一错误体、健康检查、路由挂载。

启动（项目根目录）：
    py -3.12 -m uvicorn app.main:app --app-dir backend --reload --port 8000
"""
from __future__ import annotations

import mimetypes
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text
from starlette.exceptions import HTTPException as StarletteHTTPException

from .api import analysis, combinations, egg, evolution, matchups, meta, moves, sprites
from .db import SessionLocal
from .schemas import Health

VERSION = '0.1.0'
# Windows 的注册表经常缺 webp 映射，StaticFiles 会退化成 octet-stream
mimetypes.add_type('image/webp', '.webp')

app = FastAPI(
    title='洛克王国：世界 · 精灵数据平台 API',
    version=VERSION,
    description='图鉴筛选 / 蛋反解 / 组合反查 / 精灵对比与排行 / 进化路径 / 属性分析。',
)
app.add_middleware(GZipMiddleware, minimum_size=1024)

STATUS_CODE_MAP = {
    400: 'BAD_REQUEST',
    404: 'NOT_FOUND',
    409: 'DATA_CONFLICT',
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
app.include_router(analysis.router)
app.include_router(evolution.router)
app.include_router(combinations.router)
app.include_router(matchups.router)

# ---- 生产模式：同一个进程同时提供前端（frontend/dist）----
# 开发时前端跑 Vite（5173）→ /api 代理到 8000；发布时先 npm run build，
# 再由这里托管 dist，做到「一个域名、一个端口、无需 CORS」。
DIST = Path(__file__).resolve().parents[2] / 'frontend' / 'dist'

if (DIST / 'index.html').exists():
    if (DIST / 'assets').exists():
        app.mount('/assets', StaticFiles(directory=DIST / 'assets'), name='assets')
    if (DIST / 'portraits').exists():
        app.mount('/portraits', StaticFiles(directory=DIST / 'portraits'), name='portraits')

    @app.get('/{full_path:path}', include_in_schema=False)
    def spa(full_path: str) -> FileResponse:
        """history 路由回退：/sprites/3014、/egg 等直接访问也能拿到 index.html。"""
        if full_path == 'api' or full_path.startswith('api/'):
            raise HTTPException(status_code=404, detail='接口不存在')
        target = (DIST / full_path).resolve()
        if full_path and target.is_file() and DIST.resolve() in target.parents:
            return FileResponse(target)
        return FileResponse(DIST / 'index.html')
