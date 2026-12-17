# 跨会话草稿区

解决「G3 前不建 products/」和「关掉对话后还能续跑」之间的冲突。

## 原则

- 不在 `products/` 里建未定名或未过 G3 的产品目录。
- 不把未定稿写进会提交的底座文档。
- 跨会话需要可读的中间产物时，写到 **gitignored** 的 `.oharness/drafts/`。

## 路径

```text
.oharness/drafts/<目录名>/
  PRD.md
  docs/architecture.md      # G3 通过后写入
  docs/adr/0001-*.md        # G3 通过后写入
  STATUS.md                 # 固定字段见下方模板
```

G2 前若用户明确说「下次再继续」，可用临时目录 `.oharness/drafts/_wip-<短名>/`，只放简报与 STATUS；G2 定名后改名为正式 `<目录名>`。

## STATUS.md 固定字段

各 skill 写入或更新 STATUS 时用同一套字段，不要自造格式：

```markdown
# STATUS

- 当前阶段：澄清中 / 待架构 / 待接入 / abandoned
- 已过确认点：无 / G1 / G2 / G3
- 下一步 skill：product-prd / product-tech-design / product-bootstrap / 无
- 目录名：
- product_id：
- 形态：未定 / static / service
- 起步路径：纯新建 / 旧项目迁移 / 开源或成熟产品参考
- 更新时间：
```

## 落地时必须做的底座配套

把下面一行写进底座根 `.gitignore`（若还没有）：

```gitignore
.oharness/
```

没有忽略规则就不要往这里写——否则草稿会进 git，违反「不污染底座提交」。

## 各阶段写什么

| 时机 | 动作 |
|---|---|
| G2 前、同一次对话内 | 可只留在对话里 |
| G2 前要中断 | 征得用户同意后写 `_wip-*` |
| G2 通过 | 立刻写入 `PRD.md` + `STATUS.md`（阶段=待架构） |
| G3 通过 | 写入架构与 ADR，更新 `STATUS.md`（阶段=待接入） |
| G4 用户确认通过后 | `product-bootstrap` 再删除对应 drafts（含 `_wip-*`） |
| G4 未通过 | **保留** drafts，便于改完重验 |
| Abort / Stop | 主动删除对应 drafts，不留僵尸草稿 |

## 删除与 Abort

- **G4 通过后才删 drafts**：正式文档已在 `products/<目录名>/`，且用户明确确认 G4 通过后，再删 `.oharness/drafts/<目录名>/`（及对应 `_wip-*`）。不要在落盘或检查清理后抢先删。
- **G4 未通过**：保留 drafts。若回退涉及已建的 `products/<目录名>/`，先问用户保留还是清理，**不擅自删**已建产品目录。
- **Abort / Stop**：用户放弃立项时（G1 若已有 `_wip-*`，或 G2/G3 后放弃），主动删对应 drafts 目录；`STATUS` 可先标 `abandoned` 再删。不要留下无人管的僵尸草稿。

## 新会话怎么续

1. 先看有没有 `.oharness/drafts/`。
2. 有则读 `STATUS.md` 和已有文档，从对应 skill 继续，不要重问已确认事实。
3. 没有、对话里也没有：说明缺输入，请用户贴 PRD / 指出草稿路径，或退回 `product-prd`。

## 禁止

- 用草稿区代替 `products/` 做正式挂载。
- 在草稿区跑产品业务代码或提交密钥。
- 把 `.oharness/` 提交进仓库。
