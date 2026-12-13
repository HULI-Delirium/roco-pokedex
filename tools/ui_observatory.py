"""首期观星台、演示和风铃回归。访问真实本地站点，不改浏览器个人资料。"""

from __future__ import annotations

import os
from pathlib import Path

from playwright.sync_api import Page, expect, sync_playwright

BASE = os.getenv("ROCO_BASE", "http://127.0.0.1:5173").rstrip("/")
SHOTS = os.getenv("ROCO_SHOTS")
WIDTHS = (320, 360, 375, 390, 561, 740, 741, 768, 850, 960, 961, 1024, 1280, 1440, 1920)


def capture(page: Page, name: str) -> None:
    if SHOTS:
        Path(SHOTS).mkdir(parents=True, exist_ok=True)
        page.screenshot(path=Path(SHOTS) / (name + ".png"))


def check_layout(page: Page) -> None:
    for width in WIDTHS:
        page.set_viewport_size({"width": width, "height": 900})
        issues = page.evaluate("""() => {
          const controls = document.querySelectorAll(
            '.brand, .nav a, .demo-controls, .chime, .play, .exit, .subjects a, .specimen'
          )
          return [...controls].filter(el => {
            const rect = el.getBoundingClientRect()
            if (!rect.width) return false
            return rect.left < -1 || rect.right > innerWidth + 1 ||
              el.scrollWidth > el.clientWidth + 1 ||
              (el.matches('.brand, .play, .exit') && rect.height > 46)
          }).map(el => el.outerHTML.slice(0, 60))
        }""")
        assert not issues, (width, issues)
        if page.locator(".card-grid").count() and (width <= 390 or width >= 1280):
            cols = page.locator(".card-grid").first.evaluate(
                "el=>getComputedStyle(el).gridTemplateColumns.split(' ').length"
            )
            assert cols == (2 if width <= 390 else 6), (width, cols)
    print("PASS layout", page.url, len(WIDTHS))


def check_demo(page: Page) -> None:
    bell = page.locator(".chime")
    wind = page.locator(".world.wind")
    page.goto(BASE, wait_until="networkidle")
    expect(page.locator(".card")).to_have_count(24)
    assert not page.evaluate("""performance.getEntriesByType('resource').some(
      r=> /observatory.*webp|Research.*(mjs|vue)/.test(r.name))""")
    expect(bell).to_be_enabled()
    expect(wind).to_have_count(0)
    expect(page.locator(".horizon .tower")).to_be_visible()
    assert (
        page.locator(".horizon").evaluate("e=>e.getAnimations({subtree:true}).length")
        == 0
    )
    page.locator(".play").click()
    expect(page.locator(".post")).to_be_visible()
    assert (
        page.locator(".horizon").evaluate("e=>e.getAnimations({subtree:true}).length")
        > 0
    )
    intro = page.locator(".prologue")
    expect(intro).to_be_visible()
    first = intro.element_handle()
    assert intro.evaluate("el=>getComputedStyle(el).pointerEvents") == "none"
    page.locator(".play").click()
    assert first and not first.evaluate("el=>el.isConnected")
    expect(intro).to_be_visible()
    expect(intro).to_have_count(0, timeout=3500)
    expect(wind).to_have_count(1)
    page.keyboard.press("Escape")
    expect(wind).to_have_count(0)
    bell.click()
    expect(wind).to_have_count(1)
    page.emulate_media(reduced_motion="no-preference")
    page.locator(".play").click()
    page.reload(wait_until="networkidle")
    expect(page.locator(".world.demo")).to_have_count(1)
    expect(intro).to_have_count(0)
    check_layout(page)
    page.locator(".exit").click()
    expect(wind).to_have_count(1)
    page.set_viewport_size({"width": 360, "height": 820})
    page.locator(".demo-menu").tap()
    page.locator(".play").tap()
    expect(intro).to_be_visible()
    page.locator(".demo-menu").tap()
    page.locator(".exit").tap()
    expect(intro).to_have_count(0)
    expect(wind).to_have_count(1)
    print(
        "PASS lazy assets, reduced motion, replay, Esc, session, mobile tap, preference"
    )


