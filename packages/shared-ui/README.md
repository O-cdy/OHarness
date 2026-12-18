# shared-ui

跨产品共用界面（零构建 ESM）。本阶段提供：

- [icons.js](icons.js) — 线性 SVG 图标（`stroke-width: 1.7`）
- [topbar.js](topbar.js) + [topbar.css](topbar.css) — 48px `mountOhTopbar`
- [primitives.css](primitives.css) — 卡片 / pill / 表单 / 表格钩子

配合 [../design-tokens/tokens.css](../design-tokens/tokens.css) 使用。

## 产品如何引用

1. 开发时直接链到本包路径，或
2. 用产品仓脚本复制到 `web/vendor/oh/`（离线 / 独立服务不依赖 `../../`）。

顶栏写入 `platform-theme` / `platform-locale`，并通过 `{ source: "platform-preference", key, value }` 与底座壳同步。设置图标打开轻量「偏好与运行信息」面板，不是完整系统设置页。

底座把产品 `entry` 指到 live HTTP 服务的能力见 ADR 0007（待服务挂载 ADR）；本期仅组件级嵌入检测。
