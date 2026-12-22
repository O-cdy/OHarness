# control-plane

本机平台控制面。只绑 `127.0.0.1`，只用 Python 标准库。

启动：

```text
python services/control-plane/run.py
```

端口读 `.oharness/runtime.json` 的 `platform.admin_port`。可用 `--data-dir` 把密钥、令牌和审计写到临时目录。默认数据目录，或显式 `--sync-runtime-js` 时，才把 `session.token` 合并进 gitignore 的 `.oharness/runtime.js`。自定义 `--data-dir` 或 `--no-runtime-sync` 默认不改写仓库根这份 `runtime.js`。

除 `GET /api/v1/health` 外，其余 `/api/v1/*` 都要 `Authorization: Bearer <token>`。AI probe 与 Notify 渠道 URL 只允许 `http://` 或 `https://`。Notify 渠道 GET 只返回脱敏 URL，不回明文。`GET /api/v1/ai/usage` 额外返回 `summary` 与 `by_product`。

测试：

```text
python -B -m pytest services/control-plane/tests
```
