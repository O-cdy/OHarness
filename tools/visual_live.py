"""Live 8780 visual smoke. Read-only: never syncs vendor, writes shell, or renders products."""

from __future__ import annotations

import json
import subprocess
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
SHOTS = ROOT / "var" / "phase3b-visual"
SHELL = "http://127.0.0.1:8780/var/shell.html"
ADMIN = "http://127.0.0.1:8780/admin/index.html"
CHROME = Path.home() / "AppData/Local/ms-playwright/chromium-1200/chrome-win64/chrome.exe"
REPOS = (
    ROOT,
    ROOT / "products" / "global-news-central",
    ROOT / "products" / "shop-intel",
)
EMPTY_UPDATED = ("更新 —", "更新 -", "Updated —", "Updated -", "更新—", "Updated—")


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def porcelain() -> dict[str, str]:
    out = {}
    for repo in REPOS:
        result = subprocess.run(
            ["git", "status", "--porcelain"],
            cwd=str(repo),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        out[str(repo)] = result.stdout
    return out


def timed_get(url: str, timeout: float = 30.0) -> dict:
    started = time.perf_counter()
    try:
        with urllib.request.urlopen(url, timeout=timeout) as resp:
            body = resp.read()
            return {
                "ok": True,
                "status": resp.status,
                "ms": round((time.perf_counter() - started) * 1000),
                "bytes": len(body),
            }
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        return {
            "ok": False,
            "error": str(exc),
            "ms": round((time.perf_counter() - started) * 1000),
        }


def json_get(url: str, timeout: float = 15.0) -> dict:
    with urllib.request.urlopen(url, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def attach_errors(page, bucket: list[str], requests: list[str]) -> None:
    page.on("pageerror", lambda exc: bucket.append(f"pageerror:{exc}"))
    page.on("request", lambda req: requests.append(req.url))

    def on_console(msg) -> None:
        if msg.type != "error":
            return
        loc = ""
        try:
            loc = (msg.location or {}).get("url") or ""
        except Exception:
            loc = ""
        text = msg.text or ""
        if "favicon.ico" in loc or "favicon.ico" in text:
            return
        if "runtime.js" in loc or "runtime.js" in text:
            return
        bucket.append(f"console:{text}")

    page.on("console", on_console)


def disable_cache(context, page) -> None:
    session = context.new_cdp_session(page)
    session.send("Network.enable")
    session.send("Network.setCacheDisabled", {"cacheDisabled": True})
    session.send("Network.setBypassServiceWorker", {"bypass": True})


def open_page(browser, width: int, height: int, errors: list[str], requests: list[str]):
    context = browser.new_context(
        viewport={"width": width, "height": height},
        locale="zh-CN",
        extra_http_headers={"Cache-Control": "no-cache", "Pragma": "no-cache"},
    )

    def no_cache(route) -> None:
        headers = dict(route.request.headers)
        headers["cache-control"] = "no-cache"
        headers["pragma"] = "no-cache"
        route.continue_(headers=headers)

    context.route("**/*", no_cache)
    page = context.new_page()
    attach_errors(page, errors, requests)
    disable_cache(context, page)
    page._oh_context = context  # type: ignore[attr-defined]
    return page


def close_page(page) -> None:
    context = getattr(page, "_oh_context", None)
    page.close()
    if context:
        context.close()


def screenshot(page, name: str, shots: list[str]) -> str:
    SHOTS.mkdir(parents=True, exist_ok=True)
    path = SHOTS / name
    page.screenshot(path=str(path), full_page=False)
    shots.append(str(path))
    return str(path)


def wait_shop_ready(shop) -> None:
    shop.wait_for_selector(".oh-topbar", timeout=25000)
    shop.wait_for_function(
        """() => {
          const stamp = ((document.querySelector('#oh-updated') || {}).textContent || '').trim();
          const ready = Boolean(document.querySelector('#sku-table .sku-row, .sku-row, .state-banner.empty, .state-banner.error'));
          return ready && stamp && !stamp.includes('—');
        }""",
        timeout=30000,
    )


def wait_frame(page, needles: tuple[str, ...], timeout_ms: int = 25000):
    deadline = time.time() + timeout_ms / 1000
    while time.time() < deadline:
        for frame in page.frames:
            url = (frame.url or "").replace("\\", "/")
            if any(needle in url for needle in needles) and "shell.html" not in url:
                return frame
        page.wait_for_timeout(150)
    return None


def frame_metrics(frame) -> dict:
    return frame.evaluate(
        """() => {
          const view = document.querySelector('#news-view, #sku-table, .sku-board, main, #panel, #view-root, #admin-title, body');
          const updated = document.querySelector('#oh-updated');
          const sub = document.querySelector('.oh-topbar__sub');
          const bar = document.querySelector('.oh-topbar');
          const sheets = [];
          for (const sheet of document.styleSheets) {
            try { void sheet.cssRules.length; sheets.push('ok'); }
            catch (err) { sheets.push(String(err)); }
          }
          const box = view ? view.getBoundingClientRect() : {height: 0, width: 0};
          return {
            textLen: (document.body && document.body.innerText || '').trim().length,
            mainH: box.height,
            mainW: box.width,
            updated: updated ? (updated.textContent || '').trim() : '',
            hasUpdated: Boolean(updated),
            topbarW: bar ? bar.getBoundingClientRect().width : 0,
            subText: sub ? (sub.textContent || '').trim() : '',
            subVisible: Boolean(sub && (sub.textContent || '').trim() && getComputedStyle(sub).display !== 'none' && sub.getBoundingClientRect().width > 0),
            subDisplay: sub ? getComputedStyle(sub).display : null,
            scrollWidth: document.documentElement.scrollWidth,
            clientWidth: document.documentElement.clientWidth,
            cssomBad: sheets.filter(item => item !== 'ok'),
            theme: document.documentElement.getAttribute('data-theme') || '',
          };
        }"""
    )


def updated_empty(text: str) -> bool:
    value = (text or "").strip()
    if not value:
        return True
    return any(token in value for token in EMPTY_UPDATED) or value.endswith("—")


def record(report: dict, gate: str, ok: bool, detail, hard: bool) -> None:
    item = {"gate": gate, "ok": ok, "hard": hard, "detail": detail}
    report["gates"].append(item)
    if not ok:
        (report["hard_fail"] if hard else report["baseline_fail"]).append(item)


def inspect_target(report, page, frame, label: str, shots: list[str], *, require_updated: bool, news_view: bool) -> dict:
    frame.wait_for_selector(".oh-topbar, #admin-title, #admin-tabs, .tabs", timeout=20000)
    metrics = frame_metrics(frame)
    shot = screenshot(page, f"{label}.png", shots)
    metrics["shot"] = shot
    record(report, f"{label}:main-height", metrics["mainH"] > 0, metrics["mainH"], True)
    record(report, f"{label}:no-white", metrics["textLen"] > 40 and metrics["mainH"] > 0, {"textLen": metrics["textLen"], "mainH": metrics["mainH"]}, True)
    record(report, f"{label}:cssom", not metrics["cssomBad"], metrics["cssomBad"], True)
    overflow_ok = metrics["scrollWidth"] <= metrics["clientWidth"] + 1
    record(report, f"{label}:overflow", overflow_ok, {"scrollWidth": metrics["scrollWidth"], "clientWidth": metrics["clientWidth"]}, True)
    if news_view:
        news_h = frame.evaluate("() => { const n = document.querySelector('#news-view'); return n ? n.getBoundingClientRect().height : 0; }")
        record(report, f"{label}:news-view", news_h > 0, news_h, True)
        metrics["newsH"] = news_h
        polish = frame.evaluate(
            """() => {
              const topicLabel = ((document.getElementById('topic-kpi-label') || {}).textContent || '').trim();
              const topicValue = ((document.getElementById('topic-kpi-value') || {}).textContent || '').trim();
              const topicRest = ((document.getElementById('topic-kpi-rest') || {}).textContent || '').trim();
              const rank = ((document.getElementById('ranking') || {}).innerText || '');
              return {
                topicLabel, topicValue, topicRest,
                unlabeledTitle: topicLabel === '未标注' || topicLabel === 'Untagged',
                emptyValue: !topicValue || topicValue === 'undefined',
                zeroShare: /\\b0%/.test(topicRest),
                badDelta: /新增|持平|\\+0\\.0pp|-0\\.0pp|\\bNew\\b|\\bFlat\\b/.test(rank),
                topicName: ((document.querySelector('#topic-kpi-value .kpi-topic-name') || {}).textContent || '').trim(),
                topicNameW: (() => { const n = document.querySelector('#topic-kpi-value .kpi-topic-name'); return n ? n.getBoundingClientRect().width : 0; })(),
                tip: Boolean(document.querySelector('#count-tip .oh-infotip-btn, #topic-tip .oh-infotip-btn'))
              };
            }"""
        )
        record(report, f"{label}:topic-not-untagged", not polish.get("unlabeledTitle") and not polish.get("emptyValue"), polish, True)
        record(report, f"{label}:topic-rest", not polish.get("zeroShare"), polish, True)
        record(report, f"{label}:rank-delta", not polish.get("badDelta"), polish, True)
        kpi_visible = frame.evaluate(
            """() => [...document.querySelectorAll('.oh-kpi-card')].some(card => {
              const r = card.getBoundingClientRect();
              return r.width > 0 && r.height > 0;
            })"""
        )
        if not kpi_visible:
            glance_btn = frame.query_selector("button[data-pane='glance']")
            if glance_btn and glance_btn.is_visible():
                glance_btn.click()
                frame.wait_for_timeout(120)
        topic_name = frame.evaluate(
            """() => {
              const node = document.querySelector('#topic-kpi-value .kpi-topic-name');
              return {
                topicName: ((node || {}).textContent || '').trim(),
                topicNameW: node ? node.getBoundingClientRect().width : 0,
                topicRest: ((document.getElementById('topic-kpi-rest') || {}).textContent || '').trim()
              };
            }"""
        )
        if topic_name.get("topicRest") and "暂无已标注议题" not in topic_name.get("topicRest") and "No labeled topics yet" not in topic_name.get("topicRest"):
            record(report, f"{label}:topic-top-name", bool(topic_name.get("topicName")) and float(topic_name.get("topicNameW") or 0) >= 24, topic_name, True)
        kpi_clip = frame.evaluate(
            """() => {
              const cards = [...document.querySelectorAll('.oh-kpi-card')].filter(card => {
                const r = card.getBoundingClientRect();
                return r.width > 0 && r.height > 0 && getComputedStyle(card).visibility !== 'hidden';
              });
              return cards.map(card => {
                const hint = card.querySelector('.oh-kpi-hint');
                const cr = card.getBoundingClientRect();
                const hr = hint ? hint.getBoundingClientRect() : null;
                const hintVisible = !hint || (
                  hr.height >= 12 &&
                  hr.bottom <= cr.bottom + 1 &&
                  hint.scrollHeight <= hint.clientHeight + 1
                );
                return {
                  scrollOk: card.scrollHeight <= card.clientHeight + 1,
                  hintOk: Boolean(hintVisible),
                  scrollHeight: card.scrollHeight,
                  clientHeight: card.clientHeight,
                  hintH: hr ? hr.height : null,
                  hintBottom: hr ? hr.bottom : null,
                  cardBottom: cr.bottom,
                  hintText: hint ? (hint.textContent || '').trim() : ''
                };
              });
            }"""
        )
        kpi_ok = bool(kpi_clip) and all(item.get("scrollOk") and item.get("hintOk") for item in kpi_clip)
        record(report, f"{label}:kpi-unclipped", kpi_ok, kpi_clip, True)
        if "390" in label or "320" in label:
            glance_btn = frame.query_selector("button[data-pane='glance']")
            if glance_btn and glance_btn.is_visible():
                glance_btn.click()
                frame.wait_for_timeout(120)
            tip_btn = frame.query_selector("#topic-tip:not([hidden]) .oh-infotip-btn, #count-tip:not([hidden]) .oh-infotip-btn")
            if tip_btn:
                tip_btn.evaluate("el => el.click()")
                frame.wait_for_timeout(80)
                tip_state = frame.evaluate(
                    """() => {
                      const panel = document.querySelector('.oh-infotip-panel:not([hidden])');
                      if (!panel) return { open: false };
                      const r = panel.getBoundingClientRect();
                      return {
                        open: true,
                        clipped: r.left < -1 || r.right > window.innerWidth + 1 || r.top < -1 || r.bottom > window.innerHeight + 1,
                        box: { l: r.left, r: r.right, t: r.top, b: r.bottom, w: window.innerWidth, h: window.innerHeight }
                      };
                    }"""
                )
                record(report, f"{label}:infotip-toggle", bool(tip_state.get("open")) and not tip_state.get("clipped"), tip_state, True)
                page.keyboard.press("Escape")
            else:
                record(report, f"{label}:infotip-toggle", True, {"skipped": "no visible tip"}, True)
    if require_updated:
        record(report, f"{label}:updated", metrics["hasUpdated"] and not updated_empty(metrics["updated"]), metrics["updated"], True)
    if metrics.get("subText") and (label.startswith("news-") or label.startswith("shop-")):
        expected_sub = metrics["topbarW"] >= 900
        record(
            report,
            f"{label}:subtitle-container",
            (metrics["subVisible"] == expected_sub) or metrics["topbarW"] == 0,
            {"topbarW": metrics["topbarW"], "subVisible": metrics["subVisible"], "expected": expected_sub, "display": metrics["subDisplay"], "text": metrics["subText"]},
            True,
        )
    if label.startswith("shop-390") or (label.startswith("shop-") and "390" in label):
        kpi = frame.evaluate(
            """() => {
              const cards = [...document.querySelectorAll('.kpi-card')].map(el => el.getBoundingClientRect());
              const hits = [];
              for (let i = 0; i < cards.length; i += 1) {
                for (let j = i + 1; j < cards.length; j += 1) {
                  const a = cards[i], b = cards[j];
                  const overlap = !(a.right <= b.left || b.right <= a.left || a.bottom <= b.top || b.bottom <= a.top);
                  if (overlap) hits.push([i, j]);
                }
              }
              const cols = getComputedStyle(document.querySelector('.kpi-strip') || document.body).gridTemplateColumns;
              return { n: cards.length, hits, cols };
            }"""
        )
        record(report, f"{label}:kpi-no-overlap", not kpi.get("hits"), kpi, True)
    if "390" in label and frame.query_selector(".oh-topbar"):
        capsule = frame.evaluate(
            """() => {
              const btn = document.querySelector('#oh-project-btn');
              const badge = document.querySelector('#oh-project-badge');
              const node = (btn && btn.offsetParent !== null && getComputedStyle(btn).display !== 'none') ? btn : badge;
              if (!node) return { missing: true };
              const text = (node.textContent || '').trim();
              const title = (node.getAttribute('title') || text).trim();
              return {
                text,
                title,
                scrollWidth: node.scrollWidth,
                clientWidth: node.clientWidth,
                clipped: node.scrollWidth > node.clientWidth + 1,
              };
            }"""
        )
        record(
            report,
            f"{label}:project-capsule-unclipped",
            bool(capsule) and not capsule.get("missing") and not capsule.get("clipped") and bool(capsule.get("text")),
            capsule,
            True,
        )
    return metrics


def changelog_ok(page, frame) -> dict:
    btn = frame.query_selector("#oh-changelog")
    if not btn:
        return {"ok": False, "reason": "missing changelog button"}
    btn.click()
    frame.wait_for_timeout(200)
    items = frame.evaluate(
        """() => [...document.querySelectorAll('#oh-changelog-panel .oh-changelog-item')].slice(0, 8).map(it => {
          const title = (it.querySelector('strong') || {}).textContent || '';
          const bodies = [...it.querySelectorAll('p')].map(p => (p.textContent || '').trim()).filter(Boolean);
          return { title, bodies, dup: bodies.some(body => title.includes(body) && body.length > 8) };
        })"""
    )
    page.keyboard.press("Escape")
    frame.wait_for_timeout(120)
    hidden = frame.evaluate("() => { const p = document.querySelector('#oh-changelog-panel'); return !p || p.hidden; }")
    dup = [item for item in items if item.get("dup")]
    return {"ok": not dup, "items": items, "closed": hidden, "dups": dup}


def runtime_snapshot() -> dict:
    import sys

    sys.path.insert(0, str(ROOT / "tools"))
    import runtime_services

    return runtime_services.snapshot()


def parse_start_ms(value) -> int | None:
    if not value:
        return None
    text = str(value)
    if text.startswith("/Date(") and text.endswith(")/"):
        try:
            return int(text[6:-2])
        except ValueError:
            return None
    return None


def parse_mtime_ms(value) -> int | None:
    if not value:
        return None
    try:
        return int(datetime.fromisoformat(str(value).replace("Z", "+00:00")).timestamp() * 1000)
    except ValueError:
        return None


def process_freshness(report: dict) -> None:
    snap = runtime_snapshot()
    report["runtime"] = {
        "shop_overview_updated_at": snap.get("shop_overview_updated_at"),
        "services": [
            {
                "id": item.get("id"),
                "port": item.get("port"),
                "listening": item.get("listening"),
                "pid": item.get("pid"),
                "start": (item.get("process") or {}).get("start"),
                "code_mtime_utc": item.get("code_mtime_utc"),
            }
            for item in snap.get("services") or []
        ],
    }
    zombie = next((item for item in snap.get("services") or [] if item.get("id") == "shop-zombie"), None)
    record(report, "no-8767", not (zombie and zombie.get("listening")), zombie, True)
    shop = next((item for item in snap.get("services") or [] if item.get("id") == "shop-intel"), None)
    news_admin = next((item for item in snap.get("services") or [] if item.get("id") == "news-admin"), None)
    control = next((item for item in snap.get("services") or [] if item.get("id") == "control-plane"), None)
    record(report, "shop-listening", bool(shop and shop.get("listening")), shop.get("pid") if shop else None, True)
    record(report, "news-admin-listening", bool(news_admin and news_admin.get("listening")), news_admin.get("pid") if news_admin else None, True)
    record(report, "control-plane-listening", bool(control and control.get("listening")), control.get("pid") if control else None, True)
    overview = snap.get("shop_overview_updated_at")
    record(report, "shop-overview-updated-at", bool(overview), overview, True)
    try:
        health = json_get("http://127.0.0.1:8768/api/health")
    except (urllib.error.URLError, TimeoutError, OSError, json.JSONDecodeError) as exc:
        health = {"error": str(exc)}
    record(report, "shop-production-db", bool(health.get("db_is_production")), health, True)
    for item, gate in (
        (shop, "shop-process-fresh"),
        (news_admin, "news-admin-process-fresh"),
        (control, "control-plane-process-fresh"),
    ):
        if not item:
            continue
        start_ms = parse_start_ms((item.get("process") or {}).get("start"))
        mtime_ms = parse_mtime_ms(item.get("code_mtime_utc"))
        fresh = bool(start_ms and mtime_ms and start_ms + 1000 >= mtime_ms)
        record(
            report,
            gate,
            fresh,
            {"start_ms": start_ms, "code_mtime_ms": mtime_ms, "start": (item.get("process") or {}).get("start"), "code_mtime_utc": item.get("code_mtime_utc")},
            True,
        )


def loading_placeholder(text: str) -> bool:
    value = (text or "").strip()
    return value in {"", "…", "...", "-", "—"}


def assert_news_admin_overview(report: dict, target, label: str) -> dict:
    target.wait_for_selector("#admin-tabs", timeout=20000)
    target.wait_for_function(
        """() => {
          const kpi = document.querySelector('#overview-kpis .kpi strong');
          const value = ((kpi && kpi.textContent) || '').trim();
          return Boolean(value) && value !== '…' && value !== '...';
        }""",
        timeout=20000,
    )
    payload = json_get("http://127.0.0.1:8766/api/state")
    feeds = payload.get("feeds") or []
    runs = payload.get("runs") or []
    enabled = sum(1 for feed in feeds if feed.get("enabled"))
    online = bool((payload.get("platform") or {}).get("online"))
    dom = target.evaluate(
        """() => {
          const kpis = [...document.querySelectorAll('#overview-kpis .kpi strong')].map((n) => (n.textContent || '').trim());
          const banner = document.getElementById('platform-banner');
          return {
            enabled: kpis[0] || '',
            runRows: document.querySelectorAll('#runs-list tbody tr').length,
            bannerHidden: !banner || banner.hidden,
            bannerText: banner ? (banner.textContent || '').trim() : '',
          };
        }"""
    )
    record(report, f"{label}:enabled-feeds-match-api", str(enabled) == str(dom.get("enabled")), {"api": enabled, "dom": dom.get("enabled")}, True)
    record(report, f"{label}:run-rows-match-api", int(dom.get("runRows") or 0) == len(runs), {"api": len(runs), "dom": dom.get("runRows")}, True)
    if online:
        record(
            report,
            f"{label}:no-offline-banner",
            bool(dom.get("bannerHidden")),
            {"online": online, "bannerHidden": dom.get("bannerHidden"), "bannerText": (dom.get("bannerText") or "")[:80]},
            True,
        )
    return {"enabled": enabled, "runs": len(runs), "online": online, "feeds": len(feeds), "indicators": len(payload.get("indicators") or [])}


def assert_news_admin_tabs(report: dict, page, target, shots: list[str], api_counts: dict) -> None:
    target.click("#admin-tabs [data-view='feeds']")
    target.wait_for_selector("#feed-filters button", timeout=15000)
    all_btn = target.query_selector("#feed-filters button:has-text('全部'), #feed-filters button:has-text('All')")
    if all_btn:
        all_btn.click()
    target.wait_for_function(
        """() => document.querySelectorAll('#feeds-list tbody tr').length > 0""",
        timeout=15000,
    )
    feed_rows = target.evaluate("() => document.querySelectorAll('#feeds-list tbody tr').length")
    record(report, "admin-news:feeds-real-rows", feed_rows > 0 and api_counts.get("feeds", 0) > 0, {"rows": feed_rows, "api": api_counts.get("feeds")}, True)
    screenshot(page, "admin-news-feeds.png", shots)

    target.click("#admin-tabs [data-view='indicators']")
    target.wait_for_function(
        """() => document.querySelectorAll('#indicators-list tbody tr').length > 0""",
        timeout=15000,
    )
    indicator_rows = target.evaluate("() => document.querySelectorAll('#indicators-list tbody tr').length")
    record(
        report,
        "admin-news:indicators-real-rows",
        indicator_rows > 0 and api_counts.get("indicators", 0) > 0,
        {"rows": indicator_rows, "api": api_counts.get("indicators")},
        True,
    )
    screenshot(page, "admin-news-indicators.png", shots)


def assert_shop_admin_tabs(report: dict, page, target, shots: list[str]) -> None:
    target.click(".tabs [data-tab='sites']")
    target.wait_for_selector(".sites-workbench, #sites-table-search, .sites-seg", timeout=25000)
    target.wait_for_function(
        """() => {
          const loading = document.querySelector('.sites-skeleton, .state-banner.loading');
          const all = document.querySelector('.sites-seg [data-filter="all"]');
          const text = ((all && all.textContent) || '').trim();
          return !loading && /\\(\\d+\\)/.test(text);
        }""",
        timeout=25000,
    )
    payload = json_get("http://127.0.0.1:8768/api/projects/ess/sites")
    sites = payload.get("sites") or []
    sites_dom = target.evaluate(
        """() => {
          const all = document.querySelector('.sites-seg [data-filter="all"]');
          const text = ((all && all.textContent) || '').trim();
          const match = text.match(/\\((\\d+)\\)/);
          const pager = document.querySelector('.sites-pager, .pager');
          const more = document.querySelector('.oh-ak-row-actions');
          const pagerVisible = Boolean(pager && pager.getBoundingClientRect().height > 0 && getComputedStyle(pager).display !== 'none');
          const moreVisible = Boolean(more && more.getBoundingClientRect().height > 0);
          return { text, count: match ? Number(match[1]) : null, pagerVisible, moreVisible };
        }"""
    )
    record(
        report,
        "admin-shop:sites-match-api",
        sites_dom.get("count") == len(sites),
        {"api": len(sites), "dom": sites_dom},
        True,
    )
    record(report, "admin-shop:sites-pager-visible", bool(sites_dom.get("pagerVisible")), sites_dom, True)
    record(report, "admin-shop:sites-row-menu-visible", bool(sites_dom.get("moreVisible")), sites_dom, True)
    screenshot(page, "admin-shop-sites.png", shots)

    target.click(".tabs [data-tab='jobs']")
    target.wait_for_selector(".jobs-table-wrap .jobs-table, .jobs-list-wrap .jobs-table", timeout=25000)
    target.wait_for_function(
        """() => {
          const table = document.querySelector('.jobs-table');
          const wrap = document.querySelector('.jobs-table-wrap, .jobs-list-wrap');
          if (!table || !wrap) return false;
          const stamp = [table.scrollWidth, table.clientWidth, wrap.scrollWidth, wrap.clientWidth, table.offsetHeight, wrap.offsetHeight].join('x');
          const prev = wrap.getAttribute('data-oh-jobs-measure');
          wrap.setAttribute('data-oh-jobs-measure', stamp);
          return Boolean(prev) && prev === stamp;
        }""",
        timeout=15000,
    )
    jobs = target.evaluate(
        """() => {
          const table = document.querySelector('.jobs-table');
          const wrap = document.querySelector('.jobs-table-wrap, .jobs-list-wrap');
          if (!table || !wrap) return { missing: true };
          return {
            tableScroll: table.scrollWidth,
            tableClient: table.clientWidth,
            wrapScroll: wrap.scrollWidth,
            wrapClient: wrap.clientWidth,
            overflow: wrap.scrollWidth > wrap.clientWidth + 1 || table.scrollWidth > wrap.clientWidth + 1,
          };
        }"""
    )
    record(report, "admin-shop:jobs-no-x-overflow", not jobs.get("missing") and not jobs.get("overflow"), jobs, True)
    screenshot(page, "admin-shop-jobs.png", shots)


def admin_baseline(frame, report: dict, label: str, strict: bool) -> None:
    heights = frame.evaluate(
        """() => [...document.querySelectorAll('button, .oh-btn, .btn, input, select')].slice(0, 40).map(el => {
          const r = el.getBoundingClientRect();
          return { tag: el.tagName, id: el.id || '', h: Math.round(r.height), w: Math.round(r.width), text: (el.innerText || el.value || '').trim().slice(0, 24) };
        }).filter(item => item.h > 0)"""
    )
    odd = [item for item in heights if item["h"] < 30 or item["h"] > 40]
    record(report, f"{label}:admin-control-height", not odd, {"samples": heights[:12], "odd": odd[:12]}, strict)


def run_verify_only(*, strict_admin: bool = True) -> int:
    SHOTS.mkdir(parents=True, exist_ok=True)
    before = porcelain()
    report = {
        "at": utc_now(),
        "mode": "verify-only",
        "cache": "disabled",
        "gates": [],
        "hard_fail": [],
        "baseline_fail": [],
        "shots": [],
        "perf": {},
        "interactions": [],
    }
    process_freshness(report)
    report["perf"]["news_state"] = timed_get("http://127.0.0.1:8766/api/state")
    report["perf"]["shop_sites"] = timed_get("http://127.0.0.1:8768/api/projects/ess/sites")
    report["perf"]["shop_overview"] = timed_get("http://127.0.0.1:8768/api/projects/ess/overview")
    sites_ms = report["perf"]["shop_sites"].get("ms")
    record(report, "shop-sites-under-500ms", bool(report["perf"]["shop_sites"].get("ok")) and isinstance(sites_ms, int) and sites_ms < 500, report["perf"]["shop_sites"], True)

    errors: list[str] = []
    requests: list[str] = []
    launch = {"headless": True}
    if CHROME.is_file():
        launch["executable_path"] = str(CHROME)

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(**launch)
        viewports = (
            ("1440x900", 1440, 900, None),
            ("1280x800-rail-expanded", 1280, 800, "expanded"),
            ("1280x800-rail-collapsed", 1280, 800, "collapsed"),
            ("1024x768", 1024, 768, None),
            ("390x844", 390, 844, None),
        )
        for name, width, height, rail in viewports:
            page = open_page(browser, width, height, errors, requests)
            page.goto(SHELL + "#/p/news", wait_until="domcontentloaded")
            page.wait_for_selector("#product-frame")
            if rail:
                collapsed = page.evaluate("() => document.querySelector('.shell').classList.contains('is-rail-collapsed')")
                want_collapsed = rail == "collapsed"
                if collapsed != want_collapsed:
                    page.click("#platform-expand")
                    page.wait_for_timeout(150)
            news = wait_frame(page, ("board.html",))
            if news is None:
                record(report, f"news-{name}:frame", False, "missing news frame", True)
            else:
                news.wait_for_selector(".oh-topbar", timeout=20000)
                news.wait_for_selector("#news-view", timeout=20000)
                inspect_target(report, page, news, f"news-{name}", report["shots"], require_updated=True, news_view=True)
                if news.query_selector("#oh-locale"):
                    news.click("#oh-locale")
                    news.wait_for_timeout(250)
                    inspect_target(report, page, news, f"news-{name}-en", report["shots"], require_updated=True, news_view=True)
            close_page(page)

        # Dark spot check on news 1440.
        page = open_page(browser, 1440, 900, errors, requests)
        page.goto(SHELL + "#/p/news", wait_until="domcontentloaded")
        news = wait_frame(page, ("board.html",))
        if news:
            news.wait_for_selector("#oh-theme", timeout=15000)
            news.click("#oh-theme")
            page.wait_for_timeout(200)
            theme = news.evaluate("() => document.documentElement.getAttribute('data-theme')")
            if theme != "dark":
                news.click("#oh-theme")
                page.wait_for_timeout(200)
            inspect_target(report, page, news, "news-1440-dark", report["shots"], require_updated=True, news_view=True)
            if news.query_selector("#oh-locale"):
                news.click("#oh-locale")
                news.wait_for_timeout(250)
            inspect_target(report, page, news, "news-1440-dark-en", report["shots"], require_updated=True, news_view=True)
        close_page(page)

        for name, width, height in (("1280x800", 1280, 800), ("1024x768", 1024, 768), ("390x844", 390, 844)):
            page = open_page(browser, width, height, errors, requests)
            page.goto(SHELL + "#/p/news", wait_until="domcontentloaded")
            news = wait_frame(page, ("board.html",))
            if news:
                news.wait_for_selector("#oh-theme", timeout=15000)
                news.click("#oh-theme")
                page.wait_for_timeout(200)
                theme = news.evaluate("() => document.documentElement.getAttribute('data-theme')")
                if theme != "dark":
                    news.click("#oh-theme")
                    page.wait_for_timeout(200)
                inspect_target(report, page, news, f"news-{name}-dark", report["shots"], require_updated=True, news_view=True)
                if news.query_selector("#oh-locale"):
                    news.click("#oh-locale")
                    news.wait_for_timeout(250)
                inspect_target(report, page, news, f"news-{name}-dark-en", report["shots"], require_updated=True, news_view=True)
            close_page(page)

        # Shop boards across the same viewports.
        for name, width, height, rail in viewports:
            page = open_page(browser, width, height, errors, requests)
            page.goto(SHELL + "#/p/shop-intel", wait_until="domcontentloaded")
            page.wait_for_selector("#product-frame")
            if rail:
                collapsed = page.evaluate("() => document.querySelector('.shell').classList.contains('is-rail-collapsed')")
                want_collapsed = rail == "collapsed"
                if collapsed != want_collapsed:
                    page.click("#platform-expand")
                    page.wait_for_timeout(150)
            shop = wait_frame(page, (":8768",), timeout_ms=30000)
            if shop is None:
                record(report, f"shop-{name}:frame", False, "missing shop frame", True)
            else:
                try:
                    shop.wait_for_selector(".oh-topbar", timeout=25000)
                    shop.wait_for_function(
                        """() => {
                          const stamp = ((document.querySelector('#oh-updated') || {}).textContent || '').trim();
                          const ready = Boolean(document.querySelector('#sku-table .sku-row, .sku-row, .state-banner.empty, .state-banner.error'));
                          return ready && stamp && !stamp.includes('—');
                        }""",
                        timeout=30000,
                    )
                except Exception as exc:
                    record(report, f"shop-{name}:ready", False, str(exc), True)
                else:
                    inspect_target(report, page, shop, f"shop-{name}", report["shots"], require_updated=True, news_view=False)
                    if shop.query_selector("#oh-locale"):
                        shop.click("#oh-locale")
                        wait_shop_ready(shop)
                        inspect_target(report, page, shop, f"shop-{name}-en", report["shots"], require_updated=True, news_view=False)
            close_page(page)

        page = open_page(browser, 1440, 900, errors, requests)
        page.goto(SHELL + "#/p/shop-intel", wait_until="domcontentloaded")
        shop = wait_frame(page, (":8768",), timeout_ms=30000)
        if shop:
            wait_shop_ready(shop)
            shop.wait_for_selector("#oh-theme", timeout=15000)
            shop.click("#oh-theme")
            page.wait_for_timeout(200)
            theme = shop.evaluate("() => document.documentElement.getAttribute('data-theme')")
            if theme != "dark":
                shop.click("#oh-theme")
                page.wait_for_timeout(200)
            wait_shop_ready(shop)
            inspect_target(report, page, shop, "shop-1440-dark", report["shots"], require_updated=True, news_view=False)
            if shop.query_selector("#oh-locale"):
                shop.click("#oh-locale")
                wait_shop_ready(shop)
            inspect_target(report, page, shop, "shop-1440-dark-en", report["shots"], require_updated=True, news_view=False)
        close_page(page)

        for name, width, height in (("1280x800", 1280, 800), ("1024x768", 1024, 768), ("390x844", 390, 844)):
            page = open_page(browser, width, height, errors, requests)
            page.goto(SHELL + "#/p/shop-intel", wait_until="domcontentloaded")
            shop = wait_frame(page, (":8768",), timeout_ms=30000)
            if shop:
                wait_shop_ready(shop)
                shop.wait_for_selector("#oh-theme", timeout=15000)
                shop.click("#oh-theme")
                page.wait_for_timeout(200)
                theme = shop.evaluate("() => document.documentElement.getAttribute('data-theme')")
                if theme != "dark":
                    shop.click("#oh-theme")
                    page.wait_for_timeout(200)
                wait_shop_ready(shop)
                inspect_target(report, page, shop, f"shop-{name}-dark", report["shots"], require_updated=True, news_view=False)
                if shop.query_selector("#oh-locale"):
                    shop.click("#oh-locale")
                    wait_shop_ready(shop)
                inspect_target(report, page, shop, f"shop-{name}-dark-en", report["shots"], require_updated=True, news_view=False)
            close_page(page)

        # Platform admin + product admin mounts.
        for route, label, needles in (
            (ADMIN, "platform-admin", ("admin/index.html",)),
            (SHELL + "#/admin", "shell-admin", ("admin/index.html",)),
            (SHELL + "#/admin/news", "admin-news", (":8766",)),
            (SHELL + "#/admin/shop-intel", "admin-shop", (":8768", "/web/admin")),
        ):
            page = open_page(browser, 1440, 900, errors, requests)
            page.goto(route, wait_until="domcontentloaded")
            if "shell.html" in route:
                page.wait_for_selector("#product-frame")
            frame = wait_frame(page, needles, timeout_ms=30000) if "shell.html" in route else page.main_frame
            if "shell.html" not in route:
                page.wait_for_selector("#admin-title", timeout=15000)
                inspect_target(report, page, page.main_frame, label, report["shots"], require_updated=False, news_view=False)
                if label == "platform-admin":
                    zh_overview = page.evaluate("() => (document.getElementById('overview-products') || document.body).innerText || ''")
                    record(
                        report,
                        "platform-admin:zh-static-entry",
                        "静态入口" in zh_overview and "端口 未配置" not in zh_overview,
                        zh_overview[:400],
                        True,
                    )
                if label == "platform-admin" and page.query_selector("#oh-locale"):
                    page.click("#oh-locale")
                    page.wait_for_timeout(250)
                    overview = page.evaluate("() => (document.getElementById('overview-products') || document.body).innerText || ''")
                    cjk = [line.strip() for line in overview.splitlines() if any("\u4e00" <= ch <= "\u9fff" for ch in line)]
                    record(report, "platform-admin:en-no-cjk-subtitle", not cjk, {"cjk": cjk[:8], "overview": overview[:400]}, True)
                    record(
                        report,
                        "platform-admin:en-static-entry",
                        "Static entry" in overview and "Not configured" not in overview,
                        overview[:400],
                        True,
                    )
                    screenshot(page, "platform-admin-en.png", report["shots"])
            elif frame is None:
                record(report, f"{label}:frame", False, f"missing frame for {route}", True)
            else:
                if label == "admin-news":
                    nested = wait_frame(page, (":8766",), timeout_ms=25000)
                    target = nested or frame
                    api_counts = assert_news_admin_overview(report, target, label)
                    inspect_target(report, page, target, label, report["shots"], require_updated=False, news_view=False)
                    admin_baseline(target, report, label, strict_admin)
                    assert_news_admin_tabs(report, page, target, report["shots"], api_counts)
                elif label == "admin-shop":
                    nested = wait_frame(page, ("/web/admin",), timeout_ms=25000)
                    target = nested or frame
                    target.wait_for_selector(".tabs [data-tab]", timeout=25000)
                    target.wait_for_function(
                        """() => (document.body && document.body.innerText || '').trim().length > 40""",
                        timeout=25000,
                    )
                    inspect_target(report, page, target, label, report["shots"], require_updated=False, news_view=False)
                    admin_baseline(target, report, label, strict_admin)
                    assert_shop_admin_tabs(report, page, target, report["shots"])
                else:
                    frame.wait_for_selector("#admin-title", timeout=15000)
                    inspect_target(report, page, frame, label, report["shots"], require_updated=False, news_view=False)
            close_page(page)

        # M1 interactions on live news + shop.
        page = open_page(browser, 1440, 900, errors, requests)
        page.goto(SHELL + "#/p/news", wait_until="domcontentloaded")
        news = wait_frame(page, ("board.html",))
        if news:
            news.wait_for_selector("#query", timeout=20000)
            before_errors = len(errors)
            news.fill("#query", "OpenAI")
            news.wait_for_timeout(300)
            group = news.query_selector("[data-group], #group-place, button:has-text('按地点'), button:has-text('By place')")
            if group:
                group.click()
                news.wait_for_timeout(200)
            page.keyboard.press("Escape")
            page.keyboard.press("j")
            page.keyboard.press("Escape")
            locale_before = news.inner_text("#oh-updated")
            if news.query_selector("#oh-locale"):
                news.click("#oh-locale")
                news.wait_for_timeout(250)
            locale_after = news.inner_text("#oh-updated")
            log = changelog_ok(page, news)
            record(report, "news-changelog-dedup", log.get("ok"), log, True)
            record(report, "news-locale-updated", not updated_empty(locale_after), {"before": locale_before, "after": locale_after}, True)
            record(report, "news-keys-pageerror", len(errors) == before_errors, errors[before_errors:], True)
            report["interactions"].append({"news_search": "OpenAI", "group_clicked": bool(group), "changelog": log})
            screenshot(page, "news-interact-1440.png", report["shots"])
        close_page(page)

        page = open_page(browser, 1440, 900, errors, requests)
        page.goto(SHELL + "#/p/shop-intel", wait_until="domcontentloaded")
        shop = wait_frame(page, (":8768",), timeout_ms=30000)
        if shop:
            shop.wait_for_selector("#kpi-strip, .oh-topbar", timeout=25000)
            shop.wait_for_function(
                """() => {
                  const stamp = ((document.querySelector('#oh-updated') || {}).textContent || '').trim();
                  return Boolean(stamp && !stamp.includes('—') && document.querySelector('#sku-table .sku-row, .sku-row, #kpi-strip button, [data-kpi]'));
                }""",
                timeout=30000,
            )
            kpi = shop.query_selector("#kpi-strip button, .kpi-strip button, [data-kpi]")
            if kpi:
                kpi.click()
                shop.wait_for_timeout(300)
            more = shop.query_selector("#filter-more")
            if more:
                more.click()
                shop.wait_for_timeout(200)
                page.keyboard.press("Escape")
            if shop.query_selector("#oh-locale"):
                shop.click("#oh-locale")
                wait_shop_ready(shop)
            updated = shop.inner_text("#oh-updated") if shop.query_selector("#oh-updated") else ""
            record(report, "shop-locale-updated", not updated_empty(updated), updated, True)
            report["interactions"].append({"shop_kpi": bool(kpi), "shop_more": bool(more), "updated": updated})
            screenshot(page, "shop-interact-1440.png", report["shots"])
        close_page(page)
        browser.close()

    hit_8767 = [url for url in requests if ":8767" in url]
    record(report, "requests-no-8767", not hit_8767, hit_8767[:8], True)
    pageerrors = [item for item in errors if item.startswith("pageerror:")]
    console_errors = [item for item in errors if item.startswith("console:")]
    record(report, "pageerror-zero", not pageerrors, pageerrors[:12], True)
    record(report, "console-error-zero", not console_errors, console_errors[:12], True)

    after = porcelain()
    dirty = {repo: {"before": before[repo], "after": after[repo]} for repo in before if before[repo] != after[repo]}
    record(report, "git-status-readonly", not dirty, dirty, True)

    report_path = SHOTS / "phase05-baseline.json"
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({
        "hard_fail": len(report["hard_fail"]),
        "baseline_fail": len(report["baseline_fail"]),
        "shots": len(report["shots"]),
        "report": str(report_path),
        "perf": report["perf"],
    }, ensure_ascii=False, indent=2))
    if report["hard_fail"]:
        print(json.dumps(report["hard_fail"], ensure_ascii=False, indent=2))
        return 1
    print("visual verify-only ok")
    print(SHOTS)
    return 0
