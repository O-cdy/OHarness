# 本阶段怎么验收

对照 [product-mount.md](product-mount.md) 和 [visual-standard.md](visual-standard.md)。登记文件用 [packages/contract/product.schema.json](../../packages/contract/product.schema.json) 检查。

## 契约

- 产品项目根的 `product.json` 含有 `id`、`name`、`icon`、`enabled`、`entry`、`version`。可以另写 `subtitle`、`admin_entry`、`order`。没有其他多余字段。
- `entry` 是产品项目根内的相对路径。新闻产品是 `var/board.html`。
- 拿掉其中任意一个字段后，schema 不再接受这条记录。绝对路径、盘符、`..`、上一层目录和旧文件夹路径也不能通过。
- `packages/contract/` 下的说明、schema 和示例都不出现底座的项目名称。
- `packages/contract/example.json` 只证明形状，不参与挂载。`examples/sample-product/` 是另一条固定路径上的起步样例，检查会核对它的登记和入口文件，不参与挂载。没有未命名业务产品的入口。

## 目录

- 底座仓库是自己的 git 根。产品在 `products/` 下，各自也是 git 根。底座不把产品源码收进自己的提交。
- 新闻产品在 `products/global-news-central/`。没有第二个业务目录。
- 文件夹名使用 `specs`、`playbooks`、`adr`、`contract`、`design-tokens`。不用「规范」或「经验」做文件夹名。
- `auth/` 只有预留说明。`admin/index.html` 是统一平台后台壳，由写出壳步骤内联 static 产物。页内有平台概览、只读设计资产目录、系统能力，以及按产品挂载的运营 iframe。运行期端口只读 gitignore 的 `.oharness/runtime.js`，跟踪文件不写本机端口。系统能力在控制面离线时显示启动命令 `python services/control-plane/run.py`，不展示可写表单。`packages/shared-ui/` 提供顶栏、图标、词条和布局原语（见该包 README）。新产品画布挂 `.oh-board-canvas` 或 `.oh-admin-canvas`。`packages/admin-kit/` 提供后台原语。`tools/check_products.py` 检查业务产品登记，也核对 `examples/sample-product/` 的共享资产哈希和 `.oh-*` 覆写。已挂载产品的 vendor 漂移、共享类覆写和新闻顶栏未接入都会让 `check_products.py` 退出码非 0。`src/admin.html` 或 `admin/index.html` 出现本机端口也会失败。跟踪的 HTML/JS/CSS 出现控制面示例端口或 token 路径也会失败。`logs/` 的占位会被跟踪，日志内容不会。
- 视觉门禁默认 `python -B tools/check_visual.py --verify-only`：打开 `http://127.0.0.1:8780` 真入口，Playwright 上下文禁用缓存，验收过程不写 vendor、不写壳、不改 sample-product。同步与写壳走 `--prepare`。截图写到 `var/phase3b-visual/`。浅色截图前 `--oh-card` 必须是白色。电商看板截图前要等到加载态结束并出现真实数据行。壳内深色要点产品顶栏主题按钮，iframe `--oh-card` 为 `#161d27`。新闻独立页、壳内页、390 / 320 和导出页都只有一个当前项目，没有项目「全部」。产品看板副标题在顶栏容器宽度 `>=900px` 可见，容器更窄或按 shared-ui 折叠规则可隐藏。1024 壳内新闻和电商副标题应可见。产品看板须有标准 `#oh-updated`、`#oh-refresh`、非 export 下的 `#oh-export`；更新日志为内置弹层而非整页跳转；窄屏无横向滚动；`pageerror=0`。主区可见高度大于 0。电商 `/api/projects/ess/sites` 小于 500ms。禁止误连 8767。后台数据一致性：壳内新闻后台须等到 `/api/state` 渲染完成，概览启用源数、最近运行行数与同一时刻只读 `8766/api/state` 一致；`platform.online === true` 时不显示「底座控制面未启动」；并切到订阅源、指标页核对真实行。加载中 KPI 为 `…`，离线横幅保持隐藏。壳内电商后台须切到品牌站点、采集任务；站点总数与同一时刻 `8768/api/projects/ess/sites` 一致，分页和行内菜单可见，`jobs-table` 无横向溢出。禁止把启用源数或站点总数写成固定魔法数字。390 宽下新闻和电商项目胶囊文字不得裁切；超长名称以胶囊 `max-width` 省略，折叠图标收尽后停止继续折叠。平台概览里无 runtime `port`、仅有 `admin_port` 的静态产品显示「静态入口」/ `Static entry`，不写假端口。导出态可保留项目胶囊或只读项目名，并隐藏主题、语言、关于、用户、更新日志等在线操作。控制面在线态只用本轮自己拉起的进程和临时 `--data-dir --sync-runtime-js`，测完停掉并恢复原 `runtime.js`。自定义 `--data-dir` 默认不改写仓库根 `runtime.js`。系统能力离线时只在 `#cap-offline` 显示说明和启动命令。控制面返回 401 时不报成离线。

## 新闻产品

- 迁入后仍是原来的 git 根：分支、HEAD、remote 和未提交改动与迁移前一致。原位置不再保留一份源码。
- 阅读页仍是一份静态 HTML。单独打开时没有产品侧栏。不清库，不抓取，不评分，不回刷。
- 新闻后台不自建侧栏。独立打开时有共用顶栏和模块胶囊 Tab；`?embed=admin` 时隐藏顶栏。模型页不回显密钥。
- 390 宽下列表和分页的默认可见性，以及第三张 KPI 被地图盖住，留在新闻产品里修。

## 侧栏

- 桌面和 1024 宽默认展开。展开时图标在左、完整的 Intelligence Central 在右。名称不盖住内容区顶栏的产品名，筛选文字不缺字、不从字中间断开。
- 390 宽默认只有图标，侧栏收缩宽度 56px。收起态顶部不显示 `OHarness` 文字。手动展开后侧栏浮在内容上，名称完整，内容区宽度与展开前相同，不把标题收成省略号，不把筛选挤到缺字或拆行。遮罩、Esc 和收缩按钮都能收起。桌面和 1024 宽仍是侧栏列，不是浮层。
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
- 打开壳时默认显示哪个产品，只在 [product-mount.md](product-mount.md) 第 5 节写明：按 `order`、再按目录名排序后第一个启用的产品。没有 `order` 时仍按目录名。壳支持 hash 刷新。
- 组件化、产品级优化、架构清晰合理各有结果要求和通过、不通过例子。[modules.md](modules.md) 列出各层的负责方、正文和修改入口。[tools/README.md](../../tools/README.md) 写了图标、重复 `id` 和解析失败。
- 契约必填仍是六个字段，另有三个可选字段。`packages/design-tokens/tokens.json` 的 `status` 为 `adopted`，权威变量是 `--oh-*`。共用顶栏见 [0007](../adr/0007-shared-topbar-and-tokens.md)。平台后台边界见 [0010](../adr/0010-platform-admin-control-plane.md)。
- 阶段版本 0.1.0 写在 README。本阶段说明在 CHANGELOG 顶部。取舍在 [0004](../adr/0004-pre-product-baseline.md)。
