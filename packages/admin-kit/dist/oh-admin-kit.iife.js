(function (global) {
"use strict";
/* dom.js */
/** Safe DOM helpers — never use innerHTML for business text. */

function el(tag, attrs = {}, children = []) {
  const node = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs || {})) {
    if (v == null || v === false) continue;
    if (k === "className") node.className = v;
    else if (k === "text") node.textContent = String(v);
    else if (k === "dataset" && typeof v === "object") {
      for (const [dk, dv] of Object.entries(v)) node.dataset[dk] = String(dv);
    } else if (k.startsWith("on") && typeof v === "function") {
      node.addEventListener(k.slice(2).toLowerCase(), v);
    } else if (k === "checked" || k === "disabled" || k === "hidden" || k === "selected") {
      node[k] = Boolean(v);
    } else {
      node.setAttribute(k, String(v));
    }
  }
  const list = Array.isArray(children) ? children : [children];
  for (const c of list) {
    if (c == null || c === false) continue;
    if (typeof c === "string" || typeof c === "number") node.appendChild(document.createTextNode(String(c)));
    else node.appendChild(c);
  }
  return node;
}

function text(value) {
  return document.createTextNode(value == null ? "" : String(value));
}

function clear(node) {
  while (node.firstChild) node.removeChild(node.firstChild);
}

function attr(node, name, value) {
  if (value == null || value === false) node.removeAttribute(name);
  else node.setAttribute(name, String(value));
}

/* http.js */
/** AbortController channels, timeout fetch, optional Bearer. */

const controllers = new Map();

function errorMessage(data, statusText, status) {
  const detail = data && data.detail;
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail)) return detail.map((d) => d.msg || JSON.stringify(d)).join("; ");
  return statusText || `HTTP ${status}`;
}

function withAuth(opts = {}) {
  const headers = { ...(opts.headers || {}) };
  if (opts.body && !headers["Content-Type"] && !(opts.body instanceof FormData)) {
    headers["Content-Type"] = "application/json";
  }
  if (opts.token) headers.Authorization = "Bearer " + opts.token;
  return headers;
}

async function apiFetch(key, path, opts = {}) {
  const prev = controllers.get(key);
  if (prev) prev.abort();
  const ac = new AbortController();
  controllers.set(key, ac);
  const headers = withAuth(opts);
  try {
    const r = await fetch(path, { ...opts, headers, signal: ac.signal });
    const data = await r.json().catch(() => ({}));
    if (!r.ok) {
      const err = new Error(errorMessage(data, r.statusText, r.status));
      err.status = r.status;
      throw err;
    }
    return data;
  } finally {
    if (controllers.get(key) === ac) controllers.delete(key);
  }
}

function abortAll() {
  for (const ac of controllers.values()) ac.abort();
  controllers.clear();
}

async function fetchJsonTimeout(path, ms = 8000, opts = {}) {
  const ac = new AbortController();
  const timer = setTimeout(() => ac.abort(), ms);
  const headers = withAuth(opts);
  try {
    const r = await fetch(path, { ...opts, headers, signal: ac.signal });
    const data = await r.json().catch(() => ({}));
    if (!r.ok) {
      const err = new Error(errorMessage(data, r.statusText, r.status));
      err.status = r.status;
      throw err;
    }
    return data;
  } catch (e) {
    if (e && e.name === "AbortError") {
      const err = new Error("timeout");
      err.name = "TimeoutError";
      throw err;
    }
    throw e;
  } finally {
    clearTimeout(timer);
  }
}

/* query-state.js */
/** Generic query-string helpers. No board-specific sort mapping. */

function readQuery(search = location.search) {
  const raw = String(search || "");
  return new URLSearchParams(raw.startsWith("?") ? raw.slice(1) : raw);
}

function pick(search, keys) {
  const sp = readQuery(search);
  const out = {};
  for (const k of keys || []) {
    const v = sp.get(k);
    out[k] = v == null ? "" : v;
  }
  return out;
}

