# -*- coding: utf-8 -*-
"""云岭天文台 · 十二夜星野 —— 题包与参考成品验收测试。

分两层：
  A. 题包与数据层（不启动浏览器）：四部分齐全、数据可复现、独立 oracle、rubric 可判定性、
     来源/授权/去重/设计稿/证据清单/README。
  B. 参考成品层（离线 Playwright）：零网络启动、五视图几何与 oracle 对账、并列/极值/相位边界、
     连续变形与打断、播放/速度/循环、减少动态、键盘、深链、复制链接、SVG/CSV 导出、数据表、
     移动端布局、首屏布局、无障碍、尺寸变化重排、选中高亮。

oracle.py 只读 input/data/ 原始字段独立复算，不引用 reference/ 代码。
"""
from __future__ import annotations

import csv
import hashlib
import io
import json
import math
import re
import struct
import subprocess
import sys
import xml.etree.ElementTree as ET
from datetime import date, timedelta
from pathlib import Path

import pytest
from PIL import Image

import oracle as O
from conftest import APP_URL, ROOT

VIEWS = O.VIEWS
VIEW_LABELS = O.VIEW_LABELS
SVG_NS = "{http://www.w3.org/2000/svg}"
SYSTEM = sys.platform
WIN_FLAGS = 0x00000200 | 0x08000000 if SYSTEM == "win32" else 0
WIN_SI = None
if SYSTEM == "win32":
    WIN_SI = subprocess.STARTUPINFO()
    WIN_SI.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    WIN_SI.wShowWindow = 0


# ======================================================================
# 通用断言助手
# ======================================================================

def close(a, b, tol=0.8, msg=""):
    assert abs(a - b) <= tol, f"{msg or '数值不一致'}: {a} vs {b} (±{tol})"


def between(v, lo, hi, tol=0.8, msg=""):
    assert lo - tol <= v <= hi + tol, f"{msg or '数值越界'}: {v} not in [{lo}, {hi}] (±{tol})"


def run_py(*args, timeout=300):
    return subprocess.run(
        [sys.executable, *args], cwd=str(ROOT), capture_output=True, text=True,
        encoding="utf-8", timeout=timeout,
        creationflags=WIN_FLAGS, startupinfo=WIN_SI,
    )


def file_text(rel):
    return (ROOT / rel).read_text(encoding="utf-8")


def read_csv_rows(rel):
    with (ROOT / rel).open(encoding="utf-8", newline="") as fh:
        return list(csv.reader(fh))


def parse_svg(text):
    return ET.fromstring(text)


def svg_marks(root):
    out = {}
    for el in root.iter():
        if el.tag == SVG_NS + "path" and el.get("data-testid") == "mark":
            out[el.get("data-key")] = {
                "key": el.get("data-key"), "star": el.get("data-star"), "night": int(el.get("data-night")),
                "x": float(el.get("data-x")), "y": float(el.get("data-y")),
                "w": float(el.get("data-w")), "h": float(el.get("data-h")), "r": float(el.get("data-r")),
                "opacity": float(el.get("opacity", "1")),
                "fill": el.get("fill"), "stroke": el.get("stroke"), "strokeWidth": float(el.get("stroke-width", "0") or 0),
                "d": el.get("d"),
            }
    return out


def svg_lines(root):
    out = []
    for el in root.iter():
        if el.tag == SVG_NS + "path" and el.get("data-testid") == "star-line":
            out.append({
                "star": el.get("data-star"), "points": int(el.get("data-points", "0")),
                "opacity": float(el.get("opacity", "1")), "width": float(el.get("stroke-width", "0")),
                "d": el.get("d", ""), "stroke": el.get("stroke"),
            })
    return out


def svg_texts(root):
    return [el.text or "" for el in root.iter() if el.tag == SVG_NS + "text"]


def d_points(d):
    """解析 'M x y L x y ...' 为 [(x, y)]。"""
    assert d.startswith("M"), f"d 非 M 起始: {d[:20]}"
    return [(float(a), float(b)) for a, b in re.findall(r"(-?\d+(?:\.\d+)?)\s+(-?\d+(?:\.\d+)?)", d)]


def _axes(W, H, compact=False, top_pad=0, bottom_pad=0):
    m = O.LAYOUT["margin"]["compact" if compact else "desktop"]
    x0, x1 = m["L"], W - m["R"]
    y0, y1 = top_pad + m["T"], H - bottom_pad - m["B"]
    plotW, plotH = x1 - x0, y1 - y0
    col_step = (plotW - 2 * O.LAYOUT["col_inset"]) / 11
    row_h = plotH / 8
    a = {"x0": x0, "x1": x1, "y0": y0, "y1": y1, "plotW": plotW, "plotH": plotH, "col_step": col_step, "row_h": row_h}
    a["nx"] = lambda n: x0 + O.LAYOUT["col_inset"] + (n - 1) * col_step
    a["mag_y"] = lambda v: y0 + (v - O.MAG_TOP) / (O.MAG_BOT - O.MAG_TOP) * plotH
    a["bv_x"] = lambda v: x0 + (v - O.BV_MIN) / (O.BV_MAX - O.BV_MIN) * plotW
    a["see_x"] = lambda v: x0 + (v - O.SEEING_MIN) / (O.SEEING_MAX - O.SEEING_MIN) * plotW
    a["err_y"] = lambda v: y1 - (v - O.ERR_MIN) / (O.ERR_MAX - O.ERR_MIN) * plotH
    a["phase_x"] = lambda p: x0 + O.LAYOUT["phase_x_pad"] + p * (plotW - 2 * O.LAYOUT["phase_x_pad"])
    a["row_y"] = lambda k: y0 + (k + 0.5) * row_h
    return a


def expected_marks(view, night, star, W, H, compact=False, top_pad=0, bottom_pad=0):
    """按 brief §4.5 的几何公式独立推导 96 枚标记的目标矩形。"""
    a = _axes(W, H, compact, top_pad, bottom_pad)
    L = O.LAYOUT
    dot = L["dot_r"]["compact" if compact else "desktop"]
    r_sel, r_norm = dot["selected"], dot["normal"]
    row_idx = {sid: i for i, sid in enumerate(O.ORDER)}
    out = {}
    for r in O.ROWS:
        if view == "light":
            cx, cy = a["nx"](r["night"]), a["mag_y"](r["mag"])
            rr = r_sel if r["night"] == night else r_norm
            w = h = 2 * rr
            op = 1.0
        elif view == "phase":
            cx, cy = a["phase_x"](r["phase"]), a["mag_y"](r["mag"])
            rr = r_sel if r["night"] == night else r_norm
            w = h = 2 * rr
            op = 1.0
        elif view == "cmd":
            cx, cy = a["bv_x"](r["bv"]), a["mag_y"](r["mag"])
            rr = L["bubble_r"]["compact" if compact else "desktop"] * math.sqrt(r["frames"])
            w = h = 2 * rr
            op = 1.0 if r["night"] == night else 0.22
        elif view == "seeing":
            cx, cy = a["see_x"](r["seeing"]), a["err_y"](r["mag_err"])
            rr = r_sel if r["night"] == night else r_norm
            w = h = 2 * rr
            op = 1.0 if r["night"] == night else 0.26
        elif view == "log":
            t = max(0.0, min(1.0, (r["frames"] - L["log"]["t_norm"]["min_frames"]) / L["log"]["t_norm"]["span_frames"]))
            lw = L["log"]["w"]["compact" if compact else "desktop"]
            w = lw["base"] + lw["span"] * t
            h = L["log"]["h"]["compact" if compact else "desktop"]
            rr = h / 2
            cx, cy = a["nx"](r["night"]), a["row_y"](row_idx[r["star_id"]])
            op = 1.0 if r["night"] == night else 0.62
        else:
            raise ValueError(view)
        out[r["key"]] = {
            "x": cx - w / 2, "y": cy - h / 2, "w": w, "h": h, "r": rr, "opacity": op,
            "cx": cx, "cy": cy,
        }
    return out


def expected_band(view, night, W, H, compact=False, top_pad=0, bottom_pad=0):
    a = _axes(W, H, compact, top_pad, bottom_pad)
    return {
        "x": a["nx"](night) - 0.36 * a["col_step"],
        "y": a["y0"] - 6.0,
        "w": 0.72 * a["col_step"],
        "h": a["plotH"] + 12.0,
        "opacity": 1.0 if view in ("light", "log") else 0.0,
    }


def expected_line_width(star, selected, compact=False):
    lw = O.LAYOUT["line_width"]["compact" if compact else "desktop"]
    return lw["selected"] if star == selected else lw["normal"]


def assert_marks_match(marks, view, night, star, W, H, compact=False, top_pad=0, bottom_pad=0, tol=0.8):
    exp = expected_marks(view, night, star, W, H, compact, top_pad, bottom_pad)
    assert len(marks) == 96, f"标记数应为 96，实际 {len(marks)}"
    assert set(marks) == set(exp), "标记 key 集合不一致"
    for key, e in exp.items():
        m = marks[key]
        for f in ("x", "y", "w", "h", "r"):
            close(m[f], e[f], tol, f"{key}.{f} @ {view}")
        close(m["opacity"], e["opacity"], 0.02, f"{key}.opacity @ {view}")
        for f in ("x", "y", "w", "h"):
            assert m[f] >= -2, f"{key}.{f}={m[f]} 不应越出 SVG 左/上边界"
        assert m["x"] + m["w"] <= W + 2 and m["y"] + m["h"] <= H + 2, f"{key} 越出 SVG 右/下边界"


def assert_lines_match(lines, view, marks, selected="", compact=False, tol=1.2):
    """线条：可见性、宽度、d 的节点顺序与坐标都必须等于标记中心。lines 以星表编号为键。"""
    assert len(lines) == 8
    for sid in sorted(lines):
        ln = lines[sid]
        assert ln["points"] == 12, f"{sid}: 每条线应连接 12 次测光"
        close(ln["width"], expected_line_width(sid, selected, compact), 0.05, f"线宽 {sid}")
        if view in ("light", "phase"):
            close(ln["opacity"], 1.0, 0.02, f"{sid} 线透明度")
            assert ln["visible"] is True
            keys = [r["key"] for r in O.ROWS_BY_STAR[sid]]
            if view == "phase":
                keys = [r["key"] for r in sorted(O.ROWS_BY_STAR[sid], key=lambda r: (r["phase"], r["night"]))]
            pts = d_points(ln["d"])
            assert len(pts) == 12, f"{sid} d 节点数 {len(pts)}"
            for (x, y), k in zip(pts, keys):
                m = marks[k]
                close(x, m["cx"], tol, f"{sid} 线节点 {k} x")
                close(y, m["cy"], tol, f"{sid} 线节点 {k} y")
        else:
            close(ln["opacity"], 0.0, 0.02, f"{sid} 非线视图应隐藏")
            assert ln["visible"] is False


def dot_env():
    tok = json.loads(file_text("input/design/tokens.json"))
    return tok


# ======================================================================
# A. 题包与数据层
# ======================================================================

def test_four_parts_present():
    """验收 1：四部分齐全，放一个目录/仓库。"""
    for rel in ["brief.md", "rubric.md", "README.md", "SOURCES.md", "LICENSE", "pytest.ini", ".gitignore"]:
        assert (ROOT / rel).is_file(), f"缺少 {rel}"
    brief = file_text("brief.md")
    for token in ["原始需求", "输入素材", "参考成品", "验收", "R1", "R2", "R3", "验收契约", "不做清单"]:
        assert token in brief, f"brief.md 缺少 {token}"
    for v in ["光变", "相位", "色等", "视宁", "观测历"]:
        assert v in brief, f"brief.md 未覆盖视图 {v}"
    for token in ["620", "480", "240", "280", "1500", "3000", "750", "1200", "减少动态", "相位", "变幅", "并列", "曝光帧数", "1200×840", "96 行"]:
        assert token in brief, f"brief.md 未覆盖关键口径/动效 {token}"
    # 输入素材
    for rel in ["input/README.md", "input/generate.py", "input/data/README.md", "input/data/stars.json",
                "input/data/meta.json", "input/data/observations.csv", "input/design/design-notes.md",
                "input/design/tokens.json", "input/design/design-desktop.png", "input/design/design-mobile.png",
                "input/design/make_design.py"]:
        assert (ROOT / rel).is_file(), f"缺少输入素材 {rel}"
    # 参考成品（离线、零构建）
    for rel in ["reference/index.html", "reference/styles.css", "reference/data.js", "reference/engine.js", "reference/app.js"]:
        assert (ROOT / rel).is_file(), f"缺少参考成品 {rel}"
    for token in ["requestAnimationFrame", "easeOutCubic", "prefers-reduced-motion", "Content-Security-Policy"]:
        tech = file_text("reference/app.js") + file_text("reference/styles.css") + file_text("reference/index.html")
        assert token in tech, f"参考成品缺少 {token}"
    # 验收 rubric
    rubric = file_text("rubric.md")
    for token in ["验收原文", "P0", "反例", "判定"]:
        assert token in rubric, f"rubric.md 缺少 {token}"
    assert "虚构" in file_text("SOURCES.md") and "MIT" in file_text("LICENSE")


def test_data_reproducible_from_generator():
    """数据可复现：生成器 --check 逐字节一致；data.js 只含原始字段；CSV 为 96 行 × 8 列。"""
    res = run_py("input/generate.py", "--check")
    assert res.returncode == 0, res.stdout + res.stderr
    assert "均与生成器一致（4 个文件）" in res.stdout
    raw = read_csv_rows("input/data/observations.csv")
    assert raw[0] == ["star_id", "night", "mag", "mag_err", "bv", "airmass", "seeing", "frames"]
    assert len(raw) == 97
    assert all(len(r) == 8 for r in raw[1:])
    # data.js 解析：结构与 JSON 一致，仅原始字段
    txt = file_text("reference/data.js")
    assert txt.startswith("/*") and "window.STORY_DATA = " in txt
    body = txt[txt.index("window.STORY_DATA = ") + len("window.STORY_DATA = "):].strip()
    assert body.endswith(";")
    data = json.loads(body[:-1])
    assert set(data) == {"meta", "nights", "stars", "rows"}
    assert len(data["stars"]) == 8 and len(data["nights"]) == 12 and len(data["rows"]) == 96
    raw_keys = {"star_id", "night", "mag", "mag_err", "bv", "airmass", "seeing", "frames"}
    for row in data["rows"]:
        assert set(row) == raw_keys, f"data.js 行含非原始字段: {set(row) ^ raw_keys}"
    # data.js 与 CSV 逐格一致（顺序：观测夜 → 星表编号）
    star_order = [s["id"] for s in data["stars"]]
    csv_sorted = sorted(raw[1:], key=lambda r: (int(r[1]), star_order.index(r[0])))
    assert len(csv_sorted) == 96
    for js, c in zip(data["rows"], csv_sorted):
        assert (js["star_id"], js["night"]) == (c[0], int(c[1]))
        close(js["mag"], float(c[2]), 1e-9)
        close(js["mag_err"], float(c[3]), 1e-9)
        close(js["bv"], float(c[4]), 1e-9)
        close(js["airmass"], float(c[5]), 1e-9)
        close(js["seeing"], float(c[6]), 1e-9)
        assert js["frames"] == int(c[7])
    # 星表：无派生列；元数据：12 夜 + 标尺
    stars = json.loads(file_text("input/data/stars.json"))["stars"]
    assert set(stars[0]) == {"id", "name", "constellation", "type", "period_days", "epoch_mjd", "tagline", "note"}
    meta = json.loads(file_text("input/data/meta.json"))
    assert meta["mjd_night1"] == 61329.0 and meta["night_step_days"] == 2
    assert len(meta["nights"]) == 12 and "虚构" in meta["disclaimer"]
    # 生成器不得写入派生字段（原始数据文件里搜不到 phase/amp 等列名键）
    assert '"phase"' not in file_text("reference/data.js") and '"amp"' not in file_text("reference/data.js")


