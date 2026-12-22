# -*- coding: utf-8 -*-
"""十二夜星野 —— 独立复算 oracle。

只读 `input/data/` 的原始字段（stars.json / meta.json / observations.csv），
**不引用 `reference/` 的任何代码**，独立复算全部派生口径：
相位折叠、变幅、最亮/最暗（含并列取较早夜）、均值、变幅序、象限计数、
五视图看点文案、档案字段、CSV/数据表逐格期望、KPI 与布局标尺常量。

测试（tests/test_story.py）用本模块与参考成品逐项对账；
`tests/dump_oracle.py` 把本模块结果写成 `evidence/oracle.txt`。
"""
from __future__ import annotations

import csv
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "input" / "data"

# ---------------------------------------------------------------------------
# 口径与布局常量（与 brief.md §4、tokens.json 一致；测试据此独立推导几何）
# ---------------------------------------------------------------------------

VIEWS = ["light", "phase", "cmd", "seeing", "log"]
VIEW_LABELS = {"light": "光变", "phase": "相位", "cmd": "色等", "seeing": "视宁", "log": "观测历"}

MAG_TOP = 8.0          # 纵轴最上（最亮）：视星等 8.0 等
MAG_BOT = 14.5         # 纵轴最下（最暗）：视星等 14.5 等
BV_MIN, BV_MAX = 0.15, 1.10
SEEING_MIN, SEEING_MAX = 0.95, 3.25
ERR_MIN, ERR_MAX = 0.00, 0.13

LAYOUT = {
    "margin": {"desktop": {"L": 112, "R": 28, "T": 46, "B": 56}, "compact": {"L": 44, "R": 14, "T": 36, "B": 48}},
    "height": {"desktop": 420, "compact": 380},
    "compact_breakpoint": 700,
    "export": {"W": 1200, "H": 840, "topPad": 116, "bottomPad": 56},
    "col_inset": 10,           # 12 夜/相位轴两端各留 10px
    "night_step": 1,
    "phase_x_pad": 10,
    "bubble_r": {"desktop": 2.0, "compact": 1.5},
    "dot_r": {"desktop": {"selected": 7.0, "normal": 4.6}, "compact": {"selected": 5.5, "normal": 3.6}},
    "log": {
        "h": {"desktop": 16.0, "compact": 10.0},
        "w": {"desktop": {"base": 12.0, "span": 46.0}, "compact": {"base": 5.0, "span": 15.0}},
        "t_norm": {"min_frames": 8.0, "span_frames": 20.0},
    },
    "band": {"half_frac": 0.36, "inset_y": 6.0},
    "line_width": {"desktop": {"selected": 3.2, "normal": 2.0}, "compact": {"selected": 2.6, "normal": 1.7}},
}

# 动效与导出契约
DURATION = {"view": 620, "night": 480, "select": 240, "mark": 280}
PLAY_MS = {"0.5": 3000, "1": 1500, "2": 750}
REDUCED_PLAY_MS = 1200
EXPORT = {"w": 1200, "h": 840}

# 展示记录（与 brief §4.3 / rubric 一致）
STAR_NAMES = {}

# 变星固定 8 色（与 input/design/tokens.json 的 colors.stars 一致；独立于 reference 常量）
STAR_COLORS = {
    "s1": "#F6C56B", "s2": "#7FD3E6", "s3": "#F08E7E", "s4": "#B7A4F5",
    "s5": "#86DDA6", "s6": "#F2A6C8", "s7": "#FF9F5A", "s8": "#8FB8F5",
}

# 视图副标题 / 提示（与 brief §4.6 逐字一致；测试据此核对 DOM）
VIEW_SUBTITLES = {
    "light": "十二夜里的明暗起伏：同一颗星的 12 次测光连成一条光变曲线。",
    "phase": "按各自周期折叠到 0–1 相位：把十二夜摊平成一个周期。",
    "cmd": "色指数与星等：蓝而亮，还是红而暗？每夜测光各落一方。",
    "seeing": "视宁度与测光误差：夜空越抖，测光越毛糙。",
    "log": "观测历：十二夜 × 八颗星，每格一次测光；曝光条越长，叠的帧越多。",
}
VIEW_HINTS = {
    "light": "横轴 = 观测夜（第 1–12 夜）；纵轴 = 视星等（反向，越上越亮）；8 条线 = 8 颗变星；当前夜圆点放大。",
    "phase": "横轴 = 相位（0–1）；纵轴 = 视星等（反向）；每条折线按相位升序连接 12 次测光，不跨 0/1 接缝。",
    "cmd": "横轴 = 色指数 B−V（越右越红）；纵轴 = 视星等（越上越亮）；气泡面积 ∝ 曝光帧数；虚线 = 全场均值。",
    "seeing": "横轴 = 视宁度（角秒，越右越差）；纵轴 = 测光误差（越上越大）；虚线 = 全场均值；当前夜满透明。",
    "log": "横轴 = 观测夜（12 夜），顶部注记月相；纵轴 = 变星（按变幅降序）；曝光条宽度 ∝ 曝光帧数；当前夜满透明。",
}


