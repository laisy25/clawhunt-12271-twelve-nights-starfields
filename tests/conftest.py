# -*- coding: utf-8 -*-
"""Playwright 夹具与页面读取助手。

约定：
  - 页面通过 file:// 打开 reference/index.html；浏览器上下文 offline=True，禁止网络。
  - 每个测试结束断言未出现 console.error / pageerror（导出、复制失败等预期路径也不产生错误）。
  - 动画与播放相关测试使用 Playwright Clock（install → pause_at → run_for），不依赖真实等待。
"""
from __future__ import annotations

from pathlib import Path

import pytest
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
APP_URL = (ROOT / "reference" / "index.html").as_uri()


class App:
    def __init__(self, page, errors, requests, clock=False):
        self.page = page
        self.errors = errors
        self.requests = requests
        self.clock = clock

    # ---------- 导航 ----------
    def goto(self, hash_=""):
        self.page.goto(APP_URL + hash_)
        self.page.wait_for_selector('body[data-ready="true"]', state="attached", timeout=10000)
        return self

    def run(self, ms):
        """仅 clock 模式：推进虚拟时间。"""
        assert self.clock, "run() 只用于 clock 夹具"
        self.page.clock.run_for(ms)
        return self

    def wait_idle(self, timeout=8000):
        self.page.wait_for_selector('body[data-animating="false"]', state="attached", timeout=timeout)
        return self

    def click_view(self, view, wait=True):
        self.page.locator(f'[data-testid="view-tab"][data-view="{view}"]').click()
        if wait:
            self.wait_idle()
        return self

    def click_night(self, night, wait=True):
        self.page.locator(f'[data-testid="night-btn"][data-night="{night}"]').click()
        if wait:
            self.wait_idle()
        return self

    def click_legend(self, star, wait=True):
        self.page.locator(f'[data-testid="legend-item"][data-star="{star}"]').click()
        if wait:
            self.wait_idle()
        return self

    def click_mark(self, key, wait=True):
        self.page.locator(f'[data-testid="mark"][data-key="{key}"]').click()
        if wait:
            self.wait_idle()
        return self

    # ---------- 读取 ----------
    def state(self):
        return self.page.evaluate(
            """() => {
              const b = document.body;
              const q = (s) => document.querySelector(s);
              const texts = (s) => { const e = q(s); return e ? e.textContent : null; };
              return {
                ready: b.dataset.ready, view: b.dataset.view, night: Number(b.dataset.night), star: b.dataset.star,
                animating: b.dataset.animating, playing: b.dataset.playing,
                hash: location.hash, href: location.href,
                title: texts('[data-testid="chart-title"]'),
                subtitle: texts('[data-testid="view-subtitle"]'),
                eyebrow: texts('[data-testid="view-eyebrow"]'),
                hint: texts('[data-testid="view-hint"]'),
                insight: texts('[data-testid="insight"]'),
                live: texts('[data-testid="live-status"]'),
                chartDesc: texts('#chart-desc'),
                scrollW: document.documentElement.scrollWidth,
                innerW: window.innerWidth,
                scrollH: document.documentElement.scrollHeight,
                innerH: window.innerHeight,
                svgW: Number(q('#chart').getAttribute('width')),
                svgH: Number(q('#chart').getAttribute('height')),
                viewBox: q('#chart').getAttribute('viewBox'),
                wrapW: Math.round(q('[data-testid="chart-wrap"]').clientWidth),
                historyLen: history.length,
                activeTestId: document.activeElement ? (document.activeElement.dataset ? document.activeElement.dataset.testid || '' : '') : '',
                activeTag: document.activeElement ? document.activeElement.tagName : '',
                activeKey: document.activeElement && document.activeElement.dataset ? (document.activeElement.dataset.key || document.activeElement.dataset.view || document.activeElement.dataset.night || '') : '',
              };
            }"""
        )

    def marks(self):
        return self.page.evaluate(
            """() => [...document.querySelectorAll('[data-testid="mark"]')].map(m => ({
              key: m.dataset.key, star: m.dataset.star, night: Number(m.dataset.night),
              x: Number(m.dataset.x), y: Number(m.dataset.y), w: Number(m.dataset.w), h: Number(m.dataset.h),
              r: Number(m.dataset.r), cx: Number(m.dataset.cx), cy: Number(m.dataset.cy),
              opacity: Number(m.dataset.opacity), visible: m.dataset.visible === 'true',
              selected: m.dataset.selected === 'true', stroke: m.getAttribute('stroke'),
              strokeWidth: Number(m.getAttribute('stroke-width') || 0), fill: m.getAttribute('fill'),
              d: m.getAttribute('d'), tag: m.tagName,
            }))"""
        )

    def mark(self, key):
        for m in self.marks():
            if m["key"] == key:
                return m
        raise AssertionError(f"找不到标记 {key}")

    def visible_keys(self):
        return [m["key"] for m in self.marks() if m["visible"]]

    def lines(self):
        return self.page.evaluate(
            """() => [...document.querySelectorAll('[data-testid="star-line"]')].map(l => ({
              star: l.dataset.star, points: Number(l.dataset.points), visible: l.dataset.visible === 'true',
              opacity: Number(l.getAttribute('opacity')), width: Number(l.getAttribute('stroke-width')),
              stroke: l.getAttribute('stroke'), d: l.getAttribute('d'), tag: l.tagName,
            }))"""
        )

    def line(self, star):
        for l in self.lines():
            if l["star"] == star:
                return l
        raise AssertionError(f"找不到线条 {star}")

    def band(self):
        return self.page.evaluate(
            """() => { const r = document.querySelector('[data-testid="night-band"]'); return {
              x: Number(r.getAttribute('x')), y: Number(r.getAttribute('y')), w: Number(r.getAttribute('width')),
              h: Number(r.getAttribute('height')), opacity: Number(r.getAttribute('opacity')),
              dataOpacity: Number(r.dataset.opacity) }; }"""
        )

    def static_texts(self, view):
        return self.page.evaluate(
            """(v) => { const g = document.querySelector(`[data-testid="static-${v}"]`); return g ? [...g.querySelectorAll('text')].map(t => t.textContent) : []; }""",
            view,
        )

    def static_text_nodes(self, view):
        return self.page.evaluate(
            """(v) => { const g = document.querySelector(`[data-testid="static-${v}"]`); return g ? [...g.querySelectorAll('text')].map(t => ({
              text: t.textContent, x: Number(t.getAttribute('x')), y: Number(t.getAttribute('y')), size: Number(t.getAttribute('font-size')) })) : []; }""",
            view,
        )

    def static_opacity(self, view):
        return self.page.evaluate(
            """(v) => { const g = document.querySelector(`[data-testid="static-${v}"]`); return g ? Number(g.getAttribute('opacity')) : null; }""",
            view,
        )

    def kpis(self):
        return self.page.evaluate(
            """() => Object.fromEntries([...document.querySelectorAll('[data-testid^="kpi-"]')].map(e => [e.dataset.testid, e.textContent]))"""
        )

    def legend(self):
        return self.page.evaluate(
            """() => [...document.querySelectorAll('[data-testid="legend-item"]')].map(e => ({
              star: e.dataset.star, text: e.innerText.replace(/\\s+/g, ' ').trim(),
              pressed: e.getAttribute('aria-pressed') === 'true', active: e.classList.contains('is-active'),
              swatch: e.querySelector('.swatch').className, w: Math.round(e.getBoundingClientRect().width),
              h: Math.round(e.getBoundingClientRect().height),
            }))"""
        )

    def star_detail(self):
        return self.page.evaluate(
            """() => { const d = document.querySelector('[data-testid="star-detail"]'); return {
              star: d.dataset.star, text: d.innerText.replace(/\\s+/g, ' ').trim(),
              chip: document.querySelector('[data-testid="star-chip"]').textContent }; }"""
        )

    def tooltip(self):
        return self.page.evaluate(
            """() => { const t = document.querySelector('[data-testid="tooltip"]'); return {
              hidden: t.hidden, text: t.innerText.replace(/\\s+/g, ' ').trim(), left: t.style.left, top: t.style.top,
              w: t.offsetWidth, h: t.offsetHeight }; }"""
        )

    def tabs(self):
        return self.page.evaluate(
            """() => [...document.querySelectorAll('[data-testid="view-tab"]')].map(e => ({
              view: e.dataset.view, text: e.textContent.trim(), selected: e.getAttribute('aria-selected') === 'true',
              tabindex: e.getAttribute('tabindex'), role: e.getAttribute('role'), active: e.classList.contains('is-active'),
              controls: e.getAttribute('aria-controls'), w: Math.round(e.getBoundingClientRect().width),
              h: Math.round(e.getBoundingClientRect().height) }))"""
        )

    def night_buttons(self):
        return self.page.evaluate(
            """() => [...document.querySelectorAll('[data-testid="night-btn"]')].map(e => ({
              night: Number(e.dataset.night), checked: e.getAttribute('aria-checked') === 'true',
              tabindex: e.getAttribute('tabindex'), role: e.getAttribute('role'), label: e.getAttribute('aria-label'),
              text: e.innerText.replace(/\\s+/g, ' ').trim(),
              w: Math.round(e.getBoundingClientRect().width), h: Math.round(e.getBoundingClientRect().height),
              left: Math.round(e.getBoundingClientRect().left), top: Math.round(e.getBoundingClientRect().top) }))"""
        )

    def table(self):
        return self.page.evaluate(
            """() => { const t = document.querySelector('[data-testid="data-table"]'); const w = document.querySelector('[data-testid="data-table-wrap"]');
              return {
                headers: [...t.querySelectorAll('thead th')].map(th => th.textContent.trim()),
                scopeCols: [...t.querySelectorAll('thead th')].filter(th => th.getAttribute('scope') === 'col').length,
                rows: [...t.querySelectorAll('tbody tr')].map(tr => [...tr.querySelectorAll('td')].map(td => td.textContent.trim())),
                rowKeys: [...t.querySelectorAll('tbody tr')].map(tr => tr.dataset.star + '-n' + tr.dataset.night),
                rowCount: t.querySelectorAll('tbody tr').length,
                hidden: w.hidden, expanded: document.querySelector('[data-testid="table-toggle"]').getAttribute('aria-expanded'),
                toggleText: document.querySelector('[data-testid="table-toggle"]').textContent.trim(),
                caption: t.querySelector('caption').textContent.trim(),
                scrollW: w.scrollWidth, clientW: w.clientWidth,
                tableScrollX: (() => { const sc = w.querySelector('.table-scroll, table'); return sc ? sc.scrollWidth : 0; })(),
              }; }"""
        )

    def play_button(self):
        return self.page.evaluate(
            """() => { const b = document.querySelector('[data-testid="play-toggle"]'); return { text: b.textContent.trim(), pressed: b.getAttribute('aria-pressed') === 'true' }; }"""
        )

    def kpi_cards_geometry(self):
        return self.page.evaluate(
            """() => [...document.querySelectorAll('.kpi')].map(e => { const r = e.getBoundingClientRect(); return { left: Math.round(r.left), top: Math.round(r.top), w: Math.round(r.width), h: Math.round(r.height) }; })"""
        )


