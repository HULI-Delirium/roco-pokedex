# -*- coding: utf-8 -*-
"""ORM 映射：与 db/schema.sql（v1.3）逐列对应，不许多字段少字段。

约定：
- 表名单数；列名与 schema 完全一致；
- 生成列 `sprite.stat_total` 映射为只读列（由 MySQL 计算，应用不写）；
- 导入脚本走原生 SQL，ORM 只用于 P7–P12 的查询接口。
"""
from __future__ import annotations

from datetime import date
from decimal import Decimal

from sqlalchemy import Date, Enum, Numeric, String, ForeignKey
from sqlalchemy.dialects.mysql import BIGINT, INTEGER, SMALLINT, TINYINT
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


UINT = INTEGER(unsigned=True)


class Type(Base):
    __tablename__ = 'type'

    id: Mapped[int] = mapped_column(TINYINT(unsigned=True), primary_key=True)
    name: Mapped[str] = mapped_column(String(16))
    name_en: Mapped[str] = mapped_column(String(16))
    sort_order: Mapped[int] = mapped_column(TINYINT(unsigned=True), unique=True)
    is_filterable: Mapped[int] = mapped_column(TINYINT(display_width=1), default=1)


class Family(Base):
    __tablename__ = 'family'

    id: Mapped[int] = mapped_column(UINT, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(32))


class Sprite(Base):
    __tablename__ = 'sprite'

    id: Mapped[int] = mapped_column(UINT, primary_key=True)
    name: Mapped[str] = mapped_column(String(64))
    base_name: Mapped[str] = mapped_column(String(32))
    form_name: Mapped[str | None] = mapped_column(String(32), nullable=True)
    display_name: Mapped[str] = mapped_column(String(64))
    family_id: Mapped[int] = mapped_column(UINT)
    attr1_id: Mapped[int] = mapped_column(TINYINT(unsigned=True))
    attr2_id: Mapped[int | None] = mapped_column(TINYINT(unsigned=True), nullable=True)
    hp: Mapped[int] = mapped_column(SMALLINT(unsigned=True))
    phy_atk: Mapped[int] = mapped_column(SMALLINT(unsigned=True))
    phy_def: Mapped[int] = mapped_column(SMALLINT(unsigned=True))
    mag_atk: Mapped[int] = mapped_column(SMALLINT(unsigned=True))
    mag_def: Mapped[int] = mapped_column(SMALLINT(unsigned=True))
    spd: Mapped[int] = mapped_column(SMALLINT(unsigned=True))
    stat_total: Mapped[int | None] = mapped_column(
        SMALLINT(unsigned=True), nullable=True,
        comment='STORED 生成列；MySQL 元数据报 nullable=YES，实际值恒非空',
    )
    body_weight_min: Mapped[Decimal] = mapped_column(Numeric(7, 3))
    body_weight_max: Mapped[Decimal] = mapped_column(Numeric(7, 3))
    body_height_min: Mapped[Decimal] = mapped_column(Numeric(6, 1))
    body_height_max: Mapped[Decimal] = mapped_column(Numeric(6, 1))
    handbook_no: Mapped[int | None] = mapped_column(SMALLINT(unsigned=True), nullable=True)
    is_leader_form: Mapped[int] = mapped_column(TINYINT(display_width=1), default=0)
    implemented: Mapped[int] = mapped_column(TINYINT(display_width=1), default=1)
    random_egg_ok: Mapped[int] = mapped_column(TINYINT(display_width=1), default=1)


class Move(Base):
    __tablename__ = 'move'

    id: Mapped[int] = mapped_column(UINT, primary_key=True)
    name: Mapped[str] = mapped_column(String(32))
    type_id: Mapped[int] = mapped_column(TINYINT(unsigned=True))
    category: Mapped[str] = mapped_column(Enum('physical', 'magic', 'status', 'defense', name='move_category'))
    cost: Mapped[int] = mapped_column(SMALLINT(unsigned=True))
    power: Mapped[int | None] = mapped_column(SMALLINT(unsigned=True), nullable=True)
    effect_desc: Mapped[str] = mapped_column(String(255))