def r1(x: float) -> float:
    """四舍五入（half-up）到 1 位小数。"""
    return math.floor(x * 10 + 0.5) / 10


def r2(x: float) -> float:
    """四舍五入（half-up）到 2 位小数。"""
    return math.floor(x * 100 + 0.5) / 100


def f1(x: float) -> str:
    return f"{r1(x):.1f}"


def f2(x: float) -> str:
    return f"{r2(x):.2f}"


def fint(n: int) -> str:
    return f"{int(n):,}"


def tenths(x: float) -> int:
    return int(math.floor(x * 10 + 0.5))


def cents(x: float) -> int:
    return int(math.floor(x * 100 + 0.5))


# ---------------------------------------------------------------------------
# 读取原始数据
# ---------------------------------------------------------------------------

def _load():
    stars = json.loads((DATA / "stars.json").read_text(encoding="utf-8"))["stars"]
    meta = json.loads((DATA / "meta.json").read_text(encoding="utf-8"))
    with (DATA / "observations.csv").open(encoding="utf-8", newline="") as fh:
        raw_rows = list(csv.DictReader(fh))
    return stars, meta, raw_rows


STARS, META, _RAW = _load()
STAR_BY_ID = {s["id"]: s for s in STARS}
STAR_IDS = [s["id"] for s in STARS]
NIGHTS = sorted(META["nights"], key=lambda n: n["night"])
NIGHT_BY_NUM = {n["night"]: n for n in NIGHTS}
NIGHT_NUMS = [n["night"] for n in NIGHTS]
MJD0 = float(META["mjd_night1"])
STEP = float(META["night_step_days"])


def mjd_of(night: int) -> float:
    return MJD0 + STEP * (night - 1)


def _phase(star: dict, night: int) -> float:
    period = float(star["period_days"])
    return ((mjd_of(night) - float(star["epoch_mjd"])) % period) / period


ROWS = []
for _r in _RAW:
    _sid = _r["star_id"]
    _n = int(_r["night"])
    _row = {
        "star_id": _sid,
        "night": _n,
        "mag": float(_r["mag"]),
        "mag_err": float(_r["mag_err"]),
        "bv": float(_r["bv"]),
        "airmass": float(_r["airmass"]),
        "seeing": float(_r["seeing"]),
        "frames": int(_r["frames"]),
        "phase": _phase(STAR_BY_ID[_sid], _n),
        "key": f"{_sid}-n{_n}",
    }
    ROWS.append(_row)

ROWS.sort(key=lambda r: (r["night"], STAR_IDS.index(r["star_id"])))
ROW_BY_KEY = {r["key"]: r for r in ROWS}
ROWS_BY_STAR = {sid: sorted([r for r in ROWS if r["star_id"] == sid], key=lambda r: r["night"]) for sid in STAR_IDS}
ROWS_BY_NIGHT = {n: sorted([r for r in ROWS if r["night"] == n], key=lambda r: STAR_IDS.index(r["star_id"])) for n in NIGHT_NUMS}


# ---------------------------------------------------------------------------
# 变星派生：变幅、均值、最亮/最暗（并列取较早夜）、变幅序
# ---------------------------------------------------------------------------

def _extreme(star_rows: list[dict], pick_min: bool):
    tenths_list = [tenths(r["mag"]) for r in star_rows]
    target = min(tenths_list) if pick_min else max(tenths_list)
    nights = [r["night"] for r in star_rows if tenths(r["mag"]) == target]
    return {"mag_tenths": target, "mag": target / 10.0, "nights": sorted(nights), "night": min(nights)}