def check_topics(page: Page) -> None:
    page.locator(".nav a[href='/research']").click()
    expect(page.locator(".specimen")).to_have_count(3)
    expect(page.locator(".instrument")).to_be_visible()
    expect(page.locator(".gateway")).to_have_count(0)
    capture(page, "observatory-mobile")
    check_layout(page)
    page.set_viewport_size({"width": 1440, "height": 900})
    capture(page, "observatory")
    for tab in ("rankings", "matchups"):
        page.locator('.subjects a[href$="' + tab + '"]').click()
        expect(page.locator(".subjects .selected")).to_have_attribute(
            "href", f"/research?tab={tab}"
        )
        expect(
            page.locator(".rankings" if tab == "rankings" else ".snapshot-table")
        ).to_be_visible()
        expect(page.locator(".notes, .example")).to_have_count(0)
    page.locator(".play").click()
    expect(page.locator(".notes")).to_contain_text("答辩示例")
    for tab, count, label in [
        ("rankings", 2, "加油蟹"),
        ("matchups", 3, "矿晶虫"),
        ("compare", 3, "喵喵"),
    ]:
        page.locator('.subjects a[href$="' + tab + '"]').click()
        expect(page.locator(".specimen")).to_have_count(count)
        expect(page.locator(".specimen").first).to_contain_text(label)
        expect(page.locator(".subjects .selected")).to_have_count(1)
    page.locator(".exit").click()
    page.locator(".specimen").first.click()
    expect(page.locator(".identity h1")).to_contain_text("喵喵")
    page.go_back()
    expect(page.locator(".instrument")).to_be_visible()
    page.locator(".chime").click()
    expect(page.locator(".instrument")).to_be_hidden()
    page.wait_for_function("document.getAnimations().length === 0")
    expect(page.locator(".horizon .crescent")).to_be_visible()
    page.reload(wait_until="networkidle")
    expect(page.locator(".instrument")).to_be_hidden()
    print("PASS three topics, archive, browser back, wind off")


def check_gate(page: Page) -> None:
    # 上一项测试已关闭风铃，跳转时仍需保留这个偏好。
    gate = page.locator(".gateway")
    page.locator(".brand").click()
    expect(page.locator(".card")).to_have_count(24)
    expect(gate).to_have_count(0)
    page.locator(".chime").click()
    page.locator(".card").first.click(position={"x": 45, "y": 62})
    expect(gate).to_be_visible()
    assert gate.evaluate("el=>getComputedStyle(el).animationDuration") == "0.52s"
    origin = page.evaluate("""() => [document.documentElement.style.getPropertyValue('--gate-x'),
        document.documentElement.style.getPropertyValue('--gate-y')]""")
    expect(page.locator(".identity h1")).to_contain_text("喵喵")
    expect(gate).to_have_count(0)
    page.go_back()
    expect(page.locator(".gateway.returning")).to_be_visible()
    assert (
        page.evaluate("""() => [document.documentElement.style.getPropertyValue('--gate-x'),
        document.documentElement.style.getPropertyValue('--gate-y')]""")
        == origin
    )
    expect(page.locator(".card.rediscovered")).to_have_count(1)
    page.locator(".play").click()
    page.locator(".nav a[href='/research']").click()
    expect(gate).to_be_visible()
    expect(page.locator(".prologue")).to_have_count(0)
    assert gate.evaluate("el=>getComputedStyle(el).animationDuration") == "1s"
    if page.evaluate("!!document.startViewTransition"):
        page.wait_for_function(
            "document.getAnimations().some(a=>a.animationName==='iris')"
        )
    page.wait_for_timeout(225)
    capture(page, "star-gate")
    page.locator(".nav a[href='/egg']").click()
    expect(page.locator(".notebook")).to_be_visible()
    page.locator(".chime").click()
    expect(gate).to_have_count(0)
    expect(page.locator(".world.demo")).to_have_count(0)
    page.locator(".chime").click()
    page.locator(".notebook .tabs button").last.click()
    expect(gate).to_have_count(0)
    assert page.evaluate("document.getAnimations().some(a=>a.animationName==='gilt')")
    page.evaluate("document.startViewTransition = undefined")
    page.locator(".nav a[href='/moves']").click()
    expect(gate).to_be_visible()
    expect(gate).to_have_count(0)
    expect(page.locator(".move-index")).to_be_visible()
    print("PASS wind off, daily gate, reverse, demo, rapid navigation, tab, fallback")


def main() -> None:
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="msedge")
        page = browser.new_page(reduced_motion="reduce", has_touch=True)
        failures: list[str] = []
        page.on("pageerror", lambda error: failures.append(str(error)))
        page.on(
            "response",
            lambda res: failures.append(res.url) if res.status >= 400 else None,
        )
        page.set_default_timeout(5000)
        check_demo(page)
        check_topics(page)
        check_gate(page)
        assert not failures, failures
        browser.close()
        print("PASS no HTTP or page errors")


if __name__ == "__main__":
    main()
