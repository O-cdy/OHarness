# Tier 2 演进清单

这些是已识别、本里程碑明确暂缓的共性项。接入 TK Dashboard 前后按需推进。这里不是「已定不做」；已定不做仍只写在 [out-of-scope.md](out-of-scope.md)。

本清单对应跨仓里程碑 tag：`v2026.12.22-harness-baseline`。

## 暂缓项

- 首屏主题启动脚本，避免闪白。
- 后台二级 tab 原语。
- 新闻看板色板 Token 化。
- 新闻后台迁移 `admin-kit/http.js`。
- 时间格式化统一。
- 后端 SQLite WAL。
- 统一 `/api/health`。
- `CHANGELOG` 解析统一。
- `runtime.json` 共享读取。

## 验收怎么看

本里程碑不要求上述项落地。推进其中一项时，先改对应产品或底座文档范围，再改实现。
