"""Write the self-contained product shell with the scanned registry inlined."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import check_products  # noqa: E402
import runtime_config  # noqa: E402
import sync_admin_kit  # noqa: E402
import sync_shared_ui  # noqa: E402


def posix_rel(target: Path, start: Path) -> str:
    return Path(os_relpath(target, start)).as_posix()


def os_relpath(target: Path, start: Path) -> str:
    import os

    return os.path.relpath(target, start)


def sorted_enabled(products: list[dict]) -> list[dict]:
    def key(item: dict):
        order = item.get("order")
        has_order = isinstance(order, int)
        return (0 if has_order else 1, order if has_order else 0, item["dir"])

    return sorted((item for item in products if item["enabled"]), key=key)


def visible_record(item: dict) -> dict:
    record = {
        "id": item["id"],
        "name": item["name"],
        "icon": item["icon"],
        "enabled": item["enabled"],
        "entry": item["entry"],
        "dir": item["dir"],
    }
    for key in ("subtitle", "admin_entry", "order", "version", "names"):
        if key in item:
            record[key] = item[key]
    return record


def fill_assets(template: str, css: str, iife: str) -> str:
    if "__OH_CSS__" not in template or "__OH_IIFE__" not in template:
        raise ValueError("template is missing asset placeholders")
    html = template.replace("__OH_CSS__", css).replace("__OH_IIFE__", iife)
    if "http://" in html or "https://" in html:
        raise ValueError("output would load a network URL")
    return html


def write_admin(root: Path, css: str, iife: str, registry_json: str, products_base: str) -> Path:
    template = (ROOT / "src" / "admin.html").read_text(encoding="utf-8")
    html = fill_assets(template, css, iife)
    replacements = {
        "__REGISTRY_JSON__": registry_json,
        "__PRODUCTS_BASE__": json.dumps(products_base),
    }
    for token, value in replacements.items():
        if token not in html:
            raise ValueError("admin template is missing " + token)
        html = html.replace(token, value)
    if "http://" in html or "https://" in html:
        raise ValueError("admin output would load a network URL")
    if "8766" in html or "8768" in html or "8790" in html:
        raise ValueError("admin output writes a local runtime port")
    out = root / "admin" / "index.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(html, encoding="utf-8")
    return out


def main() -> int:
    parser = argparse.ArgumentParser(description="Write the product shell")
    parser.add_argument("--root", type=Path, default=None)
    parser.add_argument("--out", type=Path, default=None)
    args = parser.parse_args()
    scan_root = ROOT if args.root is None else args.root.resolve()
    out = (scan_root / "var" / "shell.html") if args.out is None else args.out.resolve()
    official_out = (ROOT / "var" / "shell.html").resolve()
    try:
        products = check_products.load_products(scan_root)
        css = sync_shared_ui.pack_css(ROOT)
        iife = sync_shared_ui.pack_iife(ROOT)
        admin_css = css + "\n/* admin-kit */\n" + sync_admin_kit.pack_css(ROOT)
        admin_iife = iife + "\n" + sync_admin_kit.pack_iife(ROOT)
    except SystemExit as exc:
        message = exc.code
        if isinstance(message, str) and message:
            print(message, file=sys.stderr)
        return 1
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    visible = [visible_record(item) for item in sorted_enabled(products)]
    if out == official_out:
        if any(item.get("id") == "sample" or item.get("dir") == "sample-product" for item in visible):
            print("official shell must not mount examples/sample-product", file=sys.stderr)
            return 1
        if scan_root != ROOT:
            print("official shell output requires the platform root", file=sys.stderr)
            return 1
    template = (ROOT / "src" / "shell.html").read_text(encoding="utf-8")
    payload = json.dumps(visible, ensure_ascii=False).replace("<", "\\u003c")
    products_base = posix_rel(scan_root / "products", out.parent)
    admin_href = posix_rel(scan_root / "admin" / "index.html", out.parent)
    runtime_ports = {}
    try:
        mapped = runtime_config.runtime_js_payload(ROOT)
        runtime_ports = {
            key: value["port"]
            for key, value in mapped.items()
            if key != "platform" and isinstance(value.get("port"), int)
        }
        if scan_root == ROOT:
            runtime_config.write_runtime_js(ROOT)
    except Exception as exc:
        print("runtime config is invalid: " + str(exc), file=sys.stderr)
        return 1
    replacements = {
        "__REGISTRY_JSON__": payload,
        "__PRODUCTS_BASE__": json.dumps(products_base),
        "__ADMIN_HREF__": json.dumps(admin_href),
        "__RUNTIME_PORTS__": json.dumps(runtime_ports, ensure_ascii=False),
    }
    for token in replacements:
        if token not in template:
            print("shell template is missing " + token, file=sys.stderr)
            return 1
    try:
        html = fill_assets(template, css, iife)
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    for token, value in replacements.items():
        html = html.replace(token, value)
    if "http://" in html or "https://" in html:
        print("shell would load a network URL", file=sys.stderr)
        return 1
    admin_products_base = posix_rel(scan_root / "products", scan_root / "admin")
    write_admin(scan_root, admin_css, admin_iife, payload, admin_products_base)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(html, encoding="utf-8")
    print(out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