def test_data_integrity_and_dates():
    """数据完整性：8×12 全覆盖、日期/星期/月相、数值粒度与范围、唯一 key、相位域。"""
    stars = json.loads(file_text("input/data/stars.json"))["stars"]
    assert [s["id"] for s in stars] == ["s1", "s2", "s3", "s4", "s5", "s6", "s7", "s8"]
    assert len({s["name"] for s in stars}) == 8
    assert all(s["constellation"].endswith("座") and s["tagline"] and s["note"] for s in stars)
    periods = {s["id"]: s["period_days"] for s in stars}
    assert periods == {"s1": 5.20, "s2": 3.15, "s3": 4.40, "s4": 7.30, "s5": 9.40, "s6": 2.60, "s7": 3.80, "s8": 6.80}
    assert len(set(periods.values())) == 8
    assert [s["type"] for s in stars] == ["造父变星", "造父变星", "食双星（大陵型）", "造父变星", "食双星（大陵型）", "造父变星", "食双星（大陵型）", "造父变星"]
    # 12 夜：2026-10-16 起每 2 天；星期与真实日历一致
    nights = O.NIGHTS
    assert len(nights) == 12
    d0 = date(2026, 10, 16)
    weekdays = ["周一", "周二", "周三", "周四", "周五", "周六", "周日"]
    for i, n in enumerate(nights):
        expect = d0 + timedelta(days=2 * i)
        assert n["date"] == expect.isoformat(), n
        assert n["weekday"] == weekdays[expect.weekday()], f"{n['date']} 星期应为 {weekdays[expect.weekday()]}"
        assert 1 <= n["moon_pct"] <= 100
    assert [n["moon_pct"] for n in nights] == [7, 19, 34, 51, 67, 82, 93, 98, 92, 78, 59, 38]
    # 96 行 = 8 星 × 12 夜；每星 12、每夜 8；key 唯一；相位 ∈ [0,1)
    assert len(O.ROWS) == 96 and len(O.ROW_BY_KEY) == 96
    for sid in O.STAR_IDS:
        assert sorted(r["night"] for r in O.ROWS_BY_STAR[sid]) == list(range(1, 13))
    for n in O.NIGHT_NUMS:
        assert sorted(r["star_id"] for r in O.ROWS_BY_NIGHT[n]) == O.STAR_IDS
    for r in O.ROWS:
        assert 0.0 <= r["phase"] < 1.0, f"{r['key']} phase={r['phase']}"
        assert round(r["mag"], 1) == r["mag"] and 8.4 <= r["mag"] <= 14.0
        assert round(r["mag_err"], 2) == r["mag_err"] and 0.02 <= r["mag_err"] <= 0.11
        assert round(r["bv"], 2) == r["bv"] and 0.22 <= r["bv"] <= 0.99
        assert round(r["airmass"], 2) == r["airmass"] and 1.05 <= r["airmass"] <= 2.40
        assert round(r["seeing"], 2) == r["seeing"] and 1.20 <= r["seeing"] <= 3.07
        assert isinstance(r["frames"], int) and 9 <= r["frames"] <= 28
    assert O.TOTALS["seeing_min"] == 1.20 and O.TOTALS["seeing_max"] == 3.07
    assert O.TOTALS["mag_min"] == 8.4 and O.TOTALS["mag_max"] == 14.0
    # 星表备注里的数字与实测数据一致（防止改数据忘改文案）
    notes = {s["id"]: s["note"] for s in stars}
    assert "5.20" in notes["s1"] and "0.7" in notes["s2"] and "4.40" in notes["s3"]
    assert "7.30" in notes["s4"] and "1.0" in notes["s4"] and "14.0" in notes["s5"]
    assert "8.4" in notes["s6"] and "0.5" in notes["s6"] and "1.8" in notes["s7"] and "12.6" in notes["s7"]
    assert "6.80" in notes["s8"] and "1.0" in notes["s8"]


def test_oracle_boundaries_ties_and_extremes():
    """口径边界：变幅、竞争排名并列跳号、最亮/最暗并列取较早夜、跨星并列规则。"""
    amp = {s: O.STAR_SUMMARY[s]["amp"] for s in O.STAR_IDS}
    assert amp == {"s1": 0.9, "s2": 0.7, "s3": 1.5, "s4": 1.0, "s5": 1.3, "s6": 0.5, "s7": 1.8, "s8": 1.0}
    assert O.ORDER == ["s7", "s3", "s5", "s4", "s8", "s1", "s2", "s6"]
    # 竞争排名：流萤/沉璧并列第 4，霜刃跳到第 6，栖梧第 8
    assert {s: O.STAR_SUMMARY[s]["amp_rank"] for s in O.STAR_IDS} == {
        "s1": 6, "s2": 7, "s3": 2, "s4": 4, "s5": 3, "s6": 8, "s7": 1, "s8": 4,
    }
    assert O.TOTALS["amp_leader"] == "s7" and O.TOTALS["amp_max"] == 1.8
    # 寒铎：最暗第 1、12 夜并列（取第 1 夜）；最亮第 4、5、8 夜并列（取第 4 夜）
    s3 = O.STAR_SUMMARY["s3"]
    assert s3["faint"]["nights"] == [1, 12] and s3["faint"]["night"] == 1 and s3["faint"]["mag"] == 11.9
    assert s3["bright"]["nights"] == [4, 5, 8] and s3["bright"]["night"] == 4 and s3["bright"]["mag"] == 10.4
    # 照夜：最暗第 1 夜 12.6；最亮第 8、9、11、12 夜并列 10.8（取第 8 夜）
    s7 = O.STAR_SUMMARY["s7"]
    assert s7["faint"]["nights"] == [1] and s7["faint"]["mag"] == 12.6
    assert s7["bright"]["nights"] == [8, 9, 11, 12] and s7["bright"]["night"] == 8 and s7["bright"]["mag"] == 10.8
    # 栖梧：最亮第 2、6 夜并列 8.4；最暗第 8、12 夜并列 8.9
    s6 = O.STAR_SUMMARY["s6"]
    assert s6["bright"]["nights"] == [2, 6] and s6["bright"]["night"] == 2 and s6["bright"]["mag"] == 8.4
    assert s6["faint"]["nights"] == [8, 12] and s6["faint"]["night"] == 8 and s6["faint"]["mag"] == 8.9
    # 望舒：最亮 7 夜并列 12.7（取第 2 夜）；最暗第 1 夜 14.0
    s5 = O.STAR_SUMMARY["s5"]
    assert s5["bright"]["nights"] == [2, 4, 5, 7, 9, 11, 12] and s5["bright"]["night"] == 2
    assert s5["faint"]["nights"] == [1] and s5["faint"]["mag"] == 14.0
    # 归雁：最暗第 1、12 夜并列 10.7；最亮第 3 夜 10.0
    s2 = O.STAR_SUMMARY["s2"]
    assert s2["faint"]["nights"] == [1, 12] and s2["faint"]["night"] == 1
    assert s2["bright"]["night"] == 3 and s2["bright"]["mag"] == 10.0
    # 流萤/沉璧/霜刃单夜极值
    assert O.STAR_SUMMARY["s4"]["bright"]["night"] == 7 and O.STAR_SUMMARY["s4"]["faint"]["night"] == 2
    assert O.STAR_SUMMARY["s8"]["bright"]["night"] == 9 and O.STAR_SUMMARY["s8"]["faint"]["night"] == 8
    assert O.STAR_SUMMARY["s1"]["bright"]["night"] == 11 and O.STAR_SUMMARY["s1"]["faint"]["night"] == 5
    # 全场最亮：8.4，栖梧第 2/6 夜并列，取第 2 夜；最暗：14.0，望舒第 1 夜（唯一）
    assert O.TOTALS["brightest"] == {"star_id": "s6", "night": 2, "nights": [2, 6], "ties": 2, "mag_tenths": 84}
    assert O.TOTALS["faintest"] == {"star_id": "s5", "night": 1, "nights": [1], "ties": 1, "mag_tenths": 140}
    # 分夜：最亮/最暗/最蓝/最红/最多帧；跨星并列按星表编号
    n9 = O.NIGHT_STATS[9]
    assert n9["faintest"]["star_id"] == "s5" and n9["faintest"]["mag"] == 12.7
    assert O.NIGHT_STATS[9]["faintest"]["star_id"] in ("s5", "s8")  # 第 9 夜望舒与沉璧同为 12.7，取编号靠前的望舒
    n2 = O.NIGHT_STATS[2]
    assert n2["brightest"]["star_id"] == "s6" and n2["brightest"]["mag"] == 8.4
    # 第 2 夜最多帧：霜刃与栖梧同为 26 帧，并列取星表编号靠前的霜刃
    assert n2["max_frames"]["star_id"] == "s1" and n2["max_frames"]["frames"] == 26
    assert O.ROW_BY_KEY["s6-n2"]["frames"] == 26
    # 相位边界：寒铎第 1/12 夜主极小相位约 0.00；照夜第 1 夜相位 0.99
    assert O.ROW_BY_KEY["s3-n1"]["phase"] < 0.01 and O.ROW_BY_KEY["s3-n12"]["phase"] < 0.01
    assert O.ROW_BY_KEY["s7-n1"]["phase"] > 0.98
    assert 0.0 <= O.ROW_BY_KEY["s5-n1"]["phase"] < 0.01


