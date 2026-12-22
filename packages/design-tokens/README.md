# 设计令牌

状态：**已采纳**（`tokens.json` 中 `status: adopted`）。数值在 [tokens.json](tokens.json)，可直接引用的 CSS 在 [tokens.css](tokens.css)。

跨产品外壳与顶栏 chrome 使用本令牌的浅/深色板（方案 B）。权威变量是 `--oh-*`。旧名只做 `var(--oh-*)` 别名。深色 `--oh-card` 为 `#161d27`。新闻卡的标签位置与业务布局仍归产品，不因本文件单独改新闻卡。

## 引用

- 产品页：`<link rel="stylesheet" href="…/tokens.css" />`，并在首帧脚本设置 `html[data-theme]`（`light` | `dark` | `system`）。
- `tokens.css` 同时设置 `color-scheme`，避免 Windows Chrome 下原生 `<select>` 弹层白底。
- 壳内联变量应与 light/dark 色值保持一致；以本包为权威来源。

## 字号与侧栏

字号阶梯只覆盖外壳：品牌 14px / 650，副标题 12px，正文 13px，KPI 22px。侧栏名称仍是 14px。边框 1px，颜色用 `--oh-line`。顶栏高度 48px，图标按钮 32×32，`stroke-width: 1.7`。侧栏收缩宽度 `--oh-rail-collapsed-w: 56px`。展开宽度仍由壳按最长名称实测，`--oh-rail-expanded-w: 220px` 只作参考上限。顶栏与画布留白级联见 [docs/specs/visual-standard.md](../../docs/specs/visual-standard.md)，画布原语见 [docs/specs/shell-layout.md](../../docs/specs/shell-layout.md)。壳由写出步骤内联本文件，不再自带一份色板。
