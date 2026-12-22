"""Copy or pack shared UI assets. Stdlib only. No Node toolchain."""

from __future__ import annotations

import argparse
import re
import shutil
import sys
from pathlib import Path

MODULE_ORDER = (
    "icons.js",
    "i18n.js",
    "topbar.js",
    "delta-badge.js",
    "info-tip.js",
    "pagination-bar.js",
)
CSS_ORDER = (
    "tokens.css",
    "layout.css",
    "topbar.css",
    "primitives.css",
    "kpi-card.css",
    "rank-list.css",
    "delta-badge.css",
    "info-tip.css",
    "pagination-bar.css",
)
SERVICE_FILES = (
    "icons.js",
    "i18n.js",
    "topbar.js",
    "delta-badge.js",
    "info-tip.js",
    "pagination-bar.js",
    "layout.css",
    "topbar.css",
    "primitives.css",
    "kpi-card.css",
    "rank-list.css",
    "delta-badge.css",
    "info-tip.css",
    "pagination-bar.css",
)
FORBIDDEN = (
    (re.compile(r"\bimport\s*\("), "dynamic import()"),
    (re.compile(r"\bexport\s*\*"), "export *"),
    (re.compile(r"\bexport\s+default\b"), "export default"),
)
IMPORT_RE = re.compile(
    r'^import\s*\{\s*([^}]+)\s*\}\s*from\s*["\']\./([^"\']+\.js)["\']\s*;?\s*$'
)
EXPORT_LIST_RE = re.compile(r"^export\s*\{\s*([^}]+)\s*\}\s*;?\s*$")
EXPORT_DECL_RE = re.compile(r"^export\s+(const|function|let|var)\s+([A-Za-z_$][\w$]*)")
TOP_DECL_RE = re.compile(
    r"^(?:export\s+)?(?:async\s+)?(?:function|const|let|var|class)\s+([A-Za-z_$][\w$]*)"
)
PUBLIC_API = (
    "ICONS",
    "iconHtml",
    "OH_I18N",
    "ohReadLocale",
    "ohT",
    "mountOhTopbar",
    "applyTheme",
    "applyLocale",
    "readTheme",
    "readLocale",
    "isEmbedded",
    "formatDeltaBadge",
    "renderDeltaBadge",
    "mountInfoTip",
    "setInfoTipText",
    "renderPaginationBar",
)


def platform_root() -> Path:
    return Path(__file__).resolve().parents[1]


def fail(message: str) -> None:
    raise SystemExit(message)


def shared_dir(root: Path) -> Path:
    return root / "packages" / "shared-ui"


def tokens_css(root: Path) -> Path:
    return root / "packages" / "design-tokens" / "tokens.css"


def strip_comments(text: str) -> str:
    text = re.sub(r"/\*[\s\S]*?\*/", "", text)
    lines = []
    for line in text.splitlines():
        if "//" in line:
            in_str = False
            quote = ""
            out = []
            i = 0
            while i < len(line):
                ch = line[i]
                if in_str:
                    out.append(ch)
                    if ch == "\\" and i + 1 < len(line):
                        out.append(line[i + 1])
                        i += 2
                        continue
                    if ch == quote:
                        in_str = False
                    i += 1
                    continue
                if ch in "\"'`":
                    in_str = True
                    quote = ch
                    out.append(ch)
                    i += 1
                    continue
                if ch == "/" and i + 1 < len(line) and line[i + 1] == "/":
                    break
                out.append(ch)
                i += 1
            line = "".join(out)
        lines.append(line)
    return "\n".join(lines)


def declared_names(text: str) -> list[str]:
    names = []
    for raw in text.splitlines():
        line = raw.strip()
        match = TOP_DECL_RE.match(line)
        if match:
            names.append(match.group(1))
    return names


def scan_module(name: str, text: str) -> tuple[list[str], list[str]]:
    code = strip_comments(text)
    for pattern, label in FORBIDDEN:
        if pattern.search(code):
            fail(f"{name}: forbidden {label}")
    imports = []
    exports = []
    leftover_import = False
    leftover_export = False
    for raw in code.splitlines():
        line = raw.strip()
        if not line:
            continue
        imported = IMPORT_RE.match(line)
        if imported:
            source = imported.group(2)
            if source not in MODULE_ORDER:
                fail(f"{name}: import from unregistered module {source}")
            imports.append(source)
            continue
        exported = EXPORT_LIST_RE.match(line)
        if exported:
            for part in exported.group(1).split(","):
                token = part.strip().split(" as ")[0].strip()
                if token:
                    exports.append(token)
            continue
        decl = EXPORT_DECL_RE.match(line)
        if decl:
            exports.append(decl.group(2))
            continue
        if line.startswith("import ") or line.startswith("import{"):
            leftover_import = True
        if line.startswith("export "):
            leftover_export = True
    if leftover_import:
        fail(f"{name}: import is outside the static subset")
    if leftover_export:
        fail(f"{name}: export is outside the static subset")
    return imports, exports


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