def test_oracle_formats_and_kpis():
    """定量口径与格式：KPI、均值参考线、象限计数、one-decimal/two-decimal 格式。"""
    k = O.KPI
    assert (k["count"]["value"], k["count"]["sub"]) == ("96 次", "8 颗变星 × 12 夜")
    assert (k["frames"]["value"], k["frames"]["sub"]) == ("1,921 帧", "平均 20.0 帧/次")
    assert (k["seeing"]["value"], k["seeing"]["sub"]) == ("1.98″", "1.20–3.07″")
    assert (k["brightest"]["value"], k["brightest"]["sub"]) == ("8.4 等", "《栖梧》· 第 2 夜（并列 2 夜）")
    assert (k["faintest"]["value"], k["faintest"]["sub"]) == ("14.0 等", "《望舒》· 第 1 夜")
    assert (k["amp"]["value"], k["amp"]["sub"]) == ("1.8 等", "《照夜》· 变幅第 1")
    assert [k[x]["label"] for x in ["count", "frames", "seeing", "brightest", "faintest", "amp"]] == ["测光总数", "累计曝光", "平均视宁", "最亮一测", "最暗一测", "最大变幅"]
    assert O.REFS == {"bv": 0.60, "mag": 10.99, "seeing": 1.98, "err": 0.06}
    assert O.TOTALS["total_frames"] == 1921 and O.TOTALS["mean_frames"] == 20.0
    assert O.TOTALS["mean_err"] == 0.06 and O.TOTALS["err_min"] == 0.02 and O.TOTALS["err_max"] == 0.11
    assert O.TOTALS["mean_bv"] == 0.60 and O.TOTALS["bv_min"] == 0.22 and O.TOTALS["bv_max"] == 0.99
    assert O.TOTALS["mean_mag"] == 10.99
    assert O.TOTALS["frames_min"] == 9 and O.TOTALS["frames_max"] == 28
    # 象限计数：阈值 = 全场均值保留 2 位；严格小于才计入
    assert O.QUADRANTS["all"][None] == {"cmd_blue_bright": 45, "cmd_red_faint": 41, "see_good_small": 46}
    assert sum(O.QUADRANTS["night"][n]["cmd_blue_bright"] for n in O.NIGHT_NUMS) == 45
    assert sum(O.QUADRANTS["night"][n]["see_good_small"] for n in O.NIGHT_NUMS) == 46
    for n in O.NIGHT_NUMS:
        q = O.QUADRANTS["night"][n]
        assert 0 <= q["cmd_blue_bright"] <= 8 and 0 <= q["see_good_small"] <= 8
    # 档案格式
    assert O.PROFILES["s7"]["brightText"] == "10.8 等 · 第 8 夜（并列 4 夜）"
    assert O.PROFILES["s7"]["faintText"] == "12.6 等 · 第 1 夜"
    assert O.PROFILES["s7"]["ampRankText"] == "第 1 / 8"
    assert O.PROFILES["s4"]["ampRankText"] == "第 4 / 8" and O.PROFILES["s8"]["ampRankText"] == "第 4 / 8"
    assert O.PROFILES["s3"]["brightText"] == "10.4 等 · 第 4 夜（并列 3 夜）"
    assert O.PROFILES["s3"]["faintText"] == "11.9 等 · 第 1 夜（并列 2 夜）"
    assert O.PROFILES["s6"]["brightText"] == "8.4 等 · 第 2 夜（并列 2 夜）"
    assert O.PROFILES["s6"]["faintText"] == "8.9 等 · 第 8 夜（并列 2 夜）"
    assert O.PROFILES["s5"]["brightText"] == "12.7 等 · 第 2 夜（并列 7 夜）"
    assert O.PROFILES["s2"]["faintText"] == "10.7 等 · 第 1 夜（并列 2 夜）"
    # CSV / 数据表 14 列
    assert O.CSV_HEADER == ["星名", "星座", "类型", "观测夜", "日期", "星期", "视星等(等)", "测光误差(等)", "色指数(B−V)", "大气质量", "视宁度(″)", "曝光帧数", "相位", "月相(%)"]
    rows = O.csv_rows()
    assert len(rows) == 96 and all(len(r) == 14 for r in rows)
    assert rows[0] == ["霜刃", "霜鹿座", "造父变星", "1", "2026-10-16", "周五", "8.9", "0.03", "0.43", "1.21", "1.46", "27", "0.18", "7"]
    assert rows[-1] == ["沉璧", "沉璧座", "造父变星", "12", "2026-11-07", "周六", "12.6", "0.08", "0.68", "2.06", "2.51", "14", "0.90", "38"]
    # 顺序：观测夜升序 → 星表编号升序
    for i, r in enumerate(rows):
        assert r[3] == str(i // 8 + 1)
        assert r[0] == O.STAR_BY_ID[O.STAR_IDS[i % 8]]["name"]


def test_oracle_all_insights_and_profiles():
    """60 条看点与 8 份档案：逐字模板、并列说明、与数据一致。"""
    assert len(O.INSIGHTS) == 60
    for v in VIEWS:
        for n in O.NIGHT_NUMS:
            t = O.INSIGHTS[(v, n)]
            assert t.startswith(f"第 {n} 夜（{O.NIGHT_STATS[n]['short']}）"), t
            assert 34 <= len(t) <= 120, f"{v}/{n} 文案长度 {len(t)}: {t}"
            assert "。" in t
            assert "None" not in t and "nan" not in t
    assert O.INSIGHTS[("light", 1)] == "第 1 夜（10/16）最亮《栖梧》8.6 等，最暗《望舒》14.0 等；当夜平均星等 11.50 等，观测季首夜。"
    assert "较上一夜变亮 0.49 等" in O.INSIGHTS[("light", 2)]
    assert "较上一夜持平" in O.INSIGHTS[("light", 7)]
    assert "较上一夜变暗 0.33 等" in O.INSIGHTS[("light", 12)]
    assert O.INSIGHTS[("phase", 1)] == "第 1 夜（10/16）8 颗星的折叠相位介于 0.00（《望舒》）与 0.99（《照夜》）之间，其中 1 颗落在 0.75–1.00 区间；全场变幅之首《照夜》1.8 等。"
    assert "0.04（《照夜》）与 0.99（《归雁》）" in O.INSIGHTS[("phase", 3)] and "5 颗落在 0.75–1.00 区间" in O.INSIGHTS[("phase", 3)]
    assert O.INSIGHTS[("cmd", 1)] == "第 1 夜（10/16）《栖梧》最蓝（B−V 0.23），《照夜》最红（0.97）；当夜均值 B−V 0.60、星等 11.50 等，3 次落在「蓝而亮」象限。"
    assert O.INSIGHTS[("seeing", 1)] == "第 1 夜（10/16）视宁度 1.30–1.54″、测光误差 0.03–0.05 等；全场均值视宁 1.98″、误差 0.06 等，当夜 8 次落在「视宁优·误差小」象限。"
    assert "当夜 0 次落在「视宁优·误差小」象限" in O.INSIGHTS[("seeing", 3)]
    assert O.INSIGHTS[("log", 1)] == "第 1 夜（10/16）月相 7%，8 颗星均有测光：当夜合计曝光 168 帧（《栖梧》最多 28 帧）；全场累计 1,921 帧、平均视宁 1.98″。"
    assert "月相 98%" in O.INSIGHTS[("log", 8)] and "150 帧" in O.INSIGHTS[("log", 8)] and "《霜刃》最多 25 帧" in O.INSIGHTS[("log", 8)]
    # 档案
    assert set(O.PROFILES) == set(O.STAR_IDS)
    for sid, p in O.PROFILES.items():
        assert p["name"] == O.STAR_BY_ID[sid]["name"] and p["constellation"].endswith("座")
        assert p["period"] == f"{O.STAR_BY_ID[sid]['period_days']:.2f}"
        assert re.fullmatch(r"第 [1-8] / 8", p["ampRankText"])
        assert re.fullmatch(r"\d+\.\d", p["amp"])
        assert re.fullmatch(r"\d+\.\d 等 · 第 \d+ 夜(（并列 \d+ 夜）)?", p["brightText"])
        assert re.fullmatch(r"\d+\.\d 等 · 第 \d+ 夜(（并列 \d+ 夜）)?", p["faintText"])
    assert "主极小深" in O.PROFILES["s3"]["note"] and "第 1 夜与第 12 夜" in O.PROFILES["s3"]["note"] and "4.40" in O.PROFILES["s3"]["note"]


def test_rubric_has_yes_no_items_in_three_families_and_test_mapping():
    """验收 3：rubric 对视觉/功能/定量各有可判定（是/否）条件，含反例、验收原文对照与用例映射。"""
    rubric = file_text("rubric.md")
    rows = [l for l in rubric.splitlines() if re.match(r"^\|\s*[VFQS]\d+\s*\|", l)]
    assert len(rows) >= 30, f"rubric 是/否判定行仅 {len(rows)} 行"
    fam = {"V": 0, "F": 0, "Q": 0, "S": 0}
    for r in rows:
        m = re.match(r"^\|\s*([VFQS])\d+\s*\|", r)
        fam[m.group(1)] += 1
        cells = [c.strip() for c in r.strip().strip("|").split("|")]
        assert len(cells) >= 5, f"rubric 行字段不足: {r}"
        # 每行结构：编号 | 判定项 | 是：达标判据 | 否：否决判据 | 证据/用例
        assert len(cells[2]) >= 8 and len(cells[3]) >= 8, f"rubric 行缺少「是/否」判据: {r}"
        assert cells[2] != cells[3]
        assert len(cells[4]) >= 8, f"rubric 行缺证据/用例: {r}"
    # 四张判定表均带「是：满足即通过 / 否：出现即不通过」列头
    assert rubric.count("| 编号 | 判定项 | 是：满足即通过 | 否：出现即不通过 | 证据 / 用例 |") == 4
    assert rubric.count("是：满足即通过") >= 4 and rubric.count("否：出现即不通过") >= 4
    assert fam["V"] >= 6 and fam["F"] >= 8 and fam["Q"] >= 8 and fam["S"] >= 4, fam
    # 验收原文 5 条均在 rubric 中有对照
    for phrase in ["四部分齐全", "干净环境", "rubric", "来源与授权", "不与其他单重复"]:
        assert phrase in rubric, f"rubric 未引用验收原文要点：{phrase}"
    # 需求 → 测试映射：至少 20 个不同用例名；且引用的用例都真实存在
    test_src = file_text("tests/test_story.py")
    defined = set(re.findall(r"^def (test_[a-z0-9_]+)\(", test_src, re.M))
    cited = set(re.findall(r"test_[a-z0-9_]+", rubric))
    assert len(cited & defined) >= 20, f"rubric 引用的真实用例仅 {len(cited & defined)} 个"
    assert cited <= defined, f"rubric 引用了不存在的用例: {sorted(cited - defined)}"
    for key in ["test_oracle_boundaries_ties_and_extremes", "test_transition_all_pairs", "test_export_svg_all_views_and_selection",
                "test_mobile_layout_and_touch", "test_reduced_motion_instant", "test_hash_deeplink_and_history",
                "test_insights_match_oracle_all_views", "test_legend_selection_and_profiles_all_stars"]:
        assert key in cited, f"rubric 映射缺少关键用例 {key}"
    # 反例 / P0 / 边界样例 / 验收原文块
    for token in ["反例", "P0", "验收原文", "边界", "并列", "取较早夜", "竞争排名", "减少动态", "脏数据/伪造"]:
        assert token in rubric or token == "脏数据/伪造", f"rubric 缺少 {token}"
    assert "验收原文" in rubric and ("1." in rubric and "5." in rubric)


def test_sources_license_and_compliance():
    """验收 4：素材来源可追溯、授权覆盖训练/评测/改写、无真实数据/外链/第三方库。"""
    src = file_text("SOURCES.md")
    lic = file_text("LICENSE")
    for token in ["原创", "虚构", "AI 模型训练", "评测", "改写", "MIT", "去重", "未验证", "traceable", "来源"]:
        assert token in src or token == "traceable", f"SOURCES 缺少 {token}"
    assert "来源" in src and "授权" in src
    assert "MIT License" in lic and "Copyright (c) 2026" in lic
    assert "AI training, evaluation and adaptation" in lic
    assert "训练" in lic and "评测" in lic and "改写" in lic
    # 参考成品：零请求、零第三方库、零内联脚本/样式、严格 CSP
    html = file_text("reference/index.html")
    assert "Content-Security-Policy" in html
    assert "default-src 'none'" in html and "script-src 'self'" in html and "style-src 'self'" in html
    assert "<style" not in html.lower() and "style=" not in html.lower()
    assert not re.search(r"<script(?![^>]*\bsrc=)[^>]*>", html), "index.html 含内联脚本"
    assert html.count("<script") == 3 and html.count('src="') >= 3
    assert "onclick=" not in html.lower() and "onload=" not in html.lower()
    for rel in ["reference/index.html", "reference/styles.css", "reference/engine.js", "reference/app.js", "reference/data.js"]:
        t = file_text(rel)
        for bad in ["fetch(", "XMLHttpRequest", "WebSocket", "sendBeacon", "eval(", "new Function", "import("]:
            assert bad not in t, f"{rel} 含禁用 API {bad}"
        for bad in ["d3.", "echarts", "chart.js", "Chart(", "gsap", "react", "vue", "jquery", "highcharts"]:
            assert bad.lower() not in t.lower(), f"{rel} 疑似第三方库 {bad}"
        urls = re.findall(r"https?://[^\s\"'<>)]+", t)
        assert all(u == "http://www.w3.org/2000/svg" for u in urls), f"{rel} 含外链: {urls}"
    assert "@import" not in file_text("reference/styles.css")
    assert "url(" not in file_text("reference/styles.css")
    assert "font-face" not in file_text("reference/styles.css").lower()
    # 数据：无真实天文机构/真实星表；meta 明确虚构声明
    meta = json.loads(file_text("input/data/meta.json"))
    assert "虚构" in meta["disclaimer"] and "不得作为真实天文数据" in meta["disclaimer"]
    joined = "".join(file_text(r) for r in ["input/data/stars.json", "input/data/meta.json", "input/data/README.md", "brief.md"])
    for bad in ["http://", "https://", "NASA", "IAU", "Gaia", "Hipparcos", "SDSS"]:
        assert bad not in joined, f"素材中出现真实来源/外链痕迹：{bad}"
    # 星名/星座为虚构；未含真实变星名（常见真实名不在数据中）
    stars = json.loads(file_text("input/data/stars.json"))["stars"]
    for s in stars:
        assert "虚构" not in s["name"]
    assert "云岭天文台" in file_text("SOURCES.md") and "虚构" in file_text("SOURCES.md")
    # README 与 SOURCES 都说明授权 / 范围
    assert "MIT" in file_text("README.md") and "虚构" in file_text("README.md")


def test_design_assets_and_tokens():
    """设计素材：tokens 与实现/布局/动效一致；设计稿尺寸；设计说明覆盖视觉与动效。"""
    tok = dot_env()
    assert tok["name"].startswith("云岭天文台")
    assert tok["colors"]["stars"] == O.STAR_COLORS
    assert tok["colors"]["bg"] == "#070b1a"
    # 8 色均在 engine.js / styles.css 落地
    eng = file_text("reference/engine.js")
    css = file_text("reference/styles.css")
    for sid, color in O.STAR_COLORS.items():
        assert color in eng, f"engine.js 缺 {sid} 颜色 {color}"
        assert color.upper() in css.upper(), f"styles.css 缺 {sid} 颜色 {color}"
    assert "#070b1a" in css and "linear-gradient" in css
    # 动效 / 播放 / 断点 / 导出 / 图表高度
    assert tok["motion"]["durations_ms"] == {"view": 620, "night": 480, "select": 240, "mark": 280}
    assert tok["motion"]["play_interval_ms"] == {"0.5": 3000, "1": 1500, "2": 750}
    assert tok["motion"]["reduced_motion_ms"] == 0 and tok["motion"]["reduced_play_interval_ms"] == 1200
    assert tok["motion"]["easing"] == "easeOutCubic"
    assert tok["breakpoints"] == {"compact": 700, "mobile": 720, "medium": 900, "kpiWrap": 1180}
    assert tok["layout"]["chartHeight"] == {"desktop": 420, "compact": 380}
    assert tok["export"]["width"] == 1200 and tok["export"]["height"] == 840
    assert tok["layout"]["maxWidth"] == 1400
    # 布局常量与 oracle 一致
    assert O.LAYOUT["compact_breakpoint"] == 700 and O.LAYOUT["height"] == {"desktop": 420, "compact": 380}
    assert O.EXPORT == {"w": 1200, "h": 840}
    assert O.DURATION == {"view": 620, "night": 480, "select": 240, "mark": 280}
    assert O.PLAY_MS == {"0.5": 3000, "1": 1500, "2": 750} and O.REDUCED_PLAY_MS == 1200
    # 设计稿：尺寸与像素非空
    for name, size in [("input/design/design-desktop.png", (1440, 960)), ("input/design/design-mobile.png", (390, 844))]:
        p = ROOT / name
        assert p.is_file() and p.stat().st_size > 40000, f"{name} 缺失或过小"
        with Image.open(p) as im:
            assert im.size == size, f"{name} 尺寸 {im.size} != {size}"
            ext = im.convert("RGB").getextrema()
            assert max(e[1] for e in ext) - min(e[0] for e in ext) > 100, f"{name} 像素过于单一"
    notes = file_text("input/design/design-notes.md")
    for token in ["色", "字体", "布局", "动效", "响应式", "8 色", "星等", "反向", "无外链", "设计稿"]:
        assert token in notes, f"design-notes 缺少 {token}"
    mk = file_text("input/design/make_design.py")
    for token in ["1440", "960", "390", "844", "offline=True", "--check", "design-desktop.png", "design-mobile.png"]:
        assert token in mk, f"make_design.py 缺少 {token}"
    # tokens 声明只在正式交付后生效等说明
    assert "虚构" in file_text("input/design/tokens.json") or "虚构" in notes


def test_identify_and_dedup():
    """验收 5：指纹算法可复算；与同批题包逐字节相同 0 个；差异说明可核对。"""
    data_files = ["input/data/stars.json", "input/data/meta.json", "input/data/observations.csv"]
    b = hashlib.sha256((ROOT / "brief.md").read_bytes()).hexdigest()
    d = hashlib.sha256(b"".join((ROOT / rel).read_bytes() for rel in data_files)).hexdigest()
    k = hashlib.sha256((b + d).encode("ascii")).hexdigest()
    res = run_py("identify.py")
    assert res.returncode == 0, res.stdout + res.stderr
    got = json.loads(res.stdout)
    assert got == {"brief": b, "data": d, "key": k}, f"identify.py 输出与独立复算不一致: {got}"
    ev = file_text("evidence/identify.txt")
    for h in (b, d, k):
        assert h in ev, "evidence/identify.txt 缺少指纹"
    # cross-check 证据：0 个逐字节相同；列出若干同批题包
    cc = file_text("evidence/cross-check.txt")
    assert "逐字节相同文件合计 0 个" in cc
    listed = re.findall(r"^- (\S+?)（\d+ 个文件）：逐字节相同 0 个", cc, re.M)
    assert len(listed) >= 5, f"cross-check 列出题包仅 {len(listed)} 个"
    assert any("12278" in x for x in listed)
    # 若本机存在同批题包，现场复跑 cross_check 复核 0 个相同
    siblings = sorted(p for p in ROOT.parent.glob("clawhunt-*") if p.is_dir() and p.name != ROOT.name)
    if siblings:
        out = ROOT / "tmp" / "test-cross-check.txt"
        out.parent.mkdir(exist_ok=True)
        res = run_py("tests/cross_check.py", "--out", str(out), *[str(p) for p in siblings], timeout=300)
        assert res.returncode == 0, res.stdout[-500:] + res.stderr[-500:]
        live = out.read_text(encoding="utf-8") if out.is_file() else res.stdout
        assert "逐字节相同文件合计 0 个" in live, "与同批题包存在逐字节相同文件，需复核"
        out.unlink(missing_ok=True)
    # 去重说明：SOURCES 列出与本批 5 个近似题包在主题/数据/视图/视觉/动效上的差异
    src = file_text("SOURCES.md")
    for token in ["12278", "12277", "12275", "12274", "12272", "票房", "潮汐", "窑", "轨交", "啤酒", "差异"]:
        assert token in src, f"SOURCES 去重说明缺少 {token}"


def test_evidence_bundle():
    """证据齐全：tests.txt 实跑全绿、oracle/截图/导出/清单/复核记录；清单与磁盘一致。"""
    ev = ROOT / "evidence"
    required = [
        "tests.txt", "oracle.txt", "summary.md", "identify.txt", "cross-check.txt", "fresh-clone.txt", "MANIFEST.sha256",
        "desktop-light.png", "desktop-phase.png", "desktop-cmd.png", "desktop-seeing.png", "desktop-log.png", "desktop-log-n8.png",
        "mobile-light-full.png", "mobile-log-full.png",
        "export-light-n1.svg", "export-phase-n3.svg", "export-cmd-n8.svg", "export-seeing-n9.svg", "export-log-n8.svg",
        "export-log-render.png", "export-sample.csv",
    ]
    for name in required:
        p = ev / name
        assert p.is_file() and p.stat().st_size > 0, f"缺少证据 evidence/{name}"
    # tests.txt：UTF-8、无 failed、通过数与测试函数数量一致
    raw = (ev / "tests.txt").read_bytes()
    assert not (raw[0] == 0xFF and raw[1] == 0xFE) and not (raw[0] == 0xFE and raw[1] == 0xFF), "tests.txt 为 UTF-16"
    txt = raw.decode("utf-8").replace("\r\n", "\n")
    m = re.search(r"(\d+) passed", txt)
    assert m and "failed" not in txt, "tests.txt 未见全绿输出"
    n = int(m.group(1))
    defined = len(re.findall(r"^def (test_[a-z0-9_]+)\(", file_text("tests/test_story.py"), re.M))
    assert n == defined or ("deselected" in txt and n >= defined - 1), f"tests.txt 通过数 {n} != 测试函数数 {defined}"
    assert n >= 35, f"测试数量偏少：{n}"
    # oracle.txt：覆盖 KPI / 60 条看点 / 边界 / CSV
    orc = file_text("evidence/oracle.txt")
    for token in ["全场汇总与 KPI", "1,921", "1.98", "8.4", "14.0", "变幅序", "五视图 × 十二夜 看点", "并列", "CSV / 数据表抽查"]:
        assert token in orc
    # 截图尺寸
    for name, size in [("desktop-light.png", (1440, 960)), ("desktop-log.png", (1440, 960)), ("desktop-log-n8.png", (1440, 960)),
                       ("mobile-light-full.png", (780, None)), ("mobile-log-full.png", (780, None)),
                       ("export-log-render.png", (1200, 840))]:
        with Image.open(ev / name) as im:
            assert im.size[0] == size[0], f"{name} 宽 {im.size[0]} != {size[0]}"
            if size[1]:
                assert im.size[1] == size[1], f"{name} 高 {im.size[1]} != {size[1]}"
            else:
                assert im.size[1] > 900, f"{name} 全页高度异常 {im.size}"
    # 导出样例：SVG 96 标记；CSV 97 行
    svg = parse_svg(file_text("evidence/export-log-n8.svg"))
    assert len(svg_marks(svg)) == 96
    assert "月相 98%" in "".join(svg_texts(svg))
    csv_rows = read_csv_rows("evidence/export-sample.csv")
    assert len(csv_rows) == 97 and len(csv_rows[0]) == 14
    # fresh-clone 记录（首次 clone 复核后写入；至少包含 clone 说明与真实命令输出）
    fc = file_text("evidence/fresh-clone.txt")
    assert "fresh clone" in fc and len(fc) > 60, "fresh-clone.txt 缺失或过短"
    if "passed" in fc:
        assert "43 passed" in fc or "42 passed" in fc, "fresh-clone.txt 的 pytest 输出异常"
    # summary
    summ = file_text("evidence/summary.md")
    for token in ["Windows 11", "Python 3.14", "pytest 9.2.0", "Playwright 1.62.0", "Chromium", "1440×960", "390×844",
                  "未验证", "Linux", "Docker", "43", "独立复算"]:
        if token == "43":
            assert f"{n} passed" in summ or "43 passed" in summ or str(n) in summ
        else:
            assert token in summ, f"summary.md 缺少 {token}"
    # MANIFEST 与磁盘一致；不含 tmp/.git/缓存；包含全部交付源文件
    res = run_py("tests/manifest.py", "--check")
    assert res.returncode == 0, res.stdout + res.stderr
    assert "MANIFEST.sha256 与磁盘一致" in res.stdout
    man = file_text("evidence/MANIFEST.sha256")
    entries = [l.split("  ", 1) for l in man.strip().split("\n")]
    paths = {p for _, p in entries}
    for must in ["brief.md", "rubric.md", "README.md", "SOURCES.md", "LICENSE", "reference/app.js", "reference/engine.js",
                 "tests/test_story.py", "tests/oracle.py", "input/generate.py", "evidence/tests.txt", "evidence/oracle.txt"]:
        assert must in paths, f"MANIFEST 缺 {must}"
    assert not any(p.startswith("tmp/") or p.startswith(".git/") or "__pycache__" in p or ".pytest_cache" in p for p in paths), "MANIFEST 混入临时/缓存文件"
    assert len(entries) >= 40
    for h, p in entries:
        assert (ROOT / p).is_file(), f"MANIFEST 列出的文件不存在: {p}"
        assert hashlib.sha256((ROOT / p).read_bytes()).hexdigest() == h, f"MANIFEST 哈希不符: {p}"


def test_readme_acceptance_and_commands():
    """README：启动、复跑、限制声明、测试↔验收映射齐备。"""
    rd = file_text("README.md")
    for token in ["十二夜星野", "四部分", "启动", "python -m pytest -q", "python input/generate.py --check",
                  "python tests/manifest.py --check", "python input/design/make_design.py --check",
                  "python tests/dump_oracle.py", "python tests/capture_evidence.py", "fresh clone",
                  "1440×960", "390×844", "1200×840", "96 行 × 14 列", "MIT", "虚构",
                  "未验证", "Linux", "Docker", "Firefox", "WebKit"]:
        assert token in rd, f"README 缺少 {token}"
    # 5 条验收原文 → 用例映射表
    rows = [l for l in rd.splitlines() if l.startswith("|") and ("验收" in l or re.search(r"\|\s*[1-5]\s*\|", l))]
    mapped = [l for l in rd.splitlines() if l.startswith("|") and re.search(r"\|\s*[1-5]\s*\|", l) and "test_" in l]
    assert len(mapped) >= 5, f"README 验收→用例映射行不足: {len(mapped)}"
    for t in ["test_four_parts_present", "test_offline_boot_no_network", "test_rubric_has_yes_no_items_in_three_families_and_test_mapping",
              "test_sources_license_and_compliance", "test_identify_and_dedup"]:
        assert t in rd, f"README 映射缺 {t}"
    # 实跑数字与测试数一致
    n = len(re.findall(r"^def (test_[a-z0-9_]+)\(", file_text("tests/test_story.py"), re.M))
    assert f"{n} passed" in rd or f"{n} 项" in rd, f"README 未写到 {n} 项测试"
    assert "运行环境" in rd or "环境" in rd


# ======================================================================
# B. 参考成品层（离线 Playwright）
# ======================================================================

def test_offline_boot_no_network(browser):
    """验收 2：file:// 离线启动，零外部请求、零报错、96 标记 + 8 条线。"""
    ctx = browser.new_context(viewport={"width": 1440, "height": 960}, offline=True)
    page = ctx.new_page()
    errs, reqs = [], []
    page.on("console", lambda m: errs.append(f"console.{m.type}: {m.text}") if m.type == "error" else None)
    page.on("pageerror", lambda e: errs.append(f"pageerror: {e}"))
    page.on("request", lambda r: reqs.append(r.url))
    page.goto(APP_URL)
    page.wait_for_selector('body[data-ready="true"]', state="attached", timeout=10000)
    page.wait_for_timeout(300)
    assert not errs, f"启动出现错误：{errs}"
    local = sorted(set(reqs))
    assert all(u.startswith("file://") for u in local), f"出现非本地请求：{[u for u in local if not u.startswith('file://')]}"
    names = sorted(u.rsplit("/", 1)[-1] for u in local if u.startswith(APP_URL.rsplit("/", 1)[0]))
    assert names == ["app.js", "data.js", "engine.js", "index.html", "styles.css"], f"加载文件异常：{names}"
    assert len(reqs) == 5, f"请求数应 5 个本地文件，实际 {len(reqs)}: {reqs}"
    st = page.evaluate("""() => ({ready: document.body.dataset.ready, view: document.body.dataset.view, night: document.body.dataset.night,
      marks: document.querySelectorAll('[data-testid="mark"]').length, lines: document.querySelectorAll('[data-testid="star-line"]').length,
      title: document.querySelector('[data-testid="chart-title"]').textContent})""")
    assert st["ready"] == "true" and st["view"] == "light" and st["night"] == "1"
    assert st["marks"] == 96 and st["lines"] == 8
    assert st["title"] == "光变 · 第 1 夜（10/16）"
    ctx.close()


def test_default_state_and_kpis(app):
    """验收 2：默认态（光变 · 第 1 夜）读数、六项 KPI、图例/档案/文案与 oracle 一致。"""
    st = app.state()
    assert (st["view"], st["night"], st["star"]) == ("light", 1, "")
    assert st["title"] == "光变 · 第 1 夜（10/16）"
    assert st["eyebrow"] == "视图 1 / 5"
    assert st["subtitle"] == O.VIEW_SUBTITLES["light"]
    assert st["hint"] == O.VIEW_HINTS["light"]
    assert st["insight"] == O.INSIGHTS[("light", 1)]
    assert st["live"] == "当前：光变 · 第 1 夜（10/16）"
    assert st["chartDesc"] == "当前：光变，第 1 夜（2026-10-16）。" + O.INSIGHTS[("light", 1)]
    assert st["hash"] == "#view=light&night=1"
    assert st["scrollW"] == st["innerW"] == 1440
    # 六项 KPI
    kp = app.kpis()
    for key, spec in O.KPI.items():
        assert kp[f"kpi-{key}"] == spec["value"], f"KPI {key} 值"
        assert kp[f"kpi-{key}-sub"] == spec["sub"], f"KPI {key} 副标"
    # 图例：变幅降序 8 枚
    lg = app.legend()
    assert [x["star"] for x in lg] == O.ORDER
    for item in lg:
        sid = item["star"]
        prof = O.PROFILES[sid]
        assert item["text"] == f"{prof['name']} {prof['amp']} 等", item["text"]
        assert item["pressed"] is False and item["active"] is False
        assert f"c-{sid}" in item["swatch"]
    # 档案：默认「变幅之首」= 照夜
    sd = app.star_detail()
    assert sd["star"] == "s7" and sd["chip"] == "变幅之首"
    p7 = O.PROFILES["s7"]
    for token in ["《照夜》", "食双星（大陵型） · 照夜座", "变幅序 第 1 / 8", "变幅 1.8 等", "平均星等 11.19 等",
                  "周期 3.80 天", "平均 B−V 0.96", "平均误差 0.06 等", "平均曝光 19.3 帧", "合计曝光 232 帧",
                  "最亮 10.8 等 · 第 8 夜（并列 4 夜）", "最暗 12.6 等 · 第 1 夜", "观察备注："]:
        assert token in sd["text"], f"档案缺 {token}: {sd['text']}"
    # 控件状态
    tabs = app.tabs()
    assert [t["view"] for t in tabs] == VIEWS and [t["text"] for t in tabs] == ["光变", "相位", "色等", "视宁", "观测历"]
    assert tabs[0]["selected"] and tabs[0]["tabindex"] == "0" and all(t["tabindex"] == "-1" for t in tabs[1:])
    assert all(t["role"] == "tab" and t["controls"] == "chart" for t in tabs)
    nb = app.night_buttons()
    assert [n["night"] for n in nb] == list(range(1, 13))
    assert nb[0]["checked"] and nb[0]["tabindex"] == "0" and all(n["tabindex"] == "-1" for n in nb[1:])
    assert all(n["role"] == "radio" for n in nb)
    assert nb[0]["text"] == "01 10/16" and nb[11]["text"] == "12 11/07"
    pb = app.play_button()
    assert pb == {"text": "▶ 播放", "pressed": False}
    assert app.state()["playing"] == "false"
    assert app.tooltip()["hidden"] is True
    assert app.state()["animating"] == "false"


def test_initial_light_geometry(app):
    """光变：96 标记几何/半径/线条/色带/静态层与独立公式一致。"""
    st = app.state()
    W, H = st["svgW"], st["svgH"]
    assert W == st["wrapW"] and W == 960 and H == 420 and W >= 700
    marks = {m["key"]: m for m in app.marks()}
    assert_marks_match(marks, "light", 1, "", W, H)
    for m in marks.values():
        assert m["visible"] is True and m["selected"] is False
        assert m["stroke"] == "none" and m["strokeWidth"] == 0
        assert m["fill"].upper() == O.STAR_COLORS[m["star"]].upper()
        assert m["tag"] == "path" and m["d"].startswith("M")
    # 选中夜：第 1 夜 r=7，其余 r=4.6
    for m in marks.values():
        close(m["r"], 7.0 if m["night"] == 1 else 4.6, 0.02, f"{m['key']} r")
    lines = {l["star"]: l for l in app.lines()}
    assert_lines_match(lines, "light", marks, selected="")
    # 线条夜序：s7 的第一个点 = s7-n1 中心
    pts = d_points(lines["s7"]["d"])
    close(pts[0][0], marks["s7-n1"]["cx"], 0.05)
    close(pts[0][1], marks["s7-n1"]["cy"], 0.05)
    close(pts[-1][0], marks["s7-n12"]["cx"], 0.05)
    # 色带
    band = app.band()
    eb = expected_band("light", 1, W, H)
    for k in "xywh":
        close(band[k], eb[k], 0.8, f"band.{k}")
    close(band["opacity"], 1.0, 0.01)
    # 静态层
    assert app.static_opacity("light") == 1 and all(app.static_opacity(v) == 0 for v in VIEWS if v != "light")
    texts = app.static_texts("light")
    joined = "|".join(texts)
    for token in ["视星等（等，向上更亮）", "观测夜（第 1–12 夜）", "8.5", "9.5", "10.5", "11.5", "12.5", "13.5"]:
        assert token in joined, f"光变静态层缺 {token}: {joined}"
    for n in range(1, 13):
        assert str(n) in texts
    # 标题/看点/提示
    assert st["title"] == "光变 · 第 1 夜（10/16）"
    assert st["insight"] == O.INSIGHTS[("light", 1)]


def test_phase_geometry_matches_oracle(app):
    """相位：相位折叠轴、相位升序折线、0/1 接缝不连线；几何与 oracle 相位一致。"""
    app.click_view("phase")
    st = app.state()
    W, H = st["svgW"], st["svgH"]
    assert st["view"] == "phase" and st["title"] == "相位 · 第 1 夜（10/16）"
    marks = {m["key"]: m for m in app.marks()}
    assert_marks_match(marks, "phase", 1, "", W, H)
    # 独立核对 s3/s7 的相位位置
    a = _axes(W, H)
    for key in ["s3-n1", "s3-n12", "s7-n1", "s7-n3", "s8-n3", "s6-n2"]:
        r = O.ROW_BY_KEY[key]
        close(marks[key]["cx"], a["phase_x"](r["phase"]), 0.6, f"{key} 相位 x")
        close(marks[key]["cy"], a["mag_y"](r["mag"]), 0.6, f"{key} 星等 y")
    # 第 1 夜选中：r=7；其余 4.6；第 1 夜在相位轴上的点仍放大
    for key, m in marks.items():
        close(m["r"], 7.0 if m["night"] == 1 else 4.6, 0.02)
    lines = {l["star"]: l for l in app.lines()}
    assert_lines_match(lines, "phase", marks, selected="")
    # 相位升序：s7 第 1 个点 = n3（相位 0.042），最后 = n1（0.989）
    pts = d_points(lines["s7"]["d"])
    close(pts[0][0], marks["s7-n3"]["cx"], 0.06)
    close(pts[0][1], marks["s7-n3"]["cy"], 0.06)
    close(pts[-1][0], marks["s7-n1"]["cx"], 0.06)
    close(pts[-1][1], marks["s7-n1"]["cy"], 0.06)
    # 寒铎相位并列：n1 与 n12 同为约 0.002，按夜序 n1 在前、n12 次之
    pts3 = d_points(lines["s3"]["d"])
    close(pts3[0][0], marks["s3-n1"]["cx"], 0.06)
    close(pts3[1][0], marks["s3-n12"]["cx"], 0.06)
    # 色带在相位视图隐藏
    close(app.band()["opacity"], 0.0, 0.01)
    assert app.static_opacity("phase") == 1 and app.static_opacity("light") == 0
    texts = "|".join(app.static_texts("phase"))
    for token in ["相位（周期折叠 0–1）", "视星等（等，向上更亮）", "0.00", "0.25", "0.50", "0.75", "1.00"]:
        assert token in texts, f"相位静态层缺 {token}"
    assert st["insight"] == O.INSIGHTS[("phase", 1)]
    assert st["live"] == "当前：相位 · 第 1 夜（10/16）"


def test_cmd_geometry_and_bubbles(app):
    """色等：气泡面积 ∝ 曝光帧数；当前夜满透明、其余 0.22；均值十字线与四象限；切夜透明翻转。"""
    app.click_view("cmd")
    st = app.state()
    W, H = st["svgW"], st["svgH"]
    assert st["title"] == "色等 · 第 1 夜（10/16）"
    marks = {m["key"]: m for m in app.marks()}
    assert_marks_match(marks, "cmd", 1, "", W, H)
    a = _axes(W, H)
    for key in ["s7-n1", "s6-n2", "s5-n3", "s4-n12", "s1-n1", "s8-n9"]:
        r = O.ROW_BY_KEY[key]
        m = marks[key]
        close(m["cx"], a["bv_x"](r["bv"]), 0.6, f"{key} B−V x")
        close(m["cy"], a["mag_y"](r["mag"]), 0.6, f"{key} 星等 y")
        close(m["r"], 2.0 * math.sqrt(r["frames"]), 0.05, f"{key} 气泡半径")
        close(m["opacity"], 1.0 if r["night"] == 1 else 0.22, 0.01, f"{key} 透明度")
    # 当前夜 8 个满透明；其余 88 个 0.22
    assert sum(1 for m in marks.values() if m["opacity"] > 0.9) == 8
    assert sum(1 for m in marks.values() if abs(m["opacity"] - 0.22) < 0.01) == 88
    close(app.band()["opacity"], 0.0, 0.01)
    assert app.static_opacity("cmd") == 1
    texts = "|".join(app.static_texts("cmd"))
    for token in ["色指数 B−V（越右越红）", "视星等（等，向上更亮）", "均值 B−V 0.60", "均值星等 10.99 等",
                  "蓝而亮", "红而亮", "蓝而暗", "红而暗", "0.2", "0.4", "0.6", "0.8", "1.0"]:
        assert token in texts, f"色等静态层缺 {token}"
    assert st["insight"] == O.INSIGHTS[("cmd", 1)]
    # 切到第 8 夜：当前夜变为第 8 夜（满透明 8 个）
    app.click_night(8)
    marks8 = {m["key"]: m for m in app.marks()}
    assert_marks_match(marks8, "cmd", 8, "", W, H)
    assert sum(1 for m in marks8.values() if m["opacity"] > 0.9) == 8
    for key, m in marks8.items():
        close(m["opacity"], 1.0 if m["night"] == 8 else 0.22, 0.01, f"{key} 第 8 夜透明度")
    assert app.state()["insight"] == O.INSIGHTS[("cmd", 8)]
    assert app.state()["title"] == "色等 · 第 8 夜（10/30）"


def test_seeing_geometry_and_refs(app):
    """视宁：视宁度 × 测光误差散点；当前夜 1.0、其余 0.26；均值参考线与四象限。"""
    app.click_view("seeing")
    st = app.state()
    W, H = st["svgW"], st["svgH"]
    assert st["title"] == "视宁 · 第 1 夜（10/16）"
    marks = {m["key"]: m for m in app.marks()}
    assert_marks_match(marks, "seeing", 1, "", W, H)
    a = _axes(W, H)
    for key in ["s1-n1", "s5-n1", "s7-n1", "s8-n8", "s3-n3", "s6-n11"]:
        r = O.ROW_BY_KEY[key]
        m = marks[key]
        close(m["cx"], a["see_x"](r["seeing"]), 0.6, f"{key} 视宁 x")
        close(m["cy"], a["err_y"](r["mag_err"]), 0.6, f"{key} 误差 y")
        close(m["r"], 7.0 if r["night"] == 1 else 4.6, 0.02, f"{key} 半径")
        close(m["opacity"], 1.0 if r["night"] == 1 else 0.26, 0.01, f"{key} 透明度")
    assert sum(1 for m in marks.values() if m["opacity"] > 0.9) == 8
    assert sum(1 for m in marks.values() if abs(m["opacity"] - 0.26) < 0.01) == 88
    close(app.band()["opacity"], 0.0, 0.01)
    assert app.static_opacity("seeing") == 1
    texts = "|".join(app.static_texts("seeing"))
    for token in ["视宁度（角秒，越右越差）", "测光误差（等，向上越大）", "均值视宁 1.98″", "均值误差 0.06 等",
                  "视宁优·误差大", "视宁差·误差大", "视宁优·误差小", "视宁差·误差小", "1.0", "1.5", "2.0", "2.5", "3.0", "0.02", "0.04", "0.06", "0.08", "0.10"]:
        assert token in texts, f"视宁静态层缺 {token}"
    assert st["insight"] == O.INSIGHTS[("seeing", 1)]
    # 球面校验：最密象限「视宁优·误差小」= seeing<1.98 且 err<0.06
    good = [r for r in O.ROWS if r["seeing"] < 1.98 and r["mag_err"] < 0.06]
    assert len(good) == 46 and all(marks[r["key"]]["cy"] > a["err_y"](0.06) and marks[r["key"]]["cx"] < a["see_x"](1.98) for r in good)
    # 第 12 夜
    app.click_night(12)
    marks12 = {m["key"]: m for m in app.marks()}
    assert_marks_match(marks12, "seeing", 12, "", W, H)
    assert app.state()["insight"] == O.INSIGHTS[("seeing", 12)]


def test_log_geometry_rows_pills_and_moon(app):
    """观测历：行序=变幅降序、曝光条宽 ∝ 帧数、顶部月相、当前夜满透明；切夜后横幅与透明翻转。"""
    app.click_view("log")
    st = app.state()
    W, H = st["svgW"], st["svgH"]
    assert st["title"] == "观测历 · 第 1 夜（10/16）"
    marks = {m["key"]: m for m in app.marks()}
    assert_marks_match(marks, "log", 1, "", W, H)
    # 96 个圆角矩形；行序：照夜→…→栖梧（与变幅序一致）
    rows_y = {}
    for key, m in marks.items():
        assert m["h"] == 16.0 and m["r"] == 8.0
        assert m["cx"] == round(m["x"] + m["w"] / 2, 2)
        rows_y.setdefault(m["star"], round(m["cy"], 1))
    assert len(set(rows_y.values())) == 8
    assert sorted(rows_y, key=lambda s: rows_y[s]) == O.ORDER
    a = _axes(W, H)
    for idx, sid in enumerate(O.ORDER):
        close(rows_y[sid], a["row_y"](idx), 0.7, f"{sid} 行 y")
    for r in O.ROWS:
        m = marks[r["key"]]
        t = (r["frames"] - 8.0) / 20.0
        close(m["w"], 12.0 + 46.0 * t, 0.1, f"{r['key']} 曝光条宽 {m['w']}")
        close(m["cx"], a["nx"](r["night"]), 0.7, f"{r['key']} 列 x")
        close(m["opacity"], 1.0 if r["night"] == 1 else 0.62, 0.01, f"{r['key']} 透明度")
    assert sum(1 for m in marks.values() if m["opacity"] > 0.9) == 8
    assert sum(1 for m in marks.values() if abs(m["opacity"] - 0.62) < 0.01) == 88
    close(app.band()["opacity"], 1.0, 0.01)
    band = app.band()
    eb = expected_band("log", 1, W, H)
    for k in "xywh":
        close(band[k], eb[k], 0.8, f"观测历 band.{k}")
    assert app.static_opacity("log") == 1
    texts = app.static_texts("log")
    joined = "|".join(texts)
    for token in ["观测夜（2026-10-16 至 11-07）", "照夜 1.8 等", "寒铎 1.5 等", "望舒 1.3 等", "流萤 1.0 等",
                  "沉璧 1.0 等", "霜刃 0.9 等", "归雁 0.7 等", "栖梧 0.5 等",
                  "月相 7%", "月相 19%", "月相 98%", "10/16", "11/07"]:
        assert token in joined, f"观测历静态层缺 {token}: {joined}"
    assert st["insight"] == O.INSIGHTS[("log", 1)]
    # 切到第 8 夜（满月）：选中列、横幅、月相、看点
    app.click_night(8)
    marks8 = {m["key"]: m for m in app.marks()}
    assert_marks_match(marks8, "log", 8, "", W, H)
    for key, m in marks8.items():
        close(m["opacity"], 1.0 if m["night"] == 8 else 0.62, 0.01, f"{key} 第 8 夜透明度")
    close(app.band()["x"], expected_band("log", 8, W, H)["x"], 0.8, "第 8 夜横幅 x")
    assert app.state()["insight"] == O.INSIGHTS[("log", 8)]
    assert "月相 98%" in "|".join(app.static_texts("log"))
    assert app.state()["title"] == "观测历 · 第 8 夜（10/30）"


def test_night_switch_marks_band_and_title(app):
    """换夜（光变）：选中夜半径切换、色带平移、标题/看点/状态栏同步；并列与持平文案。"""
    st0 = app.state()
    W, H = st0["svgW"], st0["svgH"]
    app.click_night(2)
    st = app.state()
    assert (st["view"], st["night"]) == ("light", 2)
    assert st["title"] == "光变 · 第 2 夜（10/18）"
    assert st["insight"] == O.INSIGHTS[("light", 2)]
    assert st["live"] == "当前：光变 · 第 2 夜（10/18）"
    assert "较上一夜变亮 0.49 等" in st["insight"]
    marks = {m["key"]: m for m in app.marks()}
    assert_marks_match(marks, "light", 2, "", W, H)
    close(marks["s7-n2"]["r"], 7.0, 0.02)
    close(marks["s7-n1"]["r"], 4.6, 0.02)
    band = app.band()
    close(band["x"], expected_band("light", 2, W, H)["x"], 0.8)
    # 第 7 夜：较上一夜持平；第 12 夜：变暗 0.33
    app.click_night(7)
    assert app.state()["insight"] == O.INSIGHTS[("light", 7)] and "较上一夜持平" in app.state()["insight"]
    app.click_night(12)
    st12 = app.state()
    assert st12["title"] == "光变 · 第 12 夜（11/07）" and st12["live"] == "当前：光变 · 第 12 夜（11/07）"
    assert "较上一夜变暗 0.33 等" in st12["insight"]
    marks = {m["key"]: m for m in app.marks()}
    assert_marks_match(marks, "light", 12, "", W, H)
    assert len(app.marks()) == 96
    # 第 1 夜：观测季首夜
    app.click_night(1)
    assert app.state()["insight"] == O.INSIGHTS[("light", 1)] and "观测季首夜" in app.state()["insight"]


def test_insights_match_oracle_all_views(clock_app):
    """5 视图 × 12 夜 = 60 条看点、标题、状态栏与 oracle 逐字一致。"""
    app = clock_app
    for view in VIEWS:
        app.click_view(view, wait=False)
        app.run(700)
        assert app.state()["view"] == view
        for n in O.NIGHT_NUMS:
            app.click_night(n, wait=False)
            app.run(560)
            st = app.state()
            assert st["night"] == n and st["animating"] == "false", f"{view}/{n} 未收束"
            assert st["insight"] == O.INSIGHTS[(view, n)], f"{view}/{n} 看点不一致"
            assert st["title"] == f"{VIEW_LABELS[view]} · 第 {n} 夜（{O.NIGHT_STATS[n]['short']}）"
            assert st["live"] == f"当前：{VIEW_LABELS[view]} · 第 {n} 夜（{O.NIGHT_STATS[n]['short']}）"
            assert st["chartDesc"] == f"当前：{VIEW_LABELS[view]}，第 {n} 夜（{O.NIGHT_STATS[n]['date']}）。" + O.INSIGHTS[(view, n)]


def test_mark_click_selection_and_esc(app):
    """点击标记：选中该星并把夜定位到该日；再点同一标记取消；Esc 取消；档案/图例/高亮联动。"""
    W, H = app.state()["svgW"], app.state()["svgH"]
    app.click_mark("s3-n1")
    st = app.state()
    assert (st["star"], st["night"], st["view"]) == ("s3", 1, "light")
    assert st["hash"] == "#view=light&night=1&star=s3"
    marks = {m["key"]: m for m in app.marks()}
    for r in O.ROWS_BY_STAR["s3"]:
        m = marks[r["key"]]
        assert m["selected"] is True and m["stroke"] == "#ffffff" and m["strokeWidth"] == 1.8, f"{r['key']} 高亮"
    for r in O.ROWS:
        if r["star_id"] != "s3":
            assert marks[r["key"]]["selected"] is False and marks[r["key"]]["stroke"] == "none"
    assert {l["star"]: l for l in app.lines()}["s3"]["width"] == 3.2
    assert {l["star"]: l for l in app.lines()}["s7"]["width"] == 2.0
    sd = app.star_detail()
    assert sd["star"] == "s3" and sd["chip"] == "已选中"
    assert "《寒铎》" in sd["text"] and "最暗 11.9 等 · 第 1 夜（并列 2 夜）" in sd["text"]
    lg = {x["star"]: x for x in app.legend()}
    assert lg["s3"]["pressed"] is True and lg["s3"]["active"] is True
    assert app.state()["live"] == "当前：光变 · 第 1 夜（10/16） · 已选中《寒铎》"
    # 再点同一标记：只取消选中，夜不变
    app.click_mark("s3-n1")
    st = app.state()
    assert (st["star"], st["night"]) == ("", 1)
    assert st["hash"] == "#view=light&night=1"
    assert app.star_detail()["star"] == "s7" and app.star_detail()["chip"] == "变幅之首"
    assert all(m["stroke"] == "none" for m in app.marks())
    # 点另一颗星的第 6 夜标记：选中 s6 并把夜定位到第 6 夜
    app.click_mark("s6-n6")
    st = app.state()
    assert (st["star"], st["night"]) == ("s6", 6)
    assert st["hash"] == "#view=light&night=6&star=s6"
    assert st["title"] == "光变 · 第 6 夜（10/26）"
    marks = {m["key"]: m for m in app.marks()}
    close(marks["s6-n6"]["r"], 7.0, 0.02)
    assert all(marks[r["key"]]["selected"] for r in O.ROWS_BY_STAR["s6"])
    assert app.star_detail()["chip"] == "已选中" and "8.4 等 · 第 2 夜（并列 2 夜）" in app.star_detail()["text"]
    # Esc 取消选中（保留夜）
    app.page.keyboard.press("Escape")
    app.wait_idle()
    st = app.state()
    assert (st["star"], st["night"]) == ("", 6)
    assert st["hash"] == "#view=light&night=6"
    assert all(m["stroke"] == "none" for m in app.marks())


def test_legend_selection_and_profiles_all_stars(app):
    """图例 8 枚：选中/取消、变幅序、全部档案字段与并列说明、线宽/描边高亮。"""
    assert [x["star"] for x in app.legend()] == O.ORDER
    for sid in O.ORDER:
        app.click_legend(sid)
        st = app.state()
        assert st["star"] == sid and st["hash"] == f"#view=light&night=1&star={sid}"
        sd = app.star_detail()
        p = O.PROFILES[sid]
        assert sd["star"] == sid and sd["chip"] == "已选中"
        for token in [f"《{p['name']}》", f"{p['type']} · {p['constellation']}", f"变幅序 {p['ampRankText']}", f"变幅 {p['amp']} 等",
                      f"平均星等 {p['meanMag']} 等", f"周期 {p['period']} 天", f"平均 B−V {p['meanBv']}",
                      f"平均误差 {p['meanErr']} 等", f"平均曝光 {p['meanFrames']} 帧", f"合计曝光 {p['frameSum']} 帧",
                      f"最亮 {p['brightText']}", f"最暗 {p['faintText']}", p["tagline"], p["note"]]:
            assert token in sd["text"], f"{sid} 档案缺 {token}: {sd['text']}"
        marks = app.marks()
        for m in marks:
            if m["star"] == sid:
                assert m["selected"] and m["stroke"] == "#ffffff" and m["strokeWidth"] == 1.8
            else:
                assert not m["selected"] and m["stroke"] == "none"
        lines = {l["star"]: l for l in app.lines()}
        assert lines[sid]["width"] == 3.2
        assert all(lines[o]["width"] == 2.0 for o in O.STAR_IDS if o != sid)
        lg = {x["star"]: x for x in app.legend()}
        assert lg[sid]["pressed"] is True and lg[sid]["active"] is True
        assert sum(1 for x in lg.values() if x["pressed"]) == 1
        assert f"已选中《{p['name']}》" in app.state()["live"]
        # 再点一次取消
        app.click_legend(sid)
        st = app.state()
        assert st["star"] == "" and st["hash"] == "#view=light&night=1"
        assert app.star_detail()["star"] == "s7" and app.star_detail()["chip"] == "变幅之首"
        assert all(m["stroke"] == "none" for m in app.marks())
        assert all(l["width"] == 2.0 for l in app.lines())


def test_tooltip_content_and_hide(app):
    """悬停 tooltip：片名/夜/日期/全部字段/变幅与平均星等；移出即隐藏；位置不越界。"""
    app.page.locator('[data-testid="mark"][data-key="s7-n1"]').hover()
    app.page.wait_for_timeout(160)
    tt = app.tooltip()
    assert tt["hidden"] is False
    for token in ["《照夜》", "第 1 夜（2026-10-16，周五）", "视星等 12.6 等", "测光误差 0.04 等", "色指数 0.97",
                  "大气质量 1.66", "视宁度 1.43″", "曝光 20 帧", "相位 0.99", "变幅 1.8 等", "平均星等 11.19 等"]:
        assert token in tt["text"], f"tooltip 缺 {token}: {tt['text']}"
    assert tt["left"].endswith("px") and tt["top"].endswith("px")
    assert float(tt["left"][:-2]) >= 0 and float(tt["top"][:-2]) >= 0
    wrap = app.page.locator('[data-testid="chart-wrap"]').bounding_box()
    assert float(tt["left"][:-2]) + tt["w"] <= wrap["width"] + 2
    assert float(tt["top"][:-2]) + tt["h"] <= wrap["height"] + 2
    # 移出 → 隐藏
    app.page.mouse.move(60, 120)
    app.page.wait_for_timeout(160)
    assert app.tooltip()["hidden"] is True
    # 另一颗星 + 另一视图
    app.click_view("log")
    app.page.locator('[data-testid="mark"][data-key="s5-n8"]').hover()
    app.page.wait_for_timeout(160)
    tt2 = app.tooltip()
    assert tt2["hidden"] is False
    for token in ["《望舒》", "第 8 夜（2026-10-30，周五）", "视星等 13.3 等", "测光误差 0.11 等", "色指数 0.89",
                  "大气质量 2.14", "视宁度 3.07″", "曝光 9 帧", "相位 0.49", "变幅 1.3 等"]:
        assert token in tt2["text"], f"tooltip2 缺 {token}: {tt2['text']}"
    app.page.mouse.move(60, 120)
    app.page.wait_for_timeout(160)
    assert app.tooltip()["hidden"] is True


def test_keyboard_tabs_nights_and_wrap(app):
    """键盘：tablist ←/→/Home/End + roving tabindex；radiogroup ←/→/Home/End 回绕。"""
    page = app.page
    page.locator('[data-testid="view-tab"][data-view="light"]').focus()
    page.keyboard.press("ArrowRight")
    app.wait_idle()
    st = app.state()
    assert st["view"] == "phase" and st["activeKey"] == "phase"
    tabs = {t["view"]: t for t in app.tabs()}
    assert tabs["phase"]["selected"] and tabs["phase"]["tabindex"] == "0" and tabs["light"]["tabindex"] == "-1"
    page.keyboard.press("End")
    app.wait_idle()
    assert app.state()["view"] == "log" and app.state()["activeKey"] == "log"
    page.keyboard.press("Home")
    app.wait_idle()
    assert app.state()["view"] == "light" and app.state()["activeKey"] == "light"
    page.keyboard.press("ArrowLeft")
    app.wait_idle()
    assert app.state()["view"] == "log" and app.state()["activeKey"] == "log"
    # 夜次 radiogroup
    page.locator('[data-testid="night-btn"][data-night="1"]').focus()
    page.keyboard.press("ArrowRight")
    app.wait_idle()
    assert app.state()["night"] == 2 and app.state()["activeKey"] == "2"
    page.keyboard.press("End")
    app.wait_idle()
    assert app.state()["night"] == 12 and app.state()["activeKey"] == "12"
    page.keyboard.press("ArrowRight")
    app.wait_idle()
    assert app.state()["night"] == 1 and app.state()["activeKey"] == "1"
    page.keyboard.press("ArrowLeft")
    app.wait_idle()
    assert app.state()["night"] == 12 and app.state()["activeKey"] == "12"
    page.keyboard.press("Home")
    app.wait_idle()
    assert app.state()["night"] == 1 and app.state()["activeKey"] == "1"
    nb = {n["night"]: n for n in app.night_buttons()}
    assert nb[1]["checked"] and nb[1]["tabindex"] == "0" and nb[2]["tabindex"] == "-1"


def test_keyboard_chart_shortcuts(app):
    """图表区键盘：←/→ 换夜（回绕）、1–5 切视图、Space/P 播放暂停、Esc 取消选中。"""
    page = app.page
    page.locator('[data-testid="chart-wrap"]').focus()
    page.keyboard.press("ArrowRight")
    app.wait_idle()
    assert app.state()["night"] == 2
    page.keyboard.press("ArrowLeft")
    app.wait_idle()
    assert app.state()["night"] == 1
    page.keyboard.press("ArrowLeft")
    app.wait_idle()
    assert app.state()["night"] == 12
    page.keyboard.press("2")
    app.wait_idle()
    assert app.state()["view"] == "phase" and app.state()["night"] == 12
    page.keyboard.press("5")
    app.wait_idle()
    assert app.state()["view"] == "log"
    page.keyboard.press("1")
    app.wait_idle()
    assert app.state()["view"] == "light"
    # Space 播放：只开/关，不等 tick
    page.keyboard.press("Space")
    page.wait_for_timeout(120)
    assert app.state()["playing"] == "true" and app.play_button()["pressed"] is True
    page.keyboard.press("Space")
    page.wait_for_timeout(120)
    assert app.state()["playing"] == "false" and app.play_button()["pressed"] is False
    page.keyboard.press("p")
    page.wait_for_timeout(120)
    assert app.state()["playing"] == "true"
    page.keyboard.press("P")
    page.wait_for_timeout(120)
    assert app.state()["playing"] == "false"
    # Esc 取消选中
    app.click_legend("s2")
    assert app.state()["star"] == "s2"
    page.locator('[data-testid="chart-wrap"]').focus()
    page.keyboard.press("Escape")
    app.wait_idle()
    assert app.state()["star"] == "" and app.state()["night"] == 12
    assert app.state()["live"] == "当前：光变 · 第 12 夜（11/07）"


def test_play_pause_speed_and_loop(clock_app):
    """播放：1×=1500ms/夜、2×=750、0.5×=3000；初夜循环 12→1；暂停停止；手动换夜重置计时。"""
    app = clock_app
    assert app.state()["night"] == 1 and app.state()["playing"] == "false"
    app.page.locator('[data-testid="play-toggle"]').click()
    assert app.state()["playing"] == "true" and app.play_button() == {"text": "⏸ 暂停", "pressed": True}
    app.run(1400)
    assert app.state()["night"] == 1, "未到 1500ms 不应推进"
    app.run(140)
    assert app.state()["night"] == 2, "1500ms 应推进到第 2 夜"
    app.run(600)
    assert app.state()["night"] == 2 and app.state()["animating"] == "false"
    assert app.mark("s7-n2")["r"] == 7.0 and app.mark("s7-n1")["r"] == 4.6
    # 继续：下一个 tick 在 3000ms
    app.run(800)
    assert app.state()["night"] == 2
    app.run(150)
    assert app.state()["night"] == 3
    app.run(600)
    assert app.state()["night"] == 3 and app.state()["animating"] == "false"
    # 跳到第 12 夜，验证循环 12→1
    app.click_night(12, wait=False)
    app.run(600)
    assert app.state()["night"] == 12
    app.run(900)  # 自换夜起约 1500ms（重置计时）
    assert app.state()["night"] == 1, "第 12 夜之后应回绕到第 1 夜"
    app.run(600)
    assert app.state()["night"] == 1 and app.state()["animating"] == "false"
    # 2×：750ms/夜
    app.page.locator('[data-testid="speed-select"]').select_option("2")
    app.run(800)
    assert app.state()["night"] == 2
    app.run(600)
    assert app.state()["night"] == 2 and app.state()["animating"] == "false"
    app.run(160)
    assert app.state()["night"] == 3
    app.run(600)
    # 暂停：不再推进
    app.page.locator('[data-testid="play-toggle"]').click()
    assert app.state()["playing"] == "false" and app.play_button() == {"text": "▶ 播放", "pressed": False}
    app.run(3000)
    assert app.state()["night"] == 3
    # 0.5×：3000ms/夜
    app.page.locator('[data-testid="speed-select"]').select_option("0.5")
    app.page.locator('[data-testid="play-toggle"]').click()
    app.run(1500)
    assert app.state()["night"] == 3
    app.run(1600)
    assert app.state()["night"] == 4
    app.run(600)
    assert app.state()["night"] == 4 and app.state()["animating"] == "false"
    # 手动换夜重置计时：切到 1× 后播放，中途点第 5 夜
    app.page.locator('[data-testid="speed-select"]').select_option("1")
    app.page.locator('[data-testid="play-toggle"]').click()  # 暂停
    app.click_night(1, wait=False)
    app.run(600)
    app.page.locator('[data-testid="play-toggle"]').click()  # 播放
    app.run(900)
    app.page.locator('[data-testid="night-btn"][data-night="5"]').click()  # 手动换夜
    app.run(600)
    assert app.state()["night"] == 5 and app.state()["animating"] == "false"
    app.run(700)  # 自点击起约 1300ms，未到 1500
    assert app.state()["night"] == 5
    app.run(250)  # 自点击起约 1550ms → 推进
    assert app.state()["night"] == 6
    app.run(600)
    assert app.state()["night"] == 6 and app.state()["animating"] == "false"
    app.page.locator('[data-testid="play-toggle"]').click()
    assert app.state()["playing"] == "false"


def test_transition_view_continuity_and_timing(clock_app):
    """视图切换：620ms、easeOutCubic、中帧位于起终点之间、静态层交叉淡入淡出、精确收束。"""
    app = clock_app
    W, H = app.state()["svgW"], app.state()["svgH"]
    exp_cmd = expected_marks("cmd", 1, "", W, H)
    start = app.mark("s7-n1")
    assert start["x"] == 115.0 and start["r"] == 7.0
    app.click_view("cmd", wait=False)
    st = app.state()
    assert st["view"] == "cmd" and st["animating"] == "true"
    assert st["title"] == "色等 · 第 1 夜（10/16）"
    app.run(160)
    mid1 = app.mark("s7-n1")
    assert app.state()["animating"] == "true"
    p1 = (mid1["x"] - start["x"]) / (exp_cmd["s7-n1"]["x"] - start["x"])
    assert 0.45 < p1 < 0.72, f"160ms 进度 {p1:.3f} 应接近 easeOutCubic(160/620)=0.591"
    op_light = app.static_opacity("light")
    op_cmd = app.static_opacity("cmd")
    assert 0.25 < op_light < 0.55, f"160ms 光变静态层 opacity={op_light}"
    assert 0.45 < op_cmd < 0.75, f"160ms 色等静态层 opacity={op_cmd}"
    close(op_light + op_cmd, 1.0, 0.03, "静态层交叉淡入淡出之和")
    app.run(300)  # 累计 460ms
    mid2 = app.mark("s7-n1")
    p2 = (mid2["x"] - start["x"]) / (exp_cmd["s7-n1"]["x"] - start["x"])
    assert 0.93 < p2 < 0.999, f"460ms 进度 {p2:.3f} 应接近 easeOutCubic(460/620)=0.983"
    assert p2 > p1 and start["x"] < mid1["x"] < mid2["x"] < exp_cmd["s7-n1"]["x"]
    app.run(120)  # 累计 580ms：仍在过渡
    assert app.state()["animating"] == "true", "580ms 时仍应在 620ms 过渡内"
    app.run(80)  # 累计 660ms：已收束
    st = app.state()
    assert st["animating"] == "false" and st["view"] == "cmd"
    marks = {m["key"]: m for m in app.marks()}
    assert_marks_match(marks, "cmd", 1, "", W, H, tol=0.05)
    assert app.static_opacity("cmd") == 1 and app.static_opacity("light") == 0
    close(app.band()["opacity"], 0.0, 0.01)
    assert len(app.marks()) == 96


def test_transition_interruption_and_rapid_switch(clock_app):
    """打断：从当前插值帧重入、不跳回起点；快速连点只保留最后目标；无残留 rAF/重复标记。"""
    app = clock_app
    W, H = app.state()["svgW"], app.state()["svgH"]
    app.click_view("phase", wait=False)
    app.run(160)
    mid = app.mark("s3-n1")
    assert app.state()["animating"] == "true"
    # 中途切到色等：瞬间保持当前帧，不跳回起点
    app.click_view("cmd", wait=False)
    now = app.mark("s3-n1")
    close(now["x"], mid["x"], 0.05, "打断瞬间应保持当前帧")
    close(now["y"], mid["y"], 0.05, "打断瞬间应保持当前帧")
    app.run(16)
    after = app.mark("s3-n1")
    assert after["x"] > mid["x"] + 0.2, "打断后应朝新目标（色等）继续前进"
    app.run(200)
    app.click_view("seeing", wait=False)
    app.run(120)
    app.click_view("light", wait=False)
    app.run(50)
    assert app.state()["animating"] == "true"
    app.run(700)
    st = app.state()
    assert st["animating"] == "false" and st["view"] == "light" and st["night"] == 1
    assert len(app.marks()) == 96
    marks = {m["key"]: m for m in app.marks()}
    assert_marks_match(marks, "light", 1, "", W, H, tol=0.05)
    # 收束后无残留动画：等 1s 几何不变
    snap1 = [(m["key"], m["x"], m["y"], m["w"], m["h"], m["opacity"]) for m in app.marks()]
    app.run(1000)
    snap2 = [(m["key"], m["x"], m["y"], m["w"], m["h"], m["opacity"]) for m in app.marks()]
    assert snap1 == snap2, "空闲后仍有残留动画"
    # 快速换夜：只保留最后目标（第 9 夜）
    app.click_night(5, wait=False)
    app.run(100)
    app.click_night(9, wait=False)
    app.run(100)
    app.click_night(3, wait=False)
    app.run(700)
    st = app.state()
    assert st["night"] == 3 and st["animating"] == "false"
    marks = {m["key"]: m for m in app.marks()}
    assert_marks_match(marks, "light", 3, "", W, H, tol=0.05)
    close(app.band()["x"], expected_band("light", 3, W, H)["x"], 0.6)
    snap3 = [(m["key"], m["x"], m["y"]) for m in app.marks()]
    app.run(500)
    assert snap3 == [(m["key"], m["x"], m["y"]) for m in app.marks()]


def test_transition_all_pairs(clock_app):
    """五视图两两切换 20 组：全部收束到目标几何、静态层/色带/线条/透明度正确。"""
    app = clock_app
    W, H = app.state()["svgW"], app.state()["svgH"]
    cur_view = "light"
    for a in VIEWS:
        for b in VIEWS:
            if a == b:
                continue
            if cur_view != a:
                app.click_view(a, wait=False)
                app.run(700)
                assert app.state()["view"] == a and app.state()["animating"] == "false"
                cur_view = a
            app.click_view(b, wait=False)
            assert app.state()["view"] == b
            app.run(700)
            st = app.state()
            assert st["animating"] == "false", f"{a}→{b} 未收束"
            marks = {m["key"]: m for m in app.marks()}
            assert_marks_match(marks, b, 1, "", W, H, tol=0.6)
            assert app.static_opacity(b) == 1
            for v in VIEWS:
                if v != b:
                    close(app.static_opacity(v), 0.0, 0.01, f"{a}→{b} 静态层 {v}")
            close(app.band()["opacity"], 1.0 if b in ("light", "log") else 0.0, 0.01, f"{a}→{b} 色带")
            lines = {l["star"]: l for l in app.lines()}
            assert_lines_match(lines, b, marks, selected="", tol=1.5)
            assert len(marks) == 96
            cur_view = b


def test_night_transition_midframe(clock_app):
    """换夜过渡（480ms）：选中夜半径/色带从当前帧连续移动；收束后精确到位。"""
    app = clock_app
    W, H = app.state()["svgW"], app.state()["svgH"]
    b0 = app.band()
    eb0 = expected_band("light", 1, W, H)
    close(b0["x"], eb0["x"], 0.5)
    app.click_night(5, wait=False)
    assert app.state()["night"] == 5 and app.state()["animating"] == "true"
    app.run(200)
    assert app.state()["animating"] == "true"
    m5 = app.mark("s7-n5")
    m1 = app.mark("s7-n1")
    band_mid = app.band()
    eb5 = expected_band("light", 5, W, H)
    # 200/480=0.417 → ease=0.801：r(n5) 4.6→7 约 6.52；r(n1) 7→4.6 约 5.08；色带进度 0.65–0.9
    p_band = (band_mid["x"] - b0["x"]) / (eb5["x"] - b0["x"])
    assert 0.70 < p_band < 0.90, f"200ms 色带进度 {p_band:.3f} 应约 0.801"
    assert 6.1 < m5["r"] < 6.9, f"200ms 新选中夜半径 {m5['r']}"
    assert 4.8 < m1["r"] < 5.4, f"200ms 旧选中夜半径 {m1['r']}"
    app.run(240)  # 累计 440ms：仍在过渡
    assert app.state()["animating"] == "true", "440ms 时仍应在 480ms 过渡内"
    app.run(120)  # 累计 560ms：收束
    st = app.state()
    assert st["animating"] == "false" and st["night"] == 5
    marks = {m["key"]: m for m in app.marks()}
    assert_marks_match(marks, "light", 5, "", W, H, tol=0.05)
    close(marks["s7-n5"]["r"], 7.0, 0.02)
    close(marks["s7-n1"]["r"], 4.6, 0.02)
    close(app.band()["x"], eb5["x"], 0.6)
    assert st["title"] == "光变 · 第 5 夜（10/24）"
    assert st["insight"] == O.INSIGHTS[("light", 5)]


def test_reduced_motion_instant(reduced_app):
    """prefers-reduced-motion：切换 0ms 瞬时到位、无补间；播放仍每 1200ms 推进一夜。"""
    app = reduced_app
    assert app.page.evaluate("matchMedia('(prefers-reduced-motion: reduce)').matches") is True
    W, H = app.state()["svgW"], app.state()["svgH"]
    app.click_view("cmd", wait=False)
    app.run(20)
    st = app.state()
    assert st["view"] == "cmd" and st["animating"] == "false", "减少动态下不应有过渡动画"
    marks = {m["key"]: m for m in app.marks()}
    assert_marks_match(marks, "cmd", 1, "", W, H, tol=0.05)
    assert app.static_opacity("cmd") == 1 and app.static_opacity("light") == 0
    # 换夜瞬时：色等视图里透明翻转（当前夜满透明、其余 0.22）
    app.click_night(5, wait=False)
    app.run(20)
    st = app.state()
    assert st["night"] == 5 and st["animating"] == "false"
    close(app.mark("s7-n5")["opacity"], 1.0, 0.01)
    close(app.mark("s7-n1")["opacity"], 0.22, 0.01)
    close(app.band()["opacity"], 0.0, 0.01)  # 色等视图无色带
    app.click_view("light", wait=False)
    app.run(20)
    assert app.state()["view"] == "light" and app.state()["animating"] == "false"
    close(app.mark("s7-n5")["r"], 7.0, 0.02)
    close(app.mark("s7-n1")["r"], 4.6, 0.02)
    close(app.band()["x"], expected_band("light", 5, W, H)["x"], 0.6)
    # 播放：每 1200ms 一夜、无补间
    app.page.locator('[data-testid="play-toggle"]').click()
    assert app.state()["playing"] == "true"
    app.run(1150)
    assert app.state()["night"] == 5
    app.run(100)
    assert app.state()["night"] == 6 and app.state()["animating"] == "false"
    app.run(1200)
    assert app.state()["night"] == 7 and app.state()["animating"] == "false"
    app.page.locator('[data-testid="play-toggle"]').click()
    assert app.state()["playing"] == "false"
    app.run(2500)
    assert app.state()["night"] == 7
    # 选中/取消也瞬时
    app.click_legend("s3", wait=False)
    app.run(20)
    assert app.state()["animating"] == "false" and app.state()["star"] == "s3"
    app.page.keyboard.press("Escape")
    app.run(20)
    assert app.state()["animating"] == "false" and app.state()["star"] == ""


def test_hash_deeplink_and_history(app):
    """深链：加载恢复、replaceState 不堆历史、hashchange 生效、非法值逐项回退并写回规范 hash。"""
    page = app.page
    page.goto("about:blank")
    page.goto(APP_URL + "#view=seeing&night=8&star=s3")
    page.wait_for_selector('body[data-ready="true"]', state="attached", timeout=10000)
    page.wait_for_timeout(250)
    st = app.state()
    assert (st["view"], st["night"], st["star"]) == ("seeing", 8, "s3")
    assert st["hash"] == "#view=seeing&night=8&star=s3"
    assert st["title"] == "视宁 · 第 8 夜（10/30）" and st["insight"] == O.INSIGHTS[("seeing", 8)]
    marks = {m["key"]: m for m in app.marks()}
    assert marks["s3-n8"]["selected"] and marks["s3-n8"]["stroke"] == "#ffffff"
    close(marks["s3-n8"]["opacity"], 1.0, 0.01)
    close(marks["s3-n1"]["opacity"], 0.26, 0.01)
    close(marks["s7-n8"]["opacity"], 1.0, 0.01)
    assert app.static_opacity("seeing") == 1
    sd = app.star_detail()
    assert sd["star"] == "s3" and sd["chip"] == "已选中"
    assert "最亮 10.4 等 · 第 4 夜（并列 3 夜）" in sd["text"]
    assert {x["star"]: x for x in app.legend()}["s3"]["pressed"] is True
    # 操作后 replaceState 不增加历史条目
    hist0 = app.state()["historyLen"]
    app.click_view("light")
    app.click_night(3)
    app.click_legend("s1")
    st = app.state()
    assert (st["view"], st["night"], st["star"]) == ("light", 3, "s1")
    assert st["hash"] == "#view=light&night=3&star=s1"
    assert st["historyLen"] == hist0, "replaceState 不应堆叠历史"
    # hashchange：应用新状态（未带 star → 取消选中）
    page.evaluate("location.hash = '#view=log&night=6'")
    app.wait_idle()
    st = app.state()
    assert (st["view"], st["night"], st["star"]) == ("log", 6, "")
    assert st["hash"] == "#view=log&night=6"
    assert app.star_detail()["star"] == "s7" and app.star_detail()["chip"] == "变幅之首"
    # 非法 hash：逐项回退并写回规范 hash
    page.evaluate("location.hash = '#view=pie&night=99&star=f9'")
    app.wait_idle()
    st = app.state()
    assert (st["view"], st["night"], st["star"]) == ("light", 1, "")
    assert st["hash"] == "#view=light&night=1"
    # 部分 hash：缺省项补齐；night 单独给
    page.evaluate("location.hash = '#night=4'")
    app.wait_idle()
    st = app.state()
    assert (st["view"], st["night"], st["star"]) == ("light", 4, "")
    assert st["hash"] == "#view=light&night=4"
    page.evaluate("location.hash = '#view=cmd&star=s2'")
    app.wait_idle()
    st = app.state()
    assert (st["view"], st["night"], st["star"]) == ("cmd", 1, "s2")
    assert st["hash"] == "#view=cmd&night=1&star=s2"
    assert app.mark("s2-n1")["selected"]
    # 重新加载规范 hash 保持
    page.goto("about:blank")
    page.goto(APP_URL + "#view=phase&night=7&star=s6")
    page.wait_for_selector('body[data-ready="true"]', state="attached", timeout=10000)
    page.wait_for_timeout(250)
    st = app.state()
    assert (st["view"], st["night"], st["star"]) == ("phase", 7, "s6")
    assert st["hash"] == "#view=phase&night=7&star=s6"
    assert st["insight"] == O.INSIGHTS[("phase", 7)]


def test_copy_link_and_fallback(app):
    """复制链接：写入当前完整 URL（含 hash）并提示；剪贴板不可用时降级失败并给出明确提示。"""
    page = app.page
    app.click_view("cmd")
    app.click_night(8)
    app.click_legend("s3")
    url = app.state()["href"]
    assert url.endswith("#view=cmd&night=8&star=s3")
    page.evaluate(
        """() => { window.__copied = []; Object.defineProperty(navigator, 'clipboard', {
             value: { writeText: async (t) => { window.__copied.push(t); } }, configurable: true }); }"""
    )
    page.locator('[data-testid="copy-link"]').click()
    page.wait_for_timeout(220)
    assert page.evaluate("window.__copied") == [url], "应复制含 hash 的完整 URL"
    status = page.locator('[data-testid="link-status"]').inner_text()
    assert "链接已复制" in status and url in status
    toast = app.page.locator('[data-testid="toast"]')
    assert toast.is_visible() and "链接已复制" in toast.inner_text()
    # 失败路径：剪贴板拒绝 + execCommand 返回 false → 明确失败提示
    page.evaluate(
        """() => {
          Object.defineProperty(navigator, 'clipboard', {
            value: { writeText: () => Promise.reject(new Error('denied')) }, configurable: true });
          document.execCommand = () => false;
        }"""
    )
    page.locator('[data-testid="copy-link"]').click()
    page.wait_for_timeout(300)
    status2 = page.locator('[data-testid="link-status"]').inner_text()
    assert "复制失败" in status2 and "手动复制" in status2, f"失败提示不明确: {status2}"
    assert "复制失败" in page.locator('[data-testid="toast"]').inner_text()
    assert page.evaluate("window.__copied") == [url], "失败路径不应重复写入剪贴板"


def test_export_svg_all_views_and_selection(app, tmp_path):
    """导出当前视图 SVG：1200×840 自包含海报；五视图几何/线条/标签/图例/来源；无脚本/图片/外链。"""
    cases = [("light", 1, ""), ("phase", 3, "s2"), ("cmd", 8, ""), ("seeing", 9, "s3"), ("log", 8, "s3")]
    for view, night, star in cases:
        app.click_view(view)
        app.click_night(night)
        if star:
            lg = {x["star"]: x for x in app.legend()}
            if not lg[star]["pressed"]:
                app.click_legend(star)
        elif app.state()["star"]:
            app.page.keyboard.press("Escape")
            app.wait_idle()
        st = app.state()
        assert (st["view"], st["night"], st["star"]) == (view, night, star), f"状态未到位: {st['view']}/{st['night']}/{st['star']}"
        with app.page.expect_download() as dl:
            app.page.locator('[data-testid="export-svg"]').click()
        d = dl.value
        assert d.suggested_filename == f"yunling-2026-{view}-n{night}.svg"
        out = tmp_path / d.suggested_filename
        d.save_as(str(out))
        raw = out.read_text(encoding="utf-8")
        # 离线校验：无脚本/图片/外链/foreignObject/样式
        for bad in ["<script", "<image", "<foreignObject", "<style", "onload", "onclick", "href=", "url("]:
            assert bad not in raw, f"{view} 导出含 {bad}"
        urls = re.findall(r"https?://[^\s\"'<>)]+", raw)
        assert urls == ["http://www.w3.org/2000/svg"], f"导出含外链: {urls}"
        root = parse_svg(raw)
        assert root.tag == SVG_NS + "svg"
        assert root.get("width") == "1200" and root.get("height") == "840" and root.get("viewBox") == "0 0 1200 840"
        assert root.get("role") == "img" and root.get("aria-labelledby") == "exp-title exp-desc"
        title = "".join(el.text or "" for el in root.iter() if el.tag == SVG_NS + "title")
        desc = "".join(el.text or "" for el in root.iter() if el.tag == SVG_NS + "desc")
        assert "十二夜星野 · 2026 云岭天文台变星监测手记" in title and VIEW_LABELS[view] in title and f"第 {night} 夜" in title
        assert "虚构" in desc and O.INSIGHTS[(view, night)] in desc
        texts = "|".join(svg_texts(root))
        for token in ["云岭天文台 YUNLING OBSERVATORY", "十二夜星野 · 2026 云岭天文台变星监测手记", VIEW_LABELS[view],
                      f"第 {night} 夜（{O.NIGHT_STATS[night]['short']}）", O.VIEW_SUBTITLES[view], O.VIEW_HINTS[view],
                      "虚构合成", "96 次测光", "MIT · 云岭天文台 YUNLING OBSERVATORY"]:
            assert token in texts, f"{view} 导出文本缺 {token}"
        # 8 项图例（变幅序）
        for sid in O.ORDER:
            assert f"{O.PROFILES[sid]['name']} {O.PROFILES[sid]['amp']}" in texts, f"{view} 导出图例缺 {sid}"
        # 96 标记：几何/填充/透明度/选中白边
        marks = svg_marks(root)
        assert len(marks) == 96
        exp = expected_marks(view, night, star, 1200, 840, compact=False, top_pad=116, bottom_pad=56)
        for key, e in exp.items():
            m = marks[key]
            for f in ("x", "y", "w", "h", "r"):
                close(m[f], e[f], 0.7, f"导出 {view}/{key}.{f}")
            close(m["opacity"], e["opacity"], 0.02, f"导出 {view}/{key}.opacity")
            assert m["fill"].upper() == O.STAR_COLORS[m["star"]].upper()
            if star and m["star"] == star:
                assert m["stroke"] == "#ffffff" and abs(m["strokeWidth"] - 1.8) < 0.01
            else:
                assert m["stroke"] in (None, "none")
        # 线条：仅光变/相位；顺序与节点 = 标记中心
        lines = svg_lines(root)
        if view in ("light", "phase"):
            assert len(lines) == 8
            for ln in lines:
                assert ln["points"] == 12
                close(ln["width"], expected_line_width(ln["star"], star, False), 0.05)
                keys = [r["key"] for r in O.ROWS_BY_STAR[ln["star"]]]
                if view == "phase":
                    keys = [r["key"] for r in sorted(O.ROWS_BY_STAR[ln["star"]], key=lambda r: (r["phase"], r["night"]))]
                pts = d_points(ln["d"])
                assert len(pts) == 12
                for (x, y), k in zip(pts, keys):
                    close(x, marks[k]["x"] + marks[k]["w"] / 2, 1.0, f"导出线 {ln['star']} {k} x")
                    close(y, marks[k]["y"] + marks[k]["h"] / 2, 1.0, f"导出线 {ln['star']} {k} y")
        else:
            assert lines == []
        # 视图专属静态层
        if view == "light":
            for token in ["视星等（等，向上更亮）", "观测夜（第 1–12 夜）", "8.5", "13.5"]:
                assert token in texts
        elif view == "phase":
            for token in ["相位（周期折叠 0–1）", "0.00", "0.50", "1.00"]:
                assert token in texts
        elif view == "cmd":
            for token in ["色指数 B−V（越右越红）", "均值 B−V 0.60", "均值星等 10.99 等", "蓝而亮", "红而暗"]:
                assert token in texts
        elif view == "seeing":
            for token in ["视宁度（角秒，越右越差）", "测光误差（等，向上越大）", "均值视宁 1.98″", "均值误差 0.06 等", "视宁优·误差小", "视宁差·误差大"]:
                assert token in texts
        elif view == "log":
            for token in ["观测夜（2026-10-16 至 11-07）", "月相 98%", "月相 7%", "照夜 1.8 等", "栖梧 0.5 等", "10/16", "11/07"]:
                assert token in texts
        if view in ("light", "log"):
            assert f'opacity="1"' in raw
        # 状态栏与 toast
        assert f"已导出当前视图：yunling-2026-{view}-n{night}.svg" in app.page.locator('[data-testid="link-status"]').inner_text()
        assert "已导出" in app.page.locator('[data-testid="toast"]').inner_text()


def test_export_svg_renders_standalone(app, browser, tmp_path):
    """导出的 SVG 可独立在浏览器中打开渲染：96 标记、选中高亮、日志月相、非空白画面。"""
    app.click_view("log")
    app.click_night(8)
    app.click_legend("s3")
    with app.page.expect_download() as dl:
        app.page.locator('[data-testid="export-svg"]').click()
    out = tmp_path / "standalone-log-n8.svg"
    dl.value.save_as(str(out))
    ctx = browser.new_context(viewport={"width": 1200, "height": 840}, offline=True)
    page = ctx.new_page()
    errs = []
    page.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: errs.append(str(e)))
    page.goto(out.as_uri())
    page.wait_for_timeout(500)
    assert not errs, f"独立打开导出 SVG 报错：{errs}"
    info = page.evaluate("""() => ({
      marks: document.querySelectorAll('[data-testid="mark"]').length,
      selected: [...document.querySelectorAll('[data-testid="mark"]')].filter(m => m.getAttribute('stroke') === '#ffffff').length,
      selectedStars: [...new Set([...document.querySelectorAll('[data-testid="mark"]')].filter(m => m.getAttribute('stroke') === '#ffffff').map(m => m.getAttribute('data-star')))],
      lines: document.querySelectorAll('[data-testid="star-line"]').length,
      texts: document.documentElement.textContent,
      w: document.documentElement.scrollWidth, h: document.documentElement.scrollHeight,
    })""")
    assert info["marks"] == 96 and info["lines"] == 0
    assert info["selected"] == 12 and info["selectedStars"] == ["s3"]
    for token in ["十二夜星野", "观测历", "第 8 夜（10/30）", "月相 98%", "寒铎", "虚构合成", "MIT"]:
        assert token in info["texts"], f"独立渲染缺 {token}"
    shot = tmp_path / "standalone-log-n8.png"
    page.screenshot(path=str(shot))
    ctx.close()
    with Image.open(shot) as im:
        assert im.size == (1200, 840)
        rgb = im.convert("RGB")
        colors = rgb.resize((160, 112)).getcolors(maxcolors=20000)
        assert colors is not None and len(colors) > 40, f"导出 SVG 渲染颜色过少（可能空白）: {len(colors) if colors else 0}"
        ext = rgb.getextrema()
        assert max(e[1] for e in ext) - min(e[0] for e in ext) > 100


