# -*- coding: utf-8 -*-
"""通用出入参：统一错误体 + 分页封装。"""
from __future__ import annotations

from typing import Generic, TypeVar

from pydantic import BaseModel, ConfigDict, Field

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


class TypeRef(BaseModel):
    id: int
    name: str


class SpriteItem(BaseModel):
    id: int
    name: str
    display_name: str
    attr1: TypeRef
    attr2: TypeRef | None
    stat_total: int
    implemented: bool
    tier: int
    grp: int


class TierGroup(BaseModel):
    tier: int
    count: int


class SpritePage(BaseModel):
    items: list[SpriteItem]
    total: int
    page: int
    size: int
    groups: list[TierGroup]


class StatBlock(BaseModel):
    hp: int
    phy_atk: int
    phy_def: int
    mag_atk: int
    mag_def: int
    spd: int
    total: int


class FamilyRef(BaseModel):
    id: int
    name: str


class EvolutionEdge(BaseModel):
    id: int
    display_name: str
    condition: str | None = None


class EvolutionOut(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    from_: list[EvolutionEdge] = Field(default_factory=list, alias='from')
    to: list[EvolutionEdge] = Field(default_factory=list)


class MoveItem(BaseModel):
    id: int
    name: str
    type: TypeRef
    category: str
    cost: int
    power: int | None = None
    effect_desc: str


class LevelMove(MoveItem):
    level: int | None = None


class MoveGroups(BaseModel):
    level: list[LevelMove] = Field(default_factory=list)
    stone: list[MoveItem] = Field(default_factory=list)
    pool: list[MoveItem] = Field(default_factory=list)


class MedalBlock(BaseModel):
    big_min: float | None = None
    small_max: float | None = None
    basis: str = 'adult'


class SpriteDetail(BaseModel):
    id: int
    name: str
    display_name: str
    base_name: str
    form_name: str | None
    types: list[TypeRef]
    stats: StatBlock
    family: FamilyRef
    evolution: EvolutionOut
    moves: MoveGroups
    medal: MedalBlock
    handbook_no: int | None = None
    is_leader_form: bool = False
    implemented: bool = True


class LearnerItem(BaseModel):
    sprite_id: int
    display_name: str
    family: str
    handbook_no: int | None = None
    level: int | None = None


class LearnersOut(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    move: MoveItem
    self_: list[LearnerItem] = Field(default_factory=list, alias='self')
    stone: list[LearnerItem] = Field(default_factory=list)


class MovePage(BaseModel):
    items: list[MoveItem]
    total: int
    page: int
    size: int


class EggInput(BaseModel):
    weight_kg: float
    size_cm: float


class PredictedBody(BaseModel):
    weight_kg: float
    height_cm: float


class EggCandidate(BaseModel):
    sprite_id: int
    display_name: str
    t: float
    t_pct: float
    egg_range_kg: list[float]
    egg_range_cm: list[float]
    predicted_body: PredictedBody
    residual_cm: float
    tolerance_cm: float
    size_ok: bool
    medal: str | None = None
    prob_model: float


class EggSolveOut(BaseModel):
    input: EggInput
    assumptions: list[str]
    candidates: list[EggCandidate]


class EggCandidateHit(BaseModel):
    """随机蛋候选：只给区间命中与中点距离，不给概率（D-026）。"""
    sprite_id: int
    display_name: str
    types: list[TypeRef]
    egg_range_kg: list[float]
    egg_range_cm: list[float]
    body_range_kg: list[float]
    body_range_cm: list[float]
    egg_area: float = 0.0
    mid_dist: float
    quality: str = 'ok'
    is_best: bool = False


class EggCandidatesOut(BaseModel):
    input: EggInput
    assumptions: list[str]
    total: int
    candidates: list[EggCandidateHit]
