2026-12-22T08:10:00Z

## 变更

- shared-ui 增加 KPI、排行、变化量、说明气泡和分页原语。数值与契约见 [docs/specs/visual-standard.md](docs/specs/visual-standard.md)、[docs/specs/shell-layout.md](docs/specs/shell-layout.md)。
- admin-kit 分页改为转发 shared-ui `pagination-bar`。使用分页的 service 页加载对应 CSS/JS。
- KPI 卡按内容撑开，副行不再被过矮槽位纵向裁切。视觉验收核对卡片与副行均完整可见。

2026-12-22T07:14:00Z

## 变更

- 跨仓里程碑 tag：`v2026.12.22-harness-baseline`。
- 画布原语归口 `packages/shared-ui/layout.css`。留白级联与画布挂载分别以 [docs/specs/visual-standard.md](docs/specs/visual-standard.md)、[docs/specs/shell-layout.md](docs/specs/shell-layout.md) 为准。
- 共用顶栏支持 `idPrefix`，同一页可挂多条顶栏。
- 本机端口仍以 `.oharness/runtime.json` 为准。视觉验收默认 `python -B tools/check_visual.py --verify-only`。
- 暂缓的共性演进项见 [docs/playbooks/tier2-evolution.md](docs/playbooks/tier2-evolution.md)。

2026-12-22T04:00:00Z

## 变更

- 顶栏副标题改为按顶栏容器宽度 `>=900px` 显示，不再用视口 `960/1180`。
- 视觉验收默认 `python -B tools/check_visual.py --verify-only`：只读打开 `http://127.0.0.1:8780` 真入口，禁用浏览器缓存，验收过程不写仓库。
- admin-kit 固化表格、分页、行内编辑菜单、批量条、抽屉校验和 `formatUserError()`。
- 本机端口以 `.oharness/runtime.json` 为准。新增 [docs/ops-windows-autostart.md](docs/ops-windows-autostart.md)。平台后台页面是 `8780/admin/index.html`，控制面 API 仍读 `platform.admin_port`。

2026-12-21T18:20:00Z

## 变更

- 产品登记增加可选 `names.zh` / `names.en`。侧栏、统一后台和产品顶栏按 `platform-locale` 显示中英文名。
- 各产品根目录增加 `CHANGELOG.md`。`oh-topbar` 提供统一更新日志按钮和面板，未读圆点记在本机。
- 侧栏展开宽度改为按实际按钮和文字测量，切语言后重测，避免英文名被裁。
- 新闻订阅源分页在桌面改为单行，左每页条数、右页码和翻页。

2026-12-21T18:05:00Z

## 变更

- 底座侧栏改为顶部品牌头和 56px 收缩轨。收起态隐藏品牌文字，只留居中展开按钮。选中态去掉 inset 阴影。
- 电商嵌入壳时隐藏看板/管理后台切换，独立打开仍保留。
- 确认框不再渲染字面 `null`。新闻订阅源大屏分页锁在首屏。状态和触发词改为中文。
- 电商删除当前项目后重拉下拉并回落剩余首项。窄屏订阅源卡片可单条删除。静态资源补 `Cache-Control: no-cache`。

2026-12-21T17:40:00Z

## 变更

- 控制面 Provider 改为多模型与默认模型，探测只认 2xx，并提供模型发现和 `/api/v1/ai/chat/completions` 推理代理。上游失败入账时脱敏。
- admin-kit 抽屉改为顶栏、滚动区和固定底栏，并补上北京时间格式化与状态徽章。
- 统一后台系统能力页支持多模型；离线可重新检测。运营操作并进次级导航。新闻嵌入带 `embed=admin`。
- 新闻后台去掉产品侧栏，拆成 ESM 模块。密钥不再回显。定时链路优先走控制面代理，离线只读回落本地密钥。
- 电商删除当前项目后回落到剩余首个项目，并同步地址栏和顶栏下拉。

2026-12-21T07:50:00Z

## 变更

