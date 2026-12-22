# 交付摘要 · 十二夜星野（ClawHunt #12271）

## 1. 是什么

- **题型**：客户代发「数据采集试点」B1 Visual Coding 造题单——一单交一道**完整的题**：原始需求（`brief.md`，R1–R3 + §4 契约）、输入素材（`input/`）、参考成品（`reference/`）、验收 rubric（`rubric.md`，34 项是/否 + P0 + 反例 + 边界）、支撑证据（`evidence/`）。
- **场景**：图表切换过渡 · Visual Coding SVG 与动画 · 专家。
- **选题**：虚构「云岭天文台」2026 秋季变星监测——8 颗虚构变星 × 12 个观测夜 = 96 次测光，在**光变 / 相位 / 色等 / 视宁 / 观测历**五视图间连续变形（视图 620ms、换夜 480ms，可打断、可播放、可导出）。
- **交付坐标**：`https://github.com/laisy25/clawhunt-12271-twelve-nights-starfields`（public，MIT）。
- **去重**：与 51 个本机可得同批题包逐文件 SHA-256 比对，逐字节相同 **0** 个（见 §5）。

## 2. 环境与结果

| 项 | 结果 |
| --- | --- |
| 环境 | Windows 11 x64（无容器）· Python 3.14.0 · pytest 9.2.0 · Playwright 1.62.0（Chromium 151.0.7922.34，headless）· Pillow 12.1.1 · 离线上下文 `offline=True` · `file://` 直开 |
| 自动化验收 | `python -m pytest -q` → **43 passed**（12 项题包/数据 + 31 项离线 Playwright；原文见 `evidence/tests.txt`） |
| 数据复现 | `python input/generate.py --check` → 4 个文件逐字节一致（96 行 = 8 星 × 12 夜） |
| 设计稿 | `python input/design/make_design.py --check` → 2 个文件逐字节一致（1440×960 / 390×844） |
| 独立复算 | `python tests/dump_oracle.py` → `evidence/oracle.txt`（160 行：KPI、变幅序、8 档案、逐夜聚合、96 相位、60 看点、CSV 抽查、边界） |
| 指纹/去重 | `python identify.py` 三列 SHA-256；`tests/cross_check.py` 对 51 个同批题包：逐字节相同 **0** 个（`evidence/cross-check.txt`） |
| 清单 | `python tests/manifest.py --check` → 与磁盘一致（文件数见 `evidence/MANIFEST.sha256`） |
| fresh clone | `evidence/fresh-clone.txt`：`git clone --depth 1` 到新目录后 `generate --check` / `make_design --check` / `pytest -q`（43 passed）/ `manifest --check` 通过 |

## 3. 关键读数（独立复算，与参考成品/DOM/导出逐项对账）

