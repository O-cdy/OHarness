# 0008. 静态入口探活并同 iframe 跳转到本机服务

## 状态

已采纳（2026-12-18）。

## 背景

`service` 产品需要从底座侧栏直接进入本机 live 页面，但 `product.json` 的 `entry` 仍必须是产品根内可离线打开的静态相对路径（见 ADR 0006 / 0007，`write_shell.py` / `product.schema.json` 禁止 `http://`）。产品页内再套一层指向服务的 iframe 已被 shop-intel ADR 0002 否决。

## 决策

1. 保留 `product.json` 的 `entry` 为静态页（例如 `index.html`）。
2. 该静态页作为**轻量连接页**：用 `fetch("http://127.0.0.1:<port>/api/health", { mode: "no-cors", cache: "no-store", signal: AbortSignal.timeout(1500) })` 探活。端口优先级是 `?port=` > `.oharness/runtime.json` > 连接页模板兜底。shop-intel 的正式运行端口读 `products.shop-intel.port`，当前示例与本机 runtime 为 `8768`。`8767` 不是正式库端口，验收禁止误连。
3. 探活成功：在**同一 iframe** 内 `location.replace` 到本机服务根（保留原查询串），零双层 iframe。
4. 探活失败：展示降级说明、真实启动命令、重试、新标签打开与短周期自动重试；不呈现浏览器默认错误页。
5. 跨端口偏好同步继续用 `{ source: "platform-preference", key, value }`，发送目标 `"*"`，接收方校验 `event.source`（壳校验 `frame.contentWindow`，产品校验 `window.parent`）。连接页跳转后依赖壳侧 iframe `load` 再推一次偏好。
6. 本 ADR **不**托管服务进程、不把 live URL 写进 `product.json`、不放宽 `write_shell` 的网络 URL 禁令。全量进程托管留给后续 ADR。

## 后果

- 侧栏点进 service 产品可直达看板；服务停机时仍有可读降级页。
- 新闻等 static 产品不受影响。
- 产品须保证连接页模板与生成脚本同步，避免被展示名同步脚本覆盖回旧说明页。
