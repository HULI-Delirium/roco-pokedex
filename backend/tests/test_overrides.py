# -*- coding: utf-8 -*-
"""人工覆盖层（D-022）：新增技能/精灵、改字段、增删学习面、蛋区间、进化条件。

在 roco_test 上跑，最后整体回滚，不留数据。
"""
from __future__ import annotations

import io
import os
import sys
from pathlib import Path

import pymysql
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'tools'))

from app.db import engine
from apply_overrides import apply_all


def _write(dirpath, name, header, rows):
    with io.open(os.path.join(dirpath, name), 'w', encoding='utf-8', newline='') as f:
        f.write(header + '\n')
        for r in rows:
            f.write(','.join(str(x) for x in r) + '\n')


@pytest.fixture()
def conn():
    c = engine.raw_connection()
    c.begin()
    yield c
    c.rollback()
    c.close()


def test_overrides_pipeline(conn, tmp_path):
    _write(tmp_path, 'move_new.csv',
           'id,name,type_id,category,cost,power,effect_desc,source,recorded_at',
           [[900003, '人工技能A', 3, 'physical', 1, 10, '测试用', 'test', '2026-10-30']])
    _write(tmp_path, 'sprite_new.csv',
           'id,name,base_name,form_name,family_id,family_name,attr1_id,attr2_id,hp,phy_atk,phy_def,'
           'mag_atk,mag_def,spd,body_weight_min,body_weight_max,body_height_min,body_height_max,'
           'handbook_no,is_leader_form,implemented,source,recorded_at',
           [[900301, 'test_new', '人工精灵', '', '', '人工测试家族', 2, '', 60, 60, 60, 60, 60, 60,
             3.620, 4.600, 53.0, 75.0, '', 0, 1, 'test', '2026-10-30'],
            [900302, 'test_new2', '人工精灵二', '', '', '人工测试家族', 6, '', 50, 50, 50, 50, 50, 50,
             5.000, 6.000, 40.0, 50.0, '', 0, 1, 'test', '2026-10-30']])
    _write(tmp_path, 'sprite_patch.csv',
           'sprite_id,base_name,display_name,attr1_id,attr2_id,hp,phy_atk,phy_def,mag_atk,mag_def,spd,'
           'body_weight_min,body_weight_max,body_height_min,body_height_max,handbook_no,implemented,'
           'is_leader_form,source,recorded_at',
           [[900301, '', '', '', '', 111, '', '', '', '', '', '', '', '', '', '', '', '', 'test', '2026-10-30']])
    _write(tmp_path, 'sprite_move_patch.csv',
           'op,sprite_id,move_id,learn_method,learn_level,source,recorded_at',
           [['add', 900301, 900003, 'level', 7, 'test', '2026-10-30']])
    _write(tmp_path, 'egg_range_patch.csv',
           'op,sprite_id,variant_id,weight_min,weight_max,height_min,height_max,hatch_seconds,source,recorded_at',
           [['add', 900301, 900301001, 10.0, 20.0, 15, 25, 3600, 'test', '2026-10-30']])
    _write(tmp_path, 'evolution_override.csv',
           'from_sprite_id,to_sprite_id,mode,condition,source,recorded_at',
           [[900301, 900302, 'insert', '等级达到 20 级；大世界下雨时', 'test', '2026-10-30']])

    counts = apply_all(conn, str(tmp_path), verbose=False)
    assert counts == {'sprite_delete': 0, 'move_new': 1, 'sprite_new': 2, 'sprite_patch': 1,
                      'sprite_move_patch': 1, 'egg_range_patch': 1,
                      'evolution_rule': 0, 'evolution_override': 1}

    cur = conn.cursor(pymysql.cursors.DictCursor)
    cur.execute('SELECT hp, stat_total, family_id FROM sprite WHERE id = 900301')
    row = cur.fetchone()
    assert row['hp'] == 111 and row['stat_total'] == 111 + 60 * 5      # 6 项里只改了 hp
    cur.execute('SELECT learn_level FROM sprite_move WHERE sprite_id=900301 AND move_id=900003')
    assert cur.fetchone()['learn_level'] == 7
    cur.execute('SELECT COUNT(*) AS c FROM sprite_egg_range WHERE variant_id = 900301001')
    assert cur.fetchone()['c'] == 1
    cur.execute('SELECT evolve_condition FROM evolution WHERE from_sprite_id=900301 AND to_sprite_id=900302')
    assert cur.fetchone()['evolve_condition'] == '等级达到 20 级；大世界下雨时'
    cur.execute('SELECT name FROM family WHERE id = (SELECT family_id FROM sprite WHERE id=900302)')
    assert cur.fetchone()['name'] == '人工测试家族'


