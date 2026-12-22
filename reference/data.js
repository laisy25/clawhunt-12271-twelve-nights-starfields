/* 云岭天文台 · 2026 秋季变星监测 —— 原始观测数据（由 input/generate.py 生成，勿手改）
 * 只含原始字段；相位、变幅、均值、排名等派生值一律由 engine.js 实时计算。
 * 全部为虚构合成数据，仅用于出题与评测。 */
window.STORY_DATA = {
  "meta": {
    "observatory": "云岭天文台",
    "program": "2026 秋季变星监测",
    "season": "2026 秋季",
    "mjd_night1": 61329.0,
    "night_step_days": 2,
    "disclaimer": "全部恒星、星座、周期、观测值与文案均为虚构合成，仅用于出题与评测，不得作为真实天文数据引用。"
  },
  "nights": [
    {
      "night": 1,
      "date": "2026-10-16",
      "weekday": "周五",
      "moon_pct": 7
    },
    {
      "night": 2,
      "date": "2026-10-18",
      "weekday": "周日",
      "moon_pct": 19
    },
    {
      "night": 3,
      "date": "2026-10-20",
      "weekday": "周二",
      "moon_pct": 34
    },
    {
      "night": 4,
      "date": "2026-10-22",
      "weekday": "周四",
      "moon_pct": 51
    },
    {
      "night": 5,
      "date": "2026-10-24",
      "weekday": "周六",
      "moon_pct": 67
    },
    {
      "night": 6,
      "date": "2026-10-26",
      "weekday": "周一",
      "moon_pct": 82
    },
    {
      "night": 7,
      "date": "2026-10-28",
      "weekday": "周三",
      "moon_pct": 93
    },
    {
      "night": 8,
      "date": "2026-10-30",
      "weekday": "周五",
      "moon_pct": 98
    },
    {
      "night": 9,
      "date": "2026-11-01",
      "weekday": "周日",
      "moon_pct": 92
    },
    {
      "night": 10,
      "date": "2026-11-03",
      "weekday": "周二",
      "moon_pct": 78
    },
    {
      "night": 11,
      "date": "2026-11-05",
      "weekday": "周四",
      "moon_pct": 59
    },
    {
      "night": 12,
      "date": "2026-11-07",
      "weekday": "周六",
      "moon_pct": 38
    }
  ],
  "stars": [
    {
      "id": "s1",
      "name": "霜刃",
      "constellation": "霜鹿座",
      "type": "造父变星",
      "period_days": 5.2,
      "epoch_mjd": 61328.06,
      "tagline": "亮得像刀锋划过霜面，回落得慢条斯理。",
      "note": "经典造父变星：相位 0.72 之前缓降，随后 0.28 个周期内快升；周期 5.20 天。"
    },
    {
      "id": "s2",
      "name": "归雁",
      "constellation": "归雁座",
      "type": "造父变星",
      "period_days": 3.15,
      "epoch_mjd": 61326.73,
      "tagline": "像一行归雁，起落都踩在 3.15 天的节拍上。",
      "note": "短周期造父变星，变幅 0.7 等；第 1 夜与第 12 夜并列为最暗。"
    },
    {
      "id": "s3",
      "name": "寒铎",
      "constellation": "寒铎座",
      "type": "食双星（大陵型）",
      "period_days": 4.4,
      "epoch_mjd": 61328.99,
      "tagline": "每隔 4.40 天，伴星就把它的光挡掉一大截。",
      "note": "周期 4.40 天；主极小深、次极小浅：第 1 夜与第 12 夜两次主极小并列最暗，第 4、5、8 夜并列最亮。"
    },
    {
      "id": "s4",
      "name": "流萤",
      "constellation": "流萤座",
      "type": "造父变星",
      "period_days": 7.3,
      "epoch_mjd": 61326.01,
      "tagline": "一明一暗，像夏夜流萤忽近忽远。",
      "note": "周期 7.30 天；12 夜覆盖约 1.5 个完整周期，变幅与沉璧并列 1.0 等。"
    },
    {
      "id": "s5",
      "name": "望舒",
      "constellation": "望舒座",
      "type": "食双星（大陵型）",
      "period_days": 9.4,
      "epoch_mjd": 61329.0,
      "tagline": "为月驾车的星，也有被遮住的时候。",
      "note": "全样本最暗一测：第 1 夜主极小 14.0 等；次极小落在第 8 夜（相位约 0.49）。"
    },
    {
      "id": "s6",
      "name": "栖梧",
      "constellation": "栖梧座",
      "type": "造父变星",
      "period_days": 2.6,
      "epoch_mjd": 61328.35,
      "tagline": "全样本最亮的一颗，变幅也最克制。",
      "note": "全样本最亮：8.4 等，第 2 夜与第 6 夜并列；变幅 0.5 等排末位。"
    },
    {
      "id": "s7",
      "name": "照夜",
      "constellation": "照夜座",
      "type": "食双星（大陵型）",
      "period_days": 3.8,
      "epoch_mjd": 61325.24,
      "tagline": "它一食，整片星野都跟着暗一格。",
      "note": "变幅 1.8 等居首；第 1 夜主极小 12.6 等，第 2 夜次极小 11.6 等。"
    },
    {
      "id": "s8",
      "name": "沉璧",
      "constellation": "沉璧座",
      "type": "造父变星",
      "period_days": 6.8,
      "epoch_mjd": 61324.51,
      "tagline": "像沉在水底的一块璧，慢慢明灭。",
      "note": "周期 6.80 天；变幅与流萤并列 1.0 等，按星表编号排在其后。"
    }
  ],
  "rows": [
    {
      "star_id": "s1",
      "night": 1,
      "mag": 8.9,
      "mag_err": 0.03,
      "bv": 0.43,
      "airmass": 1.21,
      "seeing": 1.46,
      "frames": 27
    },
    {
      "star_id": "s2",
      "night": 1,
      "mag": 10.7,
      "mag_err": 0.04,
      "bv": 0.34,
      "airmass": 1.46,
      "seeing": 1.54,
      "frames": 25
    },
    {
      "star_id": "s3",
      "night": 1,
      "mag": 11.9,
      "mag_err": 0.03,
      "bv": 0.57,
      "airmass": 1.12,
      "seeing": 1.39,
      "frames": 23
    },
    {
      "star_id": "s4",
      "night": 1,
      "mag": 12.2,
      "mag_err": 0.04,
      "bv": 0.72,
      "airmass": 1.69,
      "seeing": 1.44,
      "frames": 18
    },
    {
      "star_id": "s5",
      "night": 1,
      "mag": 14.0,
      "mag_err": 0.05,
      "bv": 0.86,
      "airmass": 2.02,
      "seeing": 1.49,
      "frames": 11
    },
    {
      "star_id": "s6",
      "night": 1,
      "mag": 8.6,
      "mag_err": 0.03,
      "bv": 0.23,
      "airmass": 1.26,
      "seeing": 1.3,
      "frames": 28
    },
    {
      "star_id": "s7",
      "night": 1,
      "mag": 12.6,
      "mag_err": 0.04,
      "bv": 0.97,
      "airmass": 1.66,
      "seeing": 1.43,
      "frames": 20
    },
    {
      "star_id": "s8",
      "night": 1,
      "mag": 13.1,
      "mag_err": 0.04,
      "bv": 0.68,
      "airmass": 1.91,
      "seeing": 1.4,
      "frames": 16
    },
    {
      "star_id": "s1",
      "night": 2,
      "mag": 9.4,
      "mag_err": 0.05,
      "bv": 0.44,
      "airmass": 1.38,
      "seeing": 2.01,
      "frames": 26
    },
    {
      "star_id": "s2",
      "night": 2,
      "mag": 10.3,
      "mag_err": 0.05,
      "bv": 0.32,
      "airmass": 1.59,
      "seeing": 2.05,
      "frames": 23
    },
    {
      "star_id": "s3",
      "night": 2,
      "mag": 10.8,
      "mag_err": 0.05,
      "bv": 0.56,
      "airmass": 1.25,
      "seeing": 1.9,
      "frames": 21
    },
    {
      "star_id": "s4",
      "night": 2,
      "mag": 12.6,
      "mag_err": 0.06,
      "bv": 0.71,
      "airmass": 1.84,
      "seeing": 1.97,
      "frames": 17
    },
    {
      "star_id": "s5",
      "night": 2,
      "mag": 12.7,
      "mag_err": 0.07,
      "bv": 0.88,
      "airmass": 2.21,
      "seeing": 2.06,
      "frames": 9
    },
    {
      "star_id": "s6",
      "night": 2,
      "mag": 8.4,
      "mag_err": 0.05,
      "bv": 0.26,
      "airmass": 1.45,
      "seeing": 1.91,
      "frames": 26
    },
    {
      "star_id": "s7",
      "night": 2,
      "mag": 11.6,
      "mag_err": 0.06,
      "bv": 0.99,
      "airmass": 1.81,
      "seeing": 2.06,
      "frames": 19
    },
    {
      "star_id": "s8",
      "night": 2,
      "mag": 12.3,
      "mag_err": 0.06,
      "bv": 0.69,
      "airmass": 2.04,
      "seeing": 2.02,
      "frames": 15
    },
    {
      "star_id": "s1",
      "night": 3,
      "mag": 8.9,
      "mag_err": 0.07,
      "bv": 0.42,
      "airmass": 1.52,
      "seeing": 2.61,
      "frames": 24
    },
    {
      "star_id": "s2",
      "night": 3,
      "mag": 10.0,
      "mag_err": 0.08,
      "bv": 0.3,
      "airmass": 1.72,
      "seeing": 2.67,
      "frames": 22
    },
    {
      "star_id": "s3",
      "night": 3,
      "mag": 10.8,
      "mag_err": 0.08,
      "bv": 0.56,
      "airmass": 1.4,
      "seeing": 2.56,
      "frames": 21
    },
    {
      "star_id": "s4",
      "night": 3,
      "mag": 11.7,
      "mag_err": 0.09,
      "bv": 0.74,
      "airmass": 2.03,
      "seeing": 2.67,
      "frames": 16
    },
    {
      "star_id": "s5",
      "night": 3,
      "mag": 12.8,
      "mag_err": 0.1,
      "bv": 0.91,
      "airmass": 2.4,
      "seeing": 2.78,
      "frames": 9
    },
    {
      "star_id": "s6",
      "night": 3,
      "mag": 8.8,
      "mag_err": 0.08,
      "bv": 0.28,
      "airmass": 1.62,
      "seeing": 2.62,
      "frames": 26
    },
    {
      "star_id": "s7",
      "night": 3,
      "mag": 12.1,
      "mag_err": 0.09,
      "bv": 0.99,
      "airmass": 1.94,
      "seeing": 2.75,
      "frames": 19
    },
    {
      "star_id": "s8",
      "night": 3,
      "mag": 12.5,
      "mag_err": 0.09,
      "bv": 0.67,
      "airmass": 2.17,
      "seeing": 2.66,
      "frames": 15
    },
    {
      "star_id": "s1",
      "night": 4,
      "mag": 9.1,
      "mag_err": 0.02,
      "bv": 0.38,
      "airmass": 1.11,
      "seeing": 1.2,
      "frames": 27
    },
    {
      "star_id": "s2",
      "night": 4,
      "mag": 10.6,
      "mag_err": 0.03,
      "bv": 0.29,
      "airmass": 1.33,
      "seeing": 1.3,
      "frames": 25
    },
    {
      "star_id": "s3",
      "night": 4,
      "mag": 10.4,
      "mag_err": 0.03,
      "bv": 0.56,
      "airmass": 1.05,
      "seeing": 1.22,
      "frames": 24
    },
    {
      "star_id": "s4",
      "night": 4,
      "mag": 11.9,
      "mag_err": 0.04,
      "bv": 0.75,
      "airmass": 1.69,
      "seeing": 1.32,
      "frames": 19
    },
    {
      "star_id": "s5",
      "night": 4,
      "mag": 12.7,
      "mag_err": 0.05,
      "bv": 0.91,
      "airmass": 2.04,
      "seeing": 1.41,
      "frames": 12
    },
    {
      "star_id": "s6",
      "night": 4,
      "mag": 8.8,
      "mag_err": 0.02,
      "bv": 0.26,
      "airmass": 1.22,
      "seeing": 1.21,
      "frames": 28
    },
    {
      "star_id": "s7",
      "night": 4,
      "mag": 11.0,
      "mag_err": 0.03,
      "bv": 0.95,
      "airmass": 1.54,
      "seeing": 1.3,
      "frames": 21
    },
    {
      "star_id": "s8",
      "night": 4,
      "mag": 13.0,
      "mag_err": 0.04,
      "bv": 0.63,
      "airmass": 1.79,
      "seeing": 1.2,
      "frames": 16
    },
    {
      "star_id": "s1",
      "night": 5,
      "mag": 9.6,
      "mag_err": 0.04,
      "bv": 0.4,
      "airmass": 1.35,
      "seeing": 1.78,
      "frames": 27
    },
    {
      "star_id": "s2",
      "night": 5,
      "mag": 10.2,
      "mag_err": 0.05,
      "bv": 0.32,
      "airmass": 1.6,
      "seeing": 1.89,
      "frames": 24
    },
    {
      "star_id": "s3",
      "night": 5,
      "mag": 10.4,
      "mag_err": 0.05,
      "bv": 0.6,
      "airmass": 1.35,
      "seeing": 1.78,
      "frames": 22
    },
    {
      "star_id": "s4",
      "night": 5,
      "mag": 12.3,
      "mag_err": 0.06,
      "bv": 0.77,
      "airmass": 1.97,
      "seeing": 1.85,
      "frames": 17
    },
    {
      "star_id": "s5",
      "night": 5,
      "mag": 12.7,
      "mag_err": 0.06,
      "bv": 0.9,
      "airmass": 2.28,
      "seeing": 1.9,
      "frames": 10
    },
    {
      "star_id": "s6",
      "night": 5,
      "mag": 8.6,
      "mag_err": 0.04,
      "bv": 0.24,
      "airmass": 1.45,
      "seeing": 1.68,
      "frames": 27
    },
    {
      "star_id": "s7",
      "night": 5,
      "mag": 11.1,
      "mag_err": 0.05,
      "bv": 0.94,
      "airmass": 1.79,
      "seeing": 1.78,
      "frames": 19
    },
    {
      "star_id": "s8",
      "night": 5,
      "mag": 12.8,
      "mag_err": 0.05,
      "bv": 0.65,
      "airmass": 2.08,
      "seeing": 1.71,
      "frames": 15
    },
    {
      "star_id": "s1",
      "night": 6,
      "mag": 8.8,
      "mag_err": 0.06,
      "bv": 0.42,
      "airmass": 1.23,
      "seeing": 2.35,
      "frames": 25
    },
    {
      "star_id": "s2",
      "night": 6,
      "mag": 10.3,
      "mag_err": 0.07,
      "bv": 0.34,
      "airmass": 1.51,
      "seeing": 2.42,
      "frames": 22
    },
    {
      "star_id": "s3",
      "night": 6,
      "mag": 10.5,
      "mag_err": 0.06,
      "bv": 0.59,
      "airmass": 1.24,
      "seeing": 2.27,
      "frames": 21
    },
    {
      "star_id": "s4",
      "night": 6,
      "mag": 12.4,
      "mag_err": 0.07,
      "bv": 0.74,
      "airmass": 1.83,
      "seeing": 2.32,
      "frames": 16
    },
    {
      "star_id": "s5",
      "night": 6,
      "mag": 13.3,
      "mag_err": 0.08,
      "bv": 0.87,
      "airmass": 2.12,
      "seeing": 2.37,
      "frames": 9
    },
    {
      "star_id": "s6",
      "night": 6,
      "mag": 8.4,
      "mag_err": 0.06,
      "bv": 0.22,
      "airmass": 1.3,
      "seeing": 2.19,
      "frames": 26
    },
    {
      "star_id": "s7",
      "night": 6,
      "mag": 10.9,
      "mag_err": 0.07,
      "bv": 0.95,
      "airmass": 1.68,
      "seeing": 2.33,
      "frames": 19
    },
    {
      "star_id": "s8",
      "night": 6,
      "mag": 12.4,
      "mag_err": 0.08,
      "bv": 0.67,
      "airmass": 1.98,
      "seeing": 2.3,
      "frames": 15
    },
    {
      "star_id": "s1",
      "night": 7,
      "mag": 9.3,
      "mag_err": 0.04,
      "bv": 0.45,
      "airmass": 1.44,
      "seeing": 1.56,
      "frames": 26
    },
    {
      "star_id": "s2",
      "night": 7,
      "mag": 10.5,
      "mag_err": 0.04,
      "bv": 0.34,
      "airmass": 1.72,
      "seeing": 1.6,
      "frames": 24
    },
    {
      "star_id": "s3",
      "night": 7,
      "mag": 10.5,
      "mag_err": 0.03,
      "bv": 0.58,
      "airmass": 1.41,
      "seeing": 1.46,
      "frames": 23
    },
    {
      "star_id": "s4",
      "night": 7,
      "mag": 11.6,
      "mag_err": 0.04,
      "bv": 0.72,
      "airmass": 1.97,
      "seeing": 1.53,
      "frames": 18
    },
    {
      "star_id": "s5",
      "night": 7,
      "mag": 12.7,
      "mag_err": 0.06,
      "bv": 0.87,
      "airmass": 2.27,
      "seeing": 1.63,
      "frames": 11
    },
    {
      "star_id": "s6",
      "night": 7,
      "mag": 8.7,
      "mag_err": 0.03,
      "bv": 0.24,
      "airmass": 1.49,
      "seeing": 1.48,
      "frames": 28
    },
    {
      "star_id": "s7",
      "night": 7,
      "mag": 10.9,
      "mag_err": 0.05,
      "bv": 0.98,
      "airmass": 1.89,
      "seeing": 1.63,
      "frames": 20
    },
    {
      "star_id": "s8",
      "night": 7,
      "mag": 12.8,
      "mag_err": 0.05,
      "bv": 0.7,
      "airmass": 2.18,
      "seeing": 1.58,
      "frames": 16
    },
    {
      "star_id": "s1",
      "night": 8,
      "mag": 9.1,
      "mag_err": 0.08,
      "bv": 0.43,
      "airmass": 1.33,
      "seeing": 2.88,
      "frames": 25
    },
    {
      "star_id": "s2",
      "night": 8,
      "mag": 10.2,
      "mag_err": 0.09,
      "bv": 0.31,
      "airmass": 1.58,
      "seeing": 2.95,
      "frames": 23
    },
    {
      "star_id": "s3",
      "night": 8,
      "mag": 10.4,
      "mag_err": 0.09,
      "bv": 0.55,
      "airmass": 1.24,
      "seeing": 2.85,
      "frames": 21
    },
    {
      "star_id": "s4",
      "night": 8,
      "mag": 12.1,
      "mag_err": 0.1,
      "bv": 0.71,
      "airmass": 1.8,
      "seeing": 2.96,
      "frames": 16
    },
    {
      "star_id": "s5",
      "night": 8,
      "mag": 13.3,
      "mag_err": 0.11,
      "bv": 0.89,
      "airmass": 2.14,
      "seeing": 3.07,
      "frames": 9
    },
    {
      "star_id": "s6",
      "night": 8,
      "mag": 8.9,
      "mag_err": 0.09,
      "bv": 0.27,
      "airmass": 1.39,
      "seeing": 2.91,
      "frames": 25
    },
    {
      "star_id": "s7",
      "night": 8,
      "mag": 10.8,
      "mag_err": 0.1,
      "bv": 0.99,
      "airmass": 1.78,
      "seeing": 3.02,
      "frames": 18
    },
    {
      "star_id": "s8",
      "night": 8,
      "mag": 13.2,
      "mag_err": 0.1,
      "bv": 0.68,
      "airmass": 2.03,
      "seeing": 2.93,
      "frames": 13
    },
    {
      "star_id": "s1",
      "night": 9,
      "mag": 9.0,
      "mag_err": 0.04,
      "bv": 0.4,
      "airmass": 1.25,
      "seeing": 1.65,
      "frames": 27
    },
    {
      "star_id": "s2",
      "night": 9,
      "mag": 10.5,
      "mag_err": 0.05,
      "bv": 0.29,
      "airmass": 1.46,
      "seeing": 1.76,
      "frames": 24
    },
    {
      "star_id": "s3",
      "night": 9,
      "mag": 10.5,
      "mag_err": 0.04,
      "bv": 0.55,
      "airmass": 1.12,
      "seeing": 1.68,
      "frames": 22
    },
    {
      "star_id": "s4",
      "night": 9,
      "mag": 12.5,
      "mag_err": 0.05,
      "bv": 0.73,
      "airmass": 1.71,
      "seeing": 1.78,
      "frames": 17
    },
    {
      "star_id": "s5",
      "night": 9,
      "mag": 12.7,
      "mag_err": 0.06,
      "bv": 0.91,
      "airmass": 2.08,
      "seeing": 1.86,
      "frames": 10
    },
    {
      "star_id": "s6",
      "night": 9,
      "mag": 8.7,
      "mag_err": 0.04,
      "bv": 0.27,
      "airmass": 1.32,
      "seeing": 1.65,
      "frames": 27
    },
    {
      "star_id": "s7",
      "night": 9,
      "mag": 10.8,
      "mag_err": 0.05,
      "bv": 0.97,
      "airmass": 1.68,
      "seeing": 1.74,
      "frames": 19
    },
    {
      "star_id": "s8",
      "night": 9,
      "mag": 12.2,
      "mag_err": 0.05,
      "bv": 0.65,
      "airmass": 1.91,
      "seeing": 1.64,
      "frames": 15
    },
    {
      "star_id": "s1",
      "night": 10,
      "mag": 9.5,
      "mag_err": 0.06,
      "bv": 0.4,
      "airmass": 1.49,
      "seeing": 2.16,
      "frames": 25
    },
    {
      "star_id": "s2",
      "night": 10,
      "mag": 10.4,
      "mag_err": 0.07,
      "bv": 0.31,
      "airmass": 1.68,
      "seeing": 2.27,
      "frames": 22
    },
    {
      "star_id": "s3",
      "night": 10,
      "mag": 10.7,
      "mag_err": 0.06,
      "bv": 0.58,
      "airmass": 1.37,
      "seeing": 2.15,
      "frames": 21
    },
    {
      "star_id": "s4",
      "night": 10,
      "mag": 12.0,
      "mag_err": 0.07,
      "bv": 0.77,
      "airmass": 2.0,
      "seeing": 2.21,
      "frames": 17
    },
    {
      "star_id": "s5",
      "night": 10,
      "mag": 13.0,
      "mag_err": 0.08,
      "bv": 0.92,
      "airmass": 2.37,
      "seeing": 2.26,
      "frames": 9
    },
    {
      "star_id": "s6",
      "night": 10,
      "mag": 8.5,
      "mag_err": 0.05,
      "bv": 0.26,
      "airmass": 1.59,
      "seeing": 2.04,
      "frames": 27
    },
    {
      "star_id": "s7",
      "night": 10,
      "mag": 10.9,
      "mag_err": 0.06,
      "bv": 0.95,
      "airmass": 1.91,
      "seeing": 2.15,
      "frames": 19
    },
    {
      "star_id": "s8",
      "night": 10,
      "mag": 12.6,
      "mag_err": 0.07,
      "bv": 0.64,
      "airmass": 2.14,
      "seeing": 2.09,
      "frames": 15
    },
    {
      "star_id": "s1",
      "night": 11,
      "mag": 8.7,
      "mag_err": 0.03,
      "bv": 0.4,
      "airmass": 1.13,
      "seeing": 1.42,
      "frames": 27
    },
    {
      "star_id": "s2",
      "night": 11,
      "mag": 10.1,
      "mag_err": 0.03,
      "bv": 0.32,
      "airmass": 1.35,
      "seeing": 1.48,
      "frames": 25
    },
    {
      "star_id": "s3",
      "night": 11,
      "mag": 10.8,
      "mag_err": 0.03,
      "bv": 0.59,
      "airmass": 1.07,
      "seeing": 1.33,
      "frames": 23
    },
    {
      "star_id": "s4",
      "night": 11,
      "mag": 11.8,
      "mag_err": 0.04,
      "bv": 0.75,
      "airmass": 1.71,
      "seeing": 1.38,
      "frames": 19
    },
    {
      "star_id": "s5",
      "night": 11,
      "mag": 12.7,
      "mag_err": 0.05,
      "bv": 0.89,
      "airmass": 2.06,
      "seeing": 1.44,
      "frames": 12
    },
    {
      "star_id": "s6",
      "night": 11,
      "mag": 8.5,
      "mag_err": 0.03,
      "bv": 0.22,
      "airmass": 1.24,
      "seeing": 1.27,
      "frames": 28
    },
    {
      "star_id": "s7",
      "night": 11,
      "mag": 10.8,
      "mag_err": 0.04,
      "bv": 0.93,
      "airmass": 1.56,
      "seeing": 1.41,
      "frames": 21
    },
    {
      "star_id": "s8",
      "night": 11,
      "mag": 13.0,
      "mag_err": 0.04,
      "bv": 0.65,
      "airmass": 1.81,
      "seeing": 1.38,
      "frames": 17
    },
    {
      "star_id": "s1",
      "night": 12,
      "mag": 9.2,
      "mag_err": 0.07,
      "bv": 0.43,
      "airmass": 1.33,
      "seeing": 2.48,
      "frames": 26
    },
    {
      "star_id": "s2",
      "night": 12,
      "mag": 10.7,
      "mag_err": 0.07,
      "bv": 0.34,
      "airmass": 1.59,
      "seeing": 2.52,
      "frames": 23
    },
    {
      "star_id": "s3",
      "night": 12,
      "mag": 11.9,
      "mag_err": 0.07,
      "bv": 0.59,
      "airmass": 1.33,
      "seeing": 2.38,
      "frames": 22
    },
    {
      "star_id": "s4",
      "night": 12,
      "mag": 12.2,
      "mag_err": 0.08,
      "bv": 0.74,
      "airmass": 1.95,
      "seeing": 2.46,
      "frames": 17
    },
    {
      "star_id": "s5",
      "night": 12,
      "mag": 12.7,
      "mag_err": 0.09,
      "bv": 0.87,
      "airmass": 2.26,
      "seeing": 2.57,
      "frames": 9
    },
    {
      "star_id": "s6",
      "night": 12,
      "mag": 8.9,
      "mag_err": 0.07,
      "bv": 0.23,
      "airmass": 1.43,
      "seeing": 2.42,
      "frames": 26
    },
    {
      "star_id": "s7",
      "night": 12,
      "mag": 10.8,
      "mag_err": 0.08,
      "bv": 0.96,
      "airmass": 1.77,
      "seeing": 2.57,
      "frames": 18
    },
    {
      "star_id": "s8",
      "night": 12,
      "mag": 12.6,
      "mag_err": 0.08,
      "bv": 0.68,
      "airmass": 2.06,
      "seeing": 2.51,
      "frames": 14
    }
  ]
};
