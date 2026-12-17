# tools

`check_products.py` 检查 `products/` 下每个直接子目录的 `product.json`，也检查契约示例、`entry` 路径，以及固定路径 `examples/sample-product/` 的登记和入口文件。起步样例不合格时指出 `examples/sample-product`，不进入产品计数。写出壳仍只扫描 `products/`。不合格时整体失败，并指出目录和原因。

登记读不出来时同样整体失败，不抛出堆栈。这包括文件开头有 UTF-8 BOM、JSON 语法错误、空文件，以及不是 UTF-8。能解析之后，未知图标、重复 `id`、去掉首尾空白后为空的 `name`，也在同一次失败里指出目录。重复 `id` 的目录即使自身还有别的问题，也会同时报出重复。

写出侧栏壳的命令在 `src/write_shell.py`。它调用这里的扫描，不在打开页面时重新扫描。步骤见 [docs/playbooks/open-shell.md](../docs/playbooks/open-shell.md)。

依赖是 Python 3 和 `requirements.txt` 里的 `jsonschema`。`check_products.py` 用到这份依赖。

`python -B tools/check_skills.py` 只检查立项 skill 的 frontmatter 和仓库内路径。它不加载产品，也不代替上面的登记检查。这个脚本只用 Python 标准库。
