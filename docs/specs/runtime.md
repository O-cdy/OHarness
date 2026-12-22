# 本机运行端口

本机服务端口不写进产品登记。活文件是 `.oharness/runtime.json`，该目录不进版本库。形状见 [packages/contract/runtime.schema.json](../../packages/contract/runtime.schema.json)，示例见 [runtime.example.json](../../packages/contract/runtime.example.json)。

示例：

```json
{
  "products": {
    "shop-intel": {
      "port": 8768
    },
    "news": {
      "admin_port": 8766
    }
  },
  "platform": {
    "admin_port": 8790
  }
}
```

`products.<id>` 里 `port` 和 `admin_port` 都可选，但每条记录至少要有其中一个。`port` 给产品看板或同源服务。新闻看板仍走静态 `var/board.html`，后台才用 `admin_port`。顶层 `platform.admin_port` 给本机控制面。`runtime.json` 只存端口，不存 token。

底座提供只读校验：[tools/runtime_config.py](../../tools/runtime_config.py)。文件不存在时返回空，不报错。字段不合格时校验失败。写出壳时把同一份映射写成 gitignore 的 `.oharness/runtime.js`（`window.__OH_RUNTIME__`），并在壳打开带 `port` 的产品看板时追加 `?port=`。没有 `port` 的产品不加这个参数。

控制面在默认数据目录，或显式 `--sync-runtime-js` 时，才调用 `write_runtime_js()`，把 `platform.token` 合并进 `runtime.js`。自定义 `--data-dir` 或 `--no-runtime-sync` 时默认不改写仓库根这份文件。`platform.token` 只存在于这份 gitignored 文件和 `.oharness/platform/session.token`（或 `--data-dir` 指定目录），不进跟踪文件，不进 URL。写出壳时如果令牌文件或已有 `runtime.js` 里还有 token，要合并回去，不能把令牌冲掉。

统一后台页 `src/admin.html` 与生成后的 `admin/index.html` 只引入可选脚本 `../.oharness/runtime.js`。文件缺失或加载失败时静默忽略，运营入口显示未配置。这两个跟踪文件不得写入本机端口。后台地址在运行时用 runtime 拼出：有 `admin_port` 打开该端口根路径并带 `?embed=admin`；否则有 `port` 且登记了 `admin_entry` 时，打开 `port` 加该入口所在目录，并带 `embed=admin`。系统能力页读 `window.__OH_RUNTIME__.platform`；没有端口或健康检查失败时走离线态。

连接页端口优先级是 `?port=` > runtime > 模板兜底。`file://` 不把本机端口写进跟踪文件。不重启服务。

通过：示例记录能通过 schema。多写字段失败。只有 `admin_port` 的记录能通过。

不通过：把端口写进 `product.json`、`src/admin.html`、`admin/index.html`；把 `.oharness/runtime.json` 提交进底座仓。