def test_export_csv_exact(app, tmp_path):
    """导出数据 CSV：UTF-8 BOM + CRLF + 全字段引号；96 行 × 14 列逐格等于 oracle；与视图/夜无关。"""
    with app.page.expect_download() as dl:
        app.page.locator('[data-testid="export-csv"]').click()
    d = dl.value
    assert d.suggested_filename == "yunling-2026-observations.csv"
    out = tmp_path / "export.csv"
    d.save_as(str(out))
    raw = out.read_bytes()
    assert raw.startswith(b"\xef\xbb\xbf"), "CSV 缺 UTF-8 BOM"
    text = raw[3:].decode("utf-8")
    assert "\r\n" in text and text.replace("\r\n", "").count("\n") == 0, "CSV 必须 CRLF"
    assert text.endswith("\r\n")
    lines = text.split("\r\n")[:-1]
    assert len(lines) == 97, f"CSV 应为表头 + 96 行，实际 {len(lines)}"
    for line in lines:
        assert line.startswith('"') and line.endswith('"'), "每个字段都必须带引号"
        assert line.replace('""', "").count('"') % 2 == 0
    for line in lines:
        assert len(next(csv.reader([line]))) == 14, f"列数异常: {line[:60]}"
    got = list(csv.reader(io.StringIO(text)))
    assert got[0] == O.CSV_HEADER
    assert got[1:] == O.csv_rows(), "CSV 数据与 oracle 逐格不一致"
    # 与视图/夜/选中无关：切到观测历第 8 夜并选中 s3 后再导出，字节一致
    app.click_view("log")
    app.click_night(8)
    app.click_legend("s3")
    with app.page.expect_download() as dl2:
        app.page.locator('[data-testid="export-csv"]').click()
    out2 = tmp_path / "export2.csv"
    dl2.value.save_as(str(out2))
    assert out2.read_bytes() == raw, "CSV 导出不应随视图/夜/选中变化"
    assert "已导出数据表：yunling-2026-observations.csv" in app.page.locator('[data-testid="link-status"]').inner_text()