function writeQuery(whitelist, values = {}, { replace = true, keep = [] } = {}) {
  const sp = new URLSearchParams(location.search);
  const allow = new Set(whitelist || []);
  for (const k of allow) {
    if (keep.includes(k)) continue;
    sp.delete(k);
  }
  for (const k of allow) {
    if (keep.includes(k)) continue;
    const v = values[k];
    if (v == null || v === "" || v === false) continue;
    sp.set(k, String(v));
  }
  const qs = sp.toString();
  const url = qs ? `${location.pathname}?${qs}` : location.pathname;
  if (replace) history.replaceState(null, "", url);
  else history.pushState(null, "", url);
  return url;
}

/* page-frame.js */

/**
 * Business-agnostic page frame.
 * Default is no scrolling. contentScroll=inner declares one inner scroller via scrollRoot;
 * it does not make .oh-page-content scroll.
 */
function bindScrollRoot(node) {
  if (!node) return node;
  node.classList.add("oh-page-scroll");
  return node;
}

function createPageFrame({ toolbar = [], contentScroll = "none", scrollRoot = null } = {}) {
  const mode = contentScroll === "inner" ? "inner" : "none";
  const frame = el("div", { className: "oh-page-frame" });
  frame.dataset.contentScroll = mode;
  const bar = el("div", { className: "oh-page-toolbar" });
  const content = el("div", { className: "oh-page-content" });
  for (const node of [].concat(toolbar).filter(Boolean)) bar.appendChild(node);
  frame.append(bar, content);

  function setScrollRoot(node) {
    if (mode !== "inner") return node;
    return bindScrollRoot(node);
  }

  if (scrollRoot) setScrollRoot(scrollRoot);
  return { frame, toolbar: bar, content, setScrollRoot };
}

/* state-banner.js */

function renderStateBanner(root, { status, message, onRetry, retryLabel } = {}) {
  clear(root);
  if (!status || status === "ready") {
    root.hidden = true;
    return;
  }
  root.hidden = false;
  const cls = status === "error" ? "state-banner error" : status === "empty" ? "state-banner empty" : "state-banner loading";
  const row = el("div", { className: cls }, [
    el("span", { text: message || (status === "loading" ? "加载中…" : status === "empty" ? "暂无数据" : "加载失败") }),
  ]);
  if (status === "error" && onRetry) {
    row.appendChild(el("button", { type: "button", className: "btn wide", onClick: onRetry, text: retryLabel || "重试" }));
  }
  root.appendChild(row);
}

/* pagination.js */

const PAGER_COPY = {
  zh: {
    perPage: "每页 ",
    pageSize: "每页条数",
    prev: "上一页",
    next: "下一页",
    info: (page, pages, total) => `${page}/${pages} · 共 ${total}`,
  },
  en: {
    perPage: "Per page ",
    pageSize: "Rows per page",
    prev: "Previous",
    next: "Next",
    info: (page, pages, total) => `${page}/${pages} · ${total} total`,
  },
};

function renderPagination(root, { total = 0, limit = 50, offset = 0, sizes, onChange, locale = "zh" } = {}) {
  clear(root);
  if (!total) {
    root.hidden = true;
    return;
  }
  root.hidden = false;
  const copy = locale === "en" ? PAGER_COPY.en : PAGER_COPY.zh;
  const page = Math.floor(offset / limit) + 1;
  const pages = Math.max(1, Math.ceil(total / limit));
  const wrap = el("div", { className: "pager board-pager-inner" });
  const choices = Array.isArray(sizes) && sizes.length ? sizes : [50, 100, 200];

  const left = el("div", { className: "pager-left" });
  const size = el(
    "select",
    {
      "aria-label": copy.pageSize,
      onChange: (e) => onChange({ limit: Number(e.target.value), offset: 0 }),
    },
    choices.map((n) => el("option", { value: String(n), selected: limit === n, text: String(n) }))
  );
  left.append(el("label", {}, [el("span", { text: copy.perPage }), size]));

  const right = el("div", { className: "pager-right" }, [
    el("button", {
      type: "button",
      className: "oh-btn oh-ak-btn",
      disabled: offset <= 0,
      text: copy.prev,
      onClick: () => onChange({ offset: Math.max(0, offset - limit) }),
    }),
    el("span", { id: "page-info", text: copy.info(page, pages, total) }),
    el("button", {
      type: "button",
      className: "oh-btn oh-ak-btn",
      disabled: offset + limit >= total,
      text: copy.next,
      onClick: () => onChange({ offset: offset + limit }),
    }),
  ]);

  wrap.append(left, right);
  root.appendChild(wrap);
}

