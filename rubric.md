# 验收 rubric · 十二夜星野（图表切换过渡 · Visual Coding SVG 与动画 · 专家）

> 适用对象：参考成品 `reference/`、题包 `brief.md` + `input/` + `rubric.md` 与证据 `evidence/`。
> 判定原则：每条给出「是（满足即通过）」与「否（出现即不通过）」两类**可判定**条件；验收方按 §2 判定总表逐条打勾；P0 条目不通过则整题不达标。
> 全部数字由独立复算 oracle（只读 `input/data/` 原始字段）给出，不依赖参考成品代码；对应期望见 `evidence/oracle.txt` 与 `evidence/tests.txt`（43 项自动化验收）。

## 1. 验收原文（平台 5 条，逐条对应）

1. 一道完整的「图表切换过渡·Visual Coding SVG 与动画·专家」题：原始需求、输入素材、参考成品、rubric 四部分齐全，放一个目录/仓库。
2. 参考成品能在干净环境启动运行，与原始需求逐条对应，达可交付水准。
3. rubric 对视觉、功能、定量结果各有可判定（是/否）的达标条件。
4. 附素材来源与授权说明（覆盖训练并允许改写）。
5. 属指定场景与题型，不与其他单重复。

## 2. 判定总表（34 项：视觉 V1–V8 / 功能 F1–F12 / 定量 Q1–Q9 / 来源 S1–S5）

> 每行「是：」为达标判据（全部满足记「是」），「否：」为否决判据（任一出现记「否」）；末列为证据与自动化用例。

### 2.1 视觉（V1–V8）

| 编号 | 判定项 | 是：满足即通过 | 否：出现即不通过 | 证据 / 用例 |
| --- | --- | --- | --- | --- |
| V1 | 夜间天文台色彩体系 | 底色 `#070b1a`、星金 `#f6c56b` + 极光青 `#63d2c8` 双强调；8 颗变星固定 8 色且与 `tokens.json` 的 `colors.stars`、参考成品、图例、标记、导出逐值一致 | 底色/强调色偏离 token；8 色少于 8 种或同一星在视图/图例/导出中变色 | `input/design/tokens.json`；`test_design_assets_and_tokens`；`test_default_state_and_kpis` |
| V2 | 字体与排版气质 | 衬线中文标题（H1 46px 桌/37px 手）+ 等宽数字/刻度/日期；仅系统字体栈、无字体文件、无外链；行高/字距与 `design-notes.md` 一致 | 引入外链字体/打包字体文件；标题/数字全用默认无衬线导致气质不符；出现默认蓝色链接/未样式化控件 | `input/design/design-notes.md`；`test_sources_license_and_compliance` |
| V3 | 桌面 1440×960 首屏 | 首屏可见 H1、六项 KPI（6 列一行）、完整图表（宽=容器宽、高 420）、12 夜按钮（一行）、8 项图例（一行，底边 ≤ 960）；侧栏与图表卡顶部对齐；无横向溢出 | 图例/夜次/图表被挤出首屏；KPI 非 6 列；出现整页横向滚动；侧栏与图表卡明显错位 | `evidence/desktop-light.png`；`test_desktop_first_screen_layout` |
| V4 | 手机 390×844 布局 | 单栏；KPI 2 列 × 3 行；图表紧凑（宽=容器宽≈348、高 380）；tab 5 等分（高 ≥ 38px）；夜次 6×2（高 ≥ 42px）；图例换行（高 ≥ 36px）；数据表卡片内横滚；整页 `scrollWidth == 390` | 整页横向滚动；KPI 仍 6 列/挤成 1 列；夜次不在 6×2；按钮触控高 < 36px；数据表撑破卡片 | `evidence/mobile-light-full.png`、`evidence/mobile-log-full.png`；`test_mobile_layout_and_touch` |
| V5 | 五视图静态层语言 | 光变/相位/色等/视宁/观测历的轴标题、刻度、均值参考线、四象限文字、行标签、月相/日期注记逐字齐全（见 brief §4.3–4.4）；星等轴反向（越小越亮，向上更亮） | 星等轴未反向；缺参考线/四象限/行序说明；轴标题/刻度缺失或错字；月相注记出现在紧凑布局挤压图表 | `test_initial_light_geometry`、`test_phase_geometry_matches_oracle`、`test_cmd_geometry_and_bubbles`、`test_seeing_geometry_and_refs`、`test_log_geometry_rows_pills_and_moon` |
| V6 | 图例 / 档案 / 侧栏层级 | 图例 8 枚按变幅降序（照夜→…→栖梧）并显示「星名 + 变幅」；档案默认《照夜》与 chip「变幅之首」；侧栏三卡（看点/档案/带走这一页）；数据表默认折叠 | 图例顺序非变幅序；默认档案不是照夜；chip 文案不符；数据表默认展开或不可折叠 | `test_default_state_and_kpis`、`test_legend_selection_and_profiles_all_stars`、`test_data_table_matches_oracle` |
| V7 | 状态可辨识 | 当前 tab 为星金实心；当前夜为极光青描边/底色；选中星白边 1.8、线宽 3.2 且档案/图例/状态栏同步；当前夜在色等/视宁/观测历中满透明、其余 0.22/0.26/0.62；色带仅光变/观测历可见 | 当前态不可辨（选中与未选中同形同色）；选中高亮错星/漏线；当前夜透明度规则错；色带在色等/视宁/相位仍显示 | `test_selected_star_highlight_all_views`、`test_cmd_geometry_and_bubbles`、`test_log_geometry_rows_pills_and_moon` |
| V8 | 无第三方/无外链资产 | 仅 5 个本地文件（index.html/styles.css/data.js/engine.js/app.js）；无图片/外链字体/图标库/图表库；星图纹章为内联 SVG、夜空为 CSS 渐变；严格 CSP 生效 | 任一外链请求；第三方库（D3/ECharts/GSAP/React 等）；内联脚本或内联样式；`<img>` 外链 | `test_offline_boot_no_network`、`test_sources_license_and_compliance` |

