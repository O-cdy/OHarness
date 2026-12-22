"""Check product records under products/ and the entry path rules."""

from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path

from jsonschema import Draft202012Validator
from jsonschema.exceptions import ValidationError

import sync_admin_kit
import sync_shared_ui

FORBIDDEN_ENTRY_TEXT = ("OHarness", "Global News Central")
OH_OVERRIDE_RE = re.compile(
    r"\.(?:oh-topbar|oh-icon-btn|oh-prefs|oh-overflow|oh-project|oh-seg|oh-segmented|oh-density-seg|oh-pill|oh-card|oh-table|oh-field|oh-btn|oh-toast|oh-board-canvas|oh-admin-canvas|oh-full-bleed|oh-kpi-card|oh-kpi-label|oh-kpi-value|oh-kpi-hint|oh-kpi-visual|oh-rank-list|oh-rank-row|oh-rank-value|oh-delta-badge|oh-infotip|oh-pagination-bar|oh-pager-inner)(?:[_-][A-Za-z0-9_-]+)?\b"
)
SHARED_CSS_NAMES = {
    "layout.css",
    "oh-shared.css",
    "topbar.css",
    "primitives.css",
    "tokens.css",
    "kpi-card.css",
    "rank-list.css",
    "delta-badge.css",
    "info-tip.css",
    "pagination-bar.css",
}
CSS_COMMENT_RE = re.compile(r"/\*.*?\*/", re.S)
PASS_SAMPLES = ("var/board.html", "index.html", "dist/app.html")
FAIL_SAMPLES = (
    "/var/board.html",
    "\\var\\board.html",
    "C:/board.html",
    "D:\\board.html",
    "file:///board.html",
    "http://127.0.0.1/a.html",
    "https://example.com/a.html",
    "../var/board.html",
    "var/../../board.html",
    "./var/board.html",
    "Global News Central/var/board.html",
    "",
    "OHarness/var/board.html",
)
SAMPLE_LABEL = "examples/sample-product"
SAMPLE_VENDOR = (
    "vendor/oh/oh-shared.iife.js",
    "vendor/oh/oh-shared.css",
)


def platform_root() -> Path:
    return Path(__file__).resolve().parents[1]


def schema() -> dict:
    path = platform_root() / "packages" / "contract" / "product.schema.json"
    return json.loads(path.read_text(encoding="utf-8"))


def entry_allowed(entry: str, pattern: str) -> bool:
    if any(token in entry for token in FORBIDDEN_ENTRY_TEXT):
        return False
    return re.fullmatch(pattern, entry) is not None


def known_icons(root: Path) -> set[str]:
    block = re.search(
        r"export const ICONS = \{([\s\S]*?)\n\};",
        (root / "packages" / "shared-ui" / "icons.js").read_text(encoding="utf-8"),
    )
    if not block:
        return set()
    found = set()
    for groups in re.findall(
        r"""^\s*(?:"([^"]+)"|'([^']+)'|([A-Za-z0-9_-]+))\s*:""",
        block.group(1),
        re.M,
    ):
        found.add(next(item for item in groups if item))
    return found


def check_known_icons(root: Path) -> list[str]:
    drawn = known_icons(root)
    missing = [name for name in ("news", "shop-intel", "about", "admin", "back") if name not in drawn]
    if missing:
        return ["icons.js is missing icons: " + ", ".join(missing)]
    if "settings" in drawn and "about" in drawn:
        text = (root / "packages" / "shared-ui" / "icons.js").read_text(encoding="utf-8")
        if "about: ABOUT_ICON" not in text or "admin: ADMIN_ICON" not in text:
            return ["about and admin icons must stay distinct"]
    return []


def check_samples(pattern: str) -> list[str]:
    errors = []
    for sample in PASS_SAMPLES:
        if not entry_allowed(sample, pattern):
            errors.append(f"should pass: {sample}")
    for sample in FAIL_SAMPLES:
        if entry_allowed(sample, pattern):
            errors.append(f"should reject: {sample}")
    return errors


