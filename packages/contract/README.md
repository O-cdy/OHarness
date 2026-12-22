# 产品登记

本目录是产品可以引用的定义。给人看的条款在 `docs/specs/product-mount.md`，这里不重写那些条款。

一条产品记录必须有六个字段：`id`、`name`、`icon`、`enabled`、`entry`、`version`。还可以有可选字段 `subtitle`、`admin_entry`、`order`、`names`。`names.zh` 和 `names.en` 缺省时回落到 `name`。定义见 `product.schema.json`。`additionalProperties` 仍为 false。`example.json` 只证明记录的形状，不参与挂载，底座也不靠它查找产品。可打开的起步样例不在本目录。

本机端口不进产品登记。活文件约定为 `.oharness/runtime.json`，形状见 `runtime.schema.json`，示例见 `runtime.example.json`。条款见 `docs/specs/runtime.md`。

活记录放在每个产品自己的项目根，文件名是 `product.json`。底座扫描 `products/` 的直接子目录，读到 `id` 后把该目录当作产品项目根。

`id` 一旦使用就保持不变，显示名改了也不改 `id`。侧栏只列出 `enabled` 为真的记录。没有记录的产品没有入口。两个目录不能登记同一个 `id`。

`icon` 是侧栏已经登记的名字，不是图形。`version` 是产品自己的发行标签，不透明字符串。底座不解析它，也不把它当成导出时间。可用名字和重复 `id` 的处理见挂载条款，这里不抄。

`entry` 是产品项目根内的相对路径，从该产品自己的项目根算起。新闻产品写成 `var/board.html`。它不是浏览时要去请求的脚本地址，也不是回到上一层目录、同级旧目录或盘符的路径。

本目录的文件只使用 platform 与 product id 这些角色名。不要把底座项目的专名写进来。改底座名称时，不改这些字段。