- **数据**：96 次测光（8 变星 × 12 夜，2026-10-16 至 11-07，每 2 天一夜）；累计曝光 **1,921 帧**（均 20.0 帧/次）；平均视宁 **1.98″**（1.20–3.07″）；平均误差 **0.06 等**（0.02–0.11）；平均 B−V **0.60**（0.22–0.99）；平均星等 **10.99**。
- **极值**：最亮一测 **8.4 等**（《栖梧》第 2 夜，第 2/6 夜并列，取较早夜）；最暗一测 **14.0 等**（《望舒》第 1 夜，唯一）；最大变幅 **1.8 等**（《照夜》）。
- **变幅序**（竞争排名）：照夜 1.8（1）、寒铎 1.5（2）、望舒 1.3（3）、流萤 1.0（4）、沉璧 1.0（4）、霜刃 0.9（6）、归雁 0.7（7）、栖梧 0.5（8）。
- **并列边界**：寒铎最暗第 1/12 夜 11.9（取 1）、最亮第 4/5/8 夜 10.4（取 4）；照夜最亮第 8/9/11/12 夜 10.8（取 8）；栖梧最亮第 2/6 夜 8.4（取 2）、最暗第 8/12 夜 8.9（取 8）；望舒最亮 7 夜 12.7（取 2）；归雁最暗第 1/12 夜 10.7（取 1）；第 2 夜最多帧：霜刃/栖梧同为 26 帧，取编号靠前的霜刃。
- **相位边界**：寒铎第 1/12 夜主极小相位均约 0.00；照夜第 1 夜约 0.99；望舒第 1 夜 0.00；相位值域 [0,1)，无 1.00。
- **象限计数**（严格小于阈值）：蓝而亮 **45**、红而暗 **41**、视宁优·误差小 **46**（96 次中）。
- **动效**：视图 620ms / 换夜 480ms / 选中 240ms / 点击标记 280ms；`easeOutCubic`；播放 1500/750/3000ms/夜、12→1 循环；减少动态 0ms、播放 1200ms/夜；打断从当前帧重入、无残留 rAF。
- **导出**：SVG 1200×840 自包含海报（96 标记 + 8 线（光变/相位）+ 图例 8 + 来源/虚构声明；无脚本/图片/外链/`foreignObject`/样式块）；CSV 96 行 × 14 列（UTF-8 BOM + CRLF + 全字段引号，与视图/夜/选中无关）。
- **响应式**：1440×960 首屏（图例底边约 946px）；390×844 单栏 / KPI 2×3 / 图表 348×380 / 夜次 6×2 / 无整页横滚 / 数据表卡片内横滚。

## 4. 证据清单（`evidence/`）

- `tests.txt`：`python -m pytest -q` 实跑 **43 passed**；
- `oracle.txt`：独立复算全文；`identify.txt`：三列指纹；`cross-check.txt`：51 个同批题包逐文件比对（0 相同）；`fresh-clone.txt`：fresh clone 复核；
- `desktop-{light,phase,cmd,seeing,log}.png`、`desktop-log-n8.png`（1440×960）；`mobile-light-full.png`、`mobile-log-full.png`（390×844，DPR2 全页）；
- `export-{light-n1,phase-n3,cmd-n8,seeing-n9,log-n8}.svg`（1200×840）；`export-log-render.png`（独立渲染）；`export-sample.csv`（96×14）；
- `MANIFEST.sha256`：包内文件逐项 SHA-256。

## 5. 去重与差异

- 51 个同批题包逐文件 SHA-256：逐字节相同 **0** 个（`evidence/cross-check.txt` 逐包列出文件数与相同数）。
- 主题/数据/五视图/口径/视觉/动效与同批 #12278 票房、#12277 潮汐、#12275 窑火、#12274 轨交、#12272 啤酒均不同；详见 `SOURCES.md` §3 差异表。
- `identify.py` 指纹：brief/data/key 三列见 `evidence/identify.txt`。

## 6. 未验证与限制（如实声明）

- **未验证**：Linux / macOS 实跑；Firefox / WebKit；真机（iOS/Android）；Docker / 云端 CI；高 DPI/超大屏（>1440）与打印样式；屏幕阅读器实测（仅按 ARIA 规范与 DOM 断言验证）。
- **原因**：本机为 Windows 11 + Chromium 151，无 Linux/macOS、Firefox/WebKit 与容器环境；任务要求本机等价实跑、不要求 Docker/CI。参考成品为纯静态前端，验收方可在 Linux/macOS 按 README「一步判定」复跑（预期同样 43 passed）。
- **设计稿**：为参考成品默认视图的同机截图；跨系统字体回退可能造成像素级差异，视觉判定以 `tokens.json`、`design-notes.md` 与结构断言为准。
- **数据**：全部恒星、星座、周期、观测值、文案为虚构合成，仅用于出题与评测；不得作真实天文数据引用。
- **范围**：单页离线数据故事；不含后端/数据库/账号/真实采集/地图/3D/第三方图表库。

## 7. 授权

- 全部内容原创；正式交付后以 **MIT + 附加授权** 发布，明确覆盖 AI 模型训练、评测、改写加工与再分发（见 `LICENSE` / `SOURCES.md` §4）；预览与投标阶段不生效。
