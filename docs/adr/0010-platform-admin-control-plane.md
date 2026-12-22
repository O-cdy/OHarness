# 0010. 统一平台后台控制面边界

## 状态

已采纳（2026-12-21）。Phase 3B 落地轻量控制面与可写系统能力页。

## 背景

宪法把平台管理预留在 `admin/`。产品运营后台已经各自存在。如果再把采集、站点或产品任务并进底座，系统设置和产品设置会重新缠在一起。如果 `admin/` 继续只有说明、壳里没有入口，读者找不到平台边界。

## 决策

1. 平台管理入口在壳侧栏底部，不是侧栏里的一个产品。`admin/index.html` 是统一后台壳：平台概览、只读资产目录、系统能力，以及产品运营 iframe。系统能力页在控制面在线时可写 AI Provider 与通知渠道；离线时不崩、不堆报错。
2. 平台后台页面是 `http://127.0.0.1:8780/admin/index.html`。控制面 API 端口读 `platform.admin_port`，不占用产品端口，也不改产品 `entry`。服务只绑 `127.0.0.1`，代码放在 `services/control-plane/`，仓库根不建 `platform/` 包。平台后台页不把 `admin_port` 当成页面地址。
3. 信息架构两组：平台全局，产品运营。产品运营仍由各产品自己的后台承担。底座页只读展示已登记产品和共享资产，不改产品库。新闻登记 `admin_entry`，运行期用 `admin_port` 打开 `/?embed=admin`；电商用 `port` + `admin_entry` 打开 `/web/admin/?embed=admin`。嵌入时产品后台不挂第二条顶栏，也不自建侧栏。
4. 组件与图标目录以 `packages/shared-ui/` 为只读真源。后台原语以 `packages/admin-kit/` 为真源。`admin/index.html` 消费 static 零依赖产物，由写出步骤内联，保证 `file://` 打开不白屏。本机端口和控制面令牌只来自 gitignore 的 `runtime.js`。
5. 0005 的结论不改：正式壳侧栏不挂载起步样例。视觉验收可用临时测试壳，跑完即删。
6. 除健康检查外，控制面 API 都要 Bearer。CORS 允许 `Origin: null` 和本机页面来源，写操作仍必须带令牌。密钥只写不回显，不进审计，不进 `localStorage`。AI probe 与通知渠道 URL 只允许 `http://` 或 `https://`。
7. Provider 对外返回 `models[]`、`default_model`，并保留兼容字段 `model`。已保存 Provider 的探测和模型发现只读库内地址与密钥。探测只有 2xx 算成功。推理走 `POST /api/v1/ai/chat/completions`，服务端注入密钥并记账；上游 401/403/429/5xx 入账时脱敏。控制面离线时，统一后台系统能力页不可写，产品运营仍可用；新闻定时链路只读回落本地密钥。

## 后果

- 壳可以打开统一后台，主题和语言与侧栏同步，并转发给嵌入的产品后台。
- 产品运营后台继续留在各产品内。统一后台只挂 iframe，不重画产品任务页。
- 启动命令是 `python services/control-plane/run.py`。启动时自动把令牌合并进 `.oharness/runtime.js`。

## 理由

入口、边界和只读预览先钉住，再开独立端口和写操作。产品任务仍不进底座。
