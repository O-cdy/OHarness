---
name: product-kickoff
description: "OHarness 新产品立项编排入口。用户提出新产品想法、要立项、启动新产品、迁入旧项目或参考开源做新产品时使用。负责阶段路由、G1–G4 确认点、快速通道、跨会话草稿落点。不收集需求细节，不做技术选型。不要在用户只要改已有产品功能时使用。"
---

# product-kickoff

编排入口。遵守根目录 `AGENTS.md`。

本文件只做：阶段路由、确认点、快速通道、跨会话草稿落点。问题库在 `product-prd`，选型在 `product-tech-design`，接入在 `product-bootstrap`。

## 何时用 / 何时不用

**用：** 新产品想法、立项、迁入或重构旧项目、参考开源/成熟产品做新产品；用户没点名具体原子 skill。

**不用：** 用户已点名 `product-prd` / `product-tech-design` / `product-bootstrap`；只改已有产品功能；只问底座怎么挂产品（直接读 `docs/playbooks/add-product.md`）。

## 开始先读

确认能读本机仓库后，读当前版本：

- `CONSTITUTION.md`
- `docs/specs/product-mount.md`
- `docs/specs/product-architecture.md`
- `docs/specs/modules.md`
- `docs/specs/shell-layout.md`
- `docs/specs/visual-standard.md`
- `docs/playbooks/add-product.md`
- `docs/playbooks/out-of-scope.md`
- `examples/sample-product/README.md`

画布原语与留白级联只认 `docs/specs/shell-layout.md` 与 `docs/specs/visual-standard.md`，这里不抄条款。

细则：

- 确认点：[references/gates.md](references/gates.md)
- 跨会话草稿：[references/draft-staging.md](references/draft-staging.md)
- 交接契约：[references/handoff.md](references/handoff.md)

新会话先看 `.oharness/drafts/` 里有没有 `STATUS.md`，有则按它续跑。

## 阶段路由

| 阶段 | skill | 输入 | 产物位置 | 确认点 |
|---|---|---|---|---|
| 1 立项澄清 | `product-prd` | 想法 / 旧项目 / 参考 | 对话；中断时可进 drafts `_wip-*` | G1 |
| 2 需求 | `product-prd` | 过了 G1 的简报 | G2 后写入 `.oharness/drafts/<目录名>/PRD.md` | G2：冻结 PRD，定名称、`id`、目录名 |
| 3 架构 | `product-tech-design` | drafts 或对话里的冻结 PRD | G3 后写入 drafts 的架构与 ADR | G3 |
| 4 接入 | `product-bootstrap` | G3 产物（优先 drafts） | 一次性建 `products/<目录名>/`，写入正式文档，默认按 bootstrap 做独立 git 根；**G4 用户确认通过后**再删 drafts | G4 |

每阶段结束：交产物、未决问题和下一步，等用户确认后再往下走。交接字段见 [references/handoff.md](references/handoff.md)。

## 快速通道

用户明确说需求已经清楚时，可合并阶段 1 与 2（简报并入 PRD，G1 并入 G2）。起步路径确认、G2、G3、G4 不省。

快速通道**不跳过**：Tier 1/2 的只读环境检测；该做的精简压测；`service` 的宪法核对。中途发现范围不清就退回分阶段。

## 草稿与落盘

- **G2 前、同一次对话**：可只在对话里改；不建 `products/`。
- **要跨会话或已过 G2**：按 [references/draft-staging.md](references/draft-staging.md) 写入 `.oharness/drafts/`（必须已被 `.gitignore` 忽略）。
- **G3 通过后**：由 `product-bootstrap` 从 `examples/sample-product/` 复制建 `products/<目录名>/`，一次性写入正式文档；独立 git 根口径见该 skill。
- **Drafts 删除**：仅在 **G4 用户确认通过后**；G4 未通过则保留；Abort / Stop 时主动删。细则见 draft-staging 与 gates。
- 产品文档只引用底座文档路径，不复制全文。

## 运行形态接缝

形态 `static` / `service` 和复杂度由 `product-tech-design` 判定。阶段 3 先统一交给它；其 `static-stack.md` 与 `fullstack-stack.md` 互不依赖，以后可拆成 `arch-static` / `arch-fullstack`，只改本表路由。

## 不做

- 不放问题库、选型表。
- 不抄底座条款。
- 不代替 `docs/playbooks/add-product.md`。
- G3 前不建 `products/` 目录。

## 维护

底座文档路径变更时，同步检查 `.agents/skills/` 内引用是否仍指向真实文件。落地本套 skill 时应附带极轻的静态路径检查（核对 skill 引用的底座相对路径是否存在），挂在现有检查旁或独立小脚本即可。

## 触发后第一步

1. 核对本机读写能力；做不到就说明只能指导。
2. 看 `.oharness/drafts/`：有未完成草稿就读 `STATUS.md` 续跑，不要重头盘问。
3. 无草稿时只问 1 句：「这是纯新建，还是有本地旧项目要迁移或重构，还是有开源或成熟产品可以参考？」
4. 等回答后交给 `product-prd`，不要连问。