def check_schema_rules() -> list[str]:
    validator = Draft202012Validator(schema())
    good = {
        "id": "news",
        "name": "Global News Central",
        "icon": "news",
        "enabled": True,
        "entry": "var/board.html",
        "version": "1",
    }
    errors = []
    try:
        validator.validate(good)
    except ValidationError as exc:
        return [f"valid record rejected: {exc.message}"]
    optional = dict(good)
    optional.update({"subtitle": "Board", "admin_entry": "admin.html", "order": 2})
    try:
        validator.validate(optional)
    except ValidationError as exc:
        errors.append(f"optional fields rejected: {exc.message}")
    named = dict(good)
    named["names"] = {"zh": "新闻中心", "en": "Intelligence Central"}
    try:
        validator.validate(named)
    except ValidationError as exc:
        errors.append(f"names field rejected: {exc.message}")
    bad_names = dict(good)
    bad_names["names"] = {"zh": "", "fr": "News"}
    try:
        validator.validate(bad_names)
    except ValidationError:
        pass
    else:
        errors.append("invalid names was accepted")
    for key in list(good):
        bad = dict(good)
        del bad[key]
        try:
            validator.validate(bad)
        except ValidationError:
            continue
        errors.append(f"missing {key} was accepted")
    extra = dict(good)
    extra["shell"] = "no"
    try:
        validator.validate(extra)
    except ValidationError:
        pass
    else:
        errors.append("extra field was accepted")
    return errors


def read_product_record(path: Path, dirname: str) -> tuple[object, str | None]:
    raw = path.read_bytes()
    if raw.startswith(b"\xef\xbb\xbf"):
        return None, (
            f"{dirname}: product.json starts with a UTF-8 BOM; "
            "save as UTF-8 without BOM"
        )
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        return None, f"{dirname}: product.json is not UTF-8"
    if text.strip() == "":
        return None, f"{dirname}: product.json is empty"
    try:
        return json.loads(text), None
    except json.JSONDecodeError as exc:
        return None, f"{dirname}: product.json is not valid JSON ({exc.msg})"


def load_products(root: Path | None = None) -> list[dict]:
    root = platform_root() if root is None else root
    pattern = schema()["properties"]["entry"]["pattern"]
    validator = Draft202012Validator(schema())
    icons = known_icons(platform_root())
    products_dir = root / "products"
    found = []
    errors = []
    id_owners: dict[str, list[str]] = {}
    if not products_dir.is_dir():
        raise SystemExit("products/ is missing")
    for child in sorted(products_dir.iterdir()):
        if not child.is_dir() or child.name.startswith("."):
            continue
        manifest = child / "product.json"
        if not manifest.is_file():
            errors.append(f"{child.name} has no product.json")
            continue
        record, parse_error = read_product_record(manifest, child.name)
        if parse_error:
            errors.append(parse_error)
            continue
        if isinstance(record, dict) and isinstance(record.get("id"), str):
            id_owners.setdefault(record["id"], []).append(child.name)
        dir_errors = [
            f"{child.name}: {exc.message}"
            for exc in validator.iter_errors(record)
        ]
        if isinstance(record, dict):
            name = record.get("name")
            if isinstance(name, str) and not name.strip():
                dir_errors.append(f"{child.name}: name is empty")
            entry = record.get("entry")
            if isinstance(entry, str):
                if not entry_allowed(entry, pattern):
                    dir_errors.append(f"{child.name}: entry is not inside the product root")
                else:
                    target = (child / entry).resolve()
                    if not target.is_relative_to(child.resolve()) or not target.is_file():
                        dir_errors.append(f"{child.name}: entry file is missing")
            icon = record.get("icon")
            if isinstance(icon, str) and icon not in icons:
                dir_errors.append(f"{child.name}: icon {icon} is not registered")
            admin_entry = record.get("admin_entry")
            if isinstance(admin_entry, str) and not entry_allowed(admin_entry, pattern):
                dir_errors.append(f"{child.name}: admin_entry is not inside the product root")
            names = record.get("names")
            if names is not None:
                if not isinstance(names, dict):
                    dir_errors.append(f"{child.name}: names must be an object")
                else:
                    for key, value in names.items():
                        if key not in ("zh", "en"):
                            dir_errors.append(f"{child.name}: names.{key} is not allowed")
                        elif not isinstance(value, str) or not value.strip():
                            dir_errors.append(f"{child.name}: names.{key} is empty")
            if record.get("enabled") is True:
                changelog = child / "CHANGELOG.md"
                if not changelog.is_file() or not changelog.read_text(encoding="utf-8").strip():
                    dir_errors.append(f"{child.name}: CHANGELOG.md is missing or empty")
        if dir_errors:
            errors.extend(dir_errors)
            continue
        found.append({**record, "dir": child.name})
    for product_id, dirs in id_owners.items():
        if len(dirs) > 1:
            errors.append(
                "id " + product_id + " is registered by " + " and ".join(dirs)
            )
    if errors:
        raise SystemExit("\n".join(errors))
    return found


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def packed_assets(root: Path) -> tuple[str, str]:
    return sync_shared_ui.pack_iife(root), sync_shared_ui.pack_css(root)


