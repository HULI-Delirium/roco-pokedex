# -*- coding: utf-8 -*-
"""蛋区间勘察：归属规则覆盖率 + 三枚实蛋反解复算。

用法：py -3.12 -X utf8 tools/probe_egg_range.py
输出即 docs/02-data-dictionary.md Q-F、docs/01-data-inventory.md §6 的数字来源。

归属规则（两套写法都测）：
  P1: variant.id // 1000  == sprite.id      （7 位：3001001）
  P2: variant.id // 10000 == sprite.id      （8 位：30010001）
  R : weight_min ≈ 0.35 × body_weight_min 且 weight_max ≈ 0.40 × body_weight_max（±1%）
"""
from __future__ import annotations

import glob
import io
import json
import os
from collections import Counter

ROOT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data', 'upstream', 'public', 'data')


def jload(rel: str):
    with io.open(os.path.join(ROOT, rel), encoding='utf-8') as f:
        return json.load(f)


def load_pets() -> dict[int, dict]:
    out = {}
    for f in glob.glob(os.path.join(ROOT, 'pets', '*.json')):
        with io.open(f, encoding='utf-8') as fh:
            d = json.load(fh)
        out[int(d['id'])] = d
    return out


def hr(t: str) -> None:
    print('\n' + '=' * 10 + ' ' + t + ' ' + '=' * 10)


def main() -> int:
    pets = load_pets()
    pb = {int(r['id']): r for r in jload('BinData/PETBASE_CONF.json')['RocoDataRows'].values()}

    hr('1. 规模')
    with_var = {pid: p for pid, p in pets.items() if (p.get('breeding') or {}).get('variants')}
    total_var = sum(len((p.get('breeding') or {}).get('variants') or []) for p in pets.values())
    print('有 variants 的精灵=%d/%d ; 区间总数=%d' % (len(with_var), len(pets), total_var))

    hr('2. 归属规则：前缀 / 比值 / 交集')
    stat = Counter()
    sprite_p1 = sprite_p2 = sprite_p = sprite_p_r = 0
    conflicts = []
    for pid, p in with_var.items():
        bw_min = int(pb[pid]['weight_low'])
        bw_max = int(pb[pid]['weight_high'])
        loc_p1 = loc_p2 = loc_pr = False
        for v in (p.get('breeding') or {}).get('variants') or []:
            vid = int(v['id'])
            p1 = (vid // 1000 == pid)
            p2 = (vid // 10000 == pid)
            ratio_min = v['weight_low'] / bw_min
            ratio_max = v['weight_high'] / bw_max
            r = abs(ratio_min / 0.35 - 1) <= 0.01 and abs(ratio_max / 0.40 - 1) <= 0.01
            stat['total'] += 1
            stat['p1'] += p1
            stat['p2'] += p2
            stat['p'] += (p1 or p2)
            stat['r'] += r
            stat['p_and_r'] += ((p1 or p2) and r)
            loc_p1 |= p1
            loc_p2 |= p2
            loc_pr |= ((p1 or p2) and r)
            if ((p1 or p2) != r) and len(conflicts) < 12:
                conflicts.append((pid, vid, v.get('name'), v['weight_low'], v['weight_high'],
                                  round(ratio_min / 0.35, 3), round(ratio_max / 0.40, 3), p1 or p2, r))
        sprite_p1 += loc_p1
        sprite_p2 += loc_p2
        sprite_p += (loc_p1 or loc_p2)
        sprite_p_r += loc_pr
    print('variant 级: total=%d P1=%d P2=%d P(并)=%d R=%d P且R=%d' % (
        stat['total'], stat['p1'], stat['p2'], stat['p'], stat['r'], stat['p_and_r']))
    print('sprite 级 : 有variants=%d P1=%d P2=%d P(并)=%d P且R=%d (%.1f%%)' % (
        len(with_var), sprite_p1, sprite_p2, sprite_p, sprite_p_r,
        100.0 * sprite_p_r / max(1, len(with_var))))
    print('冲突样例（前缀与比值不一致）:')
    for c in conflicts:
        print('  sprite=%s variant=%s name=%r w=%s..%s ratio/目标=(min %.3f, max %.3f) P=%s R=%s' % c)

    hr('3. 前缀命中的区间：比值分布（应贴近 1.000）')
    rmins, rmaxs = [], []
    for pid, p in with_var.items():
        bw_min = int(pb[pid]['weight_low'])
        bw_max = int(pb[pid]['weight_high'])
        for v in (p.get('breeding') or {}).get('variants') or []:
            vid = int(v['id'])
            if vid // 1000 == pid or vid // 10000 == pid:
                rmins.append(v['weight_low'] / bw_min / 0.35)
                rmaxs.append(v['weight_high'] / bw_max / 0.40)
    print('n=%d ; min 比值/0.35: min=%.3f max=%.3f ; max 比值/0.40: min=%.3f max=%.3f' % (
        len(rmins), min(rmins), max(rmins), min(rmaxs), max(rmaxs)))
    print('偏离 1.000 超过 1%% 的条数: min=%d / max=%d' % (
        sum(1 for x in rmins if abs(x - 1) > 0.01),
        sum(1 for x in rmaxs if abs(x - 1) > 0.01)))

    hr('4. 阿米亚特 3014 与三枚实蛋复算')
    p = pets[3014]
    b = pb[3014]
    vs = [v for v in ((p.get('breeding') or {}).get('variants') or [])
          if int(v['id']) // 1000 == 3014 or int(v['id']) // 10000 == 3014]
    print('PETBASE 3014 %s: body %s..%s g / %s..%s cm' % (
        b.get('name'), b['weight_low'], b['weight_high'], b['height_low'], b['height_high']))
    print('归属区间:', [(v['id'], v['weight_low'], v['weight_high'], v['height_low'], v['height_high']) for v in vs])
    v = vs[0]
    wmin, wmax = v['weight_low'] / 1000, v['weight_high'] / 1000
    hmin, hmax = v['height_low'], v['height_high']
    bwmin, bwmax = b['weight_low'] / 1000, b['weight_high'] / 1000
    bhmin, bhmax = b['height_low'], b['height_high']
    for w, h, exp_w, exp_h in ((19.577, 33, 49.02, 79), (19.618, 33, 49.09, 79), (19.678, 33, 49.20, 79)):
        t = (w - wmin) / (wmax - wmin)
        h_pred = hmin + t * (hmax - hmin)
        body_w = bwmin + t * (bwmax - bwmin)
        body_h = bhmin + t * (bhmax - bhmin)
        print('  蛋 %.3f kg / %s cm -> t=%.4f%% h_pred=%.2f 成体重=%.3f (实测 %.2f, 差 %+.3f) 成体高=%.2f (实测 %s) 奖牌=%s' % (
            w, h, t * 100, h_pred, body_w, exp_w, body_w - exp_w, body_h, exp_h,
            'big' if t >= 0.98 else ('small' if t <= 0.02 else 'none')))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
