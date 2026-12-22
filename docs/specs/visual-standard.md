# 外壳与基础排版

状态：**已采纳**。令牌权威来源是 [packages/design-tokens/tokens.json](../../packages/design-tokens/tokens.json) 与可引用的 [tokens.css](../../packages/design-tokens/tokens.css)（方案 B 浅/深色板，含 `color-scheme`）。权威变量名使用 `--oh-*`。旧名 `--card`、`--ink` 等只做别名，新代码只写 `--oh-*`。深色 `--oh-card` 为 `#161d27`。

新闻卡的标签位置与业务布局仍归产品；不单靠本文件改新闻卡。

## 统一的范围

统一的是外壳和基础排版：字体 `--oh-font`、字号阶梯、页面背景、基础色、明暗两套、间距、圆角、边框、顶栏高度 `--oh-topbar-h: 48px`、图标按钮 `--oh-ctrl-h: 32px`（32×32，`stroke-width: 1.7`），以及侧栏尺寸。顶栏与画布水平留白默认 16px；视口 `<=1023` 为 12px；顶栏在 `<=767` 为 8px，`<=420` 为 4px。布局原语在 `packages/shared-ui/layout.css`。画布刷新态复用 `.oh-progress-bar`。画布类名与挂载结果见 [shell-layout.md](shell-layout.md)。

字阶写死为：

- `--oh-text-brand: 14px`，字重 `650`
- `--oh-text-sub: 12px`，仅产品声明且顶栏容器宽度 `>=900px` 显示；容器更窄或顶栏拥挤折叠时隐藏
- `--oh-text-body: 13px`
- `--oh-text-kpi: 24px`，字重 `700`；窄屏 `--oh-text-kpi-narrow: 20px`
- KPI 标题 / 列头 `--oh-text-kpi-label: 12px`，字重 `500`
- 排行主值 `--oh-text-rank: 12px`，字重 `600`
- 副行 / 变化量 / 底栏 `--oh-text-meta: 12px`，字重 `500`
- 数字原语：`.oh-num`、`.oh-kpi-value`、`.oh-rank-value`、`.oh-delta-badge` 使用 `font-variant-numeric: tabular-nums`
- 变化量色：`--oh-delta-up`、`--oh-delta-down-alert`、`--oh-delta-down-muted`、`--oh-delta-flat`；说明气泡 `--oh-infotip-*`。浅/深主题文字对比度不低于 `4.5:1`

产品业务样式必须消费或派生自 `--oh-*`。产品 CSS 禁止覆写 `.oh-*` 内部选择器。产品后台抽屉使用 admin-kit 自包含底栏。高基数列表用表格、分页和可读错误。时间用 admin-kit 的 UTC+8 格式化。状态徽章用 admin-kit。高危操作必须走 `confirmDialog`。

需要跨产品偏好的产品应挂载 [packages/shared-ui/](../../packages/shared-ui/) 的共用顶栏，而不是再自研第二套外观/语言按钮区。

## 留给产品的范围

新闻卡的标签位置、筛选、地图、议题分布、快看和整页阅读的内部排版，留在新闻产品里。KPI 卡、排行、变化量、说明气泡和分页的共用契约见 [shell-layout.md](shell-layout.md)。各产品自己的图表和业务标签也留在产品里。第二个产品不强制做成新闻列表。

## 侧栏尺寸（仍由壳实现）

- 侧栏收缩宽度是 56px。展开后图标在左、名称在右，名称 14px。展开宽度按当前语言下最长已启用产品名或「管理后台」的实际 `scrollWidth`，加上侧栏与按钮的 padding、图标宽度和间距，再留少量余量，且不小于 56px。名称不省略，并且留在侧栏面板内。桌面和 1024 宽展开是加宽这一列。视口宽度小于 901 时，手动展开是浮层，内容区列宽不变。收缩态顶部不显示品牌文字。
- 核对主标题时，按 `--oh-text-brand` 的计算值 `14px / 650 / --oh-font` 比对，不只看 CSS 变量声明。