def check_sample_assets(root: Path) -> list[str]:
    sample_dir = root / "examples" / "sample-product"
    errors = []
    try:
        iife, css = packed_assets(root)
    except SystemExit as exc:
        return [str(exc.code)]
    expected = {
        "vendor/oh/oh-shared.iife.js": iife,
        "vendor/oh/oh-shared.css": css,
    }
    for rel, payload in expected.items():
        path = sample_dir / rel
        if not path.is_file():
            errors.append(f"{SAMPLE_LABEL}: missing {rel}")
            continue
        if path.read_text(encoding="utf-8") != payload:
            errors.append(f"{SAMPLE_LABEL}: {rel} does not match packed shared assets")
    return errors


def strip_css_comments(text: str) -> str:
    return CSS_COMMENT_RE.sub("", text)


def css_has_shared_override(text: str) -> bool:
    return bool(OH_OVERRIDE_RE.search(strip_css_comments(text)))


def css_overrides(folder: Path) -> list[str]:
    hits = []
    if not folder.is_dir():
        return hits
    for path in folder.rglob("*.css"):
        if "vendor" in path.parts or path.name in SHARED_CSS_NAMES:
            continue
        text = path.read_text(encoding="utf-8")
        if css_has_shared_override(text):
            hits.append(path.as_posix())
    return hits


def html_style_blocks(text: str) -> str:
    blocks = re.findall(r"<style\b[^>]*>(.*?)</style>", text, flags=re.I | re.S)
    return "\n".join(blocks)


def check_sample_css(root: Path) -> list[str]:
    hits = css_overrides(root / "examples" / "sample-product")
    return [f"{SAMPLE_LABEL}: CSS overrides shared .oh-* selector in {item}" for item in hits]


def check_official_shell(root: Path) -> list[str]:
    shell = root / "var" / "shell.html"
    errors = []
    if shell.is_file():
        text = shell.read_text(encoding="utf-8")
        if re.search(r'"id"\s*:\s*"sample"', text) or "sample-product" in text:
            errors.append("official shell registry contains sample")
        if "examples/sample-product" in text:
            errors.append("official shell points at examples/sample-product")
    for rel in ("src/admin.html", "admin/index.html"):
        path = root / rel
        if not path.is_file():
            continue
        text = path.read_text(encoding="utf-8")
        if "8766" in text or "8768" in text or "8790" in text:
            errors.append(f"{rel} writes a local runtime port")
        if "runtime.js" not in text:
            errors.append(f"{rel} missing optional runtime.js script")
    products_dir = root / "products"
    if products_dir.is_dir():
        for child in products_dir.iterdir():
            manifest = child / "product.json"
            if not manifest.is_file():
                continue
            text = manifest.read_text(encoding="utf-8")
            if "8766" in text or "8768" in text:
                errors.append(f"{child.name}: product.json writes a local runtime port")
    return errors