### 2.2 功能（F1–F12）

| 编号 | 判定项 | 是：满足即通过 | 否：出现即不通过 | 证据 / 用例 |
| --- | --- | --- | --- | --- |
| F1 | 离线启动与图元 | `file://` 直开，`body[data-ready="true"]`；96 枚 `mark` + 8 条 `star-line`；控制台零 error/pageerror；零外部请求；`file://` 页面加载 5 个本地文件 | 启动报错/白屏；标记数 ≠ 96；有外链请求；控制台报错 | `test_offline_boot_no_network` |
| F2 | 五视图切换 | 20 组两两切换全部收束到目标几何；静态层仅当前视图 opacity=1；色带/线宽/透明度按视图正确 | 任一视图切换后几何错误/静态层叠加/残留动画；切到相同视图仍重播 | `test_transition_all_pairs`、`test_phase_geometry_matches_oracle`、`test_cmd_geometry_and_bubbles`、`test_seeing_geometry_and_refs` |
| F3 | 换夜 | 12 个夜次按钮；点击后选中夜半径/透明度、色带、标题、看点和状态栏同步；`第 12 夜 ↔ 第 1 夜` 键盘/播放回绕 | 夜次不切换/切错夜；标题或看点不更新；选中夜高亮留在旧夜 | `test_night_switch_marks_band_and_title`、`test_night_transition_midframe` |
| F4 | 连续变形与打断 | 视图 620ms、换夜 480ms、`easeOutCubic`；中帧位于起终点之间；视图切换时静态层交叉淡入淡出且 opacity 之和≈1；打断从当前插值帧重入、不跳回起点；连点只保留最后目标；空闲后无残留 rAF、无重复标记 | 整层硬切/淡入淡出冒充变形；打断跳回起点或重播；580ms 已收束（早于 620ms）或 620ms 仍在动；空闲后几何仍变化 | `test_transition_view_continuity_and_timing`、`test_transition_interruption_and_rapid_switch`、`test_transition_all_pairs` |
| F5 | 播放/速度/循环 | 播放/暂停按钮文本与 `aria-pressed` 同步；1× 1500ms、2× 750ms、0.5× 3000ms 每夜；第 12 夜后回第 1 夜；暂停不再推进；播放中手动换夜/切视图重置计时 | 速度不符（如 1× 用到 1400ms）；不循环；暂停仍推进；手动换夜后仍按旧节拍触发 | `test_play_pause_speed_and_loop` |
| F6 | 键盘操作 | tablist `←/→/Home/End` + roving tabindex + 焦点移动；夜次 `←/→/Home/End` 回绕；图表区 `←/→` 回绕换夜、`1–5` 切视图、`Space`/`P` 播放暂停；`Esc` 取消选中；`:focus-visible` 2px 星金描边 | 方向键不移动焦点/不回绕；数字键无效；Space 只滚动不播放；焦点不可见；Esc 不清选中 | `test_keyboard_tabs_nights_and_wrap`、`test_keyboard_chart_shortcuts`、`test_accessibility_contract` |
| F7 | 选中与 tooltip | 悬停显示 4 行 tooltip（星名、夜/日期/星期、视星等、误差、B−V、大气质量、视宁、帧数、相位、变幅、平均星等）且不越界；移出即隐藏；点标记选中该星并定位夜；再点同一标记取消且夜不变；点图例切换；`Esc` 清除 | tooltip 缺字段/不隐藏/越界；点标记不定位夜；再点未取消；选中后夜被重置；Esc 无效 | `test_tooltip_content_and_hide`、`test_mark_click_selection_and_esc`、`test_legend_selection_and_profiles_all_stars` |
| F8 | URL 深链 | 加载 `#view=…&night=…&star=…` 恢复状态；操作后 `replaceState` 不增加历史；`hashchange` 应用新状态（未带 star 即清除选中）；非法值逐项回退并写回规范 hash；页内 `#main` 不重置状态并写回规范 hash | 历史长度增长；非法 hash 崩溃或停在中途；`hashchange` 不生效；点击跳过链接清空视图/选中 | `test_hash_deeplink_and_history`、`test_accessibility_contract` |
| F9 | 复制链接 | 写入含 hash 的完整 URL，状态栏「链接已复制：<url>」、toast「链接已复制」；剪贴板拒绝时降级 `execCommand`，仍失败提示「复制失败，请手动复制地址栏链接」且不重复写入 | 复制缺失 hash；成功无提示；失败无降级或静默失败；两次写入剪贴板 | `test_copy_link_and_fallback` |
| F10 | 导出 SVG | 1200×840 自包含海报；文件名 `yunling-2026-<view>-n<night>.svg`；含 96 标记、线条（仅光变/相位）、当前视图静态层、图例 8、品牌/标题/副标题/提示/来源/虚构声明；选中星白边；无脚本/图片/外链/`foreignObject`/样式块；可独立打开渲染 | 缺标记/图例/来源；含脚本、图片、外链、`foreignObject`；文件名或尺寸错；独立打开报错或空白；选中态未导出 | `test_export_svg_all_views_and_selection`、`test_export_svg_renders_standalone` |
| F11 | 导出 CSV 与数据表 | CSV 96 行 × 14 列、BOM + CRLF + 全字段引号、逐格等于 oracle、与视图/夜/选中无关；数据表默认折叠、14 列 `scope="col"`、96 行逐格等于 CSV、行序观测夜→星表编号、可收起 | 少列/少行/错格；缺 BOM 或裸 LF；CSV 随视图变化；表头/行序不一致；数据表不能展开或撑破布局 | `test_export_csv_exact`、`test_data_table_matches_oracle` |
| F12 | 响应式重排与减少动态 | 视口 1440→900→390→1440 瞬时重排（不触发过渡），保持视图/夜/选中/hash；H 在 420↔380 切换、几何按新 W 重算；`prefers-reduced-motion` 切换 0ms、无补间、播放 1200ms/夜 | 重排后状态/选中/hash 丢失；重排触发动画；减少动态下仍有补间或播放照旧 1500ms | `test_resize_relayout`、`test_reduced_motion_instant` |