- Phase 3B 收尾：Notify Webhook URL 与签名密钥同属 write-only；发送失败按指数退避，末次失败后不再 sleep。
- 自定义 `--data-dir` 默认不改写仓库根 `runtime.js`。视觉门禁在线态改用 `--data-dir --sync-runtime-js`，测完恢复原文件。
- AI usage 记录 `product_id` 与 token，GET 返回 `summary` 与 `by_product`。
- 统一后台改走 `OHAdminKit.apiFetch`。401 不报成离线。侧抽屉类名改为 `.oh-ak-drawer`。
- shared-ui 增加 `.oh-progress-bar` 与 `.oh-skeleton`。电商看板二次刷新不再用 loading banner，KPI 位置保持不变。
- 电商壳改为按路由动态加载看板/后台模块，并加启动看门狗。连接页延迟显露兜底面板。静态 HTML/JS/CSS 由 TestClient 验收 `Cache-Control: no-cache`，不重启现网 8768。

2026-12-21T06:25:00Z

## 变更

- 收口 Phase 3A 缺陷：写出壳补传产品 `version`；`--oh-*` 浅/深色令牌匹配子树 `[data-theme]`；统一后台色板改读实时 token；视觉门禁回到浅色并断言白底。
- 新闻看板顶栏改为纯单项目胶囊，去掉项目「全部」。导出态保留项目名，并隐藏在线操作。
- 新增 `packages/admin-kit`。统一后台内联 static 产物；电商后台改走 vendor，看板继续用 `web/shared` 薄 re-export。
- 落地本机控制面 `services/control-plane/`。启动命令 `python services/control-plane/run.py`。系统能力页区分在线与离线。AI probe 与通知渠道 URL 只允许 `http://` / `https://`。
- 视觉门禁截图改到 `var/phase3b-visual/`。

2026-12-21T04:56:11Z

## 变更


- 清掉 Phase 2 留下的窄屏问题：新闻溢出按钮不再被产品 ID 规则留在 48px 行里，无项目胶囊时品牌有保底宽度；电商不再覆写 `.oh-toast`。
- `admin/index.html` 升级为统一平台后台壳：平台概览、只读资产目录、系统能力预留，以及电商 / 新闻运营 iframe。本机端口只读 gitignore 的 `runtime.js`。
- runtime 允许可选 `port` / `admin_port`，并预留 `platform.admin_port`。壳 `#/admin/<id>` 挂产品后台；壳内返回看板走 `postMessage`。
- 视觉门禁截图改到 `var/phase3a-visual/`，并补上加载等待、真深色点击和品牌宽度断言。

2026-12-21T04:20:00Z

## 变更

- 底座顶栏收尾：空溢出菜单不再显示「…」；无项目胶囊时窄屏保留品牌名；去掉默认品牌 `Ecommerce Center`；toast 兼容 `#oh-toast` 与 `#si-toast`；阅读态可用 `body[data-oh-topbar="hidden"]` 隐藏顶栏。
- 写出壳时生成 `.oharness/runtime.js`，壳打开带端口配置的产品时透传 `?port=`。
- 新闻产品挂上 static 共用顶栏，看板可用 `python -m news_board render` 离线重写。电商 vendor 同步含 `i18n.js`，连接页读取 runtime。
- 产品漂移从报告改为 `check_products.py` 硬失败。视觉门禁截图改到 `var/phase2-visual/`。

2026-12-21T03:44:12Z

## 变更

- 前端展示底座定型：tokens 改为 `--oh-*` 单源，深色 `--oh-card` 统一为 `#161d27`，字阶锁死 14/12/13/22。壳内联 tokens 与 static 共享脚本。
- 共用顶栏定型三槽、export 态、独立关于/后台图标，以及 `i18n.js`。窄屏防误触保留。
- 契约增加可选 `subtitle`、`admin_entry`、`order`。壳侧栏读 `icons.js`，底部打开管理后台占位页。支持 `#/p/<id>`、`#/admin`、`#/admin/<id>` 和 `oh:navigate-admin`。
- 新增 `sync_shared_ui.py` 的 service 复制与 static IIFE 打包。样例改为挂载 static 产物。已挂载产品漂移只报告。
- 冻结 `.oharness/runtime.json` 端口契约。本轮不改产品连接页，不拉齐新闻/电商前端。取舍见 ADR 0010、0011。0005 仍规定样例不进正式侧栏。

