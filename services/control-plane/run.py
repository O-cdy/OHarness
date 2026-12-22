"""Zero-config launcher. Injects this directory onto sys.path."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from oh_platform.__main__ import main


if __name__ == "__main__":
    raise SystemExit(main())
