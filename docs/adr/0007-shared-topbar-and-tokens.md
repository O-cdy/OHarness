# 0007. 共用顶栏资产与 Design Tokens 采纳

## 状态

已采纳（2026-12-18）。

## 背景

多产品需要同一套浅/深色板与顶栏偏好按钮（外观、语言、轻量设置、账号占位）。若每个产品自研顶栏，会出现双顶栏、偏好键不一致，以及独立服务离线引用底座路径失败。底座壳只应画产品侧栏，不应把内容区顶栏搬进壳 DOM。

## 决策

1. 采纳 `packages/design-tokens/`（`status: adopted`），提供 `tokens.css`（含 `color-scheme`）。权威变量使用 `--oh-*`。旧名只做别名映射。深色 `--oh-card` 为 `#161d27`。字阶锁死为品牌 14px / 650、副标题 12px、正文 13px、KPI 22px。
2. 在 `packages/shared-ui/` 提供零构建 ESM：`icons.js`、`i18n.js`、`topbar.js` / `topbar.css`、`primitives.css`。产品挂载 `mountOhTopbar`，写入 `platform-theme` / `platform-locale`，并用 `{ source: "platform-preference", key, value }` 与壳同步。关于图标与管理后台图标分开。
3. 需要离线或独立端口运行的产品，用 `tools/sync_shared_ui.py`：`service` 复制 ESM 到产品内 `web/vendor/oh/`，`static` 打出零依赖 IIFE 与合并 CSS。禁止依赖脆弱的 `../../packages` 运行时路径。`file://` 页面不得再 `import` ESM。
4. 顶栏「关于」可打开轻量说明面板；不另建完整系统设置页。面板不展示 `platform-theme` / `platform-locale` 等内部键名。产品看板契约：双语 `subtitle`（顶栏容器宽度 `>=900px` 可见）、标准 `updatedAt` / `setUpdatedAt`、`onRefresh`（文案「刷新最新数据 / Reload latest data」）、`exportHref` → `#oh-export`、`projects` 驱动单项目胶囊与多项目选择器、更新日志用内置 `.oh-changelog-panel`。拥挤时先藏 subtitle → updatedAt，再收起按钮；被隐藏或裁切的控件不得再接收点击或聚焦。`mode: "export"` 隐藏后台入口和内部运维控件；项目区是否出现由产品是否传入 `projects` 决定。
5. 侧栏图标名单改读 `icons.js`，至少包含 `news` 与 `shop-intel`。

## 底座实机挂服务（延期）

`product.json` 的 `entry` 仍是产品根内静态相对路径；`write_shell.py` 禁止 `http://` 入口。live 服务挂进底座 iframe 见后续 ADR 0008；本机端口只读 `.oharness/runtime.json`。视觉验收走 `http://127.0.0.1:8780` 真入口。

## 后果

- 产品可复用同一顶栏与色板，独立运行仍可用。
- 检查脚本与挂载条款必须同步维护图标名单与顶栏契约。