/* format-time.js */
/** Format timestamps as Beijing time (UTC+8). */

const BEIJING = "Asia/Shanghai";

function formatBeijingTime(value, { withSeconds = false } = {}) {
  if (value == null || value === "") return "";
  const date = value instanceof Date ? value : new Date(value);
  if (Number.isNaN(date.getTime())) return String(value);
  const parts = new Intl.DateTimeFormat("zh-CN", {
    timeZone: BEIJING,
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
    second: withSeconds ? "2-digit" : undefined,
    hour12: false,
  }).formatToParts(date);
  const pick = (type) => (parts.find((part) => part.type === type) || {}).value || "";
  const clock = withSeconds
    ? `${pick("hour")}:${pick("minute")}:${pick("second")}`
    : `${pick("hour")}:${pick("minute")}`;
  return `${pick("year")}-${pick("month")}-${pick("day")} ${clock}`;
}

/* status-badge.js */

const LABELS = {
  zh: {
    ok: "成功",
    success: "成功",
    succeeded: "成功",
    done: "成功",
    failed: "失败",
    fail: "失败",
    error: "失败",
    running: "进行中",
    pending: "进行中",
    queued: "进行中",
    cancelled: "已取消",
    canceled: "已取消",
    deferred: "延后",
    delayed: "延后",
    skipped: "延后",
    partial: "部分成功",
    interrupted: "已中断",
  },
  en: {
    ok: "Success",
    success: "Success",
    succeeded: "Success",
    done: "Success",
    failed: "Failed",
    fail: "Failed",
    error: "Failed",
    running: "Running",
    pending: "Running",
    queued: "Running",
    cancelled: "Cancelled",
    canceled: "Cancelled",
    deferred: "Deferred",
    delayed: "Deferred",
    skipped: "Deferred",
    partial: "Partial",
    interrupted: "Interrupted",
  },
};

const TONE = {
  ok: "ok",
  success: "ok",
  succeeded: "ok",
  done: "ok",
  failed: "bad",
  fail: "bad",
  error: "bad",
  running: "run",
  pending: "run",
  queued: "run",
  cancelled: "muted",
  canceled: "muted",
  deferred: "warn",
  delayed: "warn",
  skipped: "warn",
  partial: "warn",
  interrupted: "muted",
};

function statusPack(locale) {
  return locale === "en" ? LABELS.en : LABELS.zh;
}

function statusLabel(status, locale = "zh") {
  const key = String(status || "").trim();
  if (!key) return "";
  const labels = statusPack(locale);
  return labels[key] || labels[key.toLowerCase()] || key;
}

function statusBadge(status, { label, locale = "zh" } = {}) {
  const key = String(status || "").trim().toLowerCase();
  const text = label || statusLabel(status, locale);
  const tone = TONE[key] || "muted";
  return el("span", {
    className: "oh-ak-badge is-" + tone,
    text,
    dataset: { status: String(status || "") },
  });
}

/* format-error.js */
const STATUS_TEXT = {
  zh: {
    400: "提交内容不完整或格式不对。",
    401: "没有权限，请重新确认本机凭证。",
    403: "当前操作被拒绝。",
    404: "没有找到对应记录。",
    409: "当前状态不允许这次修改。",
    500: "服务暂时失败，请稍后重试。",
    network: "连不上本机服务。",
    generic: "操作失败，请稍后重试。",
  },
  en: {
    400: "The submitted content is incomplete or invalid.",
    401: "Not authorized. Check the local credential.",
    403: "This action was refused.",
    404: "The record was not found.",
    409: "The current state does not allow this change.",
    500: "The service failed. Try again later.",
    network: "Cannot reach the local service.",
    generic: "The action failed. Try again later.",
  },
};

