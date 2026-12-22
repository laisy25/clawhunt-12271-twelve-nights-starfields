# 输入素材 · 十二夜星野

给做题者（执行方）的全部输入素材；`reference/`、`rubric.md`、`tests/`、`evidence/` 由验收方持有，不随 `input/` 下发。

## 目录

```
input/
├── README.md                   本文件
├── generate.py                 确定性数据生成器（无随机、无依赖）：
│                                 python input/generate.py           # 重写 data/* 与 reference/data.js
│                                 python input/generate.py --check   # 只校验，逐字节比对
├── data/
│   ├── README.md               数据字典、星表/夜表、派生口径、边界样例
│   ├── observations.csv        96 行 × 8 原始字段（star_id, night, mag, mag_err, bv, airmass, seeing, frames）
│   ├── stars.json              8 颗虚构变星：名称/星座/类型/周期/历元/题记/观察备注
│   └── meta.json               观测季、MJD 标尺（61329.0 起每 2 天一夜）、12 夜日期/星期/月相、虚构声明
└── design/
    ├── design-notes.md         视觉口径：色彩/字体/布局/图表语言/动效/响应式/无障碍
    ├── tokens.json             视觉与动效 token（颜色、字号、边距、标尺、时长、断点、导出）
    ├── design-desktop.png      设计稿：1440×960 首屏（默认状态 光变 · 第 1 夜）
    ├── design-mobile.png       设计稿：390×844 首屏（默认状态 光变 · 第 1 夜）
    └── make_design.py          设计稿重建与逐字节校验：python input/design/make_design.py [--check]
```

## 怎么用

1. 读 `../brief.md`（三轮需求 + §4 验收契约）与 `design/design-notes.md`、`design/tokens.json`。
2. 用 `data/` 的原始字段与 `data/README.md` 的口径做单页离线作品；**不得修改原始数据**，派生值（相位/变幅/均值/排名/极值/象限计数）在运行时实时计算。
3. 视觉目标见 `design/design-desktop.png` 与 `design/design-mobile.png`；以 token 与设计说明为口径，设计稿是参考成品默认状态的目标参考。
4. 自测：`python input/generate.py --check` 校验数据未被改动；按 brief §4 逐条写断言（推荐离线 Playwright，`offline=True`）。

## 数据来源

- 8 颗变星的名称、星座、类型、周期、历元、观测值、文案全部为**原创虚构合成**；无真实天文数据、真实机构、个人信息或第三方素材。
- 数据由 `generate.py` 的固定常量表 + 确定性公式生成（无随机数、无外部依赖）；`--check` 逐字节校验 `input/data/*` 与 `reference/data.js` 四个文件。
- 生成器同时产出 `reference/data.js`（`window.STORY_DATA = {...}`，只含原始字段）。做题者可以只读 `data/*`，不依赖 `reference/`。

## 设计稿重建

```sh
python input/design/make_design.py           # 从 reference/ 默认状态重建两张设计稿
python input/design/make_design.py --check   # 与现有设计稿逐字节比对（同机同 Chromium）
```

设计稿依赖 Playwright + Chromium 与系统字体栈；跨系统字体回退可能产生像素差异，判定以 `tokens.json`、`design-notes.md` 与结构断言为准。
