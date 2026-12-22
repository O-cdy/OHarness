# 模块落在哪里

系统偏好的键和读取规则见 [shell-layout.md](shell-layout.md)。产品内部怎么组织见 [product-architecture.md](product-architecture.md)。壳与产品页的结果见那一篇的「壳与产品页」。这篇只写底座各目录放什么，并列出每一层的负责方。

## 边界

每一层只有一处正文。这里只写谁负责、正文在哪、改哪里。

- 底座挂载：契约在 [packages/contract/](../../packages/contract/)，条款在 [product-mount.md](product-mount.md)。改字段集合、图标名单或默认显示时，改这两处和 [tools/check_products.py](../../tools/check_products.py)。
- 壳与产品页：结果在 [product-architecture.md](product-architecture.md) 的「壳与产品页」。消息和回退在 [shell-layout.md](shell-layout.md)。
- 产品内部登记：各产品自己的展示页。底座不检查产品内部。
- 视觉令牌：[packages/design-tokens/](../../packages/design-tokens/) 与 [visual-standard.md](visual-standard.md)。状态为已采纳；产品 chrome 应引用 `tokens.css`。
- 共用顶栏：[packages/shared-ui/](../../packages/shared-ui/) 提供图标与 `oh-topbar`。产品可静态同步到自身 `vendor`。
- 布局骨架：画布原语在 `packages/shared-ui/layout.css`。产品业务骨架仍在产品内。布局模式的结果见 [shell-layout.md](shell-layout.md) 第 6 节。
- 系统级设置、产品级设置、产品运营后台：正文在 [shell-layout.md](shell-layout.md)。归属见 [ADR 0009](../adr/0009-system-settings-vs-product-settings.md)。运营实现留在各产品。AI Provider 与平台通知由 `services/control-plane/` 提供。
- 平台管理：宪法第 4、5 条，[admin/README.md](../../admin/README.md) 与 [auth/README.md](../../auth/README.md)。入口在壳侧栏底部，统一后台壳见 [ADR 0010](../adr/0010-platform-admin-control-plane.md)。后台原语真源是 [packages/admin-kit/](../../packages/admin-kit/)。
- 本机控制面：[services/control-plane/](../../services/control-plane/)。通知底线见 [ADR 0011](../adr/0011-platform-notify.md)。
- 起步样例：`examples/sample-product/`。检查在 [tools/check_products.py](../../tools/check_products.py) 的 `check_sample`。挂载步骤在 [add-product.md](../playbooks/add-product.md)。它不出现在侧栏。

## 模块化

- `src/` 只放产品侧栏、登记扫描，以及把当前产品放进内容区。产品侧栏的结构和展示只在底座壳。
- 系统偏好的键和读取规则由底座定义。产品提供外观或语言切换时，壳和产品页按同一约定读取。产品自己的布局、更新日志和筛选键留在产品命名空间。
- 每个产品仓库放自己的展示页、运营后台、数据库和流水线。新闻的本机控制台仍在新闻产品内，端口 8766，这是新闻的例子。
- `admin/` 有统一后台壳，由写出壳步骤内联 static 产物。`auth/` 本阶段不实现页面。`packages/shared-ui/` 提供顶栏、图标与词条。`packages/admin-kit/` 提供后台原语。`services/control-plane/` 提供本机控制面，不进仓库根 `platform/`。

通过：底座代码不读写某个产品的表结构。产品展示页不包含产品侧栏的标记。有外观切换的产品先读 `platform-theme`，没有再读旧的主题键。固定外观的产品不必读。

不通过：把新闻卡、筛选或地图抽进 `src/`；把 `admin/` 做成可提交的空完整设置页；产品页另起一套主题键名，壳却不读。

## 解耦

条款在 [product-mount.md](product-mount.md) 第 6 条。另外，`entry` 不得走出产品项目根。产品之间不引用对方仓库里的内部模块。壳不读取产品页的文档对象。

通过：停用一个产品只改它自己的 `product.json`，再重新写出壳。另一个产品的筛选和布局不变。

不通过：产品改侧栏标记来加入入口，或底座迁移某个产品的表。

## 热插拔

两层分开。新增一个页内区块时，不改其他区块和布局核心。新闻页的现状是把页内登记在写出时内联进同一份 HTML，这是新闻的实现。产品之间只看登记记录的 `enabled`。底座不提供运行时插件加载。

新增产品从 `examples/sample-product/` 整目录复制，再改自己的登记，重新写出壳。不改壳里的产品列表代码。打开壳不会重新扫描 `products/`。

通过：`enabled` 为假时，重新写出壳后侧栏没有入口，已经导出的静态页仍能单独打开。加一个页内区块后，已有区块仍按原样工作。

不通过：浏览时按地址加载插件；把页内登记和产品登记收成一个界面引擎；改壳模板里的产品列表来加入入口；某个产品目录的 `product.json` 不合格时静默跳过。

## 验收

运行 `python -B tools/check_products.py`。侧栏只列出启用的产品。直接打开产品的 `entry`。把一条记录的 `enabled` 改为假之后，入口消失，静态页文件还在。视觉验收默认 `python -B tools/check_visual.py --verify-only`，只读打开 `http://127.0.0.1:8780` 真入口，不在验收过程写仓库。本机端口以 `.oharness/runtime.json` 为准，见 [runtime.md](runtime.md) 和 [ops-windows-autostart.md](../ops-windows-autostart.md)。
