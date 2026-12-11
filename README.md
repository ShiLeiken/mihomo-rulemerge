# mihomo-rulemerge

双仓库规则整合：[HenryChiao/MIHOMO_YAMLS](https://github.com/HenryChiao/MIHOMO_YAMLS)（General_Config 全量 88 份配置）× [PuthsenTaylor/Mihomo-RuleSets](https://github.com/PuthsenTaylor/Mihomo-RuleSets)（52 份 classical 规则集，作为归属/方向与去重基准），按 [MAINTENANCE.md](https://github.com/PuthsenTaylor/Mihomo-RuleSets/blob/main/MAINTENANCE.md) 的可自动化子集整合。

## 目录

- `merge.py` 合并流水线：拉取两仓库 → 多源交叉比对 → 双闸过滤 → 遮蔽去重 → 方向判定 → 输出 merged/
- `build_config.py` 生成 `mihomo.yaml` 的脚本（骨架复刻 MihomoOverride.js v1.3.44）
- `mihomo.yaml` 开箱即用完整配置（唯一须改：`proxy-providers.sub.url` 填入订阅链接）
- `merged/Extra_Reject.yaml` / `Extra_Proxy.yaml` / `Extra_Direct.yaml` 整合产出的三个规则集
- `merged/Observe.csv` 观察清单（单源待复核 / 方向冲突 / 误杀风险 / 防回潮，逐条带原因）
- `merged/REPORT.md` 每日合并报告（含 MAINTENANCE.md 方法落实对照）

## 自动更新

GitHub Actions（`.github/workflows/merge.yml`）每天 09:00（CST）重拉两仓库并重建 `merged/`；`mihomo.yaml` 内全部 rule-providers `interval: 86400`，内核每日自动拉取，无需本地任务。

## 整合口径

- 多源交叉比对：按作者取并集，单作者独有条目一律进观察清单（单源待复核），不自动并入
- 双闸过滤：误杀闸（公共托管平台整段 / 过宽关键词 / 裸 TLD）+ 无用闸（冗余与遮蔽吸收）
- 防回潮：MAINTENANCE.md 已登记的不收名单（Hotstar 系、IP 检测 12 域、无证据 4 域、web.app/run.app 等）不得带回
- 方向：国内全直连、国外全代理、TikTok 不直连、代理软件禁收；基准 52 集 + 后缀语料 + 来源投票判定，冲突进观察
