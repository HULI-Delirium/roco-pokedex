"""用 Edge 验证实际页面。隔离截图的 API 仅在测试浏览器内转到测试库事务。"""

from __future__ import annotations

import os
import sys
from pathlib import Path
from urllib.parse import urlsplit

from analysis_test_db import isolated
from fastapi.testclient import TestClient
from playwright.sync_api import Page, Route, expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
from app.db import get_db
from app.main import app

BASE = os.getenv("ROCO_BASE", "http://127.0.0.1:5173").rstrip("/")
SHOTS = Path(os.getenv("ROCO_SHOTS", str(ROOT / ".venv/analysis")))
WIDTHS = (320, 360, 390, 768, 1280, 1440, 1920)


def visit(page: Page, path: str) -> None:
    page.goto(BASE + path, wait_until="networkidle")


def capture(page: Page, name: str, anchor: str = "main") -> None:
    for width in WIDTHS:
        page.set_viewport_size({"width": width, "height": 950})
        assert page.evaluate("document.body.scrollWidth") <= width, (name, width)
        assert page.locator("main").evaluate("e=>e.scrollWidth-e.clientWidth") <= 2, (
            name,
            width,
        )
    for width in (360, 1440):
        page.set_viewport_size(
            {"width": width, "height": 1150 if width == 1440 else 830}
        )
        page.locator(anchor).first.evaluate(
            "e=>window.scrollBy(0,e.getBoundingClientRect().top-88)"
        )
        page.wait_for_timeout(700)
        page.screenshot(path=SHOTS / f"{name}-{width}.png")
    print("PASS", name, "7 widths")


def check_egg_names(page: Page) -> None:
    el = page.locator
    visit(page, "/egg?w=19.618&h=33")
    expect(el(".candidate").first).to_contain_text("嘟嘟煲")
    expect(el(".assumptions li")).to_have_count(4)
    el(".notebook .tabs button").last.click()
    name = el(".notebook input[type=text]")
    submit = el(".notebook .btn")
    for term in ["阿米亚特", "3014", "amiyate"]:
        name.fill(term)
        with page.expect_request("**/api/egg/solve") as req:
            submit.click()
        assert req.value.post_data_json["sprite_id"] == 3014
        expect(el(".candidate")).to_contain_text("阿米亚特")
        expect(el(".candidate")).to_contain_text("大块头")
        expect(el(".assumptions li")).to_have_count(3)
    name.fill("晶石蜗")
    submit.click()
    expect(el(".egg-error button")).to_have_count(6)
    expect(el(".candidate")).to_have_count(0)
    capture(page, "egg-forms", ".notebook")
    with page.expect_request("**/api/egg/solve") as req:
        el(".egg-error button").filter(has_text="蓝锥矿").click()
    assert req.value.post_data_json["sprite_id"] == 3451
    expect(submit).to_be_enabled()
    name.fill("没有这种精灵")
    submit.click()
    expect(el(".egg-error")).to_contain_text("找不到")
    expect(el(".candidate")).to_have_count(0)
    print("PASS random egg, exact name, slug, ID, form selection and unknown name")