### 2.3 定量（Q1–Q9）

| 编号 | 判定项 | 是：满足即通过 | 否：出现即不通过 | 证据 / 用例 |
| --- | --- | --- | --- | --- |
| Q1 | 相位折叠 | `phase=((mjd−epoch) mod period)/period`，MJD 自 61329.0 每 2 天；相位 ∈ [0,1)；寒铎第 1/12 夜 ≈0.00、照夜第 1 夜 ≈0.99；相位折线按相位升序 | 相位公式/历元错；出现 1.00 或负相位；相位折线按夜序连接 | `test_oracle_boundaries_ties_and_extremes`、`test_phase_geometry_matches_oracle`、`test_oracle_all_insights_and_profiles` |
| Q2 | 变幅与竞争排名 | 变幅 1.8/1.5/1.3/1.0/1.0/0.9/0.7/0.5；变幅序 照夜、寒铎、望舒、流萤、沉璧、霜刃、归雁、栖梧；流萤/沉璧并列第 4、霜刃第 6（跳号） | 任一变幅错；把并列排成 4、5 且后续不跳号；图例/行序与变幅序不一致 | `test_oracle_boundaries_ties_and_extremes`、`test_oracle_formats_and_kpis` |
| Q3 | 最亮/最暗与并列 | 寒铎最暗 1/12 夜并列 11.9（取 1）、最亮 4/5/8 夜并列 10.4（取 4）；照夜最亮 8/9/11/12 夜并列 10.8（取 8）；栖梧最亮 2/6 夜并列 8.4（取 2）；望舒最亮 7 夜并列 12.7（取 2）；全场最亮 8.4 栖梧第 2 夜、最暗 14.0 望舒第 1 夜；跨星并列取星表编号靠前 | 取并列中的最后一夜/任意夜；漏「（并列 N 夜）」；全场最亮/最暗选错星或错夜；寒铎最暗未取第 1 夜 | `test_oracle_boundaries_ties_and_extremes`、`test_legend_selection_and_profiles_all_stars`、`test_default_state_and_kpis` |
| Q4 | 均值与参考线 | 平均视宁 1.98″（1.20–3.07）、平均误差 0.06（0.02–0.11）、平均 B−V 0.60（0.22–0.99）、平均星等 10.99、累计曝光 1,921 帧（平均 20.0 帧/次）；参考线/象限阈值 = 上述保留 2 位后的值 | 任一均值错；参考线用未舍入值导致象限计数偏差；曝光合计错误 | `test_oracle_formats_and_kpis`、`test_cmd_geometry_and_bubbles`、`test_seeing_geometry_and_refs` |
| Q5 | 六项 KPI | 值与副标逐字：`96 次`/`8 颗变星 × 12 夜`；`1,921 帧`/`平均 20.0 帧/次`；`1.98″`/`1.20–3.07″`；`8.4 等`/`《栖梧》· 第 2 夜（并列 2 夜）`；`14.0 等`/`《望舒》· 第 1 夜`；`1.8 等`/`《照夜》· 变幅第 1` | 任一 KPI 值/副标不符；单位/格式/并列说明缺失；千分位缺失 | `test_default_state_and_kpis`、`test_oracle_formats_and_kpis` |
| Q6 | 60 条看点 | 5 视图 × 12 夜逐字等于独立复算；光变含最亮/最暗/当夜均/较上一夜方向与差值（第 1 夜「观测季首夜」、第 7 夜「持平」）；相位含最小/最大相位星、≥0.75 颗数、变幅之首；色等含最蓝/最红、当夜均值、蓝而亮次数；视宁含区间、全场均值、视宁优·误差小次数；观测历含月相、当夜帧数、最多帧星、全场累计、平均视宁 | 任一文案与 oracle 不一致；方向写反（变亮/变暗）；并列时选错星；数字/单位错 | `test_insights_match_oracle_all_views`、`test_oracle_all_insights_and_profiles` |
| Q7 | 象限计数 | 96 次中「蓝而亮」45、「红而暗」41、「视宁优·误差小」46；严格小于阈值；分夜计数与合计一致；当夜 0 次时明确写「0 次」 | 把等于阈值计入；合计与分夜不一致；「蓝而亮」/「视宁优·误差小」口径对调 | `test_oracle_formats_and_kpis`、`test_oracle_all_insights_and_profiles` |
| Q8 | 五视图几何 | 平面坐标、半径、气泡、曝光条宽/高、色带、线宽、边距、标尺逐项等于 brief §4.3 公式（神谕式独立推导，容差 ≤ 0.8px；收束后 ≤ 0.05px） | 任一视图比例尺/边距错；气泡半径未按 `√帧数`；曝光条宽未按帧数线性映射；色带位置/尺寸错；标记越出 SVG | `test_initial_light_geometry`、`test_phase_geometry_matches_oracle`、`test_cmd_geometry_and_bubbles`、`test_seeing_geometry_and_refs`、`test_log_geometry_rows_pills_and_moon`、`test_night_transition_midframe` |
| Q9 | 导出数值与逐格 | SVG 用导出布局（1200×840，topPad 116 / bottomPad 56，x0=88、x1=1172、y0=162、y1=728）复算 96 标记几何与线节点；CSV 14 列 × 96 行逐格等于 oracle（含相位 2 位、月相整数） | 导出几何仍用屏幕坐标；CSV 错格/漏行/顺序错；相位或舍入与口径不符 | `test_export_svg_all_views_and_selection`、`test_export_csv_exact`、`test_oracle_formats_and_kpis` |

