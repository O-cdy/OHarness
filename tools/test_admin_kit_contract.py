"""Contract checks for admin-kit primitives. Stdlib only."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "packages" / "admin-kit" / "src"


def test_admin_kit_sources_exist():
    for name in (
        "format-error.js",
        "table.js",
        "pagination.js",
        "page-frame.css",
        "status-badge.js",
        "side-drawer.js",
    ):
        assert (SRC / name).is_file(), name


def test_format_user_error_hides_internal_text():
    text = (SRC / "format-error.js").read_text(encoding="utf-8")
    assert "export function formatUserError" in text
    assert "urlopen error" in text
    assert "channel_id" in text


def test_table_and_pagination_contract():
    table = (SRC / "table.js").read_text(encoding="utf-8")
    pager = (SRC / "pagination.js").read_text(encoding="utf-8")
    shared = (ROOT / "packages" / "shared-ui" / "pagination-bar.js").read_text(encoding="utf-8")
    css = (SRC / "page-frame.css").read_text(encoding="utf-8")
    assert "export function bindTableSelection" in table
    assert "aria-label" in table
    assert "export function syncBatchBar" in table
    assert "export function renderRowActions" in table
    assert "export function renderPagination" in pager
    assert "OHShared.renderPaginationBar" in pager
    assert "pbRoot.hidden = true" in shared
    assert "oh-ak-btn" in shared
    assert "min-height: 32px" in css
    assert "aria-pressed" in css
    assert ".oh-ak-table" in css
    assert "min-width: 40rem" in css
    assert "overflow-x: auto" in css


def test_status_badge_interrupted():
    text = (SRC / "status-badge.js").read_text(encoding="utf-8")
    assert 'interrupted: "已中断"' in text
    assert 'interrupted: "Interrupted"' in text
