# 0007. 共用顶栏资产与 Design Tokens 采纳

## 状态

已采纳（2026-12-18）。

## 背景

多产品需要同一套浅/深色板与顶栏偏好按钮（外观、语言、轻量设置、账号占位）。若每个产品自研顶栏，会出现双顶栏、偏好键不一致，以及独立服务离线引用底座路径失败。底座壳只应画产品侧栏，不应把内容区顶栏搬进壳 DOM。

## 决策

1. 采纳 `packages/design-tokens/`（`status: adopted`），提供 `tokens.css`（含 `color-scheme`）。
2. 在 `packages/shared-ui/` 提供零构建 ESM：`icons.js`、`topbar.js` / `topbar.css`、`primitives.css`。产品挂载 `mountOhTopbar`，写入 `platform-theme` / `platform-locale`，并用 `{ source: "platform-preference", key, value }` 与壳同步。
3. 需要离线或独立端口运行的产品，用脚本把上述文件复制到产品内 `web/vendor/oh/`，禁止依赖脆弱的 `../../packages` 运行时路径。
4. 顶栏「设置」可打开轻量「偏好与运行信息」面板；不另建完整系统设置页。
5. 侧栏图标名单增加 `shop-intel`（与 `news` 并列）。

## 底座实机挂服务（延期）

`product.json` 的 `entry` 仍是产品根内静态相对路径；`write_shell.py` 禁止 `http://` 入口。把 live 服务（例如 `http://127.0.0.1:8767/`）挂进底座 iframe，需后续「服务挂载」ADR。本期仅做组件级嵌入检测与偏好协议；**嵌入实测不是本期验收门禁**。

## 后果

- 产品可复用同一顶栏与色板，独立运行仍可用。
- 新闻产品业务区布局不因本 ADR 被改写。
- 检查脚本与挂载条款必须同步维护图标名单。
