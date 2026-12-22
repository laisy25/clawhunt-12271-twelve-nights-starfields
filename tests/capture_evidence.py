#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""重建 evidence/ 中的截图、导出样例与指纹。

用法（包根，需 Playwright + Chromium）：
    python tests/capture_evidence.py

产物：
    evidence/desktop-{light,phase,cmd,seeing,log}.png、desktop-log-n8.png
    evidence/mobile-light-full.png、mobile-log-full.png
    evidence/export-{light-n1,phase-n3,cmd-n8,seeing-n9,log-n8}.svg
    evidence/export-sample.csv、export-log-render.png
    evidence/identify.txt

不重建：evidence/tests.txt（pytest 实跑输出）、evidence/oracle.txt（dump_oracle.py）、
evidence/cross-check.txt（cross_check.py）、evidence/MANIFEST.sha256（manifest.py）、
evidence/summary.md / fresh-clone.txt（人工汇总与复核记录）。
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
REF = (ROOT / "reference" / "index.html").as_uri()
EV = ROOT / "evidence"
sys.path.insert(0, str(ROOT))
import identify as ID  # noqa: E402

DESKTOP_SHOTS = [
    ("desktop-light.png", "light", 1, ""),
    ("desktop-phase.png", "phase", 1, ""),
    ("desktop-cmd.png", "cmd", 1, ""),
    ("desktop-seeing.png", "seeing", 1, ""),
    ("desktop-log.png", "log", 1, ""),
    ("desktop-log-n8.png", "log", 8, ""),
]
EXPORTS = [
    ("export-light-n1.svg", "light", 1, ""),
    ("export-phase-n3.svg", "phase", 3, "s2"),
    ("export-cmd-n8.svg", "cmd", 8, ""),
    ("export-seeing-n9.svg", "seeing", 9, "s3"),
    ("export-log-n8.svg", "log", 8, "s3"),
]


def open_app(browser, **opts):
    ctx = browser.new_context(offline=True, accept_downloads=True, **opts)
    page = ctx.new_page()
    page.goto(REF)
    page.wait_for_selector('body[data-ready="true"]', state="attached", timeout=10000)
    page.wait_for_timeout(350)
    return ctx, page


def goto_state(page, view, night, star=""):
    page.locator(f'[data-testid="view-tab"][data-view="{view}"]').click()
    page.wait_for_selector('body[data-animating="false"]', state="attached", timeout=8000)
    page.locator(f'[data-testid="night-btn"][data-night="{night}"]').click()
    page.wait_for_selector('body[data-animating="false"]', state="attached", timeout=8000)
    page.keyboard.press("Escape")
    page.wait_for_selector('body[data-animating="false"]', state="attached", timeout=8000)
    if star:
        page.locator(f'[data-testid="legend-item"][data-star="{star}"]').click()
        page.wait_for_selector('body[data-animating="false"]', state="attached", timeout=8000)
    page.wait_for_timeout(260)


def main() -> int:
    EV.mkdir(exist_ok=True)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True)

        # 1) 桌面六张：五视图默认夜 + 第 8 夜（满月）观测历
        ctx, page = open_app(browser, viewport={"width": 1440, "height": 960})
        for name, view, night, star in DESKTOP_SHOTS:
            goto_state(page, view, night, star)
            page.screenshot(path=str(EV / name), full_page=False)
            print(f"[ok] evidence/{name}")
        ctx.close()

        # 2) 手机两张全页（390×844，DPR 2）
        for name, view, night, star in [("mobile-light-full.png", "light", 1, ""), ("mobile-log-full.png", "log", 8, "s3")]:
            ctx, page = open_app(browser, viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True, device_scale_factor=2)
            goto_state(page, view, night, star)
            page.screenshot(path=str(EV / name), full_page=True)
            print(f"[ok] evidence/{name}")
            ctx.close()

        # 3) 导出：五份 SVG + CSV
        ctx, page = open_app(browser, viewport={"width": 1440, "height": 960})
        for name, view, night, star in EXPORTS:
            goto_state(page, view, night, star)
            with page.expect_download() as dl:
                page.locator('[data-testid="export-svg"]').click()
            got = dl.value.suggested_filename
            assert got == f"yunling-2026-{view}-n{night}.svg", got
            dl.value.save_as(str(EV / name))
            print(f"[ok] evidence/{name}（{got}）")
        goto_state(page, "light", 1, "")
        with page.expect_download() as dl:
            page.locator('[data-testid="export-csv"]').click()
        assert dl.value.suggested_filename == "yunling-2026-observations.csv"
        dl.value.save_as(str(EV / "export-sample.csv"))
        print("[ok] evidence/export-sample.csv")
        ctx.close()

        # 4) 独立打开导出的日志 SVG 并截图（1200×840）
        ctx = browser.new_context(viewport={"width": 1200, "height": 840}, offline=True)
        page = ctx.new_page()
        page.goto((EV / "export-log-n8.svg").as_uri())
        page.wait_for_timeout(450)
        page.screenshot(path=str(EV / "export-log-render.png"), full_page=False)
        print("[ok] evidence/export-log-render.png")
        ctx.close()
        browser.close()

    # 5) 指纹
    ident = ID.identify(ROOT)
    (EV / "identify.txt").write_bytes((json.dumps(ident, indent=2, ensure_ascii=False) + "\n").encode("utf-8"))
    print("[ok] evidence/identify.txt")
    return 0


if __name__ == "__main__":
    sys.exit(main())
