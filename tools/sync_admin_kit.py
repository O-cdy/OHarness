"""Copy or pack admin-kit assets. Stdlib only. No Node toolchain."""

from __future__ import annotations

import argparse
import re
import shutil
import sys
from pathlib import Path

MODULE_ORDER = (
    "dom.js",
    "http.js",
    "query-state.js",
    "page-frame.js",
    "state-banner.js",
    "pagination.js",
    "format-time.js",
    "status-badge.js",
    "format-error.js",
    "table.js",
    "toast.js",
    "confirm-dialog.js",
    "side-drawer.js",
)
SERVICE_FILES = MODULE_ORDER + ("page-frame.css",)
IMPORT_RE = re.compile(
    r'^import\s*\{\s*([^}]+)\s*\}\s*from\s*["\']\./([^"\']+\.js)["\']\s*;?\s*$'
)
EXPORT_LIST_RE = re.compile(r"^export\s*\{\s*([^}]+)\s*\}\s*;?\s*$")
EXPORT_DECL_RE = re.compile(r"^export\s+(const|function|let|var|async function)\s+([A-Za-z_$][\w$]*)")
PUBLIC_API = (
    "el",
    "text",
    "clear",
    "attr",
    "apiFetch",
    "abortAll",
    "fetchJsonTimeout",
    "readQuery",
    "pick",
    "writeQuery",
    "bindScrollRoot",
    "createPageFrame",
    "renderStateBanner",
    "renderPagination",
    "openSideDrawer",
    "closeSideDrawer",
    "showToast",
    "confirmDialog",
    "formatBeijingTime",
    "statusLabel",
    "statusBadge",
    "formatUserError",
    "bindTableSelection",
    "syncBatchBar",
    "renderRowActions",
    "bindDrawerValidation",
)


def platform_root() -> Path:
    return Path(__file__).resolve().parents[1]


def fail(message: str) -> None:
    raise SystemExit(message)


def kit_dir(root: Path) -> Path:
    return root / "packages" / "admin-kit" / "src"


def rewrite_module(text: str) -> str:
    out = []
    for raw in text.splitlines():
        stripped = raw.strip()
        if IMPORT_RE.match(stripped) or EXPORT_LIST_RE.match(stripped):
            continue
        if stripped.startswith("export "):
            raw = raw.replace("export ", "", 1)
        out.append(raw)
    return "\n".join(out).rstrip() + "\n"


def pack_iife(root: Path) -> str:
    folder = kit_dir(root)
    chunks = []
    for name in MODULE_ORDER:
        path = folder / name
        if not path.is_file():
            fail(f"missing admin-kit module {name}")
        text = path.read_text(encoding="utf-8")
        for raw in text.splitlines():
            line = raw.strip()
            if line.startswith("import ") and not IMPORT_RE.match(line):
                fail(f"{name}: import is outside the static subset")
            imported = IMPORT_RE.match(line)
            if imported and imported.group(2) not in MODULE_ORDER:
                fail(f"{name}: import from unregistered module {imported.group(2)}")
        chunks.append(f"/* {name} */\n" + rewrite_module(text))
    body = "\n".join(chunks)
    leftover = body
    seen = {}
    decl = re.compile(r"^(?:async\s+)?(?:function|const|let|var|class)\s+([A-Za-z_$][\w$]*)")
    for raw in leftover.splitlines():
        line = raw.strip()
        if line.startswith("import ") or line.startswith("export "):
            fail("packed admin-kit IIFE still contains import or export")
        if raw[:1] in (" ", "\t"):
            continue
        matched = decl.match(raw)
        if matched:
            name = matched.group(1)
            if name in seen:
                fail(f"packed admin-kit IIFE redeclares {name}")
            seen[name] = True
    assign = ",\n    ".join(f"{name}: {name}" for name in PUBLIC_API)
    return (
        "(function (global) {\n"
        '"use strict";\n'
        f"{body}\n"
        "  global.OHAdminKit = {\n"
        f"    {assign}\n"
        "  };\n"
        "})(typeof window !== \"undefined\" ? window : globalThis);\n"
    )


def pack_css(root: Path) -> str:
    path = kit_dir(root) / "page-frame.css"
    if not path.is_file():
        fail("missing admin-kit page-frame.css")
    return path.read_text(encoding="utf-8")


def write_static(root: Path, dest: Path) -> tuple[Path, Path]:
    dest.mkdir(parents=True, exist_ok=True)
    iife = dest / "oh-admin-kit.iife.js"
    css = dest / "oh-admin-kit.css"
    iife.write_text(pack_iife(root), encoding="utf-8")
    css.write_text(pack_css(root), encoding="utf-8")
    return iife, css


def copy_service(root: Path, dest: Path) -> None:
    dest.mkdir(parents=True, exist_ok=True)
    folder = kit_dir(root)
    for name in SERVICE_FILES:
        src = folder / name
        if not src.is_file():
            fail(f"missing {name}")
        shutil.copy2(src, dest / name)


def main() -> int:
    parser = argparse.ArgumentParser(description="Sync or pack admin-kit assets")
    parser.add_argument("--mode", choices=("service", "static"), required=True)
    parser.add_argument("--dest", type=Path, default=None)
    parser.add_argument("--root", type=Path, default=None)
    args = parser.parse_args()
    root = platform_root() if args.root is None else args.root.resolve()
    try:
        if args.mode == "service":
            dest = args.dest or (root / "web" / "vendor" / "oh-admin-kit")
            copy_service(root, dest.resolve())
            print(dest.resolve())
            return 0
        dest = args.dest or (root / "packages" / "admin-kit" / "dist")
        iife, css = write_static(root, dest.resolve())
        print(iife)
        print(css)
        return 0
    except SystemExit as exc:
        message = exc.code
        if isinstance(message, str) and message:
            print(message, file=sys.stderr)
            return 1
        return 1 if message else 0


if __name__ == "__main__":
    raise SystemExit(main())