STAR_SUMMARY = {}
for _sid in STAR_IDS:
    _rows = ROWS_BY_STAR[_sid]
    _mags_t = [tenths(r["mag"]) for r in _rows]
    _amp_t = max(_mags_t) - min(_mags_t)
    _bright = _extreme(_rows, True)
    _faint = _extreme(_rows, False)
    STAR_SUMMARY[_sid] = {
        "id": _sid,
        "name": STAR_BY_ID[_sid]["name"],
        "amp_tenths": _amp_t,
        "amp": _amp_t / 10.0,
        "mean_mag": r2(sum(_mags_t) / 10.0 / len(_rows)),
        "mean_bv": r2(sum(cents(r["bv"]) for r in _rows) / 100.0 / len(_rows)),
        "mean_err": r2(sum(cents(r["mag_err"]) for r in _rows) / 100.0 / len(_rows)),
        "mean_frames": r1(sum(r["frames"] for r in _rows) / len(_rows)),
        "frame_sum": sum(r["frames"] for r in _rows),
        "bright": _bright,
        "faint": _faint,
        "bright_ties": len(_bright["nights"]),
        "faint_ties": len(_faint["nights"]),
        "period_days": float(STAR_BY_ID[_sid]["period_days"]),
    }

# 变幅序：变幅降序，并列按星表编号升序；竞争排名（并列同名次、后续跳号）
ORDER = sorted(STAR_IDS, key=lambda sid: (-STAR_SUMMARY[sid]["amp_tenths"], STAR_IDS.index(sid)))
for _sid in STAR_IDS:
    _amp_t = STAR_SUMMARY[_sid]["amp_tenths"]
    STAR_SUMMARY[_sid]["amp_rank"] = 1 + sum(1 for s in STAR_IDS if STAR_SUMMARY[s]["amp_tenths"] > _amp_t)
    STAR_SUMMARY[_sid]["amp_tie_count"] = sum(1 for s in STAR_IDS if STAR_SUMMARY[s]["amp_tenths"] == _amp_t)

AMP_LEADER = ORDER[0]


# ---------------------------------------------------------------------------
# 全场与分夜聚合
# ---------------------------------------------------------------------------

def _extreme_row(rows: list[dict], key: str, pick_min: bool, secondary: str = "night"):
    """在若干行里取某字段的极小/极大；并列取星表编号靠前者（再按 night 升序）。"""
    vals = [r[key] for r in rows]
    target = min(vals) if pick_min else max(vals)
    cands = [r for r in rows if abs(r[key] - target) < 1e-9]
    cands.sort(key=lambda r: (STAR_IDS.index(r["star_id"]), r["night"]))
    return cands[0]


_all_mag_t = [tenths(r["mag"]) for r in ROWS]
_MIN_T, _MAX_T = min(_all_mag_t), max(_all_mag_t)
_bright_rows = [r for r in ROWS if tenths(r["mag"]) == _MIN_T]
_faint_rows = [r for r in ROWS if tenths(r["mag"]) == _MAX_T]
# 全场最亮/最暗：先定星（并列取星表编号靠前），再在该星的并列夜里取较早夜
def _global_extreme(cands: list[dict]):
    star_id = sorted({r["star_id"] for r in cands}, key=lambda s: STAR_IDS.index(s))[0]
    nights = sorted(r["night"] for r in cands if r["star_id"] == star_id)
    return {"star_id": star_id, "night": nights[0], "nights": nights, "ties": len(nights), "mag_tenths": tenths(cands[0]["mag"])}


BRIGHTEST = _global_extreme(_bright_rows)
FAINTEST = _global_extreme(_faint_rows)

TOTAL_FRAMES = sum(r["frames"] for r in ROWS)
_mean_seeing = r2(sum(cents(r["seeing"]) for r in ROWS) / 100.0 / len(ROWS))
_mean_err = r2(sum(cents(r["mag_err"]) for r in ROWS) / 100.0 / len(ROWS))
_mean_bv = r2(sum(cents(r["bv"]) for r in ROWS) / 100.0 / len(ROWS))
_mean_mag = r2(sum(tenths(r["mag"]) for r in ROWS) / 10.0 / len(ROWS))

# 参考线/象限阈值 = 全场均值（保留 2 位后的展示值）
REFS = {"bv": _mean_bv, "mag": _mean_mag, "seeing": _mean_seeing, "err": _mean_err}

