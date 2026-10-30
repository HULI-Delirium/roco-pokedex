# -*- coding: utf-8 -*-
"""通用出入参：统一错误体 + 分页封装。"""
from __future__ import annotations

from typing import Generic, TypeVar

from pydantic import BaseModel, Field

T = TypeVar('T')


class ErrorBody(BaseModel):
    code: str = Field(description='机器可读错误码，如 NOT_FOUND / BAD_REQUEST / NOT_IMPLEMENTED')
    message: str = Field(description='给人看的一句话')
    detail: object | None = Field(default=None, description='可选的上下文（不返回堆栈）')


class Page(BaseModel, Generic[T]):
    items: list[T]
    total: int
    page: int
    size: int


class Health(BaseModel):
    status: str
    db: str
    version: str


class TypeOut(BaseModel):
    id: int
    name: str
    name_en: str
    sort_order: int
