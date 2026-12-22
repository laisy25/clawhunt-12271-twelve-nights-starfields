#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""云岭天文台 · 2026 秋季变星监测 —— 确定性数据生成器。

用法（包根）：
    python input/generate.py           # 重写 input/data/* 与 reference/data.js
    python input/generate.py --check   # 只校验磁盘文件与生成器是否逐字节一致（不写盘）

无随机数、无外部依赖、无网络：所有观测值由固定常量表 + 确定性公式算出。
产物：
    input/data/stars.json       8 颗虚构变星的档案（名称/星座/类型/周期/历元等）
    input/data/meta.json        观测季、12 个观测夜的日期/星期/月相与 MJD 标尺
    input/data/observations.csv 96 行 × 8 个原始字段（star_id,night,mag,mag_err,bv,airmass,seeing,frames）
    reference/data.js           window.STORY_DATA = {...}，只含原始字段，派生值由 engine.js 实时计算
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "input" / "data"
REF = ROOT / "reference"

MJD_NIGHT1 = 61329.0        # 2026-10-16 00:00 UT 的 MJD（观测季第 1 夜）
NIGHT_STEP_DAYS = 2         # 每两夜相隔 2 天
MJD_PER_DAY = 1.0

# 8 颗虚构变星：id, 名称, 星座, 类型, 周期(天), 历元 MJD, 平均星等, 变幅(等), 本征 B−V, 基准曝光帧数,
#               一句话题记, 观测备注
STARS = [
    dict(
        id="s1", name="霜刃", constellation="霜鹿座", type="造父变星", period_days=5.20, epoch_mjd=61328.06,
        mean_mag=9.15, amp=0.9, bv0=0.42, frames_base=26,
        tagline="亮得像刀锋划过霜面，回落得慢条斯理。",
        note="经典造父变星：相位 0.72 之前缓降，随后 0.28 个周期内快升；周期 5.20 天。",
    ),
    dict(
        id="s2", name="归雁", constellation="归雁座", type="造父变星", period_days=3.15, epoch_mjd=61326.73,
        mean_mag=10.35, amp=0.7, bv0=0.31, frames_base=24,
        tagline="像一行归雁，起落都踩在 3.15 天的节拍上。",
        note="短周期造父变星，变幅 0.7 等；第 1 夜与第 12 夜并列为最暗。",
    ),
    dict(
        id="s3", name="寒铎", constellation="寒铎座", type="食双星（大陵型）", period_days=4.40, epoch_mjd=61328.99,
        mean_mag=11.20, amp=1.5, bv0=0.58, frames_base=22,
        tagline="每隔 4.40 天，伴星就把它的光挡掉一大截。",
        note="周期 4.40 天；主极小深、次极小浅：第 1 夜与第 12 夜两次主极小并列最暗，第 4、5、8 夜并列最亮。",
    ),
    dict(
        id="s4", name="流萤", constellation="流萤座", type="造父变星", period_days=7.30, epoch_mjd=61326.01,
        mean_mag=12.10, amp=1.1, bv0=0.72, frames_base=18,
        tagline="一明一暗，像夏夜流萤忽近忽远。",
        note="周期 7.30 天；12 夜覆盖约 1.5 个完整周期，变幅与沉璧并列 1.0 等。",
    ),
    dict(
        id="s5", name="望舒", constellation="望舒座", type="食双星（大陵型）", period_days=9.40, epoch_mjd=61329.00,
        mean_mag=13.35, amp=1.3, bv0=0.86, frames_base=11,
        tagline="为月驾车的星，也有被遮住的时候。",
        note="全样本最暗一测：第 1 夜主极小 14.0 等；次极小落在第 8 夜（相位约 0.49）。",
    ),
    dict(
        id="s6", name="栖梧", constellation="栖梧座", type="造父变星", period_days=2.60, epoch_mjd=61328.35,
        mean_mag=8.65, amp=0.6, bv0=0.25, frames_base=27,
        tagline="全样本最亮的一颗，变幅也最克制。",
        note="全样本最亮：8.4 等，第 2 夜与第 6 夜并列；变幅 0.5 等排末位。",
    ),
    dict(
        id="s7", name="照夜", constellation="照夜座", type="食双星（大陵型）", period_days=3.80, epoch_mjd=61325.24,
        mean_mag=11.75, amp=1.8, bv0=0.95, frames_base=20,
        tagline="它一食，整片星野都跟着暗一格。",
        note="变幅 1.8 等居首；第 1 夜主极小 12.6 等，第 2 夜次极小 11.6 等。",
    ),
    dict(
        id="s8", name="沉璧", constellation="沉璧座", type="造父变星", period_days=6.80, epoch_mjd=61324.51,
        mean_mag=12.70, amp=1.1, bv0=0.64, frames_base=16,
        tagline="像沉在水底的一块璧，慢慢明灭。",
        note="周期 6.80 天；变幅与流萤并列 1.0 等，按星表编号排在其后。",
    ),
]