TOTALS = {
    "count": len(ROWS),
    "star_count": len(STARS),
    "night_count": len(NIGHTS),
    "total_frames": TOTAL_FRAMES,
    "mean_frames": r1(TOTAL_FRAMES / len(ROWS)),
    "mean_seeing": _mean_seeing,
    "seeing_min": min(r["seeing"] for r in ROWS),
    "seeing_max": max(r["seeing"] for r in ROWS),
    "mean_err": _mean_err,
    "err_min": min(r["mag_err"] for r in ROWS),
    "err_max": max(r["mag_err"] for r in ROWS),
    "mean_bv": _mean_bv,
    "bv_min": min(r["bv"] for r in ROWS),
    "bv_max": max(r["bv"] for r in ROWS),
    "mean_mag": _mean_mag,
    "mag_min": _MIN_T / 10.0,
    "mag_max": _MAX_T / 10.0,
    "frames_min": min(r["frames"] for r in ROWS),
    "frames_max": max(r["frames"] for r in ROWS),
    "amp_max": STAR_SUMMARY[AMP_LEADER]["amp"],
    "amp_leader": AMP_LEADER,
    "brightest": BRIGHTEST,
    "faintest": FAINTEST,
}

NIGHT_STATS = {}
for _n in NIGHT_NUMS:
    _rows = ROWS_BY_NIGHT[_n]
    _mt = [tenths(r["mag"]) for r in _rows]
    _mean_mag_n = r2(sum(_mt) / 10.0 / len(_rows))
    _mean_bv_n = r2(sum(cents(r["bv"]) for r in _rows) / 100.0 / len(_rows))
    _mean_err_n = r2(sum(cents(r["mag_err"]) for r in _rows) / 100.0 / len(_rows))
    _mean_seeing_n = r2(sum(cents(r["seeing"]) for r in _rows) / 100.0 / len(_rows))
    NIGHT_STATS[_n] = {
        "night": _n,
        "date": NIGHT_BY_NUM[_n]["date"],
        "weekday": NIGHT_BY_NUM[_n]["weekday"],
        "moon_pct": NIGHT_BY_NUM[_n]["moon_pct"],
        "short": NIGHT_BY_NUM[_n]["date"][5:7] + "/" + NIGHT_BY_NUM[_n]["date"][8:10],
        "label": f"第 {_n} 夜",
        "mean_mag": _mean_mag_n,
        "mean_bv": _mean_bv_n,
        "mean_err": _mean_err_n,
        "mean_seeing": _mean_seeing_n,
        "frames_sum": sum(r["frames"] for r in _rows),
        "brightest": _extreme_row(_rows, "mag", True),
        "faintest": _extreme_row(_rows, "mag", False),
        "bluest": _extreme_row(_rows, "bv", True),
        "reddest": _extreme_row(_rows, "bv", False),
        "max_frames": _extreme_row(_rows, "frames", False),
    }

# 象限计数：严格小于均值（参考线）才算；恰好落在线上不计入任何象限
QUADRANTS = {"all": {}, "night": {}}
for _n in [None] + NIGHT_NUMS:
    _rows = ROWS if _n is None else ROWS_BY_NIGHT[_n]
    QUADRANTS["night" if _n else "all"][_n] = {
        "cmd_blue_bright": sum(1 for r in _rows if r["bv"] < REFS["bv"] and r["mag"] < REFS["mag"]),
        "cmd_red_faint": sum(1 for r in _rows if r["bv"] > REFS["bv"] and r["mag"] > REFS["mag"]),
        "see_good_small": sum(1 for r in _rows if r["seeing"] < REFS["seeing"] and r["mag_err"] < REFS["err"]),
    }

