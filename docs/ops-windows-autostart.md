# Windows 本机服务与开机自启

本机端口以 `.oharness/runtime.json` 为准，不写进 `product.json`。示例形状见 [packages/contract/runtime.example.json](../packages/contract/runtime.example.json)。当前本机示例：

- 壳静态服务：`127.0.0.1:8780`，入口 `http://127.0.0.1:8780/var/shell.html`
- 新闻阅读页静态服务：`127.0.0.1:8765`，文件是 `products/global-news-central/var/board.html`
- 新闻后台：`products.news.admin_port`，当前 `8766`
- 电商看板与后台：`products.shop-intel.port`，当前 `8768`
- 平台后台页面：`http://127.0.0.1:8780/admin/index.html`
- 控制面 API：`platform.admin_port`，当前 `8790`。这不是后台页面。

`8767` 不是正式电商库端口。`tools/runtime_services.py` 只报告它，不会拉起它。杀这个进程前必须再核对该进程的命令行、工作目录和环境变量，确认没有挂正式库。

## 状态与重启

在底座根目录：

```text
python -B tools/runtime_services.py --status
python -B tools/runtime_services.py --restart shop-intel
python -B tools/runtime_services.py --restart shop-intel --yes
```

默认 `--status` 只读。`--restart` 先打印将执行的命令，必须再加 `--yes` 才真正重启。禁止静默杀进程。

Python 后台改代码后必须重启对应进程才会生效。新闻阅读页和壳是静态文件，读盘即可看到新 HTML；若浏览器仍显示旧页，再确认后重启对应静态服务。

## 开机自启

底座本身不安装开机自启。若要让电商服务随当前用户登录启动，只使用该产品自己的安装脚本，并且必须把启动命令里的端口改成 `runtime.json` 里的正式端口。检测接口如果仍查找旧文件名，以产品仓文档为准；那份检测不等于正式库已经在听。

删除当前用户 Startup 目录里的对应 `.cmd` / `.lnk` 即可取消自启。

## 验收

视觉验收默认：

```text
python -B tools/check_visual.py --verify-only
```

验收过程不得写仓库、同步 vendor 或重写壳。正式 sqlite 未备份不得写入。