def public(page: Page) -> None:
    el = page.locator
    visit(page, "/")
    for i in range(3):
        el(".card-slot .compare-btn").nth(i).click()
    assert el(".card-slot .compare-btn").nth(3).is_disabled()
    el(".basket").click()
    expect(el(".trace")).to_have_count(3)
    expect(el(".values")).to_contain_text("372")
    capture(page, "compare")
    el(".legend button").first.click()
    expect(el(".trace")).to_have_count(2)
    el(".actions").nth(1).locator("button").first.click()
    expect(el(".specimen").first).to_contain_text("水蓝蓝")
    el(".actions").last.locator("button").last.click()
    expect(el(".specimen")).to_have_count(2)
    el(".sprite-picker input").fill("阿米亚特")
    el(".options button").first.click()
    expect(el(".values")).to_contain_text("360")
    page.reload(wait_until="networkidle")
    expect(el(".values")).to_contain_text("360")
    visit(page, "/sprites/4005")
    expect(el(".profile-radar")).to_contain_text("暂缺")
    visit(page, "/research?tab=rankings")
    expect(el(".summary")).to_contain_text("532")
    el("[aria-label=榜单范围]").select_option("leader")
    expect(el(".summary span").first).to_contain_text("53")
    expect(el(".example, .notes")).to_have_count(0)
    el(".play").click()
    expect(el(".example")).to_contain_text("答辩示例")
    el(".example").click()
    expect(el(".notes .specimen")).to_have_count(2)
    el(".exit").click()
    expect(el(".example, .notes")).to_have_count(0)
    expect(el(".ranking-list strong").first).to_have_text("683")
    assert el(".place").all_text_contents()[:3] == ["1", "1", "2"]
    expect(el(".place svg")).to_have_count(4)
    assert el(".track i").evaluate_all(
        "bars => bars[0].style.transform === bars[1].style.transform && bars[1].style.transform !== bars[2].style.transform"
    )
    capture(page, "ranking")
    el(".pager button").last.click()
    expect(el(".pager span")).to_contain_text("2 /")
    el(".ranking-list a").first.click()
    el(".back").click()
    expect(el(".pager span")).to_contain_text("2 /")
    visit(page, "/sprites/3307")
    expect(el(".evo-card")).to_have_count(13)
    el("[aria-label=进化目标]").select_option("5050")
    el(".forest .btn").click()
    expect(el(".route-note")).to_contain_text("2 步")
    expect(el(".traced")).to_have_count(2)
    capture(page, "tree", ".forest")
    el(".traced").last.click()
    expect(el(".route-note").last).to_contain_text("条件暂未收录")
    el("[aria-label=进化起点]").select_option("5050")
    el("[aria-label=进化目标]").select_option("3307")
    el(".forest .btn").click()
    expect(el(".route-note")).to_contain_text("不可逆向")
    visit(page, "/moves?mode=combo")
    for move in ["偷袭", "力量增效", "有效预防", "先发制人"]:
        el(".combination input[type=search]").fill(move)
        el(".choice").filter(has_text=move).first.locator("button").nth(
            int(move == "先发制人")
        ).click()
    el(".combination input[value=at_least]").check()
    el("[aria-label=至少命中数]").select_option("2")
    el(".combination .btn").click()
    expect(el(".evidence h2")).to_contain_text("73")
    capture(page, "combo", ".combination")
    el(".evidence article a").first.click()
    el(".back").click()
    expect(el(".evidence h2")).to_contain_text("73")
    el(".proof a").first.click()
    expect(el(".move-summary h2")).to_contain_text("偷袭")
    page.go_back()
    expect(el(".evidence h2")).to_contain_text("73")
    visit(page, "/research?tab=matchups")
    expect(el(".matchups")).to_contain_text("待核验")
    expect(el(".matrix")).to_have_count(0)
    expect(el(".snapshot-table td button")).to_have_count(324)
    for kind, count in [("weak", 50), ("resist", 63), ("neutral", 211)]:
        expect(el(f".snapshot-table [data-kind={kind}]")).to_have_count(count)
    assert "×" not in el(".snapshot-table").inner_text()
    expect(el(".result")).to_contain_text("火系克制草系")
    capture(page, "pending")
    el(".swap").click()
    expect(el(".result")).to_contain_text("火系抵抗草系")
    selected = el(".snapshot-table td button[aria-pressed=true]")
    selected.focus()
    page.keyboard.press("ArrowDown")
    page.keyboard.press("Enter")
    expect(el(".dial select").first).to_have_value("6")
    el(".sprite-picker input").fill("3451")
    el(".options button").first.click()
    expect(el(".target")).to_contain_text("蓝锥矿")
    el(".target button").filter(has_text="地").click()
    expect(el(".dial select").last).to_have_value("6")
    visit(page, "/sprites/3451")
    expect(el(".defenders section")).to_have_count(2)
    capture(page, "archive", ".weakness")
    el(".defenders section").last.locator("button").filter(has_text="草").click()
    expect(el(".result")).to_contain_text("草系克制地系")
    expect(el(".target")).to_contain_text("蓝锥矿")
    expect(el(".matchups form")).to_have_count(0)
    capture(page, "dials", ".matchups")
    page.set_viewport_size({"width": 360, "height": 830})
    page.reload(wait_until="networkidle")
    expect(el(".snapshot-table td button")).to_have_count(18)
    expect(el(".result")).to_contain_text("草系克制地系")
    page.set_viewport_size({"width": 1440, "height": 1050})


def rehearsal(page: Page) -> None:
    with isolated() as db:
        app.dependency_overrides[get_db] = lambda: db
        try:
            with TestClient(app) as api:

                def relay(route: Route) -> None:
                    req = route.request
                    url = urlsplit(req.url)
                    resp = api.request(
                        req.method,
                        url.path + "?" + url.query,
                        content=req.post_data_buffer,
                        headers={"content-type": "application/json"},
                    )
                    route.fulfill(
                        status=resp.status_code,
                        body=resp.content,
                        content_type="application/json",
                    )

                page.route(BASE + "/api/**", relay)
                el = page.locator
                visit(page, "/sprites/3451")
                expect(el(".weakness")).to_contain_text("隔离测试")
                expect(el(".weakness")).to_contain_text("双重弱点")
                capture(page, "test-weakness", ".weakness")
                el(".weakness a").filter(has_text="草").click()
                expect(el(".notice")).to_contain_text("×3")
                expect(el(".matrix td button")).to_have_count(324)
                capture(page, "test-matrix", ".matchups")
                page.set_viewport_size({"width": 1600, "height": 1600})
                el(".matchups").evaluate(
                    "e=>window.scrollBy(0,e.getBoundingClientRect().top-88)"
                )
                page.wait_for_timeout(250)
                expect(el(".matrix td button").last).to_be_in_viewport()
                page.screenshot(path=SHOTS / "test-matrix-full.png")
                el(".matchups .btn").click()
                expect(el(".counters h2")).to_contain_text("474")
                el(".counters summary").first.click()
                expect(el(".counters details").first).to_contain_text("威力")
                capture(page, "test-counters", ".matchups")
                el(".counters details").first.locator(".lab-tools a").first.click()
                el(".back").click()
                expect(el(".counters h2")).to_contain_text("474")
                el(".matrix tbody tr").nth(1).locator("button").nth(2).click()
                expect(el(".notice")).to_contain_text("×2")
                el("[aria-label=矩阵范围]").select_option("column")
                expect(el(".matrix td button")).to_have_count(18)
                el("[aria-label=矩阵范围]").select_option("row")
                expect(el(".matrix td button")).to_have_count(18)
                page.unroute(BASE + "/api/**", relay)
        finally:
            app.dependency_overrides.pop(get_db)
    visit(page, "/research?tab=matchups")
    expect(page.locator(".matchups")).to_contain_text("待核验")
    print("PASS isolated rules rolled back, public gate closed")


def main() -> None:
    SHOTS.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="msedge")
        page = browser.new_page(
            viewport={"width": 1440, "height": 1050}, reduced_motion="no-preference"
        )
        errors: list[str] = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("response", lambda r: errors.append(r.url) if r.status >= 400 else None)
        page.set_default_timeout(5500)
        check_egg_names(page)
        public(page)
        rehearsal(page)
        assert not errors, errors
        browser.close()


if __name__ == "__main__":
    main()
