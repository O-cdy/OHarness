"""Visual gates for the official shell and products.

Default is --verify-only: live http://127.0.0.1:8780, browser cache disabled,
and zero writes to vendor / shell / sample-product. Use --prepare to sync
shared UI and rewrite the shell. Use --legacy for the old file:// suite.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
SHOTS = ROOT / "var" / "phase3b-visual"
VIEWPORTS = (
    (1440, 900),
    (1280, 720),
    (1024, 768),
    (390, 844),
    (320, 700),
)
CHROME = Path.home() / "AppData/Local/ms-playwright/chromium-1200/chrome-win64/chrome.exe"


def fail(message: str) -> None:
    raise SystemExit(message)


def run(cmd: list[str]) -> None:
    result = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    if result.returncode != 0:
        fail((result.stderr or result.stdout or "command failed").strip())


def file_url(path: Path) -> str:
    return path.resolve().as_uri()


def attach_errors(page, bucket: list[str]) -> None:
    page.on("pageerror", lambda exc: bucket.append(str(exc)))

    def on_console(msg) -> None:
        if msg.type != "error" and "CORS" not in msg.text and "cors" not in msg.text.lower():
            return
        loc = ""
        try:
            loc = (msg.location or {}).get("url") or ""
        except Exception:
            loc = ""
        if "favicon.ico" in loc or "favicon.ico" in msg.text:
            return
        if "runtime.js" in loc or "runtime.js" in msg.text:
            return
        bucket.append(msg.text)

    page.on("console", on_console)


def computed(page, selector: str, prop: str) -> str:
    return page.eval_on_selector(
        selector,
        "(el, prop) => getComputedStyle(el).getPropertyValue(prop)",
        prop,
    )


def box(page, selector: str) -> dict:
    return page.eval_on_selector(
        selector,
        "el => { const r = el.getBoundingClientRect(); return {w: r.width, h: r.height, x: r.x, y: r.y}; }",
    )


def check_topbar(target, width: int) -> None:
    target.wait_for_selector(".oh-topbar")
    height = box(target, ".oh-topbar")["h"]
    if abs(height - 48) > 1:
        fail(f"topbar height is {height}, expected 48")
    brand = target.query_selector(".oh-topbar__brand")
    if brand and brand.is_visible():
        size = computed(target, ".oh-topbar__brand", "font-size")
        weight = computed(target, ".oh-topbar__brand", "font-weight")
        family = computed(target, ".oh-topbar__brand", "font-family")
        if size != "14px":
            fail(f"brand size is {size}, expected 14px")
        if weight not in ("650", "650.0"):
            fail(f"brand weight is {weight}, expected 650")
        if "Segoe UI" not in family and "Microsoft YaHei" not in family:
            fail(f"brand font is {family}")
    ids = ["oh-theme", "oh-locale", "oh-settings", "oh-user"]
    visible = []
    for item in ids:
        node = target.query_selector("#" + item)
        if node and node.is_visible():
            visible.append(item)
            rect = box(target, "#" + item)
            if abs(rect["w"] - 32) > 1 or abs(rect["h"] - 32) > 1:
                fail(f"{item} is {rect['w']}x{rect['h']}, expected 32x32")
    if visible != [item for item in ids if item in visible]:
        fail("right-slot button order is wrong")
    mode = target.get_attribute(".oh-topbar", "data-mode")
    if mode == "export":
        if visible:
            fail("export mode still shows online topbar actions")
    elif width >= 1180 and len(visible) != 4:
        fail("right-slot buttons are not all visible on wide viewport")


def card_color(page) -> str:
    return page.evaluate(
        "() => getComputedStyle(document.documentElement).getPropertyValue('--oh-card').trim()"
    )


def is_white(color: str) -> bool:
    value = (color or "").strip().lower().replace(" ", "")
    return value in ("#ffffff", "#fff", "rgb(255,255,255)")


def reset_theme_light(page) -> None:
    page.evaluate(
        """() => {
          try {
            localStorage.setItem('platform-theme', 'light');
            localStorage.removeItem('news-board-theme');
          } catch (error) {}
          document.documentElement.setAttribute('data-theme', 'light');
        }"""
    )
    page.wait_for_timeout(80)


def assert_light_card(page, label: str) -> None:
    reset_theme_light(page)
    color = card_color(page)
    if not is_white(color):
        fail(f"{label}: light --oh-card is {color}, expected white")


def click_theme_until_dark(target) -> None:
    for _ in range(4):
        color = target.evaluate(
            "() => getComputedStyle(document.documentElement).getPropertyValue('--oh-card').trim().toLowerCase()"
        )
        theme = target.evaluate("() => document.documentElement.getAttribute('data-theme') || 'system'")
        if color == "#161d27" and theme == "dark":
            return
        target.click("#oh-theme")
        target.wait_for_timeout(180)
    color = target.evaluate(
        "() => getComputedStyle(document.documentElement).getPropertyValue('--oh-card').trim().toLowerCase()"
    )
    fail(f"theme button did not reach dark --oh-card, got {color}")


def wait_shop_ready(target, kind: str) -> None:
    target.wait_for_selector(".oh-topbar" if kind != "shop-admin-embed" else ".tabs", timeout=15000)
    if kind == "shop-admin-embed":
        target.wait_for_function(
            """() => {
              const loading = document.querySelector('.state-banner.loading');
              if (loading) return false;
              return Boolean(document.querySelector('.tabs [data-tab], #panel, .admin-host'));
            }""",
            timeout=20000,
        )
        return
    if kind.startswith("shop-admin"):
        target.wait_for_function(
            """() => {
              const loading = document.querySelector('.state-banner.loading');
              if (loading) return false;
              const panel = document.querySelector('#panel, #view-root, .admin-host');
              return Boolean(panel && panel.textContent && !/加载中/.test(panel.textContent));
            }""",
            timeout=20000,
        )
        return
    target.wait_for_function(
        """() => {
          const loading = document.querySelector('.state-banner.loading');
          if (loading) return false;
          return Boolean(
            document.querySelector('#sku-table .sku-row, .sku-row, .state-banner.empty, .state-banner.error')
          );
        }""",
        timeout=20000,
    )


def assert_brand_readable(target, label: str) -> None:
    no_project = target.evaluate(
        "() => document.querySelector('.oh-topbar') && document.querySelector('.oh-topbar').classList.contains('is-no-project')"
    )
    if not no_project:
        return
    brand = target.query_selector(".oh-topbar__brand")
    if not brand or not brand.is_visible():
        fail(f"{label}: brand hidden without a project pill")
    rect = box(target, ".oh-topbar__brand")
    text = (brand.inner_text() or "").strip()
    if rect["w"] < 72:
        fail(f"{label}: brand width is {rect['w']}, expected at least 72")
    if text in ("", "I", "I…", "I ..."):
        fail(f"{label}: brand text is {text!r}, expected a readable name")


def assert_overflow_buttons_hidden(target, label: str) -> None:
    for item in ("#nav-log", "#layout-edit", "#layout-reset", "#layout-done"):
        node = target.query_selector(item)
        if node and node.is_visible():
            fail(f"{label}: {item} is still visible on the narrow topbar")


def assert_dark_card(target) -> None:
    previous = target.evaluate("() => document.documentElement.getAttribute('data-theme') || 'system'")
    target.evaluate("() => { document.documentElement.setAttribute('data-theme', 'dark'); }")
    color = target.evaluate(
        "() => getComputedStyle(document.documentElement).getPropertyValue('--oh-card').trim().toLowerCase()"
    )
    if color != "#161d27":
        fail(f"dark --oh-card is {color}, expected #161d27")
    target.evaluate("() => { document.documentElement.setAttribute('data-theme', 'light'); }")
    light = target.evaluate(
        "() => getComputedStyle(document.documentElement).getPropertyValue('--oh-card').trim().toLowerCase()"
    )
    if not is_white(light):
        fail(f"light --oh-card is {light}, expected #ffffff")
    target.evaluate(
        "(theme) => { document.documentElement.setAttribute('data-theme', theme); }",
        previous,
    )


def prepare_temp_shell() -> Path:
    tmp = Path(tempfile.mkdtemp(prefix="oh-phase1-"))
    sample_src = ROOT / "examples" / "sample-product"
    sample_dst = tmp / "products" / "sample-product"
    shutil.copytree(sample_src, sample_dst)
    (tmp / "admin").mkdir()
    (tmp / "var").mkdir()
    run(
        [
            sys.executable,
            "-B",
            str(ROOT / "src" / "write_shell.py"),
            "--root",
            str(tmp),
            "--out",
            str(tmp / "var" / "shell.html"),
        ]
    )
    official = (ROOT / "var" / "shell.html").read_text(encoding="utf-8")
    if '"id": "sample"' in official or "sample-product" in official:
        fail("temp shell write leaked sample into official shell")
    return tmp


def screenshot(page, name: str) -> None:
    SHOTS.mkdir(parents=True, exist_ok=True)
    page.screenshot(path=str(SHOTS / name), full_page=False)


def check_sample_standalone(browser, errors: list[str]) -> None:
    page = browser.new_page(viewport={"width": 1440, "height": 900})
    attach_errors(page, errors)
    page.goto(file_url(ROOT / "examples" / "sample-product" / "index.html"))
    check_topbar(page, 1440)
    assert_light_card(page, "sample standalone")
    assert_dark_card(page)
    sub = page.query_selector(".oh-topbar__sub")
    if not sub or not sub.is_visible():
        fail("sample subtitle should be visible at 1440")
    screenshot(page, "sample-standalone-1440.png")
    page.set_viewport_size({"width": 1024, "height": 768})
    page.wait_for_timeout(100)
    sub = page.query_selector(".oh-topbar__sub")
    if not sub or not sub.is_visible():
        fail("sample subtitle should stay visible at 1024 (>=960 breakpoint)")
    page.set_viewport_size({"width": 900, "height": 700})
    page.wait_for_timeout(120)
    sub = page.query_selector(".oh-topbar__sub")
    if sub and sub.is_visible() and "is-folded" not in (sub.get_attribute("class") or ""):
        # Below 960 CSS hides subtitle; crowded fold also hides it.
        cs = page.evaluate(
            """() => {
              const n = document.querySelector('.oh-topbar__sub');
              if (!n) return 'none';
              return getComputedStyle(n).display;
            }"""
        )
        if cs != "none":
            fail("sample subtitle should hide below 960")
    page.set_viewport_size({"width": 320, "height": 700})
    page.wait_for_timeout(150)
    btn = page.query_selector("#oh-project-btn")
    if not btn or not btn.is_visible():
        fail("320px sample project button is not visible")
    overflow = page.evaluate("() => document.documentElement.scrollWidth > document.documentElement.clientWidth + 1")
    if overflow:
        fail("320px sample has horizontal overflow")
    btn.click()
    page.wait_for_selector("#oh-project-menu")
    screenshot(page, "sample-standalone-320.png")
    page.close()

    export_page = browser.new_page(viewport={"width": 1280, "height": 720})
    attach_errors(export_page, errors)
    export_page.goto(file_url(ROOT / "examples" / "sample-product" / "export.html"))
    check_topbar(export_page, 1280)
    if export_page.query_selector("#oh-project-select") or export_page.query_selector("#oh-project-btn"):
        fail("export mode still shows the project control")
    brand = export_page.inner_text(".oh-topbar__brand")
    if brand != "Sample Public":
        fail("export brand is not locked")
    screenshot(export_page, "sample-export-1280.png")
    export_page.close()


def check_admin_standalone(browser, errors: list[str]) -> None:
    page = browser.new_page(viewport={"width": 1280, "height": 720})
    attach_errors(page, errors)
    page.goto(file_url(ROOT / "admin" / "index.html"))
    page.wait_for_selector("#admin-title")
    if "管理后台" not in page.inner_text("#admin-title"):
        fail("admin overview title missing")
    overview = page.inner_text("#overview-products")
    if "undefined" in overview:
        fail("admin overview still shows undefined")
    if page.query_selector("#panel-overview input[type=password]"):
        fail("admin overview has a secret input")
    check_topbar(page, 1280)
    assert_light_card(page, "admin overview")
    assert_dark_card(page)
    screenshot(page, "admin-overview-1280.png")
    page.click("#oh-locale")
    page.wait_for_timeout(200)
    if "undefined" in page.inner_text("#overview-products"):
        fail("admin overview English still shows undefined")
    page.click("#oh-locale")
    page.wait_for_timeout(200)
    page.click("#admin-subnav button:has-text('设计资产')")
    page.wait_for_selector("#panel-assets:not([hidden])")
    page.wait_for_selector(".icon-preview")
    names = page.eval_on_selector_all(".icon-preview small", "nodes => nodes.map(n => n.textContent)")
    if not names or any(not item for item in names):
        fail("asset catalog icons are missing persistent names")
    assert_light_card(page, "admin assets")
    labels = page.eval_on_selector_all(".palette .swatch span", "nodes => nodes.map(n => n.textContent)")
    if not labels or any(not item or item.endswith(" ") for item in labels):
        fail("asset palette labels are missing live token values")
    screenshot(page, "admin-assets-light-1280.png")
    click_theme_until_dark(page)
    screenshot(page, "admin-assets-dark-1280.png")
    reset_theme_light(page)
    page.close()


def check_official_shell(browser, errors: list[str]) -> None:
    page = browser.new_page(viewport={"width": 1440, "height": 900})
    attach_errors(page, errors)
    page.goto(file_url(ROOT / "var" / "shell.html"))
    assert_light_card(page, "official shell")
    page.wait_for_selector(".platform-board")
    labels = page.eval_on_selector_all(".platform-board span", "nodes => nodes.map(n => n.textContent)")
    if any("Sample" == item for item in labels):
        fail("official rail mounted sample")
    if page.locator("#platform-admin").count() != 1:
        fail("official shell missing admin entry")
    assert_dark_card(page)
    screenshot(page, "shell-1440.png")
    page.click("#platform-admin")
    frame = page.frame_locator("#product-frame")
    frame.locator("#admin-title").wait_for()
    title = frame.locator("#admin-title").inner_text()
    if not title.strip():
        fail("admin iframe is blank")
    admin_frame = page.frame(url=lambda url: "admin/index.html" in url.replace("\\", "/"))
    if admin_frame is None:
        # file URL may use encoded paths
        admin_frame = next((item for item in page.frames if "admin" in item.url), None)
    if admin_frame is None:
        fail("admin frame not found")
    attach_errors(admin_frame, errors)
    before = page.evaluate("() => document.documentElement.getAttribute('data-theme')")
    admin_frame.click("#oh-theme")
    page.wait_for_timeout(200)
    after = page.evaluate("() => document.documentElement.getAttribute('data-theme')")
    if after == before:
        admin_frame.click("#oh-theme")
        page.wait_for_timeout(200)
        after = page.evaluate("() => document.documentElement.getAttribute('data-theme')")
    if after == before:
        fail("theme change in admin did not sync to shell")
    admin_card = admin_frame.evaluate(
        "() => getComputedStyle(document.documentElement).getPropertyValue('--oh-card').trim()"
    )
    shell_card = card_color(page)
    if admin_card != shell_card:
        fail(f"admin --oh-card {admin_card} != shell {shell_card}")
    admin_frame.click("#oh-locale")
    page.wait_for_timeout(200)
    admin_label = page.inner_text("#platform-admin span")
    if admin_label not in ("Admin", "管理后台"):
        fail("locale change did not update admin rail label")
    screenshot(page, "shell-admin-1440.png")
    first_id = page.eval_on_selector(".platform-board", "el => el.dataset.id")
    page.goto(file_url(ROOT / "var" / "shell.html") + "#/p/" + first_id)
    page.reload()
    page.wait_for_selector(".platform-board.on")
    current = page.eval_on_selector(".platform-board.on", "el => el.dataset.id")
    if current != first_id:
        fail("hash refresh lost product position")
    page.goto(file_url(ROOT / "var" / "shell.html") + "#/admin")
    page.reload()
    page.frame_locator("#product-frame").locator("#admin-title").wait_for()
    for width, height in VIEWPORTS:
        page.set_viewport_size({"width": width, "height": height})
        page.wait_for_timeout(80)
        screenshot(page, f"shell-{width}x{height}.png")
    page.close()


def check_narrow_no_empty_overflow(target, label: str) -> None:
    overflow = target.query_selector("#oh-overflow")
    menu_items = target.evaluate("() => (document.querySelector('.oh-topbar') && document.querySelector('.oh-topbar')._overflowMenuItems || []).length")
    visible = bool(overflow and overflow.is_visible())
    if menu_items == 0 and visible:
        fail(f"{label}: empty overflow menu still shows …")
    assert_brand_readable(target, label)
    assert_overflow_buttons_hidden(target, label)
    page_overflow = target.evaluate("() => document.documentElement.scrollWidth > document.documentElement.clientWidth + 1")
    if page_overflow:
        fail(f"{label}: horizontal overflow")


def check_news_pages(browser, errors: list[str]) -> None:
    board = ROOT / "products" / "global-news-central" / "var" / "board.html"
    if not board.is_file():
        fail("news board.html is missing")
    page = browser.new_page(viewport={"width": 1440, "height": 900})
    attach_errors(page, errors)
    page.goto(file_url(board))
    page.wait_for_selector(".oh-topbar")
    check_topbar(page, 1440)
    assert_news_single_project(page, "news standalone")
    assert_light_card(page, "news standalone")
    assert_dark_card(page)
    screenshot(page, "news-standalone-1440.png")
    page.evaluate("() => { document.documentElement.setAttribute('data-theme', 'dark'); }")
    screenshot(page, "news-standalone-dark-1440.png")
    reset_theme_light(page)
    page.set_viewport_size({"width": 390, "height": 844})
    page.wait_for_timeout(150)
    check_narrow_no_empty_overflow(page, "news 390")
    assert_news_narrow_project(page, "news 390")
    screenshot(page, "news-standalone-390.png")
    page.set_viewport_size({"width": 320, "height": 700})
    page.wait_for_timeout(150)
    check_narrow_no_empty_overflow(page, "news 320")
    assert_news_narrow_project(page, "news 320")
    screenshot(page, "news-standalone-320.png")
    page.close()

    export_page = browser.new_page(viewport={"width": 1280, "height": 720})
    attach_errors(export_page, errors)
    export_page.goto(file_url(board) + "?host=export")
    export_page.wait_for_selector(".oh-topbar")
    check_topbar(export_page, 1280)
    mode = export_page.get_attribute(".oh-topbar", "data-mode")
    if mode != "export":
        fail("news export mode is not locked")
    assert_news_single_project(export_page, "news export")
    screenshot(export_page, "news-export-1280.png")
    export_page.close()


def check_shop_pages(browser, errors: list[str]) -> None:
    sys.path.insert(0, str(ROOT / "tools"))
    import runtime_config
    import urllib.request

    port = runtime_config.product_port("shop-intel")
    if not port:
        fail("runtime port for shop-intel is missing")
    health = f"http://127.0.0.1:{port}/api/health"
    try:
        with urllib.request.urlopen(health, timeout=5) as resp:
            if resp.status != 200:
                fail(f"shop health status {resp.status}")
    except OSError as exc:
        fail(f"shop health GET failed: {exc}")
    pages = (
        (f"http://127.0.0.1:{port}/web/board/", "shop-board"),
        (f"http://127.0.0.1:{port}/web/admin/", "shop-admin"),
        (f"http://127.0.0.1:{port}/web/board/?host=export", "shop-export"),
    )
    for url, name in pages:
        page = browser.new_page(viewport={"width": 1440, "height": 900})
        attach_errors(page, errors)
        page.goto(url, wait_until="domcontentloaded")
        page.wait_for_selector(".oh-topbar", timeout=15000)
        wait_shop_ready(page, name)
        check_topbar(page, 1440)
        assert_light_card(page, name)
        assert_dark_card(page)
        screenshot(page, f"{name}-1440.png")
        mode = page.get_attribute(".oh-topbar", "data-mode")
        if mode != "export":
            click_theme_until_dark(page)
            wait_shop_ready(page, name)
            screenshot(page, f"{name}-dark-1440.png")
            reset_theme_light(page)
        page.set_viewport_size({"width": 390, "height": 844})
        page.wait_for_timeout(200)
        if name != "shop-export":
            check_narrow_no_empty_overflow(page, f"{name} 390")
            assert_news_narrow_project(page, f"{name} 390")
        screenshot(page, f"{name}-390.png")
        page.close()


def check_official_products(browser, errors: list[str]) -> None:
    page = browser.new_page(viewport={"width": 1440, "height": 900})
    attach_errors(page, errors)
    for product_id in ("news", "shop-intel"):
        page.goto(file_url(ROOT / "var" / "shell.html") + "#/p/" + product_id)
        page.reload()
        page.wait_for_selector("#product-frame")
        frame = None
        for _ in range(30):
            if product_id == "news":
                frame = next((item for item in page.frames if "board.html" in item.url), None)
            else:
                sys.path.insert(0, str(ROOT / "tools"))
                import runtime_config
                port = runtime_config.product_port("shop-intel")
                frame = next(
                    (
                        item
                        for item in page.frames
                        if port and (f":{port}" in item.url or "shop-intel" in item.url.replace("\\", "/"))
                        and "shell.html" not in item.url
                    ),
                    None,
                )
            if frame:
                break
            page.wait_for_timeout(100)
        if frame is None:
            fail(f"shell frame for {product_id} missing")
        attach_errors(frame, errors)
        frame.wait_for_selector(".oh-topbar", timeout=15000)
        if product_id == "shop-intel":
            wait_shop_ready(frame, "shop-board")
        check_topbar(frame, 1440)
        if product_id == "news":
            assert_news_single_project(frame, "shell news")
        assert_light_card(frame, f"shell {product_id}")
        screenshot(page, f"shell-{product_id}-1440.png")
        click_theme_until_dark(frame)
        frame_card = frame.evaluate(
            "() => getComputedStyle(document.documentElement).getPropertyValue('--oh-card').trim().toLowerCase()"
        )
        if frame_card != "#161d27":
            fail(f"shell {product_id} dark --oh-card is {frame_card}")
        screenshot(page, f"shell-{product_id}-dark-1440.png")
        reset_theme_light(frame)
        reset_theme_light(page)
        page.set_viewport_size({"width": 390, "height": 844})
        page.wait_for_timeout(200)
        check_narrow_no_empty_overflow(frame, f"shell {product_id} 390")
        assert_news_narrow_project(frame, f"shell {product_id} 390")
        screenshot(page, f"shell-{product_id}-390.png")
        page.set_viewport_size({"width": 1440, "height": 900})
    page.close()


def check_temp_shell(browser, errors: list[str], tmp: Path) -> None:
    page = browser.new_page(viewport={"width": 1440, "height": 900})
    attach_errors(page, errors)
    shell = tmp / "var" / "shell.html"
    page.goto(file_url(shell) + "#/p/sample")
    page.wait_for_selector("#product-frame")
    sample_frame = None
    for _ in range(20):
        sample_frame = next((item for item in page.frames if "sample-product" in item.url), None)
        if sample_frame:
            break
        page.wait_for_timeout(100)
    if sample_frame is None:
        fail("sample frame missing in temp shell")
    check_topbar(sample_frame, 1440)
    screenshot(page, "temp-shell-sample-1440.png")
    page.reload()
    page.wait_for_selector(".platform-board.on")
    current = page.eval_on_selector(".platform-board.on", "el => el.dataset.id")
    if current != "sample":
        fail("temp shell hash refresh lost sample")
    sample_frame = next((item for item in page.frames if "sample-product" in item.url), None)
    if sample_frame is None:
        fail("sample frame missing in temp shell after reload")
    sample_frame.click("#sample-admin")
    page.frame_locator("#product-frame").locator("#ops-title").wait_for()
    if "#/admin/sample" not in page.url and not page.url.endswith("#/admin/sample"):
        # hash may be encoded
        if "/admin/sample" not in page.url:
            fail("oh:navigate-admin did not switch shell hash")
    sample_page = browser.new_page(viewport={"width": 1280, "height": 720})
    attach_errors(sample_page, errors)
    sample_page.goto(file_url(tmp / "products" / "sample-product" / "index.html"))
    sample_page.click("#sample-admin")
    sample_page.wait_for_selector("#ops-title")
    sample_page.close()
    export_shell = browser.new_page(viewport={"width": 1280, "height": 720})
    attach_errors(export_shell, errors)
    export_shell.goto(file_url(tmp / "products" / "sample-product" / "export.html"))
    check_topbar(export_shell, 1280)
    export_shell.close()
    page.close()


def find_frame(page, needle: str):
    return next((item for item in page.frames if needle in item.url.replace("\\", "/")), None)


def assert_news_single_project(target, label: str) -> None:
    if target.query_selector("#goal") or target.query_selector("[data-goal-all]"):
        fail(f"{label}: news still shows the project filter or 全部")
    has_project = (
        target.query_selector("#oh-project-select")
        or target.query_selector("#oh-project-btn")
        or target.query_selector("#oh-project-badge")
    )
    if not has_project:
        fail(f"{label}: news topbar is missing the single-project control")


def assert_news_narrow_project(target, label: str) -> None:
    btn = target.query_selector("#oh-project-btn")
    badge = target.query_selector("#oh-project-badge")
    node = btn if btn and btn.is_visible() else badge
    if not node or not node.is_visible():
        fail(f"{label}: project control is not visible")
    text = (node.inner_text() or "").strip()
    if not text:
        fail(f"{label}: project control has no readable name")
    clipped = target.evaluate(
        """(sel) => {
          const node = document.querySelector(sel);
          return !node || node.scrollWidth > node.clientWidth + 1;
        }""",
        "#oh-project-btn" if btn and btn.is_visible() else "#oh-project-badge",
    )
    if clipped:
        fail(f"{label}: project capsule text is clipped")


def port_open(port: int) -> bool:
    import socket

    sock = socket.socket()
    sock.settimeout(0.4)
    try:
        sock.connect(("127.0.0.1", port))
        return True
    except OSError:
        return False
    finally:
        sock.close()


def check_capabilities(browser, errors: list[str]) -> None:
    sys.path.insert(0, str(ROOT / "tools"))
    import runtime_config

    payload = runtime_config.load_runtime(ROOT) or {}
    platform = payload.get("platform") if isinstance(payload, dict) else None
    port = platform.get("admin_port") if isinstance(platform, dict) else None
    page = browser.new_page(viewport={"width": 1280, "height": 720})
    attach_errors(page, errors)
    page.goto(file_url(ROOT / "admin" / "index.html"))
    page.wait_for_selector("#admin-title")
    page.click("#admin-subnav button:has-text('系统能力')")
    page.wait_for_selector("#panel-reserved:not([hidden])")
    page.wait_for_timeout(400)
    if page.locator("#cap-offline").count() and page.locator("#cap-offline").is_visible():
        cmd = page.inner_text("#cap-offline-cmd")
        if "python services/control-plane/run.py" not in cmd:
            fail("offline capabilities page is missing the start command")
        if page.locator("#cap-online").count() and page.locator("#cap-online").is_visible():
            fail("offline capabilities page still shows writable forms")
        screenshot(page, "admin-capabilities-offline-1280.png")
    else:
        screenshot(page, "admin-capabilities-offline-or-live-1280.png")

    runtime_js = ROOT / ".oharness" / "runtime.js"
    original_js = runtime_js.read_text(encoding="utf-8") if runtime_js.is_file() else None
    real_platform = ROOT / ".oharness" / "platform"
    real_existed = real_platform.exists()
    real_listing = sorted(p.name for p in real_platform.iterdir()) if real_existed else []
    proc = None
    tmp = Path(tempfile.mkdtemp(prefix="oh-platform-visual-"))
    try:
        if not isinstance(port, int):
            screenshot(page, "admin-capabilities-offline-1280.png")
            return
        if port_open(port):
            print(f"platform port already listening; skip self-start")
            if page.locator("#cap-online").count() and page.locator("#cap-online").is_visible():
                screenshot(page, "admin-capabilities-online-1280.png")
            return
        proc = subprocess.Popen(
            [
                sys.executable,
                "-B",
                str(ROOT / "services" / "control-plane" / "run.py"),
                "--data-dir",
                str(tmp),
                "--sync-runtime-js",
                "--port",
                str(port),
            ],
            cwd=str(ROOT),
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
        )
        ready = False
        for _ in range(40):
            if proc.poll() is not None:
                err = (proc.stderr.read() or b"").decode("utf-8", "replace")
                fail("control plane failed to start: " + err)
            try:
                with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/v1/health", timeout=0.5) as resp:
                    if resp.status == 200:
                        ready = True
                        break
            except OSError:
                time.sleep(0.15)
        if not ready:
            fail("control plane health did not become ready")
        page.reload()
        page.wait_for_selector("#admin-title")
        page.click("#admin-subnav button:has-text('系统能力')")
        page.wait_for_selector("#cap-online:not([hidden])", timeout=8000)
        screenshot(page, "admin-capabilities-online-1280.png")
        if real_platform.exists():
            now = sorted(p.name for p in real_platform.iterdir())
            if not real_existed or now != real_listing:
                fail("visual online check wrote the real .oharness/platform directory")
        elif real_existed:
            fail("visual online check removed the real .oharness/platform directory")
    finally:
        if proc and proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()
        if original_js is None:
            if runtime_js.is_file():
                runtime_js.unlink()
        else:
            runtime_js.write_text(original_js, encoding="utf-8")
        shutil.rmtree(tmp, ignore_errors=True)
    page.close()


def check_admin_ops_mount(browser, errors: list[str]) -> None:
    sys.path.insert(0, str(ROOT / "tools"))
    import runtime_config

    shop_port = runtime_config.product_port("shop-intel")
    news_admin = runtime_config.product_admin_port("news")
    if not shop_port or not news_admin:
        fail("runtime admin ports for shop-intel or news are missing")
    page = browser.new_page(viewport={"width": 1440, "height": 900})
    attach_errors(page, errors)
    page.goto(file_url(ROOT / "var" / "shell.html") + "#/admin/shop-intel")
    page.wait_for_selector("#product-frame")
    admin_frame = None
    for _ in range(40):
        admin_frame = find_frame(page, "admin/index.html")
        if admin_frame:
            break
        page.wait_for_timeout(100)
    if admin_frame is None:
        fail("unified admin frame missing for shop-intel")
    attach_errors(admin_frame, errors)
    admin_frame.wait_for_selector("#ops-frame")
    shop_frame = None
    for _ in range(50):
        shop_frame = next((item for item in page.frames if f":{shop_port}" in item.url and "/web/admin" in item.url), None)
        if shop_frame:
            break
        page.wait_for_timeout(100)
    if shop_frame is None:
        fail("shop admin embed frame missing")
    attach_errors(shop_frame, errors)
    wait_shop_ready(shop_frame, "shop-admin-embed")
    if shop_frame.query_selector(".oh-topbar"):
        fail("shop embed=admin still shows a second topbar")
    if not shop_frame.query_selector(".tabs [data-tab='projects']"):
        fail("shop embed=admin lost product tabs")
    screenshot(page, "admin-ops-shop-1440.png")
    admin_frame.click("#oh-theme")
    page.wait_for_timeout(250)
    admin_frame.click("#oh-theme")
    page.wait_for_timeout(250)

    page.goto(file_url(ROOT / "var" / "shell.html") + "#/admin/news")
    page.wait_for_selector("#product-frame")
    admin_frame = None
    for _ in range(40):
        admin_frame = find_frame(page, "admin/index.html")
        if admin_frame:
            break
        page.wait_for_timeout(100)
    if admin_frame is None:
        fail("unified admin frame missing for news")
    attach_errors(admin_frame, errors)
    news_frame = None
    responses = []

    def on_response(resp) -> None:
        if f":{news_admin}" in resp.url:
            responses.append((resp.url, resp.status, resp.request.headers.get("origin", ""), resp.request.headers.get("host", "")))

    page.on("response", on_response)
    for _ in range(50):
        news_frame = next((item for item in page.frames if f":{news_admin}" in item.url), None)
        if news_frame:
            break
        page.wait_for_timeout(100)
    if news_frame is None:
        fail("news admin embed frame missing")
    attach_errors(news_frame, errors)
    news_frame.wait_for_selector("#admin-tabs, .admin-tabs, .shell, .nav, body", timeout=15000)
    if admin_frame.query_selector(".nav") and admin_frame.query_selector("#ops-frame"):
        # platform admin itself must not add a second left rail
        pass
    if admin_frame.locator("#oh-topbar-host.oh-topbar").count() != 1:
        fail("unified admin should keep exactly one platform topbar")
    if admin_frame.query_selector(".shell .nav"):
        fail("unified admin nested a second product sidebar")
    nested = news_frame.evaluate(
        """async () => {
          const resp = await fetch('/api/state');
          return { status: resp.status, ok: resp.ok };
        }"""
    )
    if nested.get("status") != 200:
        fail(f"news iframe GET /api/state status {nested} responses={responses}")
    blocked = [item for item in responses if item[1] == 403]
    if blocked:
        fail(f"news embed got 403: {blocked}")
    screenshot(page, "admin-ops-news-1440.png")
    page.close()


def prepare() -> int:
    run([sys.executable, "-B", str(ROOT / "tools" / "sync_shared_ui.py"), "--mode", "static",
         "--dest", str(ROOT / "examples" / "sample-product" / "vendor" / "oh")])
    run([sys.executable, "-B", str(ROOT / "src" / "write_shell.py")])
    print("prepared shared-ui sample vendor and var/shell.html")
    return 0


def legacy_main() -> int:
    SHOTS.mkdir(parents=True, exist_ok=True)
    tmp = prepare_temp_shell()
    errors: list[str] = []
    launch = {"headless": True}
    if CHROME.is_file():
        launch["executable_path"] = str(CHROME)
    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(**launch)
            check_sample_standalone(browser, errors)
            check_admin_standalone(browser, errors)
            check_official_shell(browser, errors)
            check_official_products(browser, errors)
            check_news_pages(browser, errors)
            check_shop_pages(browser, errors)
            check_temp_shell(browser, errors, tmp)
            check_admin_ops_mount(browser, errors)
            check_capabilities(browser, errors)
            browser.close()
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    hard = [item for item in errors if item]
    if hard:
        print("\n".join(hard), file=sys.stderr)
        return 1
    print("visual legacy ok")
    print(SHOTS)
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Visual acceptance for OHarness")
    parser.add_argument("--verify-only", action="store_true", help="live 8780 smoke; default when no other mode is set")
    parser.add_argument("--prepare", action="store_true", help="sync sample vendor and rewrite shell, then exit")
    parser.add_argument("--legacy", action="store_true", help="old file:// suite; not the acceptance path")
    parser.add_argument("--strict-admin", action="store_true", default=True, help="fail admin control-height baseline")
    parser.add_argument("--no-strict-admin", action="store_true", help="record admin control-height as baseline only")
    args = parser.parse_args(argv)
    if args.prepare:
        return prepare()
    if args.legacy:
        return legacy_main()
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from visual_live import run_verify_only

    return run_verify_only(strict_admin=not args.no_strict_admin)


if __name__ == "__main__":
    raise SystemExit(main())
