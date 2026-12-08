# -*- coding: utf-8 -*-
"""头像素材自检：清单与文件是否对得上、规格是否超标。

用法：
    py -3.12 -X utf8 tools/check_portraits.py
    py -3.12 -X utf8 tools/check_portraits.py --max-kb 80

检查项：
  1. manifest.json 是否存在、count 与 slugs 数量是否一致
  2. 每个 slug 是否有对应 <slug>.webp
  3. 图片能否解码、最长边是否 <= 256、是否 RGBA、单张是否超过 --max-kb
  4. 目录里是否有清单外的 .webp（多余文件）
任何一项失败，退出码 1；全部通过退出码 0。
"""
from __future__ import annotations

import argparse
import io
import json
import os
import sys

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIR = os.path.join(ROOT, 'frontend', 'public', 'portraits')
MANIFEST = os.path.join(DIR, 'manifest.json')
MAX_SIDE = 256


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('--max-kb', type=float, default=80.0, help='单张体积上限 KB（默认 80）')
    args = ap.parse_args()

    problems: list[str] = []
    if not os.path.isfile(MANIFEST):
        print('[FAIL] 找不到 %s' % MANIFEST, file=sys.stderr)
        return 1
    with io.open(MANIFEST, encoding='utf-8') as fh:
        data = json.load(fh)

    slugs = data.get('slugs') or []
    if data.get('count') != len(slugs):
        problems.append('manifest.count=%r 与 slugs 数量 %d 不一致' % (data.get('count'), len(slugs)))
    if len(set(slugs)) != len(slugs):
        problems.append('manifest.slugs 有重复项')

    total = 0
    missing: list[str] = []
    big: list[str] = []
    bad_mode: list[str] = []
    too_side: list[str] = []

    for slug in slugs:
        path = os.path.join(DIR, slug + '.webp')
        if not os.path.isfile(path):
            missing.append(slug)
            continue
        size = os.path.getsize(path)
        total += size
        if size > args.max_kb * 1024:
            big.append('%s(%.0fKB)' % (slug, size / 1024))
        try:
            with Image.open(path) as im:
                w, h = im.size
                if max(w, h) > MAX_SIDE:
                    too_side.append('%s(%dx%d)' % (slug, w, h))
                if im.mode != 'RGBA':
                    bad_mode.append('%s(%s)' % (slug, im.mode))
        except Exception as exc:  # noqa: BLE001 - 素材坏图要逐张报出来
            problems.append('%s 无法解码：%s' % (slug, exc))

    known = {s + '.webp' for s in slugs}
    extra = sorted(
        name for name in os.listdir(DIR)
        if name.lower().endswith('.webp') and name not in known
    )

    def report(title: str, items: list[str], limit: int = 15) -> None:
        if not items:
            return
        print('[WARN] %s：%d 个' % (title, len(items)))
        for item in items[:limit]:
            print('       - %s' % item)
        if len(items) > limit:
            print('       ... 其余 %d 个省略' % (len(items) - limit))

    report('清单里有、文件缺失', missing)
    report('单张超过 %.0f KB' % args.max_kb, big)
    report('最长边超过 %d px' % MAX_SIDE, too_side)
    report('不是 RGBA（可能带白底）', bad_mode)
    report('目录里存在清单外的 webp', extra)

    for item in problems:
        print('[FAIL] %s' % item)

    print('头像：%d 张，合计 %.2f MB，目录 %s' % (len(slugs) - len(missing), total / 1024 / 1024, DIR))
    failed = bool(problems or missing or big or too_side or bad_mode or extra)
    if failed:
        print('结果：未通过（见上面的 WARN/FAIL）', file=sys.stderr)
        return 1
    print('结果：通过')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
