# G4 验收表

逐项记：通过 / 不通过 / 不适用，附依据。要看默认高度下的实际画面，不能只看命令输出。

底座要求读当前 `docs/playbooks/add-product.md`、`docs/specs/product-mount.md`、`docs/specs/product-architecture.md`、`docs/specs/visual-standard.md`、`docs/specs/shell-layout.md`、`examples/sample-product/README.md`。画布原语与留白级联以这两份 specs 为准，本表不抄像素。挂进正式壳后用 `python -B tools/check_visual.py --verify-only` 打开真入口。

## 1. 目录与落盘

- [ ] 目录在 G3 后的阶段 4 才创建
- [ ] `PRD.md`、`docs/architecture.md`、`docs/adr/` 已一次性写入
- [ ] 登记无样例占位值，`id` 不重复
- [ ] 登记符合当前契约
- [ ] 产品目录已 `git init`，是自己的 git 根（口径见 `product-bootstrap/SKILL.md`「独立 git 根」；G3 明确写明不要初始化时标不适用）
- [ ] 未复制旧项目 `.git`，未自动 `git commit`
- [ ] drafts 仍保留到本表结论由用户确认通过之后（未抢先删除）

## 2. 独立性

- [ ] 路径都在产品根内
- [ ] 未引用其他产品内部模块
- [ ] 无密钥、本机虚拟环境进交付物。平台控制面令牌和 Provider 密钥也不进产品可提交树
- [ ] 依赖可按声明重建

## 3. 检查与壳

- [ ] 底座登记检查通过且含该产品
- [ ] 产品自带检查结果已记录；旧版误拦已说明并给修复建议
- [ ] 写出壳成功
- [ ] 以上来自真实执行

## 4. 壳里打开（静态 entry，含 service 的薄入口）

- [ ] 侧栏出现该产品名
- [ ] 产品页无第二道产品侧栏
- [ ] 默认高度能看到主要内容
- [ ] 若默认显示产品因目录名变化，已告知用户

## 5. 单独打开（同上 entry）

- [ ] 无产品侧栏、无为侧栏留空
- [ ] 铺满自己的视口
- [ ] 可纵向滚、无横向滚
- [ ] 桌面宽与窄屏默认高度都能直接看到主要内容

## 6. 迁移（如有）

- [ ] 按 G3 策略接入
- [ ] 旧项目原文件未改
- [ ] 未带入与底座冲突的部分

## 7. service（形态为 service 时必填；否则标不适用）

细则见 `product-tech-design/references/fullstack-stack.md` 与 `product-bootstrap/SKILL.md`。

- [ ] 静态入口可离线打开，并说明如何启服务 / 失败时看见什么
- [ ] 宪法核对已处理或用户接受为待办
- [ ] 服务进程、API、数据库与运行时挂载已显式标「未启用 / 未验证」
- [ ] 未把「侧栏能打开入口」写成「全栈已接通」

## 8. 清理与交付

- [ ] 已删过程草稿、空占位、多余注释、无收益封装（指产品目录内；不含 drafts）
- [ ] 汇报含：结论与状态、实测命令、日常命令（入口与服务分开）、后续如何读文档、阻塞与未启用项
- [ ] 汇报含 MVP 开发衔接：读本产品 `PRD.md` 与 `docs/architecture.md` 按架构拆首个任务，不重写 PRD 范围；日常改动按 `docs/playbooks/add-product.md` 之后常规检查验证
- [ ] 未把样例页写成业务完成

## 9. G4 确认后的 drafts

- [ ] 用户确认 G4 **通过** 后，才删除 `.oharness/drafts/<目录名>/`（含对应 `_wip-*`）
- [ ] 若 G4 **未通过**：drafts 仍保留；涉及已建 `products/<目录名>/` 时已询问用户保留或清理，未擅自删产品目录
- [ ] 若用户 Abort：已按 draft-staging 删除对应 drafts

## 结论

- 不通过：
- 待用户决定：
- G4 用户确认：
