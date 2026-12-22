# shared-ui

跨产品共用界面（零构建 ESM）。本阶段提供：

- [icons.js](icons.js) — 线性 SVG 图标（`stroke-width: 1.7`），含 `news`、`shop-intel`、返回箭头、`about`、`admin`
- [i18n.js](i18n.js) — 底座通用中英词条
- [topbar.js](topbar.js) + [topbar.css](topbar.css) — 48px `mountOhTopbar`
- [layout.css](layout.css) — `.oh-board-canvas`、`.oh-admin-canvas`、`.oh-full-bleed`。画布提供 `position: relative`，刷新态复用 `.oh-progress-bar`。
- [primitives.css](primitives.css) — 卡片 / pill / 表单 / 表格钩子，以及 `.oh-progress-bar`、`.oh-skeleton`。选择器只挂 `.oh-*` 类。
- KPI / 排行 / 变化量 / 说明气泡 / 分页原语见 [docs/specs/shell-layout.md](../../docs/specs/shell-layout.md) 与 [docs/specs/visual-standard.md](../../docs/specs/visual-standard.md)。

配合 [../design-tokens/tokens.css](../design-tokens/tokens.css) 使用。新样式只写 `--oh-*`。

## 产品如何引用

1. `service`：`python -B tools/sync_shared_ui.py --mode service --dest <产品>/web/vendor/oh/`
2. `static`：`python -B tools/sync_shared_ui.py --mode static --dest <目标目录>`，得到 `oh-shared.iife.js` 与 `oh-shared.css`

`static` 打包模块顺序固定为 `icons.js` → `i18n.js` → `topbar.js` → `delta-badge.js` → `info-tip.js` → `pagination-bar.js`。只允许静态 `import` / `export` 子集。产物挂到 `window.OHShared`，内部不留 `import` / `export`。`file://` 页面不得再 `import` ESM。

顶栏三槽：左为品牌、副标题（产品看板必填，双语）、项目胶囊；中为业务操作、标准 `updatedAt`、刷新、导出视图；右为全局线性图标，顺序是主题、更新日志（可选）、语言、关于、用户。关于与管理后台图标分开。`projects: null` 时隐藏项目胶囊。`projects.length > 1` 显示可切换胶囊；恰好 1 个时显示只读项目名。产品应传 `projects` + `onProjectChange`，用 `api.setProjects(rows, id)` 在后台新建/改名后同步顶栏，不要手写 `#project-select`。`mode: "export"` 隐藏后台入口和内部运维控件，品牌锁定 `exportBrand`；项目区是否出现由产品是否传入 `projects` 决定。兼容旧参数 `projectSelect` / `showViewSeg` / `forceViewLabels`。`showViewSeg` 默认仍显示，电商现有挂载点依赖这一点；样例、新闻和管理后台显式传 `false`。标准参数含 `projects`、`subtitle`、`updatedAt`、`onRefresh`、`exportHref`、`changelog`、`actions`、`exportBrand`、`overflowItems`、`navigateAdmin`、`idPrefix`。`idPrefix` 默认空，保持 `#oh-updated` 等既有 id；同一页挂多条顶栏时传入互不相同的前缀。`updatedAt` 传 `null`/`{ text, title }` 预留 `#oh-updated`；`setUpdatedAt(text, title)` 更新，空值统一为「更新 — / Updated —」。副标题在顶栏容器宽度 `>=900px` 显示；顶栏拥挤时先藏 subtitle → updatedAt，仍拥挤且窄屏再收起按钮（业务 overflowItems → user → settings → changelog → theme → locale → refresh）。被收起或折叠的控件不可点、不可聚焦。无项目胶囊时窄屏保留品牌名。阅读态由产品 JS 设置 `body[data-oh-topbar="hidden"]`，隐藏规则只在本包 CSS。

顶栏写入 `platform-theme` / `platform-locale`，并通过 `{ source: "platform-preference", key, value }` 与底座壳同步。产品启动只读取这两个键，不得覆盖用户已保存的 `platform-locale`。窄屏把项目选择收成按钮，菜单挂到 `body`。「看板 | 管理」跟随 `platform-locale`。关于面板按实际打开方式写独立页、底座内容区或外发视图，Esc 关闭并把焦点回到按钮。面板文案不展示内部键名。账号按钮可点，提示「账号体系暂未接入」。`setFxText(text, meta)` 可用 `meta.title` 做 tooltip。响应式规则只留在本包。产品 CSS 禁止覆写 `.oh-*` 内部选择器。

壳内切后台发 `{ source: "oh:navigate-admin", productId }`。无外层壳时产品回退到同源后台。

本包提供顶栏和画布原语。产品业务骨架仍留在产品内。