### 2.4 来源与合规（S1–S5）

| 编号 | 判定项 | 是：满足即通过 | 否：出现即不通过 | 证据 / 用例 |
| --- | --- | --- | --- | --- |
| S1 | 原创与虚构 | 8 颗变星、星座、周期、观测值、文案与代码均为原创虚构；`meta.json` 与 SOURCES 明确虚构、不得作真实天文数据；无真实机构/星表/个人信息/凭证 | 出现真实天文数据/真实机构名/可识别个人信息/有效凭证；未声明虚构 | `test_sources_license_and_compliance`、`test_data_integrity_and_dates` |
| S2 | 授权覆盖训练与改写 | `LICENSE` 为 MIT + 附加授权，明确覆盖 AI 模型训练、评测、改写加工与再分发；保留版权与许可声明；正式交付后生效、非独占 | 无 MIT/无训练评测改写授权/禁止改写/未保留声明 | `test_sources_license_and_compliance`、`test_four_parts_present` |
| S3 | 可追溯与可复现 | `input/generate.py --check` 逐字节复现 4 个文件；`data.js` 只含原始字段；全部派生值浏览器端实时计算；星表备注与实测一致 | 手改数据与生成器不一致；预存相位/变幅/均值/排名；备注数字与数据不符 | `test_data_reproducible_from_generator`、`test_data_integrity_and_dates` |
| S4 | 去重 | `identify.py` 三列指纹可复算；`evidence/cross-check.txt` 对本机全部同批题包逐文件比对为 0 个逐字节相同；SOURCES 给出与 12278/12277/12275/12274/12272 在主题/数据/视图/视觉/动效上的差异 | 任一同批题包文件逐字节相同；指纹相同；未做去重或差异说明与事实不符 | `test_identify_and_dedup` |
| S5 | 证据与复跑 | `evidence/` 含 tests.txt（43 passed）、oracle.txt、6 张桌面截图、2 张手机全页、5 份 SVG、CSV 样例、渲染图、指纹、去重、fresh clone 记录、summary、MANIFEST；`manifest.py --check` 与磁盘一致；无伪造输出 | 缺证据/清单不一致/测试未全绿/证据与仓库状态矛盾；伪造跨环境记录 | `test_evidence_bundle`、`test_readme_acceptance_and_commands` |

