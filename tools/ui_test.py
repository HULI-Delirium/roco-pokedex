# -*- coding: utf-8 -*-
"""P12 前端交互手测（Playwright + 本机 Edge，无需下载浏览器）。

前置：已启动站点。开发模式用 5173（Vite），生产模式用 8000（FastAPI 托管 dist）。
环境变量 ROCO_BASE 可覆盖，默认 http://127.0.0.1:5173。
用法：py -3.12 -X utf8 tools/ui_test.py
输出：docs/screens/06-third-chip.png + 逐条 PASS/FAIL
"""
from __future__ import annotations

import os
import sys

from playwright.sync_api import sync_playwright

BASE = os.environ.get('ROCO_BASE', 'http://127.0.0.1:5173')
SHOT = r'docs\screens\06-third-chip.png'

results: list[tuple[str, bool, str]] = []


def check(name: str, cond: bool, detail: str = '') -> None:
    results.append((name, cond, detail))


def main() -> int:
    with sync_playwright() as p:
        browser = p.chromium.launch(channel='msedge', headless=True)
        page = browser.new_page(viewport={'width': 1440, 'height': 1100})

        # 1. 图鉴默认：605 只，无未实装
        page.goto(BASE + '/', wait_until='networkidle')
        page.wait_for_selector('.card')
        total_text = page.inner_text('p.muted')
        check('默认列表只含已实装', '共 605 只' in total_text, total_text)
        check('无“只看已实装”开关', page.locator('input[type=checkbox]').count() == 0)

        # 2. 连点 火 → 草 → 水：第 3 个应剔除第 1 个，最终生效 草+水
        chips = page.locator('.chip')
        names = [chips.nth(i).inner_text().strip() for i in range(chips.count())]
        idx = {n: i for i, n in enumerate(names)}
        chips.nth(idx['火']).click()
        chips.nth(idx['草']).click()
        chips.nth(idx['水']).click()
        page.wait_for_timeout(600)
        active = [chips.nth(i).inner_text().strip() for i in range(chips.count())
                  if 'active' in (chips.nth(i).get_attribute('class') or '')]
        check('选第 3 个属性自动剔除最早的', set(active) == {'草', '水'}, 'active=' + str(active))
        check('已选提示按点选顺序', '已选：草 + 水' in page.inner_text('p.muted'), page.inner_text('p.muted'))
        check('请求参数同步为 草+水', 'attr1=2' in page.url and 'attr2=4' in page.url, page.url)
        page.screenshot(path=SHOT)

        # 3. 点击第一张卡进详情
        page.locator('.card').first.click()
        page.wait_for_selector('h1')
        check('卡片可进入详情', page.url.startswith(BASE + '/sprites/'), page.url)

        # 4. 蛋反解：19.618 / 33 → 首条阿米亚特，大块头
        page.goto(BASE + '/egg?w=19.618&h=33', wait_until='networkidle')
        page.wait_for_selector('.candidate')
        first = page.locator('.candidate').first.inner_text()
        check('蛋反解首条是阿米亚特', '阿米亚特' in first, first.split('\n')[0])
        check('蛋反解声明三条假设', page.locator('.assumptions li').count() == 3)

        # 5. 技能页：偷袭 → 两张名单
        page.goto(BASE + '/moves?kw=' + '%E5%81%B7%E8%A2%AD', wait_until='networkidle')
        page.wait_for_selector('.split')
        check('偷袭出现本身/技能石两张名单',
              page.locator('.split .panel').count() == 2,
              page.locator('.split').inner_text().split('\n')[0])

        browser.close()

    ok = True
    for name, passed, detail in results:
        print(('PASS' if passed else 'FAIL'), name, ('| ' + detail) if detail and not passed else '')
        ok = ok and passed
    print('\n%d/%d passed' % (sum(1 for _, p, _ in results if p), len(results)))
    return 0 if ok else 1


if __name__ == '__main__':
    raise SystemExit(main())
