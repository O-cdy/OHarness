# admin-kit

通用后台原语。零构建 ESM，真源在 `src/`。不含电商看板业务组件。

- `dom.js` / `http.js` / `query-state.js` / `page-frame.js` + `page-frame.css`
- `state-banner.js` / `pagination.js` / `side-drawer.js` / `toast.js` / `confirm-dialog.js`
- `format-time.js` / `status-badge.js` / `format-error.js` / `table.js`

`http.js` 合并按 key abort、JSON、timeout，以及可选 Bearer。密钥只走请求头，不进 URL。`apiFetch` 只在有 body 时补 `Content-Type: application/json`，不会自动 `JSON.stringify`。失败抛出的 Error 带 `status`。侧抽屉使用 `.oh-ak-drawer-overlay`、`.oh-ak-drawer-head`、`.oh-ak-drawer-body`、`.oh-ak-drawer-foot`，底栏固定可见。旧调用只传 `title`、`body`、`onClose` 仍然有效。`formatBeijingTime` 把时间显示为北京时间。`statusBadge` / `statusLabel` 默认中文，传入 `locale: "en"` 时输出 Success、Failed、Running、Cancelled、Deferred、Interrupted。分页和表头全选同样接受 `locale`。`formatUserError()` 按 status / 网络失败映射用户句子，不把 `<urlopen error`、Python 栈或内部 id 直接给用户。`bindTableSelection` 处理表头全选和行复选 `aria-label`。`syncBatchBar` 在 0 选时隐藏批量条并禁用批量按钮。`renderRowActions` 输出「编辑 + ⋯」，删除放进菜单。`confirmDialog({ title, message, confirmLabel, cancelLabel, danger })` 使用 `role="alertdialog"`，ESC 与遮罩关闭；`danger` 可选，旧调用只传 `message` 仍然有效。控件高度 32/36，基准字号 13/14。分页签名仍是 `renderPagination(root, opts)`，实现转发到 shared-ui 的 `pagination-bar`；页面须先具备该资产。分页在 `total=0` 时隐藏宿主。表格最小宽度 40rem，窄容器横向滚动，状态徽章和行内操作不拆字。

## 同步

```text
python -B tools/sync_admin_kit.py --mode service --dest products/shop-intel/web/vendor/oh-admin-kit
python -B tools/sync_admin_kit.py --mode static
```

`service` 复制 ESM 与 CSS。`static` 打出 `oh-admin-kit.iife.js` 与 `oh-admin-kit.css`，挂到 `window.OHAdminKit`，给 `file://` 统一后台内联。
