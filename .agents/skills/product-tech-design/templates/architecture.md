# 架构说明：<产品名称>

- 状态：草稿 / 已确认（G3）
- 跨会话草稿：`.oharness/drafts/<目录名>/docs/architecture.md`
- 正式落盘：G3 后由 product-bootstrap 写入 `products/<目录名>/docs/architecture.md`
- 依据：冻结 PRD；底座 `CONSTITUTION.md`、`docs/specs/product-architecture.md`、`docs/specs/product-mount.md` 当前版

## 1. 范围

-

## 2. 运行形态

- `static` / `service`
- 理由：
- `service` 时的宪法核对与待底座决定事项：
- `service` 时本阶段 G4 能验证什么 / 标未启用什么（细则见 `../references/fullstack-stack.md`）：

## 3. 复杂度

- Tier：
- 理由：
- 升级条件：

## 4. 环境检测

- 跳过 / 已执行 / 未启用

| 项目 | 结果 | 未知时查看方法 |
|---|---|---|
| 操作系统 |  |  |
| Python |  |  |
| Node |  |  |
| Docker |  |  |
| 数据库 / 运行环境 |  |  |
| 底座仓库状态 |  |  |

## 5. 结构

- 模块：
- 数据流：
- 目录：
- 静态 `entry` 是什么（`service` 也必填）：

## 6. 选型与备选

| 维度 | 选择 | 备选 | 为何不选备选 | ADR |
|---|---|---|---|---|
|  |  |  |  |  |

- 是否偏离底座默认推荐基底：否 / 是（对应 ADR 编号）

## 7. 配置、密钥与 design tokens

- 配置分层：
- 密钥存放与禁入项：
- design tokens（口径见 `../references/interaction-checklist.md`）：参考 / 不参考 / 待定；参考时的用法：

## 8. 迁移差距（如有）

| 项目 | 现状 | 冲突 | 处理 |
|---|---|---|---|
|  |  |  |  |

- 策略与拍板记录：
- 产品目录 git（默认见 `product-bootstrap`「独立 git 根」）：采用默认 / G3 写明跳过：
- 旧仓历史（迁移时）：是否保留、放在哪里：
- Git 历史结论（有意设计 / 妥协 / 包袱）：

## 9. 壳适配

-

## 10. 底座条目对照

| 条目（名称 + 文档路径） | 是否适用 | 怎么满足 |
|---|---|---|
|  |  |  |

## 11. 精简压测（Tier 0 跳过）

- 隐含前提与反例：
- 二阶影响：
- 最大风险与止损：

## 12. 风险与未决

-
