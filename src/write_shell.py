"""Write the self-contained product shell with the scanned registry inlined."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import check_products  # noqa: E402


def main() -> int:
    try:
        products = check_products.load_products(ROOT)
    except SystemExit as exc:
        message = exc.code
        if isinstance(message, str) and message:
            print(message, file=sys.stderr)
        return 1
    visible = [
        {
            "id": item["id"],
            "name": item["name"],
            "icon": item["icon"],
            "enabled": item["enabled"],
            "entry": item["entry"],
            "dir": item["dir"],
        }
        for item in products
        if item["enabled"]
    ]
    template = (ROOT / "src" / "shell.html").read_text(encoding="utf-8")
    payload = json.dumps(visible, ensure_ascii=False).replace("<", "\\u003c")
    if "__REGISTRY_JSON__" not in template:
        print("shell template is missing __REGISTRY_JSON__", file=sys.stderr)
        return 1
    html = template.replace("__REGISTRY_JSON__", payload)
    if "http://" in html or "https://" in html:
        print("shell would load a network URL", file=sys.stderr)
        return 1
    out = ROOT / "var" / "shell.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(html, encoding="utf-8")
    print(out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
