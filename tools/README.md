# tools

`check_products.py` 检查 `products/` 下每个直接子目录的 `product.json`，也检查契约示例、`entry` 路径，以及固定路径 `examples/sample-product/` 的登记、入口文件、static 共享资产哈希和 `.oh-*` 覆写。起步样例不合格时指出 `examples/sample-product`，不进入产品计数。写出壳仍只扫描 `products/`。正式壳登记不得出现样例。已挂载产品的 vendor 漂移、共享类覆写、新闻顶栏未接入和连接页把本机端口写进跟踪文件，都会硬失败。跟踪的 HTML/JS/CSS 写入控制面示例端口或 token 路径也会失败。不合格时整体失败，并指出目录和原因。

`runtime_services.py` 默认 `--status`，只读 `.oharness/runtime.json` 并报告本机端口、进程启动时间和健康检查。`--restart` 先打印命令，必须再加 `--yes` 才真正重启。它不会拉起旧端口 `8767`。
`sync_shared_ui.py --mode service` 复制 ESM。`--mode static` 打出零依赖 IIFE 与合并 CSS。`sync_admin_kit.py` 同步后台原语：电商用 `--mode service`，统一后台用 `--mode static` 后由写出壳内联。`check_visual.py` 默认 `--verify-only`：用无头浏览器打开 `http://127.0.0.1:8780` 真入口，Playwright 上下文禁用缓存，覆盖 1440/1280/1024/390、亮暗和中英，截图写到 `var/phase3b-visual/`。验收过程不调用 `sync_shared_ui`、不写壳、不改 sample-product。同步与写壳走 `python -B tools/check_visual.py --prepare`。旧 `file://` 套件仅 `--legacy`。`check_products.py --verify-only` 仍做登记和 vendor 哈希检查，并提示用 `git status` 核对验收前后无新增改动。`runtime_config.py` 只读校验 `.oharness/runtime.json`，并可写出 `.oharness/runtime.js`。写出时合并已有 `platform.token`。`port` 与 `admin_port` 都可选，但每条产品记录至少要有其中一个。

登记读不出来时同样整体失败，不抛出堆栈。这包括文件开头有 UTF-8 BOM、JSON 语法错误、空文件，以及不是 UTF-8。能解析之后，未知图标、重复 `id`、去掉首尾空白后为空的 `name`，也在同一次失败里指出目录。重复 `id` 即使该目录自身还有别的问题，也会同时报出重复。

写出侧栏壳的命令在 `src/write_shell.py`。它调用这里的扫描，不在打开页面时重新扫描。步骤见 [docs/playbooks/open-shell.md](../docs/playbooks/open-shell.md)。

依赖是 Python 3 和 `requirements.txt` 里的 `jsonschema`。`check_products.py` 用到这份依赖。

`python -B tools/check_skills.py` 只检查立项 skill 的 frontmatter 和仓库内路径。它不加载产品，也不代替上面的登记检查。这个脚本只用 Python 标准库。

`python -B -m pytest services/control-plane/tests` 从底座根目录直跑，不依赖 `PYTHONPATH`。
