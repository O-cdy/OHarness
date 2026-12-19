# 本阶段怎么验收

对照 [product-mount.md](product-mount.md) 和 [visual-standard.md](visual-standard.md)。登记文件用 [packages/contract/product.schema.json](../../packages/contract/product.schema.json) 检查。

## 契约

- 产品项目根的 `product.json` 含有 `id`、`name`、`icon`、`enabled`、`entry`、`version`，并且没有多余字段。
- `entry` 是产品项目根内的相对路径。新闻产品是 `var/board.html`。
- 拿掉其中任意一个字段后，schema 不再接受这条记录。绝对路径、盘符、`..`、上一层目录和旧文件夹路径也不能通过。
- `packages/contract/` 下的说明、schema 和示例都不出现底座的项目名称。
- `packages/contract/example.json` 只证明形状，不参与挂载。`examples/sample-product/` 是另一条固定路径上的起步样例，检查会核对它的登记和入口文件，不参与挂载。没有未命名业务产品的入口。

## 目录

- 底座仓库是自己的 git 根。产品在 `products/` 下，各自也是 git 根。底座不把产品源码收进自己的提交。
- 新闻产品在 `products/global-news-central/`。没有第二个业务目录。
- 文件夹名使用 `specs`、`playbooks`、`adr`、`contract`、`design-tokens`。不用「规范」或「经验」做文件夹名。
- `admin/`、`auth/` 只有预留说明。`packages/shared-ui/` 提供最小顶栏与图标（见该包 README）。`tools/check_products.py` 检查业务产品登记，也核对 `examples/sample-product/`，不加载产品脚本。`logs/` 的占位会被跟踪，日志内容不会。

## 新闻产品

- 迁入后仍是原来的 git 根：分支、HEAD、remote 和未提交改动与迁移前一致。原位置不再保留一份源码。
- 阅读页仍是一份静态 HTML。单独打开时没有产品侧栏。不清库，不抓取，不评分，不回刷。
- 390 宽下列表和分页的默认可见性，以及第三张 KPI 被地图盖住，留在新闻产品里修。

## 侧栏

- 桌面和 1024 宽默认展开。展开时图标在左、完整的 Intelligence Central 在右。名称不盖住内容区顶栏的产品名，筛选文字不缺字、不从字中间断开。
- 390 宽默认只有图标。手动展开后侧栏浮在内容上，名称完整，内容区宽度与展开前相同，不把标题收成省略号，不把筛选挤到缺字或拆行。遮罩、Esc 和收缩按钮都能收起。桌面和 1024 宽仍是侧栏列，不是浮层。
- 顶栏改外观或界面语言后，侧栏跟着变。键名和分层见 [shell-layout.md](shell-layout.md)。

## 风格

- `packages/design-tokens/tokens.json` 的 `status` 为 `adopted`，并提供可引用的 `tokens.css`。
- 说明里写明已采纳外壳色板，并且写明不单靠令牌改新闻卡布局。

## 产品内部架构

- [product-architecture.md](product-architecture.md) 存在。要求按结果写，并写明适用条件。
- [add-product.md](../playbooks/add-product.md) 在挂载步骤之前有「建立产品内部结构」，链接那一篇，并附自查项。本阶段没有新增 playbook 文件。
- 谁为准，以及新闻仓以后再对齐的待办，写在 [0003](../adr/0003-product-architecture.md)。
- 已有 `examples/sample-product/`。没有生成器。`products/` 下没有第二个业务目录。

## 开工前收尾

- 只按 [README.md](../../README.md) 到 [add-product.md](../playbooks/add-product.md) 能找到建立内部结构、登记、检查、写出壳和打开壳的步骤。检查命令只写在 [open-shell.md](../playbooks/open-shell.md)。`icon` 写明可用 `news` 与 `shop-intel`，并链接新增图标的做法。
- [product-architecture.md](product-architecture.md) 有「壳与产品页」，按结果和适用条件写，并链接 [shell-layout.md](shell-layout.md)，不复制消息正文。面向所有产品的顶栏和设置按角色描述。
- `product.json` 带 BOM、语法错误、空文件或不是 UTF-8 时，`python -B tools/check_products.py` 和 `python -B src/write_shell.py` 都不是退出码 0，输出含目录和原因，没有 Python 堆栈。未知图标、重复 `id`、空白 `name` 同样指出目录。重复 `id` 的目录自身不合格时，同一次输出里也有重复原因。
- 现有新闻登记仍通过：含 `news global-news-central/var/board.html`（启用产品数随登记变化）。
- 打开壳时默认显示哪个产品，只在 [product-mount.md](product-mount.md) 第 5 节写明：按目录名排序后第一个启用的产品。壳不因此改行为。
- 组件化、产品级优化、架构清晰合理各有结果要求和通过、不通过例子。[modules.md](modules.md) 列出各层的负责方、正文和修改入口。[tools/README.md](../../tools/README.md) 写了图标、重复 `id` 和解析失败。
- 契约仍是六个字段。`packages/design-tokens/tokens.json` 的 `status` 为 `adopted`。共用顶栏见 [0007](../adr/0007-shared-topbar-and-tokens.md)。
- 阶段版本 0.1.0 写在 README。本阶段说明在 CHANGELOG 顶部。取舍在 [0004](../adr/0004-pre-product-baseline.md)。
