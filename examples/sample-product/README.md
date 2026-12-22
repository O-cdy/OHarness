# Sample

这是底座里的起步样例，不是侧栏里的业务产品。单独打开 `index.html` 时没有产品侧栏，页面铺满自己的视口。内容高出视口时可以向下滚，不能横向滚。挂进壳之后，产品侧栏只由底座绘制，这一页不再画侧栏。正式壳不挂载这份样例；视觉验收只用临时测试壳，跑完即删。

这一页挂载 `vendor/oh/` 里的 static 共享产物，演示副标题、项目胶囊、主题和语言。KPI、排行、变化量、说明气泡和分页契约见底座 `docs/specs/shell-layout.md`。`export.html` 是 `mode: "export"` 态。`file://` 打开这两页都不从网络加载脚本。

复制到 `products/` 下的新目录之后，先改 `product.json` 的 `id`、`name`、`version`。需要时再改 `icon`、`entry`、`subtitle`、`admin_entry` 和 `order`。占位 `id` 不能留到挂载。两个复制结果都留着 `sample` 时，重复 `id` 会让整次检查失败。`entry` 仍是新产品项目根内的相对路径。

系统偏好按底座 `docs/specs/product-architecture.md` 的「壳与产品页」，以及 `docs/specs/shell-layout.md`。产品启动不得覆盖已保存的 `platform-locale`。复制出去的产品可以有离线按钮和页内脚本，不能在浏览时从网络加载脚本。

侧栏图标名以 `packages/shared-ui/icons.js` 为准，不再限定只有 `news`。新增名字时按 `docs/specs/product-mount.md` 第 1 节改图标库、检查脚本和该节名单。

没有持久数据、运营界面或可替换来源时，不要为此再造空的存储层、后台或来源登记。产品 CSS 不得覆写 `.oh-*` 内部选择器。

在这个目录里执行 `python -B check.py`，确认登记和入口页仍然成立。
