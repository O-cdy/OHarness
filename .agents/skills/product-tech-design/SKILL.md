---
name: product-tech-design
description: "OHarness 新产品架构与选型。在已有冻结 PRD（对话或 .oharness/drafts）后使用：判定 static/service 与 Tier；Tier 1/2 先只读环境检测；关键分歧给 2–3 个真有差异的选项；复杂场景 G3 前做精简压测。可由 product-kickoff 路由，或用户明确只要做技术选型时单独使用。不要在还没有冻结 PRD 时使用——先走 product-prd 或 product-kickoff。"
---

# product-tech-design

从冻结 PRD 到确认的架构方案。可独立使用。遵守根目录 `AGENTS.md`。G3 前不建 `products/`。

## 输入 / 输出（交接）

**输入（缺一则停）：** 冻结 PRD；名称 / `id` / 目录名；G2 已通过。优先读 `.oharness/drafts/<目录名>/PRD.md`，否则读对话或已有 `products/*/PRD.md`。契约见 `../product-kickoff/references/handoff.md`。

**输出：** 对话 + drafts 中的架构说明与 ADR；G3 用户确认；`STATUS.md` 指向 `product-bootstrap`。`service` 必须写清本阶段 G4 能验证什么、什么标未启用。

## 开始前

确认能读本机后，读：`CONSTITUTION.md`、`docs/specs/product-architecture.md`、`docs/specs/product-mount.md`、`docs/specs/modules.md`、`docs/specs/visual-standard.md`、`docs/specs/shell-layout.md`、`docs/playbooks/out-of-scope.md`、`examples/sample-product/README.md`、`packages/shared-ui/README.md`。壳适配与 `--oh-*` 提醒见 [references/interaction-checklist.md](references/interaction-checklist.md)（PRD 已有结论则不重问）。画布原语与留白级联只认 `shell-layout.md` 与 `visual-standard.md`，这里不抄条款。

确认 PRD 已冻结，名称、`id`、目录名已定。

## 步骤

### 1. 定运行形态

- `static`：读者页可提前生成。
- `service`：打开时要实时服务处理。

拿不准就用白话列差别、代价、未知点，只问 1 题。

### 2. 定复杂度

必须先读 [references/complexity-tiers.md](references/complexity-tiers.md)，定 Tier 0 / 1 / 2。简单产品不展开用不到的维度。

### 3. 只读环境检测

- Tier 0：跳过。
- Tier 1 / 2：选型前只读检测，整理成小表。不安装、不改配置。测不到写「未知」并给查看方法。没跑过就标「未启用 / 未验证」。快速通道也不跳过本步。

| 项目 | 结果 | 未知时的查看方法 |
|---|---|---|
| 操作系统 |  |  |
| Python |  |  |
| Node |  |  |
| Docker |  |  |
| 本地或容器数据库 / 运行环境 |  |  |
| 底座仓库状态（分支、未提交改动） |  |  |

### 4. 按形态加载清单

- `static` → 必须读 [references/static-stack.md](references/static-stack.md)
- `service` → 必须读 [references/fullstack-stack.md](references/fullstack-stack.md)

两份文件互不依赖，以后可拆成 `arch-static` / `arch-fullstack`。

### 5. 壳适配与 design tokens

过一遍 [references/interaction-checklist.md](references/interaction-checklist.md)（含 tokens 可选参考口径）。产品决定参考时，写明怎么用；不要把 token 数值抄进架构文档。

### 6. 迁移与 Git 策略

产品目录 git 默认按 `product-bootstrap`「独立 git 根」执行；这里不用专门提问，只在架构说明里写明是否采用默认、旧仓历史如何处理。

命中旧项目时，结合 PRD 盘点与 Git 历史结论，列三种策略差距。另说明旧仓历史是否保留、放在哪里；若要保留，对照当前 `CONSTITUTION.md` 关于迁移与版本历史的条款写进架构。拍板前讲清收益、代价、边界、未知点，只问 1 题。

### 6a. 与原项目的技术路线对齐（仅命中旧项目迁移或开源 / 成熟产品参考时）