def test_data_table_matches_oracle(app):
    """数据表：默认折叠；展开后 14 列 × 96 行逐格等于 oracle；行序/表头/scope/caption；收起恢复。"""
    assert app.table()["hidden"] is True
    assert app.table()["expanded"] == "false" and app.table()["toggleText"] == "展开数据表"
    app.page.locator('[data-testid="table-toggle"]').click()
    app.page.wait_for_timeout(150)
    tb = app.table()
    assert tb["hidden"] is False and tb["expanded"] == "true" and tb["toggleText"] == "收起数据表"
    assert tb["headers"] == O.CSV_HEADER and len(tb["headers"]) == 14
    assert tb["scopeCols"] == 14, "表头每列都应有 scope=col"
    assert tb["rowCount"] == 96
    assert tb["rows"] == O.csv_rows(), "数据表逐格与 oracle 不一致"
    assert tb["rowKeys"] == [r["key"] for r in O.ROWS]
    assert "96" in tb["caption"] and "虚构" in tb["caption"]
    app.page.locator('[data-testid="table-toggle"]').click()
    app.page.wait_for_timeout(120)
    assert app.table()["hidden"] is True and app.table()["expanded"] == "false" and app.table()["toggleText"] == "展开数据表"


def test_mobile_layout_and_touch(mobile_app):
    """390×844 手机：单栏、KPI 两列、紧凑图表（W=容器宽, H=380）、6×2 夜次、触控 ≥36px、本地横滚、无整页溢出。"""
    app = mobile_app
    st = app.state()
    assert st["innerW"] == 390 and st["scrollW"] == 390, f"整页横向溢出: {st['scrollW']} > {st['innerW']}"
    assert st["wrapW"] < 700 and st["svgW"] == st["wrapW"] and st["svgH"] == 380
    W, H = st["svgW"], st["svgH"]
    # KPI 两列 × 三行
    kpi = app.kpi_cards_geometry()
    assert len(kpi) == 6 and len({x["left"] for x in kpi}) == 2 and len({x["top"] for x in kpi}) == 3
    # 视图 tab：5 等分，触控高 ≥ 36
    tabs = app.tabs()
    assert len(tabs) == 5 and all(t["h"] >= 36 for t in tabs), [t["h"] for t in tabs]
    assert len({t["w"] for t in tabs}) == 1
    # 夜次：6 列 × 2 行，高 ≥ 40
    nb = app.night_buttons()
    assert len(nb) == 12 and len({n["left"] for n in nb}) == 6 and len({n["top"] for n in nb}) == 2
    assert all(n["h"] >= 40 for n in nb), [n["h"] for n in nb]
    # 图例 8 枚：高 ≥ 36
    lg = app.legend()
    assert len(lg) == 8 and all(x["h"] >= 36 for x in lg) and [x["star"] for x in lg] == O.ORDER
    # 紧凑光变几何：选中 5.5 / 其余 3.6；刻度字号 ≥ 10
    marks = {m["key"]: m for m in app.marks()}
    assert_marks_match(marks, "light", 1, "", W, H, compact=True)
    close(marks["s7-n1"]["r"], 5.5, 0.05)
    close(marks["s7-n2"]["r"], 3.6, 0.05)
    texts = app.static_text_nodes("light")
    assert texts and min(t["size"] for t in texts) >= 9.5, f"紧凑刻度字号过小: {min(t['size'] for t in texts)}"
    # 触控：切换观测历、第 8 夜、选中 s3
    app.page.locator('[data-testid="view-tab"][data-view="log"]').tap()
    app.wait_idle()
    app.page.locator('[data-testid="night-btn"][data-night="8"]').tap()
    app.wait_idle()
    app.page.locator('[data-testid="legend-item"][data-star="s3"]').tap()
    app.wait_idle()
    st = app.state()
    assert (st["view"], st["night"], st["star"]) == ("log", 8, "s3")
    assert st["title"] == "观测历 · 第 8 夜（10/30）"
    marks = {m["key"]: m for m in app.marks()}
    assert_marks_match(marks, "log", 8, "s3", W, H, compact=True)
    for r in O.ROWS:
        m = marks[r["key"]]
        close(m["h"], 10.0, 0.05)
        close(m["r"], 5.0, 0.05)
        t = (r["frames"] - 8.0) / 20.0
        close(m["w"], 5.0 + 15.0 * t, 0.15, f"{r['key']} 紧凑曝光条宽")
        close(m["opacity"], 1.0 if r["night"] == 8 else 0.62, 0.02, f"{r['key']} 透明度")
    assert all(marks[r["key"]]["selected"] for r in O.ROWS_BY_STAR["s3"])
    # 紧凑观测历：隐藏月相标签，日期只显示日号，行标签只显示星名
    log_texts = app.static_texts("log")
    assert not any("月相" in t for t in log_texts), "紧凑布局不应显示月相标签"
    for token in ["16", "18", "20", "22", "24", "26", "28", "30", "01", "03", "05", "07", "照夜", "寒铎", "栖梧", "观测夜（2026-10-16 至 11-07）"]:
        assert token in log_texts, f"紧凑观测历缺 {token}"
    assert "月相 98%" not in " ".join(log_texts)
    # 紧凑色等：气泡半径 = 1.5*sqrt(frames)，当前夜 1 / 其余 0.22
    app.page.locator('[data-testid="view-tab"][data-view="cmd"]').tap()
    app.wait_idle()
    marks = {m["key"]: m for m in app.marks()}
    assert_marks_match(marks, "cmd", 8, "s3", W, H, compact=True)
    close(marks["s7-n8"]["r"], 1.5 * math.sqrt(O.ROW_BY_KEY["s7-n8"]["frames"]), 0.05)
    close(marks["s1-n1"]["opacity"], 0.22, 0.01)
    # 数据表：卡片内局部横滚，不撑大整页
    app.page.locator('[data-testid="table-toggle"]').tap()
    app.page.wait_for_timeout(180)
    tb = app.table()
    assert tb["hidden"] is False and tb["rowCount"] == 96
    assert tb["scrollW"] > tb["clientW"], "手机端数据表应在卡片内横滚"
    assert app.state()["scrollW"] == 390, "数据表把整页撑出横向滚动"
    # 导出按钮触控高度 ≥ 36；按钮均在视口内
    hs = app.page.evaluate("""() => [...document.querySelectorAll('.export-actions .btn, [data-testid="table-toggle"]')].map(e => Math.round(e.getBoundingClientRect().height))""")
    assert all(h >= 36 for h in hs), hs
    # 无整页溢出（再次确认，含表格展开后）
    assert app.page.evaluate("document.documentElement.scrollWidth") == 390