## 3. 验收原文 → 判定与用例对照

| 验收原文 | 判定条目 | 代表性用例 | 期望结果 |
| --- | --- | --- | --- |
| 1 四部分齐全，放一个目录/仓库 | V1–V8、S1–S5 的交付物前提 | `test_four_parts_present`、`test_readme_acceptance_and_commands`、`test_data_reproducible_from_generator`、`test_rubric_has_yes_no_items_in_three_families_and_test_mapping` | brief（R1–R3+§4 契约）、`input/`（数据+口径+设计稿）、`reference/`（离线成品）、`rubric.md`（34 项+反例+对照+P0+边界）齐全；一个 git 仓库 |
| 2 干净环境启动运行、逐条对应需求 | V3–V7、F1–F12、Q1–Q9 | `test_offline_boot_no_network`、`test_default_state_and_kpis`、`test_transition_all_pairs`、`test_export_svg_all_views_and_selection`、`test_mobile_layout_and_touch`、`test_reduced_motion_instant` | `file://` 零请求零报错启动；默认态读数=oracle；20 组切换、播放/打断、深链、导出、手机、无障碍全部通过；43 passed |
| 3 rubric 视觉/功能/定量各有是/否条件 | V1–V8、F1–F12、Q1–Q9 | `test_rubric_has_yes_no_items_in_three_families_and_test_mapping`、`test_oracle_boundaries_ties_and_extremes`、`test_oracle_formats_and_kpis`、`test_oracle_all_insights_and_profiles` | 34 条是/否判定；每题 ≥1 个「是」与「否」；反例、P0、边界、验收原文对照与用例映射齐备 |
| 4 来源与授权（覆盖训练并允许改写） | S1–S5 | `test_sources_license_and_compliance`、`test_design_assets_and_tokens`、`test_identify_and_dedup` | 原创虚构声明；MIT + 训练/评测/改写授权；无真实数据/外链/第三方库；指纹与 0 相同文件可复跑 |
| 5 属指定场景与题型、不与其他单重复 | V1–V8、S4 | `test_identify_and_dedup`、`test_offline_boot_no_network`、`test_design_assets_and_tokens` | 场景「图表切换过渡 · Visual Coding SVG 与动画 · 专家」；主题/数据/五视图/视觉/动效与同批票房/潮汐/窑火/轨交/啤酒题均不同；0 个逐字节相同文件 |