def check_product_drift(root: Path) -> list[str]:
    products_dir = root / "products"
    if not products_dir.is_dir():
        return []
    try:
        iife, css = packed_assets(root)
    except SystemExit as exc:
        return [str(exc) or "packed shared assets failed"]
    packed = {
        "oh-shared.iife.js": iife,
        "oh-shared.css": css,
    }
    service_names = list(sync_shared_ui.SERVICE_FILES) + ["tokens.css"]
    errors: list[str] = []
    for child in sorted(products_dir.iterdir()):
        if not child.is_dir() or child.name.startswith("."):
            continue
        label = child.name
        shop_vendor = child / "web" / "vendor" / "oh"
        news_vendor = child / "vendor" / "oh"
        if shop_vendor.is_dir():
            for name in service_names:
                src = (
                    root / "packages" / "design-tokens" / "tokens.css"
                    if name == "tokens.css"
                    else root / "packages" / "shared-ui" / name
                )
                dest = shop_vendor / name
                if not dest.is_file():
                    errors.append(f"{label}: missing vendor {name}")
                elif src.is_file() and dest.read_bytes() != src.read_bytes():
                    errors.append(f"{label}: vendor drift {name}")
        if news_vendor.is_dir() or (child / "templates" / "board.html").is_file():
            if not news_vendor.is_dir():
                errors.append(f"{label}: missing vendor/oh")
            else:
                for name, payload in packed.items():
                    dest = news_vendor / name
                    if not dest.is_file():
                        errors.append(f"{label}: missing vendor {name}")
                    elif dest.read_text(encoding="utf-8") != payload:
                        errors.append(f"{label}: vendor drift {name}")
        for hit in css_overrides(child):
            errors.append(f"{label}: CSS overrides shared selector in {Path(hit).name}")
        page = child / "index.html"
        if page.is_file():
            page_text = page.read_text(encoding="utf-8")
            if child.name == "shop-intel" or (child / "entry.template.html").is_file():
                if "__OH_RUNTIME__" not in page_text:
                    errors.append(f"{label}: connection page missing __OH_RUNTIME__ chain")
                if "8768" in page_text:
                    errors.append(f"{label}: connection page writes local port 8768")
                if "8766" in page_text:
                    errors.append(f"{label}: connection page writes local port 8766")
                if "8790" in page_text:
                    errors.append(f"{label}: connection page writes local port 8790")
        kit_vendor = child / "web" / "vendor" / "oh-admin-kit"
        if child.name == "shop-intel" or kit_vendor.is_dir():
            kit_src = root / "packages" / "admin-kit" / "src"
            for name in sync_admin_kit.SERVICE_FILES:
                dest = kit_vendor / name
                src = kit_src / name
                if not dest.is_file():
                    errors.append(f"{label}: missing admin-kit vendor {name}")
                elif src.is_file() and dest.read_bytes() != src.read_bytes():
                    errors.append(f"{label}: admin-kit vendor drift {name}")
        news_admin = child / "web" / "admin" / "app.js"
        if news_admin.is_file():
            news_kit = child / "vendor" / "oh-admin-kit"
            kit_src = root / "packages" / "admin-kit" / "src"
            for name in sync_admin_kit.SERVICE_FILES:
                dest = news_kit / name
                src = kit_src / name
                if not dest.is_file():
                    errors.append(f"{label}: missing admin-kit vendor {name}")
                elif src.is_file() and dest.read_bytes() != src.read_bytes():
                    errors.append(f"{label}: admin-kit vendor drift {name}")
            for name in service_names:
                src = (
                    root / "packages" / "design-tokens" / "tokens.css"
                    if name == "tokens.css"
                    else root / "packages" / "shared-ui" / name
                )
                dest = news_vendor / name
                if not dest.is_file():
                    errors.append(f"{label}: missing vendor {name}")
                elif src.is_file() and dest.read_bytes() != src.read_bytes():
                    errors.append(f"{label}: vendor drift {name}")
            admin_page = child / "templates" / "admin.html"
            if admin_page.is_file():
                admin_text = admin_page.read_text(encoding="utf-8")
                if css_has_shared_override(html_style_blocks(admin_text)):
                    errors.append(f"{label}: templates/admin.html CSS overrides shared .oh-*")
                if "8790" in admin_text:
                    errors.append(f"{label}: templates/admin.html writes local port 8790")
        template = child / "templates" / "board.html"
        if template.is_file():
            template_text = template.read_text(encoding="utf-8")
            if "mountOhTopbar" not in template_text:
                errors.append(f"{label}: templates/board.html missing mountOhTopbar")
            if "#18202b" in template_text:
                errors.append(f"{label}: templates/board.html still has #18202b")
            if css_has_shared_override(html_style_blocks(template_text)):
                errors.append(f"{label}: templates/board.html CSS overrides shared .oh-*")
            board = child / "var" / "board.html"
            if board.is_file():
                board_text = board.read_text(encoding="utf-8")
                if "mountOhTopbar" not in board_text:
                    errors.append(f"{label}: var/board.html missing mountOhTopbar")
                if "#18202b" in board_text:
                    errors.append(f"{label}: var/board.html still has #18202b")
    return errors


