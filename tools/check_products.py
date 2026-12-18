"""Check product records under products/ and the entry path rules."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

from jsonschema import Draft202012Validator
from jsonschema.exceptions import ValidationError

FORBIDDEN_ENTRY_TEXT = ("OHarness", "Global News Central")
KNOWN_ICONS = ("news", "shop-intel")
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


def platform_root() -> Path:
    return Path(__file__).resolve().parents[1]


def schema() -> dict:
    path = platform_root() / "packages" / "contract" / "product.schema.json"
    return json.loads(path.read_text(encoding="utf-8"))


def entry_allowed(entry: str, pattern: str) -> bool:
    if any(token in entry for token in FORBIDDEN_ENTRY_TEXT):
        return False
    return re.fullmatch(pattern, entry) is not None


def shell_icon_names(root: Path) -> set[str]:
    text = (root / "src" / "shell.html").read_text(encoding="utf-8")
    match = re.search(r"const ICONS = \{([\s\S]*?)\};", text)
    if not match:
        return set()
    return set(re.findall(r"^\s*[\"']?([A-Za-z0-9_-]+)[\"']?\s*:", match.group(1), re.M))


def check_known_icons(root: Path) -> list[str]:
    drawn = shell_icon_names(root)
    missing = [name for name in KNOWN_ICONS if name not in drawn]
    if missing:
        return ["shell is missing icons: " + ", ".join(missing)]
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
            if isinstance(icon, str) and icon not in KNOWN_ICONS:
                dir_errors.append(f"{child.name}: icon {icon} is not registered")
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


SAMPLE_LABEL = "examples/sample-product"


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
    if isinstance(icon, str) and icon not in KNOWN_ICONS:
        errors.append(f"{SAMPLE_LABEL}: icon {icon} is not registered")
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
    if record.get("icon") not in KNOWN_ICONS:
        return ["example.json icon is not registered"]
    text = "\n".join(
        path.read_text(encoding="utf-8")
        for path in (root / "packages" / "contract").rglob("*")
        if path.is_file()
    )
    if "OHarness" in text:
        return ["contract directory contains the platform name"]
    return []


def main() -> int:
    root = platform_root()
    pattern = schema()["properties"]["entry"]["pattern"]
    errors = check_samples(pattern)
    errors.extend(check_schema_rules())
    errors.extend(check_known_icons(root))
    errors.extend(check_example(root))
    errors.extend(check_sample(root))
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
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
