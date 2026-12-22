---
name: product-bootstrap
description: "OHarness 新产品接入。G3 已通过后使用：从 examples/sample-product 建 products 目录，写入 PRD/架构/ADR，检查、写出壳，双视角验收并交付 G4。可由 product-kickoff 路由，或名称/id/目录名与架构都已确认时单独使用。不要在 G3 未通过或还没有冻结架构时使用。"
---

# product-bootstrap

把已确认的立项产物接到底座上。可独立使用。遵守根目录 `AGENTS.md`。

## 输入 / 输出（交接）

**输入（缺一则停）：** G2+G3 已通过；名称 / `id` / 目录名；冻结 PRD；架构说明与 ADR。优先从 `.oharness/drafts/<目录名>/` 读，否则从对话取。契约见 `../product-kickoff/references/handoff.md`。

**输出：** `products/<目录名>/` 正式文件；检查与壳的实测结果；G4 交付清单；**用户确认 G4 通过后**再删对应 drafts。

## 开始前

1. 核对本机读写与终端能力；做不到就只给可复制步骤，不要声称本机已部署。
2. 读：`docs/playbooks/add-product.md`、`docs/playbooks/open-shell.md`、`docs/specs/product-mount.md`、`docs/specs/product-architecture.md`、`docs/specs/shell-layout.md`、`CONSTITUTION.md`、`examples/sample-product/README.md`、`examples/sample-product/check.py`、`packages/shared-ui/README.md`。画布原语与留白级联只认 `docs/specs/shell-layout.md` 与 `docs/specs/visual-standard.md`，这里不抄条款。
3. 确认 `.gitignore` 含 `.oharness/`（落地本套 skill 时应已加）。
4. 确认 G2、G3 都已通过；形态是 `static` 还是 `service`。缺一项就停，不建目录。

## 步骤

接入顺序以 `docs/playbooks/add-product.md` 为准。下面只补落盘、形态分支与验收。

### 1. 一次性建目录并落盘

- 从 `examples/sample-product/` 整目录复制到 `products/<目录名>`。
- 把 drafts（或对话）里的 `PRD.md`、`docs/architecture.md`、`docs/adr/` 一次性写入产品目录。
- 不从新闻产品或其他产品复制页面。
- 迁移时按 G3 策略接入；旧项目原文件不动。

#### 独立 git 根（默认口径只写在这里）

文档写入后，在 `products/<目录名>/` 内执行 `git init`，让新产品从第一天起就是自己的 git 根：

- 不复制旧项目的 `.git`，不自动 `git commit`。
- 只有用户在 G3 架构里明确写明不要初始化时才跳过。
- 若要保留旧仓版本历史，对照当前 `CONSTITUTION.md` 关于迁移与版本历史的条款，把做法写进 G3 架构后再执行；不要擅自改默认。
- 执行前确认底座根 `.gitignore` 已忽略 `products/*`；若样例或迁入文件带有 `.git`，先报告并交用户决定，不擅自删。
- 没真实执行就不说已初始化；执行后用 `git -C products/<目录名> rev-parse --show-toplevel` 核对返回的是产品目录本身。

失败就保留原始错误和下一步，不换地方静默重来。

### 2. 按形态处理入口

读现行 `docs/specs/product-mount.md`：`entry` 必须是产品根内可打开的静态页。

- **`static`：** 按架构改入口与结构，走完整检查与壳验收。
- **`service`：** 保留薄静态入口页（可改成状态/说明页）：能单独离线打开；写清如何启动服务、服务不可用时看到什么。侧栏挂的是这张静态页。服务进程、API、数据库与运行时挂载一律显式标「未启用 / 未验证」，等首个全栈产品立项时再通过独立 ADR 细化底座运行时挂载；G4 不得报成已接通。细则见 `../product-tech-design/references/fullstack-stack.md`。

### 3. 登记与内部结构

按接入步骤改登记，并按架构方案只补真正需要的结构。`id` 不得与已有产品重复。

### 4. 防旧项目污染

检查：无产品根外路径；无第二道产品侧栏；无浏览时网络加载脚本；无冲突偏好键；无密钥或本机虚拟环境；无引用其他产品内部模块。细则读当前底座文档。

### 5. 产品自带检查

落地 skill 时会顺手放宽 `examples/sample-product/check.py`：只禁止从网络加载产品脚本，不再把页面内联脚本或占位按钮判失败。

执行前先看当前逻辑。若仍是旧版误拦合法内联脚本或占位按钮：说明旧口径，给出「改为只禁网络加载」的修复建议，交用户决定。不擅自删检查，也不为过检查删交互。

### 6. 检查与写出壳

按 `docs/playbooks/open-shell.md` 先检查再写出。失败按输出修完重跑。没真实执行就不要说已检查或已写出。

### 7. 双视角验收

按 [references/verify-checklist.md](references/verify-checklist.md)：壳里看侧栏与单侧栏；单独打开看默认高度内容与滚动；核对目录独立性；`service` 按形态分行勾选。挂进正式壳后，视觉验收走 `python -B tools/check_visual.py --verify-only`，画布与留白对照 `docs/specs/shell-layout.md` 与 `docs/specs/visual-standard.md`。

### 8. 工程洁癖清理

G4 汇报前扫一遍新建产品目录：删过程草稿、空占位、多余注释、没收益的过度封装，只留干净正向版本。不碰旧项目，不碰其他产品，不碰底座无关未提交改动。

**Drafts 何时删：** 本步**不删** `.oharness/drafts/`。等用户确认 G4 通过后，再按 `../product-kickoff/references/draft-staging.md` 删除对应 drafts（含 `_wip-*`）。G4 未通过则保留 drafts。若回退涉及已建 `products/<目录名>/`，先问用户保留还是清理，不擅自删产品目录。

### 9. 结果导向汇报（G4）

按这个顺序交 G4：

1. 结论与当前状态（`static` / `service` 分开说清已验证与未启用）
2. 实测命令与结果
3. 后续日常开发 / 启动 / 再检查命令（`service` 把「开静态入口」和「启服务」分开写）
4. AI 后续如何读本产品 `PRD.md` 与架构文档
5. **进入 MVP 开发时：** 直接读本产品 `PRD.md` 与 `docs/architecture.md`，按架构拆首个开发任务；**不要把 PRD 范围再重写一遍**（对齐 `docs/specs/product-architecture.md`）。日常改动继续按 `docs/playbooks/add-product.md` 之后的常规检查项验证。
6. 阻塞点或待用户操作；未启用 / 未验证项
7. 提醒：你确认 G4 通过后，才会删除 `.oharness/drafts/<目录名>/`

用户确认 G4 通过后：删除对应 drafts。用户 Abort / 放弃：按 draft-staging 删 drafts；已建产品目录是否清理先问用户。

## 不做

- G3 前不建 `products/`。
- 除约定要顺手放宽的 `check.py` 与 `.gitignore` 中的 `.oharness/` 外，不擅自改底座或其他产品来硬过检。
- 不提交 git，除非用户明确要求。
- 不替用户过 G4；G4 未确认前不删 drafts；不擅自删已建 `products/`。

## 触发后第一步

1. 核对本机能力；读 drafts 或对话产物。
2. 只问：「G2 和 G3 是否都已由你确认？请再确认目录名、`id`、名称和运行形态（static/service）。」
3. 确认后再按 `docs/playbooks/add-product.md` 复制样例并一次性写入文档。