# KPI 文案（静态；只依赖全场汇总）
KPI = {
    "count": {"label": "测光总数", "value": f"{TOTALS['count']} 次", "sub": f"{TOTALS['star_count']} 颗变星 × {TOTALS['night_count']} 夜"},
    "frames": {"label": "累计曝光", "value": f"{fint(TOTALS['total_frames'])} 帧", "sub": f"平均 {f1(TOTALS['mean_frames'])} 帧/次"},
    "seeing": {"label": "平均视宁", "value": f"{f2(TOTALS['mean_seeing'])}″", "sub": f"{f2(TOTALS['seeing_min'])}–{f2(TOTALS['seeing_max'])}″"},
    "brightest": {
        "label": "最亮一测",
        "value": f"{f1(TOTALS['brightest']['mag_tenths'] / 10.0)} 等",
        "sub": f"《{STAR_BY_ID[TOTALS['brightest']['star_id']]['name']}》· 第 {TOTALS['brightest']['night']} 夜"
               + (f"（并列 {TOTALS['brightest']['ties']} 夜）" if TOTALS['brightest']['ties'] > 1 else ""),
    },
    "faintest": {
        "label": "最暗一测",
        "value": f"{f1(TOTALS['faintest']['mag_tenths'] / 10.0)} 等",
        "sub": f"《{STAR_BY_ID[TOTALS['faintest']['star_id']]['name']}》· 第 {TOTALS['faintest']['night']} 夜"
               + (f"（并列 {TOTALS['faintest']['ties']} 夜）" if TOTALS['faintest']['ties'] > 1 else ""),
    },
    "amp": {
        "label": "最大变幅",
        "value": f"{f1(TOTALS['amp_max'])} 等",
        "sub": f"《{STAR_BY_ID[AMP_LEADER]['name']}》· 变幅第 1",
    },
}


# ---------------------------------------------------------------------------
# 五视图看点文案（逐字契约；engine.js 必须产出同一文本）
# ---------------------------------------------------------------------------

def insight(view: str, night: int) -> str:
    st = NIGHT_STATS[night]
    short = st["short"]
    if view == "light":
        b = st["brightest"]
        f = st["faintest"]
        if night == 1:
            delta = "观测季首夜"
        else:
            prev = NIGHT_STATS[night - 1]["mean_mag"]
            d = r2(st["mean_mag"] - prev)
            if d > 0:
                delta = f"较上一夜变暗 {f2(d)} 等"
            elif d < 0:
                delta = f"较上一夜变亮 {f2(-d)} 等"
            else:
                delta = "较上一夜持平"
        return (
            f"第 {night} 夜（{short}）最亮《{STAR_BY_ID[b['star_id']]['name']}》{f1(b['mag'])} 等，"
            f"最暗《{STAR_BY_ID[f['star_id']]['name']}》{f1(f['mag'])} 等；"
            f"当夜平均星等 {f2(st['mean_mag'])} 等，{delta}。"
        )
    if view == "phase":
        rows = ROWS_BY_NIGHT[night]
        smin = min(rows, key=lambda r: (r["phase"], STAR_IDS.index(r["star_id"])))
        smax = max(rows, key=lambda r: (r["phase"], -STAR_IDS.index(r["star_id"])))
        # 并列时取星表编号靠前者：min 用 (phase, idx)；max 用 (-phase, idx) 再取最小
        smax = min(rows, key=lambda r: (-r["phase"], STAR_IDS.index(r["star_id"])))
        k = sum(1 for r in rows if r["phase"] >= 0.75)
        lead = STAR_BY_ID[AMP_LEADER]
        return (
            f"第 {night} 夜（{short}）8 颗星的折叠相位介于 {f2(smin['phase'])}（《{STAR_BY_ID[smin['star_id']]['name']}》）"
            f"与 {f2(smax['phase'])}（《{STAR_BY_ID[smax['star_id']]['name']}》）之间，其中 {k} 颗落在 0.75–1.00 区间；"
            f"全场变幅之首《{lead['name']}》{f1(STAR_SUMMARY[AMP_LEADER]['amp'])} 等。"
        )
    if view == "cmd":
        b = st["bluest"]
        r = st["reddest"]
        k = QUADRANTS["night"][night]["cmd_blue_bright"]
        return (
            f"第 {night} 夜（{short}）《{STAR_BY_ID[b['star_id']]['name']}》最蓝（B−V {f2(b['bv'])}），"
            f"《{STAR_BY_ID[r['star_id']]['name']}》最红（{f2(r['bv'])}）；"
            f"当夜均值 B−V {f2(st['mean_bv'])}、星等 {f2(st['mean_mag'])} 等，{k} 次落在「蓝而亮」象限。"
        )
    if view == "seeing":
        rows = ROWS_BY_NIGHT[night]
        smin = min(rows, key=lambda r: (r["seeing"], STAR_IDS.index(r["star_id"])))
        smax = min(rows, key=lambda r: (-r["seeing"], STAR_IDS.index(r["star_id"])))
        emin = min(rows, key=lambda r: (r["mag_err"], STAR_IDS.index(r["star_id"])))
        emax = min(rows, key=lambda r: (-r["mag_err"], STAR_IDS.index(r["star_id"])))
        k = QUADRANTS["night"][night]["see_good_small"]
        return (
            f"第 {night} 夜（{short}）视宁度 {f2(smin['seeing'])}–{f2(smax['seeing'])}″、"
            f"测光误差 {f2(emin['mag_err'])}–{f2(emax['mag_err'])} 等；"
            f"全场均值视宁 {f2(REFS['seeing'])}″、误差 {f2(REFS['err'])} 等，当夜 {k} 次落在「视宁优·误差小」象限。"
        )
    if view == "log":
        mf = st["max_frames"]
        return (
            f"第 {night} 夜（{short}）月相 {st['moon_pct']}%，8 颗星均有测光：当夜合计曝光 {st['frames_sum']} 帧"
            f"（《{STAR_BY_ID[mf['star_id']]['name']}》最多 {mf['frames']} 帧）；"
            f"全场累计 {fint(TOTAL_FRAMES)} 帧、平均视宁 {f2(REFS['seeing'])}″。"
        )
    raise ValueError(view)