# 12 个观测夜：夜次, 日期, 星期, 月相照度(%)
NIGHTS = [
    (1, "2026-10-16", "周五", 7),
    (2, "2026-10-18", "周日", 19),
    (3, "2026-10-20", "周二", 34),
    (4, "2026-10-22", "周四", 51),
    (5, "2026-10-24", "周六", 67),
    (6, "2026-10-26", "周一", 82),
    (7, "2026-10-28", "周三", 93),
    (8, "2026-10-30", "周五", 98),
    (9, "2026-11-01", "周日", 92),
    (10, "2026-11-03", "周二", 78),
    (11, "2026-11-05", "周四", 59),
    (12, "2026-11-07", "周六", 38),
]

# 夜况基准：视宁度（角秒）与大气质量漂移；每颗星另有固定的星位偏移。
NIGHT_BASE_SEEING = [1.35, 1.92, 2.58, 1.18, 1.71, 2.24, 1.48, 2.86, 1.63, 2.08, 1.31, 2.41]
STAR_SEEING_OFF = [0.06, 0.14, 0.02, 0.10, 0.18, 0.00, 0.12, 0.05]
AIR_BASE = [0.10, 0.26, 0.42, 0.05, 0.31, 0.18, 0.36, 0.22, 0.13, 0.39, 0.07, 0.29]
STAR_AIR = [1.08, 1.32, 1.02, 1.62, 1.95, 1.16, 1.52, 1.78]

DISCLAIMER = "全部恒星、星座、周期、观测值与文案均为虚构合成，仅用于出题与评测，不得作为真实天文数据引用。"


def round1(x: float) -> float:
    return math.floor(x * 10 + 0.5) / 10


def round2(x: float) -> float:
    return math.floor(x * 100 + 0.5) / 100


def is_cepheid(st: dict) -> bool:
    return st["type"] == "造父变星"


def shape(st: dict, phase: float) -> float:
    """归一化光变形状：−1 = 最亮，+1 = 最暗。

    造父变星：相位 0→0.72 缓降（−1→+1），0.72→1.0 快升（+1→−1）。
    食双星（大陵型）：主食在相位 0（宽 0.070，深 2.0），次食在相位 0.5（宽 0.055，深 0.95），食外 −1。
    """
    if is_cepheid(st):
        if phase < 0.72:
            return -1.0 + 2.0 * (phase / 0.72)
        return 1.0 - 2.0 * ((phase - 0.72) / 0.28)
    dp = min(phase, 1.0 - phase)
    ds = abs(phase - 0.5)
    return -1.0 + 2.0 * math.exp(-((dp / 0.070) ** 2)) + 0.95 * math.exp(-((ds / 0.055) ** 2))


def phase_of(st: dict, night: int) -> float:
    mjd = MJD_NIGHT1 + NIGHT_STEP_DAYS * (night - 1)
    return ((mjd - st["epoch_mjd"]) % st["period_days"]) / st["period_days"]


