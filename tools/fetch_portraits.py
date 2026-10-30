# -*- coding: utf-8 -*-
"""把上游 `public/assets/webp/friends/JL_<slug>.webp` 处理成前端头像（256px webp）。

用法：py -3.12 -X utf8 tools/fetch_portraits.py
前置：data/upstream 已 sparse-checkout 到 `public/assets/webp/friends`
      （git -C data/upstream sparse-checkout add public/assets/webp/friends）

输出：
  frontend/public/portraits/<slug>.webp     —— 前端按 sprite.name 直接拼 URL
  frontend/public/portraits/manifest.json   —— 可用 slug 清单（前端做 404 兜底）

命名：源文件 `JL_amiyate.webp` → 输出 `amiyate.webp`，与 `pets.name`（英文 slug）一致。
说明：素材版权归腾讯，仅用于课设，不公开部署（见 README）。
"""
from __future__ import annotations

import glob
import io
import json
import os
import sys

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'data', 'upstream', 'public', 'assets', 'webp', 'friends')
DST = os.path.join(ROOT, 'frontend', 'public', 'portraits')
DATA = os.path.join(ROOT, 'data', 'upstream', 'public', 'data')
MAX_SIDE = 256
QUALITY = 80


def main() -> int:
    if not os.path.isdir(SRC):
        print('源目录不存在：%s\n先执行：git -C data/upstream sparse-checkout add public/assets/webp/friends' % SRC,
              file=sys.stderr)
        return 2
    os.makedirs(DST, exist_ok=True)

    files = sorted(glob.glob(os.path.join(SRC, '*.webp')))
    total = 0
    done = 0
    for f in files:
        slug = os.path.basename(f)[3:-5]          # 去掉 "JL_" 与 ".webp"
        out = os.path.join(DST, slug + '.webp')
        if os.path.exists(out) and os.path.getmtime(out) >= os.path.getmtime(f):
            total += os.path.getsize(out)
            continue
        with Image.open(f) as im:
            im = im.convert('RGBA')
            im.thumbnail((MAX_SIDE, MAX_SIDE), Image.BILINEAR)
            im.save(out, 'WEBP', quality=QUALITY, method=4)
        total += os.path.getsize(out)
        done += 1
        if done % 100 == 0:
            print('  ... %d/%d' % (done, len(files)))

    slugs = sorted(os.path.basename(f)[3:-5] for f in files)
    with io.open(os.path.join(DST, 'manifest.json'), 'w', encoding='utf-8') as f:
        json.dump({'count': len(slugs), 'slugs': slugs}, f, ensure_ascii=False)
    print('头像：%d 张，合计 %.1f MB，输出到 %s' % (len(files), total / 1024 / 1024, DST))

    # 覆盖率（按英文 slug 去重）
    pets = {}
    for p in glob.glob(os.path.join(DATA, 'pets', '*.json')):
        with io.open(p, encoding='utf-8') as fh:
            d = json.load(fh)
        pets[d['name']] = d
    have = set(slugs)
    impl = [s for s, d in pets.items() if d.get('implemented')]
    miss = sorted(s for s in impl if s not in have)
    print('已实装 slug=%d ; 有头像=%d ; 缺=%d' % (len(impl), len(impl) - len(miss), len(miss)))
    if miss:
        print('缺图样例：', miss[:8])
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