def test_override_requires_provenance(tmp_path, conn):
    _write(tmp_path, 'move_new.csv',
           'id,name,type_id,category,cost,power,effect_desc,source,recorded_at',
           [[900004, '无来源技能', 3, 'physical', 0, 0, '', '', '']])
    with pytest.raises(RuntimeError, match='source'):
        apply_all(conn, str(tmp_path), verbose=False)



def test_evolution_rule_batch(conn, tmp_path):
    """批量文本规则：需激活第 X 条进化分支 → 突破 X 次。"""
    cur = conn.cursor(pymysql.cursors.DictCursor)
    cur.execute("INSERT INTO family (id,name) VALUES (900005,'规则测试家族')")
    for sid in (900401, 900402):
        cur.execute(
            'INSERT INTO sprite (id,name,base_name,form_name,display_name,family_id,attr1_id,attr2_id,'
            'hp,phy_atk,phy_def,mag_atk,mag_def,spd,body_weight_min,body_weight_max,'
            'body_height_min,body_height_max,handbook_no,is_leader_form,implemented) '
            "VALUES (%s,'rule_t','规则测试',NULL,'规则测试',900005,2,NULL,60,60,60,60,60,60,"
            '3.620,4.600,53.0,75.0,NULL,0,1)', (sid,))
    cur.execute("INSERT INTO evolution (from_sprite_id,to_sprite_id,evolve_condition) "
                "VALUES (900401,900402,'等级达到 28 级；需激活第 1 条进化分支')")

    _write(tmp_path, 'evolution_rule.csv', 'pattern,replacement,source,recorded_at',
           [['需激活第 ([0-9]+) 条进化分支', '突破 $1 次', 'test', '2026-10-30']])
    counts = apply_all(conn, str(tmp_path), verbose=False)
    assert counts['evolution_rule'] == 1
    cur.execute('SELECT evolve_condition FROM evolution WHERE from_sprite_id=900401')
    assert cur.fetchone()['evolve_condition'] == '等级达到 28 级；突破 1 次'



def test_sprite_delete_guard(conn, tmp_path):
    """sprite_delete：只允许删 stat_total=0；删除时连带清子表。"""
    cur = conn.cursor(pymysql.cursors.DictCursor)
    cur.execute("INSERT INTO family (id,name) VALUES (900006,'删除测试家族')")
    for sid, stats in ((900501, 0), (900502, 60)):
        cur.execute(
            'INSERT INTO sprite (id,name,base_name,form_name,display_name,family_id,attr1_id,attr2_id,'
            'hp,phy_atk,phy_def,mag_atk,mag_def,spd,body_weight_min,body_weight_max,'
            'body_height_min,body_height_max,handbook_no,is_leader_form,implemented) '
            "VALUES (%s,'del_t','删除测试',NULL,'删除测试',900006,2,NULL,%s,%s,%s,%s,%s,%s,"
            '1.000,2.000,10.0,20.0,NULL,0,1)', (sid, stats, stats, stats, stats, stats, stats))
    cur.execute("INSERT INTO evolution (from_sprite_id,to_sprite_id,evolve_condition) VALUES (900501,900502,'等级达到 10 级')")

    _write(tmp_path, 'sprite_delete.csv', 'sprite_id,force,source,recorded_at',
           [[900501, 0, 'test', '2026-10-30']])
    counts = apply_all(conn, str(tmp_path), verbose=False)
    assert counts['sprite_delete'] == 1
    cur.execute('SELECT COUNT(*) AS c FROM sprite WHERE id = 900501')
    assert cur.fetchone()['c'] == 0
    cur.execute('SELECT COUNT(*) AS c FROM evolution WHERE from_sprite_id = 900501 OR to_sprite_id = 900501')
    assert cur.fetchone()['c'] == 0

    # 有种族值的精灵默认拒绝删除
    _write(tmp_path, 'sprite_delete.csv', 'sprite_id,force,source,recorded_at',
           [[900502, 0, 'test', '2026-10-30']])
    with pytest.raises(RuntimeError, match='拒绝删除'):
        apply_all(conn, str(tmp_path), verbose=False)