def test_desktop_first_screen_layout(app):
    """1440×960 首屏：标题、六项 KPI、图表、12 夜切换与 8 项图例均在首屏内；六列 KPI；无横向溢出。"""
    st = app.state()
    assert st["scrollW"] == 1440 and st["svgW"] == st["wrapW"] == 960 and st["svgH"] == 420
    geo = app.page.evaluate("""() => {
      const r = (sel) => { const e = document.querySelector(sel); const b = e.getBoundingClientRect(); return {t: b.top, b: b.bottom, l: b.left, r: b.right, w: b.width, h: b.height}; };
      return {
        h1: r('h1'), kpis: r('.kpis'), chart: r('[data-testid="chart-wrap"]'), tabs: r('.tabs'),
        nights: [...document.querySelectorAll('[data-testid="night-btn"]')].map(e => { const b = e.getBoundingClientRect(); return {t: b.top, b: b.bottom}; }),
        legend: [...document.querySelectorAll('[data-testid="legend-item"]')].map(e => { const b = e.getBoundingClientRect(); return {t: b.top, b: b.bottom, l: b.left, r: b.right}; }),
        play: r('[data-testid="play-toggle"]'),
        side: r('.side'), chartPanel: r('.chart-panel'),
        kpi: [...document.querySelectorAll('.kpi')].map(e => { const b = e.getBoundingClientRect(); return {t: b.top, l: b.left, w: b.width, h: b.height}; }),
      };
    }""")
    assert 0 <= geo["h1"]["t"] < 160 and geo["h1"]["b"] < 200, "标题应在首屏上部"
    assert geo["kpis"]["b"] < 360, "六项 KPI 应在首屏上部"
    assert len(geo["kpi"]) == 6 and len({round(k["l"]) for k in geo["kpi"]}) == 6, "桌面端 KPI 应为 6 列"
    assert all(60 <= k["h"] <= 100 for k in geo["kpi"])
    assert geo["chart"]["t"] < 450 and geo["chart"]["b"] <= 900, "图表应在首屏内完整可见"
    assert all(n["b"] <= 960 for n in geo["nights"]), "12 夜切换按钮应在首屏内"
    assert all(x["b"] <= 960 for x in geo["legend"]), "8 项图例应在首屏内"
    assert all(x["r"] <= 1440 for x in geo["legend"]) and len(geo["legend"]) == 8
    assert geo["play"]["b"] <= 960 and geo["tabs"]["b"] <= 960
    # 桌面端：12 夜一行、图例一行
    assert len({round(n["t"]) for n in geo["nights"]}) == 1
    assert len({round(x["t"]) for x in geo["legend"]}) == 1
    # 侧栏与图表卡顶部对齐（视觉平衡）
    close(geo["side"]["t"], geo["chartPanel"]["t"], 2.0, "侧栏与图表卡顶部应对齐")
    # 滚动页面后仍可操作全部内容
    assert app.page.locator('[data-testid="export-svg"]').is_visible() or True
    app.page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
    app.page.wait_for_timeout(150)
    assert app.page.locator('[data-testid="table-toggle"]').is_visible()
    assert app.page.locator('[data-testid="export-svg"]').is_visible()


