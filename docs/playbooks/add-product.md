# 接入一个产品

## 适用场景

新的业务产品要出现在产品侧栏里。立项细节在 `.agents/skills/product-kickoff`，接入实操只在这一篇。名称和目录还没在 G2 定下的时候，不要在 `products/` 下建目录。

## 做法

1. 用 `.agents/skills/product-kickoff` 把名称和用途走到 G2 再定。快速通道只合并阶段 1 和 2，不跳过起步路径检查、G2、G3、G4、按需环境检测和精简压测。G2 之前不要在 `products/` 下建业务目录。确认点的清单不在这里再写一遍。
2. 把 `examples/sample-product/` 整目录复制到 `products/<目录名>`。目录名不必等于 `id`。不要从新闻产品复制页面。
3. 立刻改 `product.json` 的 `id`、`name`、`version`。需要时再改 `icon` 和 `entry`。占位 `id` 不能留到挂载，也不能与已有产品重复。`entry` 仍是新产品项目根内的相对路径。
4. 按 [product-architecture.md](../specs/product-architecture.md) 补产品自己需要的内部结构。实现语言和工具自定，前端设计可以不同。只有产品确实有持久数据、运营界面或可替换的来源和步骤时，才补存储与导出、运营入口或登记。没有就不造。用下面的自查项对照，不把那一篇的正文再抄一份。
5. 如果 `entry` 是构建产物，先生成它。页面是一份可以单独打开的静态 HTML，脚本写在文件里。`service` 产品可把 `entry` 做成探活连接页（同 iframe 跳本机端口），见 [ADR 0008](../adr/0008-static-entry-live-redirect.md)；**不要**把 `http://` 写进 `product.json` 的 `entry`。
6. 项目根的 `product.json` 只有 `id`、`name`、`icon`、`enabled`、`entry`、`version`。`id` 一旦使用就保持不变。`entry` 写成产品项目根内的相对路径，例如 `index.html`。`icon` 必须是已登记的名字，现在是 `news` 或 `shop-intel`。需要自己的图标时，按 [product-mount.md](../specs/product-mount.md) 第 1 节同时改壳里的图形、检查脚本的允许名单和该节名单。
7. 先检查，再写出壳。命令在 [open-shell.md](open-shell.md)。登记不合格时整体失败，并指出目录和原因。改完登记要重新写出。
8. 打开壳，确认侧栏出现这条 `name`。打开时默认显示哪个产品，见 [product-mount.md](../specs/product-mount.md) 第 5 节。
9. 单独打开 `entry`，确认没有产品侧栏，并且页面铺满自己的视口。系统偏好按 [product-architecture.md](../specs/product-architecture.md) 的「壳与产品页」。

自查：

- 每类说明只有一处正文，README 只做入口。
- 发版说明和开发变更记录分开。决策只新增。
- 有自动化测试，而且不访问外网。
- 换机器能按依赖声明重建环境，不带本机虚拟环境和密钥。
- 有持久数据时，存储和静态导出分开。有运营界面时，运营入口只对本机或写明的访问开放。
- 有可替换来源时，未知名称只让该项失败。产品存储键不占用 `platform-*`。
- 整目录拷走后，入口仍是产品根内的相对路径。
- 起步页从 `examples/sample-product/` 复制，不从新闻产品复制，不把新闻页的侧栏标记拷进去。

不要复制新闻页里的产品侧栏，也不要引用新闻产品的内部模块。不要把 `entry` 写成旧的项目位置、上一层目录或盘符。

## 反例

先建一个还没有名称的目录，或先写一条没有产品的入口。把新闻模板里的侧栏标记拷进新产品。留下占位 `id` `sample`。浏览时再去下载产品脚本。改完登记只刷新浏览器。

## 验收怎么看

`python -B tools/check_products.py` 通过时，先打印 `products N enabled N`，接下来每行是一个启用产品的 `id 目录/entry`。写出的壳里出现该产品的 `name`。直接打开 `entry` 指向的文件时，没有底座的产品侧栏。