def _make_context(browser, **kwargs):
    opts = {"viewport": {"width": 1440, "height": 960}, "offline": True, "accept_downloads": True}
    opts.update(kwargs)
    return browser.new_context(**opts)


def _attach(page, errors, requests):
    page.on("console", lambda m: errors.append(f"console.{m.type}: {m.text}") if m.type == "error" else None)
    page.on("pageerror", lambda e: errors.append(f"pageerror: {e}"))
    page.on("request", lambda r: requests.append(r.url))
    return errors


@pytest.fixture(scope="session")
def browser():
    with sync_playwright() as p:
        b = p.chromium.launch(headless=True)
        yield b
        b.close()


@pytest.fixture
def app(browser):
    ctx = _make_context(browser)
    page = ctx.new_page()
    errors, requests = [], []
    _attach(page, errors, requests)
    a = App(page, errors, requests).goto()
    yield a
    assert not a.errors, f"页面出现错误：{a.errors}"
    ctx.close()


@pytest.fixture
def clock_app(browser):
    """虚拟时钟：用于动画中帧、打断、播放与精确时长断言。"""
    ctx = _make_context(browser)
    page = ctx.new_page()
    errors, requests = [], []
    _attach(page, errors, requests)
    page.clock.install()
    a = App(page, errors, requests, clock=True).goto()
    page.wait_for_timeout(120)
    # 冻结虚拟时钟：先把目标设在当前假时钟的 +5s（避免 pause_at 目标落在过去），此后只有 run_for() 推进时间。
    page.clock.pause_at(page.evaluate("new Date(Date.now() + 5000).toISOString()"))
    yield a
    assert not a.errors, f"页面出现错误：{a.errors}"
    ctx.close()


@pytest.fixture
def mobile_app(browser):
    ctx = _make_context(browser, viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True, device_scale_factor=2)
    page = ctx.new_page()
    errors, requests = [], []
    _attach(page, errors, requests)
    a = App(page, errors, requests).goto()
    yield a
    assert not a.errors, f"页面出现错误：{a.errors}"
    ctx.close()


@pytest.fixture
def reduced_app(browser):
    ctx = _make_context(browser, reduced_motion="reduce")
    page = ctx.new_page()
    errors, requests = [], []
    _attach(page, errors, requests)
    page.clock.install()
    a = App(page, errors, requests, clock=True).goto()
    page.wait_for_timeout(120)
    page.clock.pause_at(page.evaluate("new Date(Date.now() + 5000).toISOString()"))
    yield a
    assert not a.errors, f"页面出现错误：{a.errors}"
    ctx.close()