## 4. 关键边界样例（必测）

| 边界 | 期望 | 对应条目 / 用例 |
| --- | --- | --- |
| 寒铎最暗夜并列 | 第 1、12 夜同为 11.9 等；取第 1 夜并显示「（并列 2 夜）」 | Q3；`test_oracle_boundaries_ties_and_extremes`、`test_legend_selection_and_profiles_all_stars` |
| 寒铎最亮夜并列 | 第 4、5、8 夜同为 10.4 等；取第 4 夜 | Q3；`test_legend_selection_and_profiles_all_stars` |
| 栖梧最亮/最暗并列 | 最亮第 2、6 夜 8.4（取 2）；最暗第 8、12 夜 8.9（取 8） | Q3、Q5；`test_default_state_and_kpis` |
| 照夜最亮夜并列 | 第 8、9、11、12 夜同为 10.8 等；取第 8 夜 | Q3；`test_legend_selection_and_profiles_all_stars` |
| 望舒最亮 7 夜并列 | 第 2、4、5、7、9、11、12 夜同为 12.7 等；取第 2 夜 | Q3；`test_oracle_boundaries_ties_and_extremes` |
| 全场最亮并列 | 8.4 等出现在栖梧第 2、6 夜；KPI 取第 2 夜并标「（并列 2 夜）」 | Q3、Q5；`test_default_state_and_kpis` |
| 变幅并列与竞争排名 | 流萤/沉璧同为 1.0 等 → 并列第 4；霜刃第 6；图例/行序按星表编号：流萤在沉璧前 | Q2；`test_oracle_boundaries_ties_and_extremes` |
| 相位 0/1 边界 | 寒铎第 1/12 夜相位约 0.00、照夜第 1 夜约 0.99；折线不跨接缝；相位并列按夜序 | Q1；`test_phase_geometry_matches_oracle` |
| 均值/象限严格小于 | 参考线 0.60 / 10.99 / 1.98 / 0.06；恰好等于阈值不计入；蓝而亮 45、视宁优·误差小 46 | Q4、Q7；`test_oracle_formats_and_kpis` |
| 换夜方向文案 | 第 2 夜「变亮 0.49 等」；第 5 夜「变暗 0.02 等」；第 7 夜「持平」；第 1 夜「观测季首夜」；第 12 夜「变暗 0.33 等」 | Q6；`test_insights_match_oracle_all_views` |
| 窗口打断 | 620ms 过渡中 580ms 仍 `data-animating="true"`、660ms 收束；打断瞬间几何等于中帧 | F4；`test_transition_view_continuity_and_timing`、`test_transition_interruption_and_rapid_switch` |
| 回绕 | 夜次键盘 `12→1`、`1→12`；播放 `12→1` | F3、F5、F6；`test_keyboard_tabs_nights_and_wrap`、`test_play_pause_speed_and_loop` |
| 减少动态 | 切换 0ms 瞬时；播放 1200ms/夜且无补间 | F12；`test_reduced_motion_instant` |

## 5. 反例（常见不合格，验收时直接判「否」）