def check_sample(root: Path) -> list[str]:
    sample_dir = root / "examples" / "sample-product"
    if not sample_dir.is_dir():
        return [f"{SAMPLE_LABEL} is missing"]
    manifest = sample_dir / "product.json"
    if not manifest.is_file():
        return [f"{SAMPLE_LABEL}: product.json is missing"]
    record, parse_error = read_product_record(manifest, SAMPLE_LABEL)
    if parse_error:
        return [parse_error]
    if not isinstance(record, dict):
        return [f"{SAMPLE_LABEL}: product.json is not an object"]
    validator = Draft202012Validator(schema())
    icons = known_icons(root)
    errors = [
        f"{SAMPLE_LABEL}: {exc.message}"
        for exc in validator.iter_errors(record)
    ]
    name = record.get("name")
    if isinstance(name, str) and not name.strip():
        errors.append(f"{SAMPLE_LABEL}: name is empty")
    entry = record.get("entry")
    pattern = schema()["properties"]["entry"]["pattern"]
    if isinstance(entry, str):
        if not entry_allowed(entry, pattern):
            errors.append(f"{SAMPLE_LABEL}: entry is not inside the product root")
        else:
            target = (sample_dir / entry).resolve()
            if not target.is_relative_to(sample_dir.resolve()) or not target.is_file():
                errors.append(f"{SAMPLE_LABEL}: entry file is missing")
    icon = record.get("icon")
    if isinstance(icon, str) and icon not in icons:
        errors.append(f"{SAMPLE_LABEL}: icon {icon} is not registered")
    changelog = sample_dir / "CHANGELOG.md"
    if not changelog.is_file() or not changelog.read_text(encoding="utf-8").strip():
        errors.append(f"{SAMPLE_LABEL}: CHANGELOG.md is missing or empty")
    return errors


def check_tracked_leaks(root: Path) -> list[str]:
    errors = []
    suffixes = {".html", ".js", ".css"}
    skip_parts = {"products", "var", ".oharness", "dist"}
    for path in root.rglob("*"):
        if not path.is_file() or path.suffix.lower() not in suffixes:
            continue
        if any(part in skip_parts for part in path.parts):
            continue
        if path.name.endswith(".iife.js") and "vendor" in path.parts:
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        rel = path.relative_to(root).as_posix()
        if "8790" in text:
            errors.append(f"{rel} writes a local runtime port")
        if "session.token" in text or "platform.token" in text:
            errors.append(f"{rel} mentions a control-plane token path")
    return errors


def check_example(root: Path) -> list[str]:
    example = root / "packages" / "contract" / "example.json"
    if not example.is_file():
        return ["example.json is missing"]
    record = json.loads(example.read_text(encoding="utf-8"))
    validator = Draft202012Validator(schema())
    try:
        validator.validate(record)
    except ValidationError as exc:
        return [f"example.json: {exc.message}"]
    pattern = schema()["properties"]["entry"]["pattern"]
    if not entry_allowed(record["entry"], pattern):
        return ["example.json entry is not a product-root path"]
    if record.get("icon") not in known_icons(root):
        return ["example.json icon is not registered"]
    text = "\n".join(
        path.read_text(encoding="utf-8")
        for path in (root / "packages" / "contract").rglob("*")
        if path.is_file()
    )
    if "OHarness" in text:
        return ["contract directory contains the platform name"]
    runtime_example = root / "packages" / "contract" / "runtime.example.json"
    runtime_schema = root / "packages" / "contract" / "runtime.schema.json"
    if not runtime_example.is_file() or not runtime_schema.is_file():
        return ["runtime contract files are missing"]
    runtime_record = json.loads(runtime_example.read_text(encoding="utf-8"))
    runtime_validator = Draft202012Validator(json.loads(runtime_schema.read_text(encoding="utf-8")))
    try:
        runtime_validator.validate(runtime_record)
    except ValidationError as exc:
        return [f"runtime.example.json: {exc.message}"]
    return []


def main() -> int:
    verify_only = "--verify-only" in sys.argv[1:]
    if verify_only:
        print("verify-only: check_products.py is read-only; compare git status before/after check_visual.py --verify-only")
    root = platform_root()
    pattern = schema()["properties"]["entry"]["pattern"]
    errors = check_samples(pattern)
    errors.extend(check_schema_rules())
    errors.extend(check_known_icons(root))
    errors.extend(check_example(root))
    errors.extend(check_sample(root))
    errors.extend(check_sample_assets(root))
    errors.extend(check_sample_css(root))
    errors.extend(check_official_shell(root))
    if errors:
        print("\n".join(errors), file=sys.stderr)
        return 1
    try:
        products = load_products(root)
    except SystemExit as exc:
        print(exc, file=sys.stderr)
        return 1
    enabled = [item for item in products if item["enabled"]]
    print(f"products {len(products)} enabled {len(enabled)}")
    for item in enabled:
        print(f"{item['id']} {item['dir']}/{item['entry']}")
    drift = check_product_drift(root)
    leaks = check_tracked_leaks(root)
    if drift or leaks:
        print("\n".join(drift + leaks), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    raise SystemExit(main())