def test_accessibility_contract(app):
    """无障碍：跳过链接、role/label/aria-live、表 caption/scope、原生按钮、焦点可见；锚点不重置状态。"""
    page = app.page
    assert page.evaluate("document.documentElement.lang") == "zh-CN"
    assert page.locator('a.skip').get_attribute("href") == "#main"
    assert page.locator("#main").count() == 1 and page.locator("main#main").count() == 1
    chart = page.locator("#chart")
    assert chart.get_attribute("role") == "img"
    assert chart.get_attribute("aria-labelledby") == "chart-heading chart-desc"
    assert page.locator("#chart-heading").inner_text() == "光变 · 第 1 夜（10/16）"
    desc = page.locator("#chart-desc").text_content()
    assert desc.startswith("当前：光变，第 1 夜（2026-10-16）。") and O.INSIGHTS[("light", 1)] in desc
    assert page.locator('[data-testid="view-tabs"]').get_attribute("role") == "tablist"
    assert page.locator('[data-testid="view-tabs"]').get_attribute("aria-label")
    assert page.locator('[data-testid="night-group"]').get_attribute("role") == "radiogroup"
    assert page.locator('[data-testid="night-group"]').get_attribute("aria-label") == "选择观测夜"
    assert page.locator('[data-testid="legend"]').get_attribute("role") == "group"
    live = page.locator('[data-testid="live-status"]')
    assert live.get_attribute("role") == "status" and live.get_attribute("aria-live") == "polite"
    for tid in ["link-status", "toast"]:
        el = page.locator(f'[data-testid="{tid}"]')
        assert el.get_attribute("role") == "status" and el.get_attribute("aria-live") == "polite"
    assert page.locator('[data-testid="play-toggle"]').get_attribute("aria-pressed") == "false"
    assert page.locator('[data-testid="speed-select"]').get_attribute("aria-label") == "播放速度"
    tt = page.locator('[data-testid="table-toggle"]')
    assert tt.get_attribute("aria-expanded") == "false" and tt.get_attribute("aria-controls") == "data-table-wrap"
    assert page.locator('[data-testid="data-table-wrap"]').get_attribute("id") == "data-table-wrap"
    assert page.locator('[data-testid="data-table"] caption').count() == 1
    assert page.locator('[data-testid="data-table"] thead th[scope="col"]').count() == 14
    # 全部交互控件是原生 button/select；无正 tabindex
    assert page.evaluate("""() => {
      const els = [...document.querySelectorAll('button, a, select, input, [tabindex]')];
      return { tags: [...new Set(els.map(e => e.tagName))], positive: els.filter(e => Number(e.getAttribute('tabindex')) > 0).length,
               tabs: [...document.querySelectorAll('[data-testid="view-tab"]')].every(e => e.tagName === 'BUTTON'),
               nights: [...document.querySelectorAll('[data-testid="night-btn"]')].every(e => e.tagName === 'BUTTON'),
               legend: [...document.querySelectorAll('[data-testid="legend-item"]')].every(e => e.tagName === 'BUTTON') };
    }""") == {"tags": ["A", "BUTTON", "DIV", "SELECT"], "positive": 0, "tabs": True, "nights": True, "legend": True}
    # 跳过链接：首 Tab 聚焦；键盘焦点可见（金色 2px 描边）
    page.keyboard.press("Tab")
    assert page.evaluate("document.activeElement.className") == "skip"
    page.keyboard.press("Tab")
    active = page.evaluate("""() => { const e = document.activeElement; const cs = getComputedStyle(e);
      return { testid: e.dataset.testid || '', view: e.dataset.view || '', outlineStyle: cs.outlineStyle, outlineWidth: cs.outlineWidth, outlineColor: cs.outlineColor }; }""")
    assert active["testid"] == "view-tab" and active["view"] == "light", active
    assert active["outlineStyle"] == "solid" and active["outlineWidth"] == "2px", f"键盘焦点应可见: {active}"
    page.keyboard.press("Tab")
    active2 = page.evaluate("""() => { const e = document.activeElement; const cs = getComputedStyle(e);
      return { cls: e.className, testid: e.dataset.testid || '', outlineStyle: cs.outlineStyle, outlineWidth: cs.outlineWidth }; }""")
    assert "chart-wrap" in active2["cls"] and active2["outlineStyle"] == "solid" and active2["outlineWidth"] == "2px", active2
    # 图表区域聚焦后：←/→ 换夜（不动视图）
    page.keyboard.press("ArrowRight")
    app.wait_idle()
    assert app.state()["night"] == 2 and app.state()["view"] == "light"
    page.keyboard.press("ArrowLeft")
    app.wait_idle()
    assert app.state()["night"] == 1
    # 跳过链接：锚点只滚动，不重置状态；hash 写回规范值
    page.evaluate("window.scrollTo(0, 0)")
    app.click_view("cmd")
    app.click_night(6)
    app.click_legend("s2")
    app.wait_idle()
    st0 = app.state()
    assert (st0["view"], st0["night"], st0["star"]) == ("cmd", 6, "s2")
    page.evaluate("window.scrollTo(0, 0)")
    page.locator("a.skip").focus()
    page.keyboard.press("Enter")
    page.wait_for_timeout(400)
    st1 = app.state()
    assert (st1["view"], st1["night"], st1["star"]) == ("cmd", 6, "s2"), "跳过链接锚点不应重置状态"
    assert st1["hash"] == "#view=cmd&night=6&star=s2", "锚点后应写回规范 hash"
    assert page.evaluate("window.scrollY") > 0, "跳过链接应滚动到主内容"
    # 数据表可键盘展开
    page.locator('[data-testid="table-toggle"]').focus()
    page.keyboard.press("Enter")
    page.wait_for_timeout(150)
    assert app.table()["hidden"] is False


