# 打开底座壳

## 适用场景

在本机看产品侧栏和当前产品。新增、停用或修改 `product.json` 之后，也用这篇重新写出壳。

## 做法

在底座根目录执行。需要 Python 3，以及 `jsonschema`。依赖写在 [tools/requirements.txt](../../tools/requirements.txt)，不使用某个产品自己的虚拟环境。

```text
python -m pip install -r tools/requirements.txt
python tools/check_products.py
python src/write_shell.py
```

`write_shell.py` 扫描 `products/` 的直接子目录，把启用的登记、tokens 和 static 共享脚本内联进壳，写出 `var/shell.html`，并写出 `admin/index.html`。打开壳不会再扫描。检查还会核对 `examples/sample-product/`；这份样例不计入 `products N`，正式写出壳也不扫描它。临时测试壳使用 `--root` 与 `--out`，不得写到正式 `var/shell.html`。

然后任选一种打开方式：

- 直接打开 `var/shell.html`。
- 从底座根起一个本地静态服务，打开 `/var/shell.html`。

单独打开产品 `entry` 时没有产品侧栏。新闻产品是 `products/global-news-central/var/board.html`。

`service` 产品（如 shop-intel）的 `entry` 仍是静态连接页：端口读 `.oharness/runtime.json` 的 `products.shop-intel.port`（当前示例 `8768`），侧栏点入会在同一 iframe 跳到该本机服务；停机则见降级说明。改完产品图标或登记后必须重跑 `write_shell.py`，否则 `var/shell.html` 可能仍是旧图标。本机进程状态与受控重启见 [ops-windows-autostart.md](../ops-windows-autostart.md)。

`var/` 被忽略。克隆底座之后要重新执行 `python src/write_shell.py`。

## 登记变化

任一直接子目录缺少 `product.json`，或记录不合格，写出整体失败，并指出是哪个目录、缺了什么或哪里不合格。不静默跳过。

只有 `enabled` 为真的产品出现在侧栏。把某条改成假之后，要重新写出壳，入口才会消失。

## 反例

改完 `product.json` 只刷新浏览器。用产品自己的阅读页服务去打开底座的 `/var/shell.html`。某个目录登记坏了仍写出一个少了该产品的壳。