2026-12-17T02:55:59Z

## 变更

- 新产品立项改由 `.agents/skills/product-kickoff` 编排，三个原子 skill 可单独触发。确认点只由用户确认。跨会话草稿在 `.oharness/drafts/`，不进底座提交。
- 新产品长期同时允许 `static` 和 `service`。第一个全栈产品跑通之前，接入仍只挂一张可离线打开的薄静态入口。服务进程、API、数据库和运行时挂载标成「未启用 / 未验证」。
- 默认技术栈基底写在产品架构。偏离要在该产品 G3 的一条 ADR 里说明理由、多出来的本机依赖和长期维护。
- 样例页检查拒绝的是浏览时从网络加载，不是页内脚本或按钮。
- 取舍见 ADR 0006。宪法只改了第 2 条。0001–0005 的结论不改。

2026-12-16T07:35:09Z

## 变更

- 起步样例放在 `examples/sample-product/`。它能单独打开并铺满自己的视口，不是侧栏里的业务产品。新业务产品整目录复制后，先改 `id`、`name`、`version`。
- `check_products.py` 核对这份样例的登记和入口文件。不合格时指出 `examples/sample-product`。它不计入 `products N`，写出壳也不扫描它。
- 取舍见 ADR 0005。0004 的结论不改：名称确定之前，不在 `products/` 下建业务目录。宪法第 7 条未改，产品仍位于 `products/` 下并各自独立。

2026-12-15T04:01:25Z 0.1.0

## 变更

- 接入步骤收成一条路：确定名称、建目录、建立内部结构、生成入口、写登记、检查、写出壳、在壳里看到、单独打开入口。`icon` 现在只有 `news`。检查和写出的命令只留在打开壳的步骤里。
- 壳与产品页按结果约定。有明暗或语言切换的产品才读写对应系统键。固定外观或单一语言的产品不必读。`platform-rail` 只由壳读写。
- 登记文件带 BOM、不是 UTF-8、为空或 JSON 无法解析时，检查和写出都指出目录和原因，不再抛出堆栈。空白名称被拒绝。重复 `id` 即使该目录还有别的问题，也会在同一次失败里报出。
- 打开壳时默认显示按目录名排序后第一个启用的产品。不记住上次打开的产品。壳的选择行为未改。
- 视口宽度小于 901 时，手动展开的侧栏浮在内容上，不改变内容区宽度，也不写入桌面侧栏状态。窄屏每次打开都先收缩。桌面和 1024 宽仍是侧栏列。
- 组件化、产品级优化和架构清晰合理写成可核对的结果。各层边界集中列出负责方和修改入口。
- 当前阶段版本记为 0.1.0。取舍见 ADR 0004。

## 验证

- `python -B tools/check_products.py` 输出 `products 1 enabled 1` 和 `news global-news-central/var/board.html`，退出码 0。
- 副本里 BOM、JSON 语法错误、空文件、非 UTF-8：检查和写出的退出码都是 1，输出含目录 `alpha` 和原因，没有 Python 堆栈。未知图标、空白名称同样指出目录。自身不合格的目录与另一目录重复 `id` 时，同一次输出里既有它自己的原因，也有 `id news is registered by alpha and beta`。
- 副本里一条合格登记通过检查，写出的壳内联了该产品。
- 契约仍是六个字段。视觉令牌 `status` 仍是 `candidate`，`adopted` 仍是 false。没有第二个产品目录，没有新增 playbook。文档相对链接都能打开。
- 390×844 在已保存展开状态时仍默认只有 52px 图标栏，内容区宽 338px。手动展开后侧栏宽 171px，名称 `Global News Central` 不省略；内容区仍是 338px。标题文字没有被收成省略号。筛选「近7日」「项目：全部」「主题：全部」「更多」「重置筛选」不缺字、不拆行。遮罩、Esc、收缩按钮和选中产品都能收起，焦点回到收缩按钮。Tab 只在侧栏内循环。浅色下侧栏是白底、遮罩是深色半透明；深色下侧栏是深底、遮罩是浅色半透明。浮层不改写 `platform-rail`。
- 1440×900 与 1024×768 默认展开，侧栏是列而不是浮层，名称完整，顶栏产品名和筛选不被盖住。
- 新闻仓未改，HEAD 仍是 `55054c6`。新闻阅读页在 1024、390 默认视口下列表不可见，以及 390 下第三张 KPI 不可见，仍留在新闻产品。新闻仓对齐底座标准的五项待办仍在 ADR 0003。