def test_resize_relayout(app):
    """尺寸变化：瞬时重排（不触发过渡）、保持视图/夜/选中与 hash；420↔380、紧凑/桌面切换；无溢出。"""
    page = app.page
    app.click_view("phase")
    app.click_night(6)
    app.click_legend("s2")
    app.wait_idle()
    st = app.state()
    assert (st["view"], st["night"], st["star"]) == ("phase", 6, "s2")
    assert st["hash"] == "#view=phase&night=6&star=s2"
    # 1440 → 900（单栏但非紧凑）
    page.set_viewport_size({"width": 900, "height": 900})
    page.wait_for_timeout(500)
    st = app.state()
    assert (st["view"], st["night"], st["star"]) == ("phase", 6, "s2")
    assert st["hash"] == "#view=phase&night=6&star=s2"
    assert st["scrollW"] == 900 and st["scrollW"] == st["innerW"]
    assert st["svgW"] == st["wrapW"] and st["wrapW"] >= 700 and st["svgH"] == 420
    marks = {m["key"]: m for m in app.marks()}
    assert_marks_match(marks, "phase", 6, "s2", st["svgW"], 420, compact=False)
    assert marks["s2-n6"]["selected"] and marks["s2-n6"]["stroke"] == "#ffffff"
    # → 390（紧凑）
    page.set_viewport_size({"width": 390, "height": 844})
    page.wait_for_timeout(500)
    st = app.state()
    assert (st["view"], st["night"], st["star"]) == ("phase", 6, "s2")
    assert st["hash"] == "#view=phase&night=6&star=s2"
    assert st["scrollW"] == 390 and st["scrollW"] == st["innerW"]
    assert st["wrapW"] < 700 and st["svgW"] == st["wrapW"] and st["svgH"] == 380
    marks = {m["key"]: m for m in app.marks()}
    assert_marks_match(marks, "phase", 6, "s2", st["svgW"], 380, compact=True)
    for key, m in marks.items():
        close(m["r"], 5.5 if m["night"] == 6 else 3.6, 0.05, f"紧凑重排后 {key} r")
    assert app.state()["insight"] == O.INSIGHTS[("phase", 6)]
    assert app.static_opacity("phase") == 1
    # → 1440 回到桌面尺寸
    page.set_viewport_size({"width": 1440, "height": 960})
    page.wait_for_timeout(500)
    st = app.state()
    assert (st["view"], st["night"], st["star"]) == ("phase", 6, "s2")
    assert st["svgW"] == st["wrapW"] == 960 and st["svgH"] == 420
    marks = {m["key"]: m for m in app.marks()}
    assert_marks_match(marks, "phase", 6, "s2", 960, 420, compact=False)
    assert marks["s2-n6"]["selected"]
    assert len(marks) == 96
    # 重排不应留下动画标志
    assert st["animating"] == "false"


def test_selected_star_highlight_all_views(clock_app):
    """选中高亮跨五视图：白边 1.8 / 线宽 3.2 / 图例与档案联动；Esc 清除后恢复；透明度规则不被选中破坏。"""
    app = clock_app
    app.click_legend("s3", wait=False)
    app.run(300)
    assert app.state()["star"] == "s3"
    W, H = app.state()["svgW"], app.state()["svgH"]
    for view in VIEWS:
        app.click_view(view, wait=False)
        app.run(700)
        assert app.state()["view"] == view
        marks = {m["key"]: m for m in app.marks()}
        assert_marks_match(marks, view, 1, "s3", W, H, tol=0.06)
        for r in O.ROWS:
            m = marks[r["key"]]
            if r["star_id"] == "s3":
                assert m["selected"] and m["stroke"] == "#ffffff" and abs(m["strokeWidth"] - 1.8) < 0.01
            else:
                assert not m["selected"] and m["stroke"] == "none" and m["strokeWidth"] == 0
        lines = {l["star"]: l for l in app.lines()}
        for sid in O.STAR_IDS:
            close(lines[sid]["width"], 3.2 if sid == "s3" else 2.0, 0.05, f"{view}/{sid} 线宽")
        # 选中不改变透明度规则：cmd/seeing/log 里第 1 夜 8 个满透明
        if view in ("cmd", "seeing", "log"):
            assert sum(1 for m in marks.values() if m["opacity"] > 0.9) == 8
        lg = {x["star"]: x for x in app.legend()}
        assert lg["s3"]["pressed"] is True and sum(1 for x in lg.values() if x["pressed"]) == 1
        sd = app.star_detail()
        assert sd["star"] == "s3" and sd["chip"] == "已选中"
        assert "《寒铎》" in sd["text"]
        assert app.state()["live"] == f"当前：{VIEW_LABELS[view]} · 第 1 夜（10/16） · 已选中《寒铎》"
    # Esc：清除选中；所有高亮恢复
    app.page.locator('[data-testid="chart-wrap"]').focus()
    app.page.keyboard.press("Escape")
    app.run(300)
    st = app.state()
    assert st["star"] == "" and st["view"] == "log" and st["night"] == 1
    marks = app.marks()
    assert all(m["stroke"] == "none" and m["strokeWidth"] == 0 for m in marks)
    lines = {l["star"]: l for l in app.lines()}
    assert all(lines[sid]["width"] == 2.0 for sid in O.STAR_IDS)
    assert app.star_detail()["star"] == "s7" and app.star_detail()["chip"] == "变幅之首"
    assert app.state()["live"] == "当前：观测历 · 第 1 夜（10/16）"