落地迁移前，把技术选型、本机环境差异、架构形态、前后端复用边界这些关键差异项，逐项和用户对齐。

默认以 OHarness 底座的架构路线作为基准推荐，把「按底座路线适配或重构」和「沿用原项目方案」放在一起对比，每项写清：

| 对比项 | 按底座路线适配 / 重构 | 沿用原项目方案 |
|---|---|---|
| 改造成本 / 工作量 |  |  |
| 本机环境与运行成本 |  |  |
| 与底座冲突或长期维护风险 |  |  |
| 推荐结论 |  |  |

如果原项目某个独立内核本身稳定、不撞底座边界、按契约封装明显更划算，如实写出来交给用户拍板，不为推底座而夸大重写的必要性。需要拍板时一次只问 1 题。纯新建跳过本段。

选型默认优先对照 `docs/specs/product-architecture.md` 当前版中的底座默认推荐技术栈基底；具体栈名以该文档为准，这里不写死。

旧项目迁移、吸纳开源项目或新建产品，如确需偏离默认基底（例如保留原项目里稳定、独立的内部内核），外层入口与挂载契约仍须对齐底座，并在 G3 单写一条 ADR：写清不用默认基底的理由，以及多出来的环境依赖和长期维护成本怎么兜底。

### 7. 关键路线：给有差异的选项

关键技术分歧不要只给一个方案。给 2–3 个真正不同的选项，说人话写清：收益、代价、适用条件、未知点、你的推荐。不要只换词凑数。然后问 1 题让用户拍板。迁移或参考场景下，6a 已对齐并拍板的维度不要在步骤 7 重复提问。

密钥与配置：Tier 1/2 必须写清密钥放哪、如何不进仓库/日志/导出页；读 `docs/playbooks/out-of-scope.md` 与宪法当前版关于账号后端的边界，未接通标「未启用」。

### 8. 精简压测（按复杂度自动触发）

- Tier 0：跳过。
- Tier 1 复杂流水线、Tier 2，或旧项目重构：G3 前自动做一次精简版（快速通道也不跳过）：
  1. 列出 2–3 个默认成立的隐含前提，追问「不成立会怎样」和边界反例。
  2. 推演对底座壳、其他产品、长期维护、拆仓的二阶影响。
  3. 写清最大风险和止损点，再请用户确认 G3。

### 9. 底座边界与 service 的 G4 预期

对照 `docs/specs/product-architecture.md` 适用条目。`service` 必须读 [references/fullstack-stack.md](references/fullstack-stack.md)：核对宪法当前版，并按其「现行底座下 G4 能做什么」写入架构说明（薄静态入口 + 未启用项）。不要把「侧栏能点开静态入口」写成「全栈服务已接通」。

### 10. 产出与 G3

整理 [templates/architecture.md](templates/architecture.md) 与 [templates/adr.md](templates/adr.md)。G3 通过后写入 `.oharness/drafts/<目录名>/`（见 `../product-kickoff/references/draft-staging.md`），再交给 `product-bootstrap` 一次性落入 `products/`。决策只新增 ADR，不改旧 ADR 结论。

## service 与宪法

落地这套 skill 时，同步用 ADR 微调 `CONSTITUTION.md` 相关条款，确立 `static` / `service` 共存：

- `static`：守离线静态页。
- `service`：守独立运行、契约挂载、不侵入底座、产品互相隔离。

首个全栈产品前，不写死运行时挂载细节。运行时仍读宪法当前版；微调未完成就把冲突项交给用户拍板，不能当已通过。

## 不做

- G3 前不建 `products/`、不写正式产品目录里的架构文件。
- 不替用户过 G3。
- 不改新闻产品或其他产品。
- 不把 token 数值或底座条款抄进产品文档。

## 触发后第一步

1. 核对本机能力；查找 drafts / 对话 / 已有 `PRD.md`。
2. 输入不齐：只问缺的那一项，或请用户回到 `product-prd`。
3. 输入齐：从「定运行形态」开始，每次只推进到下一个需要用户拍板的点。