INSIGHTS = {(v, n): insight(v, n) for v in VIEWS for n in NIGHT_NUMS}


# ---------------------------------------------------------------------------
# 档案与 CSV / 数据表
# ---------------------------------------------------------------------------

def star_profile(sid: str) -> dict:
    s = STAR_SUMMARY[sid]
    star = STAR_BY_ID[sid]
    tie = lambda k: f"（并列 {k} 夜）" if k > 1 else ""
    return {
        "id": sid,
        "name": star["name"],
        "constellation": star["constellation"],
        "type": star["type"],
        "tagline": star["tagline"],
        "note": star["note"],
        "period": f"{float(star['period_days']):.2f}",
        "amp": f1(s["amp"]),
        "ampRank": s["amp_rank"],
        "ampRankText": f"第 {s['amp_rank']} / {len(STARS)}",
        "meanMag": f2(s["mean_mag"]),
        "meanBv": f2(s["mean_bv"]),
        "meanErr": f2(s["mean_err"]),
        "meanFrames": f1(s["mean_frames"]),
        "frameSum": f"{s['frame_sum']}",
        "brightText": f"{f1(s['bright']['mag'])} 等 · 第 {s['bright']['night']} 夜{tie(s['bright_ties'])}",
        "faintText": f"{f1(s['faint']['mag'])} 等 · 第 {s['faint']['night']} 夜{tie(s['faint_ties'])}",
    }


PROFILES = {sid: star_profile(sid) for sid in STAR_IDS}

CSV_HEADER = ["星名", "星座", "类型", "观测夜", "日期", "星期", "视星等(等)", "测光误差(等)", "色指数(B−V)", "大气质量", "视宁度(″)", "曝光帧数", "相位", "月相(%)"]


def csv_rows() -> list[list[str]]:
    """CSV 与数据表的 96 行 × 14 列期望（顺序：观测夜升序 → 星表编号升序）。"""
    out = []
    for r in ROWS:
        star = STAR_BY_ID[r["star_id"]]
        night = NIGHT_BY_NUM[r["night"]]
        out.append([
            star["name"], star["constellation"], star["type"], str(r["night"]), night["date"], night["weekday"],
            f1(r["mag"]), f2(r["mag_err"]), f2(r["bv"]), f2(r["airmass"]), f2(r["seeing"]), str(r["frames"]),
            f2(r["phase"]), str(night["moon_pct"]),
        ])
    return out


def phases_for(star_id: str) -> list[dict]:
    return [{"night": r["night"], "phase": r["phase"], "phase_text": f2(r["phase"]), "mag": r["mag"]} for r in ROWS_BY_STAR[star_id]]