function errorPack(locale) {
  return locale === "en" ? STATUS_TEXT.en : STATUS_TEXT.zh;
}

function looksInternal(text) {
  return /urlopen error|Traceback|sqlite3\.|channel_id|File \"|WinError|ECONNREFUSED/i.test(text);
}

function formatUserError(error, { locale = "zh" } = {}) {
  const copy = errorPack(locale);
  const status = Number(error && error.status);
  const raw = String((error && (error.message || error.detail)) || error || "").trim();
  if (status && copy[status]) return copy[status];
  if (/Failed to fetch|NetworkError|Load failed|not listening/i.test(raw)) return copy.network;
  if (!raw || looksInternal(raw)) return copy.generic;
  return raw;
}

/* table.js */

const TABLE_COPY = {
  zh: { selectAll: "全选", selectRow: (n) => "选择第 " + n + " 行", selected: (n) => "已选 " + n + " 项" },
  en: { selectAll: "Select all", selectRow: (n) => "Select row " + n, selected: (n) => n + " selected" },
};

function tablePack(locale) {
  return locale === "en" ? TABLE_COPY.en : TABLE_COPY.zh;
}

function bindTableSelection(table, { onChange, locale = "zh" } = {}) {
  if (!table) return { selected: () => [], sync: () => {} };
  const copy = tablePack(locale);
  const head = table.querySelector("thead input[type=checkbox]");
  const rows = () => [...table.querySelectorAll("tbody input[type=checkbox]")];
  const selected = () => rows().filter((node) => node.checked).map((node) => node.value || node.dataset.id || "");
  const sync = () => {
    const boxes = rows();
    const count = boxes.filter((node) => node.checked).length;
    if (head) {
      head.checked = boxes.length > 0 && count === boxes.length;
      head.indeterminate = count > 0 && count < boxes.length;
      if (!head.getAttribute("aria-label")) head.setAttribute("aria-label", copy.selectAll);
    }
    boxes.forEach((node, index) => {
      if (!node.getAttribute("aria-label")) node.setAttribute("aria-label", copy.selectRow(index + 1));
    });
    if (typeof onChange === "function") onChange(selected());
  };
  if (head) {
    head.addEventListener("change", () => {
      rows().forEach((node) => {
        node.checked = head.checked;
      });
      sync();
    });
  }
  table.addEventListener("change", (event) => {
    if (event.target && event.target.matches("tbody input[type=checkbox]")) sync();
  });
  sync();
  return { selected, sync };
}

function syncBatchBar(bar, buttons, count, locale = "zh") {
  const copy = tablePack(locale);
  const n = Number(count) || 0;
  if (bar) {
    bar.hidden = n <= 0;
    bar.textContent = n > 0 ? copy.selected(n) : "";
  }
  [].concat(buttons || []).forEach((button) => {
    if (button) button.disabled = n <= 0;
  });
}

function renderRowActions({ editLabel = "编辑", moreLabel = "更多", deleteLabel = "删除", onEdit, onDelete, items = [] } = {}) {
  const wrap = el("div", { className: "oh-ak-row-actions" });
  if (typeof onEdit === "function") {
    wrap.appendChild(el("button", { type: "button", className: "oh-btn oh-ak-btn", text: editLabel, onClick: onEdit }));
  }
  const menu = el("div", { className: "oh-ak-menu" });
  const panel = el("div", { className: "oh-ak-menu-panel", hidden: true });
  items.forEach((item) => {
    panel.appendChild(el("button", {
      type: "button",
      className: "oh-btn oh-ak-btn",
      text: item.label,
      onClick: item.onClick,
    }));
  });
  if (typeof onDelete === "function") {
    panel.appendChild(el("button", {
      type: "button",
      className: "oh-btn oh-ak-btn danger",
      text: deleteLabel,
      onClick: onDelete,
    }));
  }
  const more = el("button", {
    type: "button",
    className: "oh-btn oh-ak-btn",
    text: moreLabel,
    "aria-haspopup": "menu",
    onClick: (event) => {
      event.stopPropagation();
      panel.hidden = !panel.hidden;
    },
  });
  menu.append(more, panel);
  wrap.appendChild(menu);
  return wrap;
}