- **拿淡入淡出冒充变形**：视图切换时旧图层整体淡出、新图层整体淡入，标记没有从旧位置移动到新位置 → F4 否。
- **打断跳回起点**：过渡中切视图，标记先跳回上一视图起点再出发 → F4 否；测试以打断瞬间几何是否保持中帧判定。
- **星等轴不反向**：视星等 14.0 的画在顶部、8.4 画在底部 → V5、Q8 否。
- **并列任取一夜**：寒铎最暗取第 12 夜、照夜最亮取第 12 夜或栖梧最亮取第 6 夜 → Q3 否；必须取较早夜且跨星并列取星表编号靠前。
- **竞争排名写成 1–8 连续名次**：流萤第 4、沉璧第 5、霜刃第 6 → Q2 否；应并列第 4 后跳到第 6。
- **均值阈值用未舍入值或把等于阈值计入象限**：蓝而亮/视宁优·误差小次数偏离 45/46 → Q4、Q7 否。
- **变亮/变暗写反**：光变第 2 夜写「变暗 0.49 等」→ Q6 否（均值星等下降 = 变亮）。
- **把派生值写回数据**：`observations.csv` 多出 `phase`/`amp` 列或 `data.js` 预存均值 → S3 否。
- **导出带外链/脚本**：SVG 含 `<script>`、`<image>`、`href` 或 `http`（`xmlns` 除外）→ F10 否。
- **CSV 随状态变化**：切到观测历第 8 夜后导出的 CSV 与默认态不同 → F11 否。
- **跳过链接重置状态**：点击 `#main` 后视图/夜/选中被清空 → F8 否。
- **手机整页横向滚动**或 12 夜按钮挤成一行 → V4 否。
- **伪造跨环境记录**：本机无 Linux/macOS/Docker 却写「已在 Linux 跑通」→ S5 否；必须如实声明未验证范围。

## 6. P0 达标线（全部通过才视为题目可用；任一否 → 整题退回）

| 编号 | P0 条目 | 通过线 |
| --- | --- | --- |
| P0-1 | 四部分齐全 / 可复现 | `test_four_parts_present`、`test_data_reproducible_from_generator`、`test_evidence_bundle` 全过 |
| P0-2 | 离线启动与五视图正确 | `test_offline_boot_no_network`、`test_initial_light_geometry`、`test_phase_geometry_matches_oracle`、`test_cmd_geometry_and_bubbles`、`test_seeing_geometry_and_refs`、`test_log_geometry_rows_pills_and_moon` 全过 |
| P0-3 | 连续变形/打断/播放 | `test_transition_view_continuity_and_timing`、`test_transition_interruption_and_rapid_switch`、`test_transition_all_pairs`、`test_play_pause_speed_and_loop`、`test_reduced_motion_instant` 全过 |
| P0-4 | 口径与并列/排序边界 | `test_oracle_boundaries_ties_and_extremes`、`test_oracle_formats_and_kpis`、`test_oracle_all_insights_and_profiles`、`test_insights_match_oracle_all_views` 全过 |
| P0-5 | 导出/深链/手机/无障碍 | `test_export_svg_all_views_and_selection`、`test_export_csv_exact`、`test_hash_deeplink_and_history`、`test_mobile_layout_and_touch`、`test_accessibility_contract` 全过 |
| P0-6 | 来源/授权/去重/证据 | `test_sources_license_and_compliance`、`test_identify_and_dedup`、`test_evidence_bundle`、`test_readme_acceptance_and_commands` 全过 |

> 补充（非 P0，但影响交付品质）：视觉 V1–V8 由验收方对照设计稿与参考成品人工复核；F2/F6/F7/F9/F12/Q8/Q9 的覆盖由 43 项自动化验收与截图/导出证据共同佐证。

## 7. 测试 ↔ 需求覆盖（43 项自动化验收）