def load_modules(root: Path) -> dict[str, str]:
    folder = shared_dir(root)
    missing = [name for name in MODULE_ORDER if not (folder / name).is_file()]
    if missing:
        fail("missing shared modules: " + ", ".join(missing))
    extra = sorted(
        path.name
        for path in folder.glob("*.js")
        if path.name not in MODULE_ORDER
    )
    if extra:
        fail("unregistered shared modules: " + ", ".join(extra))
    return {name: (folder / name).read_text(encoding="utf-8") for name in MODULE_ORDER}


def pack_iife(root: Path) -> str:
    modules = load_modules(root)
    seen: dict[str, str] = {}
    provided: set[str] = set()
    chunks = []
    for index, name in enumerate(MODULE_ORDER):
        text = modules[name]
        imports, exports = scan_module(name, text)
        for source in imports:
            if source not in provided:
                fail(f"{name}: depends on {source} which is not earlier in pack order")
            if MODULE_ORDER.index(source) >= index:
                fail(f"{name}: import order is not satisfied for {source}")
        for symbol in declared_names(strip_comments(text)):
            owner = seen.get(symbol)
            if owner and owner != name:
                fail(f"duplicate top-level symbol {symbol} in {owner} and {name}")
            seen[symbol] = name
        provided.add(name)
        chunks.append(f"/* {name} */\n" + rewrite_module(text))
    body = "\n".join(chunks)
    leftover = strip_comments(body)
    for raw in leftover.splitlines():
        line = raw.strip()
        if line.startswith("import ") or line.startswith("export "):
            fail("packed IIFE still contains import or export")
    if "import()" in leftover or "export *" in leftover:
        fail("packed IIFE still contains import() or export *")
    assign = ",\n    ".join(f"{name}: {name}" for name in PUBLIC_API)
    return (
        "(function (global) {\n"
        '"use strict";\n'
        f"{body}\n"
        "  global.OHShared = {\n"
        f"    {assign}\n"
        "  };\n"
        "})(typeof window !== \"undefined\" ? window : globalThis);\n"
    )


def pack_css(root: Path) -> str:
    parts = []
    mapping = {
        "tokens.css": tokens_css(root),
        "layout.css": shared_dir(root) / "layout.css",
        "topbar.css": shared_dir(root) / "topbar.css",
        "primitives.css": shared_dir(root) / "primitives.css",
        "kpi-card.css": shared_dir(root) / "kpi-card.css",
        "rank-list.css": shared_dir(root) / "rank-list.css",
        "delta-badge.css": shared_dir(root) / "delta-badge.css",
        "info-tip.css": shared_dir(root) / "info-tip.css",
        "pagination-bar.css": shared_dir(root) / "pagination-bar.css",
    }
    for name in CSS_ORDER:
        path = mapping[name]
        if not path.is_file():
            fail(f"missing stylesheet {name}")
        parts.append(f"/* {name} */\n" + path.read_text(encoding="utf-8").rstrip() + "\n")
    return "\n".join(parts)


def write_static(root: Path, dest: Path) -> tuple[Path, Path]:
    dest.mkdir(parents=True, exist_ok=True)
    iife = dest / "oh-shared.iife.js"
    css = dest / "oh-shared.css"
    iife.write_text(pack_iife(root), encoding="utf-8")
    css.write_text(pack_css(root), encoding="utf-8")
    return iife, css


def copy_service(root: Path, dest: Path) -> None:
    dest.mkdir(parents=True, exist_ok=True)
    folder = shared_dir(root)
    for name in SERVICE_FILES:
        src = folder / name
        if not src.is_file():
            fail(f"missing {name}")
        shutil.copy2(src, dest / name)
    tokens = tokens_css(root)
    if not tokens.is_file():
        fail("missing tokens.css")
    shutil.copy2(tokens, dest / "tokens.css")


def scan_static_output(iife_text: str) -> list[str]:
    errors = []
    code = strip_comments(iife_text)
    for raw in code.splitlines():
        line = raw.strip()
        if line.startswith("import ") or line.startswith("export "):
            errors.append("static output still contains import or export")
            break
    if "import()" in code or "export *" in code:
        errors.append("static output still contains import() or export *")
    if "window.OHShared" not in iife_text and "global.OHShared" not in iife_text:
        errors.append("static output does not assign OHShared")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description="Sync or pack shared UI assets")
    parser.add_argument("--mode", choices=("service", "static"), required=True)
    parser.add_argument("--dest", type=Path, default=None)
    parser.add_argument("--root", type=Path, default=None)
    args = parser.parse_args()
    root = platform_root() if args.root is None else args.root.resolve()
    try:
        if args.mode == "service":
            dest = args.dest or (root / "web" / "vendor" / "oh")
            copy_service(root, dest.resolve())
            print(dest.resolve())
            return 0
        dest = args.dest or (shared_dir(root) / "dist")
        iife, css = write_static(root, dest.resolve())
        errors = scan_static_output(iife.read_text(encoding="utf-8"))
        if errors:
            print("\n".join(errors), file=sys.stderr)
            return 1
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