2026-12-15T02:16:14Z

## 变更

- 新增产品内部架构要求。新产品以它为准。要求按结果写，并写明哪些只在有持久数据、运营界面或可替换来源时才做。
- 挂载条款补上可用图标、不透明的 `version`，以及重复 `id` 整次失败。检查脚本按此拒绝未知图标和重复 `id`。
- 接入步骤在挂载之前增加建立产品内部结构。新闻仓是否对齐记为以后的待办，本次不改新闻仓。

## 验证

- `check_products.py` 对现有新闻登记仍通过。
- 视觉令牌仍是 candidate。没有新建第二个产品，也没有新增 playbook 文件。

2026-12-14T10:20:00Z

## 变更

- 系统偏好键定为 `platform-theme`、`platform-locale`、`platform-rail`。壳读取并应用主题和界面语言，旧键只作回退，不删除。
- 产品侧栏展开时改为图标在左、名称在右，名称 14px。选中、悬停和焦点可以区分。窄屏展开仍推开内容。
- 写明壳、内容区顶栏和设置三层的职责。补上生成壳、打开和重新生成的步骤。
- 候选令牌里的侧栏测量改为同一套数值，状态仍是未采纳。

## 验证

- `check_products.py` 仍在登记不合格时整体失败，并指出目录。
- 壳内没有网络地址。外观和语言按钮仍在产品顶栏。
- 从底座根用 HTTP 打开壳。1440×900 默认展开，浅色和深色时侧栏与内容区同色。1024×768 默认展开，侧栏名称完整，顶栏产品名未被盖住；该高度下新闻列表不在视口内。390×844 默认收缩为 52px。手动展开后侧栏仍是网格列，名称完整；内容区标题被产品页收成省略号，地图卡标题换行。390 下第三张 KPI 和列表不在默认视口，仍记在新闻产品。
- 拦截 `storage` 事件后，顶栏改深色，侧栏仍经 `postMessage` 跟着变。单独打开新闻页没有产品侧栏。浏览器工具打不开 `file://`。

2026-12-14T08:03:45Z

## 变更

- 产品登记的 `entry` 改为产品项目根内的相对路径。新闻产品是 `var/board.html`。
- 新闻产品迁入 `products/global-news-central/`，保留自己的 git 根。底座不提交产品源码。
- 产品侧栏改由底座壳绘制。新闻页单独打开时不再自带产品侧栏。
- `logs/` 改为忽略日志内容、保留占位。候选令牌补上字号阶梯、边框和侧栏展开宽度的测量规则，状态仍是未采纳。

## 验证

- schema 接受 `var/board.html`，拒绝绝对路径、盘符、`..` 和旧的项目位置。
- 契约目录不包含底座项目名。
- 迁移后新闻仓库的分支、HEAD 和未提交改动与迁移前一致。

2026-12-14T07:36:12Z

## 变更

- 建立底座仓库骨架：宪法、接入条款、产品登记契约、候选视觉令牌和五篇跨产品做法。
- 新闻产品仍留在同级目录，不迁入 `products/`，不改阅读页。
- `admin/`、`auth/`、`packages/shared-ui/`、`tools/`、`logs/` 只预留位置，没有实现。

## 验证

- 契约目录和示例记录不包含底座项目名。
- 未创建第二个产品目录，未复制新闻阅读页。