| 组别 | 用例 | 覆盖 |
| --- | --- | --- |
| 题包与数据（12） | `test_four_parts_present`、`test_data_reproducible_from_generator`、`test_data_integrity_and_dates`、`test_oracle_boundaries_ties_and_extremes`、`test_oracle_formats_and_kpis`、`test_oracle_all_insights_and_profiles`、`test_rubric_has_yes_no_items_in_three_families_and_test_mapping`、`test_sources_license_and_compliance`、`test_design_assets_and_tokens`、`test_identify_and_dedup`、`test_evidence_bundle`、`test_readme_acceptance_and_commands` | 四部分、数据可复现、口径边界、rubric、来源授权、设计稿、去重、证据、README |
| 启动与读数（4） | `test_offline_boot_no_network`、`test_default_state_and_kpis`、`test_desktop_first_screen_layout`、`test_tooltip_content_and_hide` | 离线零请求、六 KPI、首屏布局、tooltip |
| 五视图几何（5） | `test_initial_light_geometry`、`test_phase_geometry_matches_oracle`、`test_cmd_geometry_and_bubbles`、`test_seeing_geometry_and_refs`、`test_log_geometry_rows_pills_and_moon` | 五视图标记/线/色带/静态层/透明度/半径/气泡/曝光条 |
| 交互与状态（8） | `test_night_switch_marks_band_and_title`、`test_mark_click_selection_and_esc`、`test_legend_selection_and_profiles_all_stars`、`test_selected_star_highlight_all_views`、`test_keyboard_tabs_nights_and_wrap`、`test_keyboard_chart_shortcuts`、`test_hash_deeplink_and_history`、`test_copy_link_and_fallback` | 换夜、选星、档案、高亮、键盘、深链、复制降级 |
| 动效与播放（6） | `test_play_pause_speed_and_loop`、`test_transition_view_continuity_and_timing`、`test_transition_interruption_and_rapid_switch`、`test_transition_all_pairs`、`test_night_transition_midframe`、`test_reduced_motion_instant` | 播放/速度/循环、620/480ms、easeOutCubic、打断、20 组两两切换、中帧、减少动态 |
| 文案与数据（1） | `test_insights_match_oracle_all_views` | 60 条看点逐字、标题、状态栏、chart-desc |
| 导出与数据表（4） | `test_export_svg_all_views_and_selection`、`test_export_svg_renders_standalone`、`test_export_csv_exact`、`test_data_table_matches_oracle` | SVG 自包含/几何/图例/渲染；CSV 逐格/字节；数据表逐格 |
| 移动端/无障碍/重排（3） | `test_mobile_layout_and_touch`、`test_accessibility_contract`、`test_resize_relayout` | 390×844 布局与触控、ARIA/焦点/锚点、尺寸重排 |

## 8. 判定说明

- **判定单位**：以 `rubric.md` 的 34 条 + P0 六项为验收 checklist；自动化断言之外，V1–V7 需验收方对照 `input/design/design-*.png` 与 `tokens.json` 目检。
- **证据优先级**：独立 oracle（`tests/oracle.py`，只读原始数据）> 自动化断言（`evidence/tests.txt`）> 截图与导出样例（`evidence/`）> 文档描述。
- **可复跑**：`python -m pytest -q` 应得到 `43 passed`；`python input/generate.py --check`、`python input/design/make_design.py --check`、`python tests/manifest.py --check` 全部通过。
- **可执行判定**：`python tests/dump_oracle.py` 重算 `evidence/oracle.txt`，按节对照：§1 全场与 KPI → Q4/Q5；§2 变幅序 → Q2；§3 档案 → Q3；§4 逐夜聚合与象限 → Q7；§5 96 个相位 → Q1；§6 60 条看点 → Q6；§7 CSV 抽查 → Q9；§8 并列与极值 → Q3。**「达可交付水准」的界限**：`python -m pytest -q` 全绿（43 passed）且 §6 的 P0-1…P0-6 全部用例通过、§2 判定总表无「否」项；任一项不满足即未达交付水准。
- **验收范围**：自动验收以桌面 Chromium（实测 151.0.7922.34）+ 1440×960 / 390×844 视口为范围；Linux / macOS、Firefox / WebKit、真机不在自动验收范围（未跑，如实声明，见 README 跨环境说明与 SOURCES §5）；验收方可在对应环境执行 `python -m pytest -q` 复跑（预期同样 43 passed），或手动打开 `reference/index.html` 核对最小验收。
- **未验证范围**（如实声明，不扣分但不得伪造）：Linux / macOS 实跑、Firefox / WebKit、真机、Docker / 云端 CI、屏幕阅读器实测；本机为 Windows 11 + Chromium 151，跨环境复跑命令与预期见 `README.md`。
- **允许的差异**：系统字体回退导致像素级差异（以 token/结构/断言为准）；不同机器重建设计稿的字节差异（同机同 Chromium 下 `make_design.py --check` 逐字节一致）；非本机时钟的动画帧抖动（测试使用虚拟时钟，断言时长与中帧区间而非逐帧）。
