---
name: product-prd
description: "OHarness 新产品需求澄清与 PRD。每次只问 1 个主要问题；先确认起步路径；产出简报与可冻结 PRD，交付 G1/G2。在 product-kickoff 路由后使用，或用户明确只要写 PRD / 评估迁移与参考时单独使用。不要在用户只说「做一个新产品」且尚未指定只要 PRD 时抢入口——那种情况用 product-kickoff。"
---

# product-prd

从想法到冻结的 PRD。可独立使用。遵守根目录 `AGENTS.md`。

## 输入 / 输出（交接）

**输入：** 想法、旧项目路径、参考对象；或 `product-kickoff` 交来的起步路径答案；或 `.oharness/drafts/` 里未完成的简报。

**输出（交给 tech-design 的必需项）：** 见 `../product-kickoff/references/handoff.md`。至少包括：冻结 PRD；名称 / `id` / 目录名；起步路径结论；G2 用户明确冻结。G2 后写入 `.oharness/drafts/<目录名>/PRD.md`。

## 开始前

1. 读当前版本：`CONSTITUTION.md`、`docs/specs/product-architecture.md`、`docs/specs/product-mount.md`、`docs/specs/visual-standard.md`、`docs/specs/shell-layout.md`、`docs/playbooks/add-product.md`、`docs/playbooks/out-of-scope.md`。只引用路径，不抄条款。画布与留白以这两份 specs 为准。
2. 看清进度：`STATUS.md` / 对话里无简报、已过 G1、PRD 进行中——从对应处继续，已确认的不重问。
3. 能从仓库或本机读到的信息自己读，不要让用户抄。

## 真伪需求校准

开工先判断：用户是不是把症状当原因、把手段当目标。若有更值得解决的问题，直接指出，不顺着错误前提往下问。

## 提问方式

- 每次只问 1 个主要问题。
- 提问前用 1 句话说清：上一条回答更新了什么判断。
- 只问能改变结论的问题。问题库 [references/discovery-questions.md](references/discovery-questions.md) 只供挑选。
- **「最多 6 轮」= 一次澄清批次**：在交出 G1 或 G2 草稿前，连续追问不超过 6 个主要问题。信息够了立刻停，不凑题。
- 6 轮后若关键缺口还在：先交出带「未决」的草稿，问用户要不要再开一轮（最多再 6 题），还是先冻结并把缺口记为推迟。不要硬写残缺 PRD 假装齐全。
- **不计入 6 轮的：** G1/G2 确认话术、请用户在 go/clarify/stop 或冻结上表态、名称/`id`/目录名的最终确认、用户主动补充。
- 澄清结束时在对话里分开写：已确认的事实 / 仍未验证的假设 / 最可能改变结论的关键变量。

## 第一问：起步路径

先问：「这是纯新建，还是有本地旧项目要迁移或重构，还是有开源或成熟产品可以参考？」

- 纯新建：不加载迁移模块。
- 旧项目：要位置后加载 [references/migration-and-reference.md](references/migration-and-reference.md)，只读盘点。
- 开源或成熟产品：要名称或链接后加载同一文件，先一句话说清它解决了什么问题，再反向拆解，再写进 PRD。

## 阶段 1：立项澄清

用 [templates/brief.md](templates/brief.md) 在对话里整理简报。用户、问题、成功标准、投入、不做的事、主要风险清楚后，交付 G1：go / clarify / stop。给建议和理由，不强行逼选。

## 阶段 2：PRD

用 [templates/PRD.md](templates/PRD.md) 起草。按缺口每次只问 1 题。交互只写本产品设计意图；底座共性要求以当前底座文档为准，已有产品自己的版面规则不自动套用。

必须覆盖到能开干的程度：用户与场景、MVP 第一版边界、主页面与关键状态（空/加载/错误）、数据来源与敏感内容、验收标准、非目标。细节问不够就进「未决」，不要留白假装没有。

交付 G2：请用户冻结，并确定名称、`id`、目录名。

## G2 通过后

1. 确认底座根 `.gitignore` 含 `.oharness/`；没有就先告诉用户并停，或只把 PRD 留在对话并警告跨会话会丢。
2. 写入 `.oharness/drafts/<目录名>/PRD.md` 与 `STATUS.md`（下一步 = `product-tech-design`）。规则见 `../product-kickoff/references/draft-staging.md`。
3. **不建** `products/`。下一步交给 `product-tech-design`。

## 快速通道

需求已经清楚时，可合并阶段 1 与 2。起步路径仍是第一问。G2 不省。合并后仍按上面写入 drafts。

## 不做

- 不一次问多题，不甩问卷。
- G3 前不建 `products/`。
- 不替用户过 G1 / G2。
- 不改旧项目文件。
- 不做技术选型。

## 触发后第一步

1. 确认进度（含 drafts），读需要的底座文档。
2. 只问起步路径那 1 句（若 drafts 里已有答案则跳过）。
3. 等回答后再问下一题。
