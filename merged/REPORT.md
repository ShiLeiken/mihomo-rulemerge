# 规则整合报告

- 运行日期：2026-12-11
- 来源一 HenryChiao/MIHOMO_YAMLS · General_Config：解析 88 份配置（其中 5 份 YAML 有瑕疵、走文本兜底提取），提取内联规则 711 条，覆盖作者 19 位；另有外部 RULE-SET 引用 3771 条（不展开）
- 来源二 PuthsenTaylor/Mihomo-RuleSets：52 份 classical 规则集，作为归属/方向基准与去重基准（其规则由内核 interval 每日自动拉取）
- 下载任务 140 个，失败 0 个

## 过闸结果（MAINTENANCE.md 可自动化子集）

| 闸门 | 数量 |
|---|---|
| 防回潮不收 | 0 |
| 代理软件禁收 | 3 |
| 误杀闸 | 22 |
| 类型/格式 | 0 |
| 基准集已覆盖 | 253 |
| 自身冗余遮蔽 | 7 |
| 单源待复核 | 167 |
| 方向冲突 | 2 |
| 方向无法判定 | 1 |

## 最终产出

- Extra_Reject.yaml：0 条（REJECT）
- Extra_Proxy.yaml：5 条（代理侧）
- Extra_Direct.yaml：1 条（直连侧）
- Observe.csv 观察清单：195 条（单源/冲突/误杀风险/防回潮，逐条带原因）

## 提取规则数 TOP 作者

| 作者 | 提取规则数 |
|---|---|
| From_clash_by_hako | 295 |
| XVSVTSAMA | 103 |
| Sgraqwq | 99 |
| Accademia | 72 |
| Pililink | 30 |
| loneshu7 | 25 |
| Mitchell | 23 |
| AIsouler | 12 |
| wanswu | 10 |
| zuluion | 8 |
| HenryChiao | 7 |
| Lanlan13-14 | 6 |
| liuran001 | 5 |
| lvbibir | 4 |
| Ayanami0-configs | 4 |

## MAINTENANCE.md 方法落实对照

| 方法项 | 本次落实 |
|---|---|
| 多源交叉比对（37 作者并集） | ✅ 自动；单源条目进观察清单待人工复核 |
| 双闸过滤（误杀/无用） | ✅ 自动（平台整段、过宽关键词、冗余遮蔽） |
| 归属与方向（国内直连/国外代理/TikTok 不直连） | ✅ 以基准 52 集 + 后缀语料 + 来源投票自动判定；冲突进观察 |
| 防回潮（已剔除名单） | ✅ 自动（Hotstar 系、IP 检测 12 域、无证据 4 域、web.app/run.app） |
| 代理软件禁收 | ✅ 自动（关键词闸） |
| 运营方变更 / RDAP / BGP / 应用商店实证 | ⏳ 无法自动；观察清单交人工按原方法逐项核验 |
| 每日巡检 | ✅ GitHub Actions 每日 09:00（CST）重拉两仓库并重建 |