/* toast.js */
function showToast(message, { bad = false, ms = 1800 } = {}) {
  let toast = document.getElementById("oh-admin-toast");
  if (!toast) {
    toast = document.createElement("div");
    toast.id = "oh-admin-toast";
    toast.className = "oh-admin-toast";
    document.body.appendChild(toast);
  }
  toast.hidden = !message;
  toast.classList.toggle("is-bad", Boolean(bad));
  toast.textContent = message || "";
  clearTimeout(toast._timer);
  if (message) {
    toast._timer = setTimeout(() => {
      toast.hidden = true;
    }, ms);
  }
}

/* confirm-dialog.js */

function confirmDialog({
  title = "",
  message = "",
  confirmLabel = "确定",
  cancelLabel = "取消",
  danger = false,
} = {}) {
  return new Promise((resolve) => {
    const overlay = el("div", { className: "oh-confirm-overlay" });
    const panel = el("div", {
      className: "oh-confirm-panel",
      role: "alertdialog",
      "aria-modal": "true",
      "aria-label": title || message || "确认",
    });
    if (danger) panel.classList.add("is-danger");
    const finish = (ok) => {
      document.removeEventListener("keydown", onKey);
      overlay.remove();
      resolve(ok);
    };
    const onKey = (event) => {
      if (event.key === "Escape") {
        event.preventDefault();
        finish(false);
      }
    };
    panel.append(
      ...[
        title ? el("strong", { text: title }) : null,
        el("p", { text: message }),
        el("div", { className: "actions" }, [
          el("button", { type: "button", className: "oh-btn", text: cancelLabel, onClick: () => finish(false) }),
          el("button", {
            type: "button",
            className: danger ? "oh-btn danger" : "oh-btn primary",
            text: confirmLabel,
            onClick: () => finish(true),
          }),
        ]),
      ].filter(Boolean)
    );
    overlay.appendChild(panel);
    overlay.addEventListener("click", (event) => {
      if (event.target === overlay) finish(false);
    });
    document.addEventListener("keydown", onKey);
    document.body.appendChild(overlay);
    const first = panel.querySelector("button");
    if (first) first.focus();
  });
}

/* side-drawer.js */

let active = null;

function focusables(panel) {
  return [...panel.querySelectorAll('button, [href], input, select, textarea, [tabindex]:not([tabindex="-1"])')].filter(
    (node) => !node.disabled && node.offsetParent !== null
  );
}

function teardown() {
  if (!active) return;
  const { overlay, onKey, prevFocus } = active;
  document.removeEventListener("keydown", onKey);
  overlay.remove();
  active = null;
  if (prevFocus && prevFocus.focus) {
    try {
      prevFocus.focus();
    } catch {
      /* ignore */
    }
  }
}

async function closeSideDrawer({ force = false } = {}) {
  if (!active) return true;
  if (!force && typeof active.isDirty === "function" && active.isDirty()) {
    const ok = await confirmDialog({
      title: active.leaveTitle || "未保存的修改",
      message: active.leaveMessage || "有未保存的修改，确定离开？",
      confirmLabel: "离开",
      cancelLabel: "继续编辑",
      danger: true,
    });
    if (!ok) return false;
  }
  const onClose = active.onClose;
  teardown();
  if (onClose) onClose();
  return true;
}

