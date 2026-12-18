# 设计令牌

状态：**已采纳**（`tokens.json` 中 `status: adopted`）。数值在 [tokens.json](tokens.json)，可直接引用的 CSS 在 [tokens.css](tokens.css)。

跨产品外壳与顶栏 chrome 使用本令牌的浅/深色板（方案 B）。新闻卡的标签位置与业务布局仍归产品，不因本文件单独改新闻卡。

## 引用

- 产品页：`<link rel="stylesheet" href="…/tokens.css" />`，并在首帧脚本设置 `html[data-theme]`（`light` | `dark` | `system`）。
- `tokens.css` 同时设置 `color-scheme`，避免 Windows Chrome 下原生 `<select>` 弹层白底。
- 壳内联变量应与 light/dark 色值保持一致；以本包为权威来源。

## 字号与侧栏

字号阶梯只覆盖外壳：侧栏名称 14px，次要文字 12px，正文 16px。边框 1px，颜色用 `line`。顶栏高度 48px，图标按钮 32×32，`stroke-width: 1.7`。