class Evolution(Base):
    __tablename__ = 'evolution'

    from_sprite_id: Mapped[int] = mapped_column(UINT, primary_key=True)
    to_sprite_id: Mapped[int] = mapped_column(UINT, primary_key=True)
    evolve_condition: Mapped[str | None] = mapped_column(String(255), nullable=True)


class SpriteMove(Base):
    __tablename__ = 'sprite_move'

    sprite_id: Mapped[int] = mapped_column(UINT, primary_key=True)
    move_id: Mapped[int] = mapped_column(UINT, primary_key=True)
    learn_method: Mapped[str] = mapped_column(Enum('level', 'stone', 'pool', name='learn_method'), primary_key=True)
    learn_level: Mapped[int | None] = mapped_column(SMALLINT(unsigned=True), nullable=True)


class SpriteEggRange(Base):
    __tablename__ = 'sprite_egg_range'

    id: Mapped[int] = mapped_column(BIGINT(unsigned=True), primary_key=True, autoincrement=True)
    sprite_id: Mapped[int] = mapped_column(UINT)
    variant_id: Mapped[int] = mapped_column(UINT, unique=True)
    weight_min: Mapped[Decimal] = mapped_column(Numeric(7, 3))
    weight_max: Mapped[Decimal] = mapped_column(Numeric(7, 3))
    height_min: Mapped[Decimal] = mapped_column(Numeric(6, 1))
    height_max: Mapped[Decimal] = mapped_column(Numeric(6, 1))
    hatch_seconds: Mapped[int | None] = mapped_column(UINT, nullable=True)


class EggCase(Base):
    __tablename__ = 'egg_case'

    id: Mapped[int] = mapped_column(BIGINT(unsigned=True), primary_key=True, autoincrement=True)
    weight_kg: Mapped[Decimal] = mapped_column(Numeric(7, 3))
    size_cm: Mapped[Decimal] = mapped_column(Numeric(6, 1))
    hatched_sprite_id: Mapped[int] = mapped_column(UINT)
    expected_medal: Mapped[str] = mapped_column(Enum('big', 'small', 'none', name='expected_medal'))
    note: Mapped[str | None] = mapped_column(String(64), nullable=True)
    recorded_at: Mapped[date] = mapped_column(Date)

class TypeRuleSet(Base):
    __tablename__ = 'type_rule_set'

    id: Mapped[int] = mapped_column(UINT, primary_key=True, autoincrement=True)
    version_label: Mapped[str] = mapped_column(String(96), unique=True)
    source_ref: Mapped[str] = mapped_column(String(768))
    source_sha256: Mapped[str] = mapped_column(String(64))
    verified_at: Mapped[date | None] = mapped_column(Date, nullable=True)
    status: Mapped[str] = mapped_column(Enum('pending','verified','retired'), default='pending')
    dual_weak_multiplier: Mapped[Decimal] = mapped_column(Numeric(4, 2))
    dual_resist_multiplier: Mapped[Decimal] = mapped_column(Numeric(4, 2))
    mixed_multiplier: Mapped[Decimal] = mapped_column(Numeric(4, 2))


class TypeMatchup(Base):
    __tablename__ = 'type_matchup'

    rule_set_id: Mapped[int] = mapped_column(UINT, ForeignKey('type_rule_set.id'), primary_key=True)
    attack_type_id: Mapped[int] = mapped_column(TINYINT(unsigned=True), ForeignKey('type.id'), primary_key=True)
    defense_type_id: Mapped[int] = mapped_column(TINYINT(unsigned=True), ForeignKey('type.id'), primary_key=True)
    multiplier: Mapped[Decimal] = mapped_column(Numeric(4, 2))
