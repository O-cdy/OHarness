"""Start the local control plane and merge the session token into runtime.js."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools"))

import runtime_config  # noqa: E402

from .auth import load_or_create_token
from .server import serve
from .store import Store, default_data_dir


def platform_port(explicit: int | None) -> int:
    if explicit:
        return explicit
    payload = runtime_config.load_runtime(ROOT) or {}
    platform = payload.get("platform") if isinstance(payload, dict) else None
    port = platform.get("admin_port") if isinstance(platform, dict) else None
    if not isinstance(port, int):
        raise SystemExit("platform.admin_port is missing from .oharness/runtime.json")
    return port


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Start the local OHarness control plane")
    parser.add_argument("--data-dir", type=Path, default=None)
    parser.add_argument("--port", type=int, default=None)
    parser.add_argument("--sync-runtime-js", action="store_true")
    parser.add_argument("--no-runtime-sync", action="store_true")
    args = parser.parse_args(argv)
    data_dir = args.data_dir.resolve() if args.data_dir else default_data_dir(ROOT)
    store = Store(data_dir)
    token = load_or_create_token(store.token_path())
    sync_runtime = True
    if args.no_runtime_sync:
        sync_runtime = False
    elif args.data_dir is not None and not args.sync_runtime_js:
        sync_runtime = False
    if sync_runtime:
        runtime_config.write_runtime_js(ROOT, data_dir=data_dir)
    port = platform_port(args.port)
    httpd = serve("127.0.0.1", port, store, token)
    print(f"oh_platform listening on 127.0.0.1:{port}", flush=True)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        httpd.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