def build_rows() -> list[dict]:
    rows = []
    for n, date, weekday, moon_pct in NIGHTS:
        for si, st in enumerate(STARS):
            sid = st["id"]
            p = phase_of(st, n)
            seeing = round2(NIGHT_BASE_SEEING[n - 1] + STAR_SEEING_OFF[si] + 0.05 * math.sin(1.3 * n + 0.7 * si))
            airmass = round2(STAR_AIR[si] + AIR_BASE[n - 1] + 0.04 * math.sin(0.9 * n + 1.1 * si))
            frames = int(round(st["frames_base"] - 1.5 * (seeing - 1.8) - 0.8 * (airmass - 1.4) + 0.6 * math.sin(1.7 * n + 0.4 * si)))
            frames = max(8, min(28, frames))
            eps = 0.012 * math.sin(1.9 * n + 1.3 * si) + 0.008 * math.sin(0.7 * n * n + 2.1 * si)
            mag = round1(st["mean_mag"] + st["amp"] / 2.0 * shape(st, p) + eps)
            err = round2(0.008 + 0.011 * seeing ** 1.8 + 0.006 * (airmass - 1.0) + 0.0008 * (28 - frames) + 0.0015 * math.sin(1.4 * n + 0.8 * si))
            err = max(0.02, err)
            bv = round2(st["bv0"] + 0.04 * (airmass - 1.4) + 0.025 * math.sin(1.1 * n + 0.9 * si))
            rows.append(dict(
                star_id=sid, night=n, mag=mag, mag_err=err, bv=bv,
                airmass=airmass, seeing=seeing, frames=frames,
            ))
    return rows


def build_outputs() -> dict[str, str]:
    """返回 {相对路径: 文件全文}；--check 与落盘共用同一份文本。"""
    rows = build_rows()
    stars_doc = {"stars": [
        {k: st[k] for k in ("id", "name", "constellation", "type", "period_days", "epoch_mjd", "tagline", "note")}
        for st in STARS
    ]}
    meta_doc = {
        "observatory": "云岭天文台",
        "program": "2026 秋季变星监测",
        "season": "2026 秋季",
        "mjd_night1": MJD_NIGHT1,
        "night_step_days": NIGHT_STEP_DAYS,
        "nights": [
            {"night": n, "date": date, "weekday": weekday, "moon_pct": moon_pct}
            for n, date, weekday, moon_pct in NIGHTS
        ],
        "disclaimer": DISCLAIMER,
    }
    header = "star_id,night,mag,mag_err,bv,airmass,seeing,frames"
    body = ["%s,%d,%.1f,%.2f,%.2f,%.2f,%.2f,%d" % (
        r["star_id"], r["night"], r["mag"], r["mag_err"], r["bv"], r["airmass"], r["seeing"], r["frames"]
    ) for r in rows]
    csv_text = "\n".join([header] + body) + "\n"
    data_js = (
        "/* 云岭天文台 · 2026 秋季变星监测 —— 原始观测数据（由 input/generate.py 生成，勿手改）\n"
        " * 只含原始字段；相位、变幅、均值、排名等派生值一律由 engine.js 实时计算。\n"
        " * 全部为虚构合成数据，仅用于出题与评测。 */\n"
        "window.STORY_DATA = " + json.dumps({
            "meta": {k: v for k, v in meta_doc.items() if k != "nights"},
            "nights": meta_doc["nights"],
            "stars": stars_doc["stars"],
            "rows": rows,
        }, ensure_ascii=False, indent=2) + ";\n"
    )
    return {
        "input/data/stars.json": json.dumps(stars_doc, ensure_ascii=False, indent=2) + "\n",
        "input/data/meta.json": json.dumps(meta_doc, ensure_ascii=False, indent=2) + "\n",
        "input/data/observations.csv": csv_text,
        "reference/data.js": data_js,
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="只校验、不写盘")
    args = ap.parse_args()
    outputs = build_outputs()
    paths = {rel: (ROOT / rel) for rel in outputs}
    if args.check:
        bad = []
        for rel, text in outputs.items():
            p = paths[rel]
            if not p.is_file():
                bad.append(f"缺 {rel}")
            elif p.read_bytes() != text.encode("utf-8"):
                bad.append(f"{rel} 与生成器不一致")
        if bad:
            print("[fail] " + "；".join(bad))
            return 1
        print(f"OK: input/data/* 与 reference/data.js 均与生成器一致（{len(outputs)} 个文件）")
        return 0
    for rel, text in outputs.items():
        p = paths[rel]
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(text.encode("utf-8"))
    print(f"[ok] 已生成 {len(outputs)} 个文件：" + "、".join(outputs))
    print(f"[ok] 96 行观测 = 8 颗变星 × 12 个观测夜；MJD {MJD_NIGHT1:.1f} 起每 {NIGHT_STEP_DAYS} 天一夜")
    return 0


if __name__ == "__main__":
    sys.exit(main())