def _dump() -> str:
    out = []
    out.append("十二夜星野 · 独立复算 oracle（只读 input/data/ 原始字段）")
    out.append("=" * 72)
    out.append(f"数据：{TOTALS['star_count']} 颗变星 × {TOTALS['night_count']} 夜 = {TOTALS['count']} 次测光；MJD 起点 {MJD0:.1f}，步长 {STEP:.0f} 天")
    out.append("")
    out.append("## 1. 全场汇总与 KPI")
    for k, v in KPI.items():
        out.append(f"  {k:10s} {v['label']} {v['value']} ｜ {v['sub']}")
    out.append(f"  累计曝光 {TOTAL_FRAMES} 帧；平均视宁 {f2(REFS['seeing'])}″；平均误差 {f2(REFS['err'])} 等；平均 B−V {f2(REFS['bv'])}；平均星等 {f2(REFS['mag'])} 等")
    out.append(f"  均值参考线：B−V {f2(REFS['bv'])} ｜ 星等 {f2(REFS['mag'])} ｜ 视宁 {f2(REFS['seeing'])}″ ｜ 误差 {f2(REFS['err'])} 等")
    out.append("")
    out.append("## 2. 变幅序（变幅降序，并列按星表编号）")
    for i, sid in enumerate(ORDER, 1):
        s = STAR_SUMMARY[sid]
        flag = "" if s["amp_rank"] == i else "（并列）"
        out.append(f"  {i}. {sid} {s['name']}  变幅 {f1(s['amp'])} 等  名次 {s['amp_rank']}{flag}")
    out.append("")
    out.append("## 3. 变星档案")
    for sid in STAR_IDS:
        p = PROFILES[sid]
        s = STAR_SUMMARY[sid]
        out.append(f"  {sid} 《{p['name']}》 {p['type']} · {p['constellation']} · 周期 {p['period']} 天")
        out.append(f"     变幅 {p['amp']} 等（{p['ampRankText']}）｜平均星等 {p['meanMag']} 等｜平均 B−V {p['meanBv']}｜平均误差 {p['meanErr']} 等｜平均曝光 {p['meanFrames']} 帧（合计 {p['frameSum']}）")
        out.append(f"     最亮 {p['brightText']}｜最暗 {p['faintText']}")
    out.append("")
    out.append("## 4. 逐夜聚合（平均星等、均值、曝光、象限计数）")
    for n in NIGHT_NUMS:
        st = NIGHT_STATS[n]
        q = QUADRANTS["night"][n]
        out.append(
            f"  第 {n:2d} 夜 {st['date']} {st['weekday']} 月相 {st['moon_pct']:2d}%｜平均星等 {f2(st['mean_mag'])}｜均值 B−V {f2(st['mean_bv'])}｜均值误差 {f2(st['mean_err'])}｜均值视宁 {f2(st['mean_seeing'])}″｜曝光 {st['frames_sum']} 帧｜蓝而亮 {q['cmd_blue_bright']}｜视宁优·误差小 {q['see_good_small']}"
        )
    out.append("")
    out.append("## 5. 相位折叠（96 次测光，按星列出）")
    for sid in STAR_IDS:
        ph = phases_for(sid)
        out.append(f"  {sid} 《{STAR_BY_ID[sid]['name']}》 P={STAR_BY_ID[sid]['period_days']:.2f}d: " + " ".join(f"n{x['night']}={x['phase_text']}" for x in ph))
    out.append("")
    out.append("## 6. 五视图 × 十二夜 看点（共 60 条）")
    for v in VIEWS:
        out.append(f"  [{VIEW_LABELS[v]}]")
        for n in NIGHT_NUMS:
            out.append(f"    {n:2d}: {INSIGHTS[(v, n)]}")
    out.append("")
    out.append("## 7. CSV / 数据表抽查（14 列 × 96 行；全量期望由 tests 生成）")
    out.append("  " + ",".join(CSV_HEADER))
    for idx in (0, 7, 8, 23, 47, 55, 94, 95):
        out.append("  " + ",".join(csv_rows()[idx]))
    out.append("")
    out.append("## 8. 边界与并列汇总")
    out.append(f"  全场最亮一测：{f1(TOTALS['brightest']['mag_tenths'] / 10.0)} 等《{STAR_BY_ID[TOTALS['brightest']['star_id']]['name']}》第 {TOTALS['brightest']['night']} 夜（并列 {TOTALS['brightest']['ties']} 夜：{TOTALS['brightest']['nights']}）")
    out.append(f"  全场最暗一测：{f1(TOTALS['faintest']['mag_tenths'] / 10.0)} 等《{STAR_BY_ID[TOTALS['faintest']['star_id']]['name']}》第 {TOTALS['faintest']['night']} 夜")
    for sid in STAR_IDS:
        s = STAR_SUMMARY[sid]
        if s["bright_ties"] > 1 or s["faint_ties"] > 1:
            out.append(f"  {sid} 《{s['name']}》并列：最亮 {s['bright']['nights']}（取第 {s['bright']['night']} 夜）｜最暗 {s['faint']['nights']}（取第 {s['faint']['night']} 夜）")
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    print(_dump())
