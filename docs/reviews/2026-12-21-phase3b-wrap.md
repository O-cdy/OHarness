# Phase 3B 收尾复盘

日期：2026-12-21T07:50:00Z

本轮补齐 Notify 脱敏与退避、`--data-dir` 隔离、usage 审计、admin-kit 狗粮化、共用加载原语，以及电商壳故障隔离。未 commit / push。未写正式库。未杀、未重启 8765 / 8766 / 8767 / 8768 / 8780。

仓库没有 `tools/build_shell.py`，写出壳入口是 `src/write_shell.py`。也没有 `tools/check_i18n.py`，本轮没有假装跑过。

## 事实

- 底座 HEAD 仍是 `26f1a746b6935931c3b24e4f485275c8d19c5f5f`。
- 新闻 HEAD 仍是 `c5a193a9906a688121af0cb2c87f6f93a6cfc6ad`。
- 电商 HEAD 仍是 `33b4f4ea4de6a8fb03bc10281818cfba512fd897`。
- 正式库 SHA256 仍是 `128C21235A6EC41999616A3739B89B84921F6AFCB68FF187F50E55FAECCEF6BD`，大小 `67833856`。
- 8765 PID 仍是 `36732`，8766 PID 仍是 `37416`，8767 PID 仍是 `22424`，8768 PID 仍是 `35744`，8780 PID 仍是 `50480`。
- 验收结束后 `8790` 没有 LISTENING。`.oharness/runtime.js` 仍是端口映射，不含 token。
- Notify 渠道 GET/POST 只返回 `url_masked`、`has_url`、`has_secret`。明文 URL 与密钥写在 `secrets.json`。旧的纯字符串密钥按 `{"secret": old}` 读取。
- 发送失败退避为 `min(0.4, 0.05 * 2^(attempt-1))`。控制面 pytest 注入 `sleep_fn` 后得到 `[0.05, 0.1]`，没有第三次 sleep。
- 自定义 `--data-dir` 启动控制面后，真实 `.oharness/runtime.js` 内容与 mtime 不变。
- `GET /api/v1/ai/usage` 返回 `items`、`summary`、`by_product`。缺省 `product_id` 为 `unknown`。
- `src/admin.html` 经 `OHAdminKit.apiFetch` 访问控制面。离线只保留 `#cap-offline`。401 时页面提示令牌不匹配，不进入离线态。
- 全仓业务与产物中的抽屉类名已改为 `.oh-ak-drawer`。`.sites-drawer-body` 仍是电商业务内部类。
- 电商看板二次刷新前后 KPI `top` 都是 `60`。快于 150ms 的刷新没有露出进度条。慢刷新出现 `.oh-progress-bar`，进度条 opacity 为 `1`，KPI 卡 opacity 为 `0.65`。
- 拦截 `/web/admin/admin.js` 后主看板仍能出 SKU 行。拦截 `/web/shell/app.js` 后出现错误条，强制刷新 URL 带 `_r=`。
- 连接页正常跳转期间面板 opacity 为 `0`。禁用脚本后约 420ms 面板可见。
- 现网 8768 进程没有重载 Python。`Cache-Control: no-cache` 只由 TestClient 断言 `/` 与 `/web/shell/app.js`。静态 HTML/JS/CSS 改动已被现网 `StaticFiles` 读到。

## 推断

- 8768 现网响应目前仍可能带旧缓存头。要让中间件生效，需要以后单独安排重启，本轮按红线没有做。
- `products/shop-intel/entry.template.html` 仍保留 `#panel[hidden]`。如果以后用模板覆盖 `index.html`，连接页延迟显露会丢。本轮按点名范围只改了入口页。

## 未知 / 待核

- Windows 上 `secrets.json` 的 `chmod 0o600` 只是尽力调用，没有核对 NTFS ACL 是否达到同等权限。
- 8780 打开壳时浏览器会请求 `/favicon.ico` 并得到 404。这不是本轮页面脚本错误，但也还没有单独补图标。
- 没有 `check_i18n.py`，词条仍以现有 shared-ui 与产品页面为准。

## 验收命令

- `python -B src/write_shell.py` 退出码 0
- `python -B -m pytest services/control-plane/tests`：9 passed
- 新闻仓 `.\.venv\Scripts\python.exe -B -m pytest tests`：286 passed
- 电商仓 `python -B -m pytest tests`：89 passed，含 `tests/test_cache_headers.py`
- `python -B tools/check_visual.py` 退出码 0，输出 `visual ok`
- `python -B tools/check_products.py` 退出码 0，输出 `products 2 enabled 2`
- `python -B tools/check_skills.py` 退出码 0
- `python -B examples/sample-product/check.py` 退出码 0
- `python -B products/shop-intel/check.py` 退出码 0
- `python -B products/shop-intel/scripts/sync_oh_vendor.py --check` 输出 `VENDOR_OK`
- Playwright 打开现网 `http://127.0.0.1:8780/var/shell.html#/p/shop-intel`、`#/p/news`、`#/admin`，页面能渲染。专项断言见上文事实。