function openSideDrawer({
  title = "",
  body = [],
  footer = null,
  onClose,
  closeLabel = "关闭",
  isDirty,
  leaveTitle,
  leaveMessage,
} = {}) {
  if (active) teardown();
  const prevFocus = document.activeElement;
  const overlay = el("div", { className: "oh-ak-drawer-overlay" });
  const panel = el("aside", {
    className: "oh-ak-drawer",
    role: "dialog",
    "aria-modal": "true",
    "aria-label": title || "侧栏",
  });
  const requestClose = () => {
    closeSideDrawer();
  };
  const closeBtn = el("button", {
    type: "button",
    className: "oh-ak-btn oh-btn",
    text: closeLabel,
    onClick: requestClose,
  });
  const bodyWrap = el("div", { className: "oh-ak-drawer-body" }, [].concat(body).filter(Boolean));
  const footNodes = [].concat(footer || []).filter(Boolean);
  panel.append(
    el("div", { className: "oh-ak-drawer-head" }, [el("strong", { text: title }), closeBtn]),
    bodyWrap
  );
  if (footNodes.length) {
    panel.append(el("div", { className: "oh-ak-drawer-foot" }, footNodes));
  }
  overlay.appendChild(panel);
  overlay.addEventListener("click", (e) => {
    if (e.target === overlay) requestClose();
  });
  const onKey = (e) => {
    if (e.key === "Escape") {
      requestClose();
      return;
    }
    if (e.key !== "Tab") return;
    const nodes = focusables(panel);
    if (!nodes.length) {
      e.preventDefault();
      return;
    }
    const first = nodes[0];
    const last = nodes[nodes.length - 1];
    if (e.shiftKey && document.activeElement === first) {
      e.preventDefault();
      last.focus();
    } else if (!e.shiftKey && document.activeElement === last) {
      e.preventDefault();
      first.focus();
    }
  };
  document.addEventListener("keydown", onKey);
  document.body.appendChild(overlay);
  active = { overlay, onKey, prevFocus, onClose, isDirty, leaveTitle, leaveMessage };
  const firstField = bodyWrap.querySelector("input, select, textarea, button");
  (firstField || closeBtn).focus();
  return { close: closeSideDrawer, panel };
}

function bindDrawerValidation(panel, rules = []) {
  const note = panel.querySelector("[data-drawer-error]") || el("p", { className: "muted", dataset: { drawerError: "1" } });
  if (!note.parentNode) panel.querySelector(".oh-ak-drawer-body")?.appendChild(note);
  const check = () => {
    for (const rule of rules) {
      const field = typeof rule.field === "string" ? panel.querySelector(rule.field) : rule.field;
      const value = field ? String(field.value || "").trim() : "";
      if (rule.required && !value) {
        note.textContent = rule.message || "请填写必填项";
        return false;
      }
      if (rule.pattern && value && !rule.pattern.test(value)) {
        note.textContent = rule.message || "格式不正确";
        return false;
      }
    }
    note.textContent = "";
    return true;
  };
  rules.forEach((rule) => {
    const field = typeof rule.field === "string" ? panel.querySelector(rule.field) : rule.field;
    if (field) field.addEventListener("input", check);
  });
  return check;
}

  global.OHAdminKit = {
    el: el,
    text: text,
    clear: clear,
    attr: attr,
    apiFetch: apiFetch,
    abortAll: abortAll,
    fetchJsonTimeout: fetchJsonTimeout,
    readQuery: readQuery,
    pick: pick,
    writeQuery: writeQuery,
    bindScrollRoot: bindScrollRoot,
    createPageFrame: createPageFrame,
    renderStateBanner: renderStateBanner,
    renderPagination: renderPagination,
    openSideDrawer: openSideDrawer,
    closeSideDrawer: closeSideDrawer,
    showToast: showToast,
    confirmDialog: confirmDialog,
    formatBeijingTime: formatBeijingTime,
    statusLabel: statusLabel,
    statusBadge: statusBadge,
    formatUserError: formatUserError,
    bindTableSelection: bindTableSelection,
    syncBatchBar: syncBatchBar,
    renderRowActions: renderRowActions,
    bindDrawerValidation: bindDrawerValidation
  };
})(typeof window !== "undefined" ? window : globalThis);
