# 跨 skill 交接契约

每个 skill 交出的东西，必须能被下一个 skill 单独读懂。优先读 `.oharness/drafts/<目录名>/`；没有再读对话。

## product-prd → product-tech-design

必需：

- 已冻结 PRD（对话或 `PRD.md`）
- 名称、`id`、目录名已定
- 起步路径已确认；迁移 / 参考的结论写在 PRD 里
- G2 用户已明确冻结

建议有：

- 澄清结论三档（事实 / 假设 / 关键变量）
- 运行形态线索、数据与敏感内容线索
- `STATUS.md` 指向下一步 `product-tech-design`

缺任一必需项：停，回到 `product-prd`，不开始选型。

## product-tech-design → product-bootstrap

必需：

- 上面那份冻结 PRD 仍有效
- 形态 `static` / `service`、Tier、选型拍板记录
- 架构说明与至少一份 ADR 草稿（对话或 drafts）
- G3 用户已明确确认
- Tier 1/2：环境检测表或「未知」+ 查看方法
- 该做精简压测时：压测结论已写

`service` 额外必需：

- 宪法当前版核对结果
- 「底座还要决定什么 / 本阶段 G4 能验证什么」写清楚

缺任一必需项：停，回到 `product-tech-design`，不建 `products/`。

## 独立触发原子 skill 时

用户没走 `product-kickoff`、直接点名某个原子 skill 时：

1. 先按本文件核对输入是否齐全。
2. 本阶段结束后，用一句话说清：下一 skill 是谁、缺什么、用户要确认什么。
3. 不要偷偷跳过 G2 / G3 / G4。
