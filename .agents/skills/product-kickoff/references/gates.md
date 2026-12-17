# 确认点 G1 到 G4

每道确认点由用户本人表态。请求确认时列出：产物、已满足、未满足、建议。

`products/<目录名>/` 只在 G3 通过后的阶段 4 创建。跨会话中间产物写 `.oharness/drafts/`，规则见 [draft-staging.md](draft-staging.md)。

## G1 立项

只能是：go / clarify / stop。

go 需要：起步路径已确认；用户与问题写清；不做的事已列；命中迁移时旧项目位置已知且只读盘点过。

拦截：起步路径未确认；用户没明确说 go。

用户选 **stop**：若已有 `.oharness/drafts/_wip-*`，按 [draft-staging.md](draft-staging.md) 主动删除，不留僵尸草稿。

## G2 冻结 PRD 并定名

需要：PRD 覆盖模板各节；未决已解决或写明推迟；验收可核对；名称、`id`、目录名已定且 `id` 不重复（格式以当前登记契约为准）；用户明确冻结。

通过后：

1. 写入 `.oharness/drafts/<目录名>/PRD.md` 与 `STATUS.md`（前提：`.oharness/` 已在 `.gitignore`）。
2. **仍不建** `products/`。
3. 进入架构。

拦截：名称 / `id` / 目录名任一未定；还有影响范围的未决；只说「差不多」；`.oharness/` 未被忽略却要落盘。

## G3 确认架构

需要：

- 形态 `static` / `service` 与复杂度已判定并写明理由。
- Tier 1 / Tier 2 已做只读环境检测，或标「未启用 / 未知」并给出查看方法（快速通道也不跳过）。
- 关键选型有 2–3 个真有差异的选项，说清收益、代价、适用条件、未知点和推荐，由用户拍板。
- 已对照 `docs/specs/product-architecture.md` 适用条目。
- 命中迁移时策略已拍板；有 Git 时已区分有意设计 / 历史妥协 / 过时包袱；旧仓历史是否保留、放在哪里已写清；产品目录 git 默认按 `product-bootstrap` 执行（见该 skill「独立 git 根」），除非 G3 明确写明不要初始化。
- 命中旧项目迁移或开源 / 成熟产品参考时，技术路线已按 `product-tech-design` 6a 对齐；采用底座默认推荐基底，或偏离已单写 ADR。
- Tier 1 复杂流水线、Tier 2 或旧项目重构：已做精简压测（隐含前提、二阶影响、最大风险与止损），再请用户确认（快速通道也不跳过）。
- `service`：已按双形态共存口径核对 `CONSTITUTION.md` 当前版本；宪法微调未完成时冲突项交用户拍板；G4 边界按 `product-tech-design/references/fullstack-stack.md` 写清「本阶段能验证什么 / 标未启用什么」。
- 架构与 ADR 已写入 drafts（或同会话即将交给 bootstrap 前写入）。

通过后才进阶段 4。

## G4 接入验收

需要：阶段 4 已建 `products/` 并一次性写入正式文档；按 `product-bootstrap/references/verify-checklist.md` 逐项有结果；交付清单写清路径、实测命令、日常命令、后续如何读文档与开发衔接、阻塞与未启用项；**用户确认通过后**再删对应 drafts；用户确认通过。

`static`：壳里与单独打开都看过默认高度画面。

`service`：按 fullstack-stack 与 bootstrap 的约定验收薄静态入口；服务、API、数据库与运行时挂载标「未启用 / 未验证」；不得报成已接通。

拦截：只看命令没看画面；检查失败；出现第二道产品侧栏；把样例页或占位入口当业务完成；`service` 未标清未启用项却声称全栈已验收。

## 回退与 Abort

- PRD 要改：回阶段 2，重走 G2；同步改 drafts 里的 PRD；受影响的架构同步改。
- 选型不成立：回阶段 3，新增 ADR，不改旧结论；目录未建则只改 drafts / 对话。
- **G4 未通过**：保留 drafts；若涉及已建 `products/<目录名>/`，先问用户保留还是清理，不擅自删产品目录。
- **Abort / Stop（放弃立项）**：按 [draft-staging.md](draft-staging.md) 主动删对应 drafts（含 `_wip-*`）；若已建 `products/<目录名>/`，先问用户是否清理。
