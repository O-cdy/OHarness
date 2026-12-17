import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PARENT = "." + "." + "/"
PARENT_WIN = "." + "." + "\\"
REQUIRED = ("id", "name", "icon", "enabled", "entry", "version")
PAGE_FORBIDDEN = (
    "platform-rail",
    'class="rail"',
    "class='rail'",
    "platform-theme",
    "platform-locale",
)
LOAD_TAG = re.compile(
    r"<(script|link|img|source|iframe)\b([^>]*)>",
    re.IGNORECASE,
)
ATTR = re.compile(
    r"""(?:src|href)\s*=\s*(?:"([^"]*)"|'([^']*)')""",
    re.IGNORECASE,
)
CASES = (
    ("<button>打开</button><script>var n = 1;</script>", False),
    ('<script src="app.js"></script>', False),
    ('<script src="https://example.com/a.js"></script>', True),
    ('<script src="//cdn.example/a.js"></script>', True),
)


def fail(message):
    print(message, file=sys.stderr)
    raise SystemExit(1)


def network_loads(text):
    found = []
    for match in LOAD_TAG.finditer(text):
        tag = match.group(1).lower()
        attrs = match.group(2)
        for attr in ATTR.finditer(attrs):
            value = (attr.group(1) if attr.group(1) is not None else attr.group(2)).strip()
            lowered = value.lower()
            if lowered.startswith(("http:", "https:")) or value.startswith("//"):
                found.append(tag + " " + value)
    return found


def main():
    for index, (sample, blocked) in enumerate(CASES, start=1):
        loads = network_loads(sample)
        if blocked and not loads:
            fail("case " + str(index) + ": network load was not blocked")
        if not blocked and loads:
            fail("case " + str(index) + ": offline markup was blocked")

    source = Path(__file__).read_text(encoding="utf-8")
    if PARENT in source or PARENT_WIN in source:
        fail("check reads outside the sample root")

    record = json.loads((ROOT / "product.json").read_text(encoding="utf-8"))
    if not isinstance(record, dict):
        fail("product.json must be an object")
    for key in REQUIRED:
        if key not in record:
            fail("missing field: " + key)
    entry = record["entry"]
    if not isinstance(entry, str) or not entry:
        fail("entry must be a non-empty string")
    entry_path = (ROOT / entry).resolve()
    if ROOT not in entry_path.parents and entry_path != ROOT:
        fail("entry escapes the sample root")
    if not entry_path.is_file():
        fail("entry file is missing")
    page = entry_path.read_text(encoding="utf-8")
    for token in PAGE_FORBIDDEN:
        if token in page:
            fail("page contains " + token)
    loads = network_loads(page)
    if loads:
        fail("page loads from the network: " + loads[0])
    print("sample ok")


if __name__ == "__main__":
    main()
