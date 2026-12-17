"""Check skill frontmatter and the paths those Markdown files cite.

Stdlib only. Does not load products and does not import check_products.py.
Scans AGENTS.md and every Markdown file under .agents/skills/.
"""

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILLS = ROOT / ".agents" / "skills"
PLATFORM_FILES = {"CONSTITUTION.md", ".gitignore"}
PLATFORM_PREFIXES = (
    "docs/specs/",
    "docs/playbooks/",
    "packages/",
    "examples/",
    "tools/",
)
PLATFORM_RE = re.compile(
    r"(?<![\w./-])(?:"
    r"CONSTITUTION\.md|"
    r"\.gitignore|"
    r"docs/specs/(?:[A-Za-z0-9_.-]+/)*[A-Za-z0-9_.-]+|"
    r"docs/playbooks/(?:[A-Za-z0-9_.-]+/)*[A-Za-z0-9_.-]+|"
    r"packages/(?:[A-Za-z0-9_.-]+/)*[A-Za-z0-9_.-]+|"
    r"examples/(?:[A-Za-z0-9_.-]+/)*[A-Za-z0-9_.-]+|"
    r"tools/(?:[A-Za-z0-9_.-]+/)*[A-Za-z0-9_.-]+"
    r")"
)
RELATIVE_RE = re.compile(
    r"(?<![\w./-])(?:"
    r"\.\./(?:[A-Za-z0-9_.-]+/)*[A-Za-z0-9_.-]+\.[A-Za-z0-9]+|"
    r"\./(?:[A-Za-z0-9_.-]+/)*[A-Za-z0-9_.-]+\.[A-Za-z0-9]+|"
    r"(?:references|templates)/(?:[A-Za-z0-9_.-]+/)*[A-Za-z0-9_.-]+\.[A-Za-z0-9]+|"
    r"product-[a-z0-9-]+/(?:[A-Za-z0-9_.-]+/)*[A-Za-z0-9_.-]+\.[A-Za-z0-9]+|"
    r"\.agents/(?:[A-Za-z0-9_.-]+/)*[A-Za-z0-9_.-]+"
    r")"
)


def rel(path):
    return path.relative_to(ROOT).as_posix()


def fail(message):
    print(message, file=sys.stderr)
    raise SystemExit(1)


def frontmatter(text):
    if not text.startswith("---\n"):
        return ""
    end = text.find("\n---\n", 4)
    if end < 0:
        return ""
    return text[4:end]


def field(block, key):
    prefix = key + ":"
    for line in block.splitlines():
        if line.startswith(prefix):
            value = line[len(prefix):].strip()
            if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
                value = value[1:-1]
            return value
    return ""


def normalize(token):
    token = token.strip().strip("<>").strip()
    if not token:
        return ""
    token = token.split("#", 1)[0].split("?", 1)[0].strip()
    while token.endswith("/"):
        token = token[:-1]
    return token


def is_placeholder(token):
    if "<" in token or ">" in token or "*" in token:
        return True
    if token.startswith(("products/", ".oharness/")):
        return True
    if token in ("PRD.md", "docs/architecture.md", "docs/adr", "docs/adr/"):
        return True
    if token.startswith("docs/adr/") and not token.endswith(".md"):
        return True
    return False


def looks_like_path(token):
    if not token or " " in token or token.startswith(("#", "http:", "https:")):
        return False
    if "/" in token or token.startswith("../") or token in PLATFORM_FILES:
        return True
    return token.endswith((".md", ".py", ".json", ".html"))


def is_platform(token):
    return token in PLATFORM_FILES or token.startswith(PLATFORM_PREFIXES)


def is_skill_path(token):
    if "/" not in token:
        return False
    return token.split("/", 1)[0].startswith("product-")


def is_relative(token):
    return token.startswith(("references/", "templates/", "../", "./", ".agents/")) or is_skill_path(token)


def cited_tokens(text):
    found = []
    seen = set()

    def add(token, from_link):
        token = normalize(token)
        if not token or token in seen:
            return
        seen.add(token)
        found.append((token, from_link))

    i = 0
    while True:
        tick = text.find("`", i)
        if tick < 0:
            break
        end = text.find("`", tick + 1)
        if end < 0:
            break
        add(text[tick + 1:end], False)
        i = end + 1
    i = 0
    while True:
        mark = text.find("](", i)
        if mark < 0:
            break
        end = text.find(")", mark + 2)
        if end < 0:
            break
        target = text[mark + 2:end].strip().split()[0]
        add(target, True)
        i = end + 1
    for match in PLATFORM_RE.finditer(text):
        add(match.group(0), False)
    for match in RELATIVE_RE.finditer(text):
        add(match.group(0), False)
    return found


def locations(token, file_dir, from_link):
    if is_placeholder(token) or not looks_like_path(token):
        return []
    if is_platform(token) or (token.startswith("docs/adr/") and token.endswith(".md")):
        return [ROOT / token]
    if token.startswith(".agents/"):
        return [ROOT / token]
    if is_relative(token):
        options = [(file_dir / token).resolve()]
        if is_skill_path(token):
            options.append((SKILLS / token).resolve())
        return options
    if from_link:
        return [(file_dir / token).resolve()]
    sibling = (file_dir / token).resolve()
    if "/" not in token and not token.startswith(".") and sibling.is_file():
        return [sibling]
    return []


def missing_citations(path, text):
    file_dir = path.parent
    missing = []
    for token, from_link in cited_tokens(text):
        options = locations(token, file_dir, from_link)
        if not options:
            continue
        if any(item.exists() for item in options):
            continue
        missing.append(token)
    return missing


def check_frontmatter(path, text):
    if path.name != "SKILL.md" or path.parent.parent != SKILLS:
        return
    block = frontmatter(text)
    name = field(block, "name")
    description = field(block, "description")
    label = rel(path)
    if name != path.parent.name:
        fail(label + ": name is " + (name or "missing"))
    if not description or "不要" not in description:
        fail(label + ": description must say what not to trigger")


def check_file(path):
    text = path.read_text(encoding="utf-8")
    check_frontmatter(path, text)
    missing = missing_citations(path, text)
    if missing:
        fail(rel(path) + ": missing " + missing[0])


def skill_markdown_files():
    agents = ROOT / "AGENTS.md"
    files = sorted(SKILLS.rglob("*.md"))
    if not agents.is_file() or not files:
        fail("skill files are missing")
    return [agents] + files


def main():
    files = skill_markdown_files()
    for path in files:
        check_file(path)
    print(str(len(files)) + " files")
    print("skills ok")


if __name__ == "__main__":
    main()
