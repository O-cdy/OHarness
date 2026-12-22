"""Inspect and optionally restart local OHarness services from runtime.json.

Default is --status and never starts, stops, or kills a process.
--restart prints the exact commands and requires --yes before acting.
Zombie port 8767 is reported only; it is never started by this script.
"""

from __future__ import annotations

import argparse
import json
import os
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

import runtime_config

ROOT = Path(__file__).resolve().parents[1]
ZOMBIE_SHOP_PORT = 8767
SHELL_PORT = 8780


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def listening_pid(port: int) -> int | None:
    if os.name == "nt":
        try:
            out = subprocess.check_output(
                ["netstat", "-ano", "-p", "tcp"],
                text=True,
                encoding="utf-8",
                errors="replace",
            )
        except (OSError, subprocess.CalledProcessError):
            return None
        needle = f":{port}"
        for line in out.splitlines():
            if "LISTENING" not in line.upper() or needle not in line:
                continue
            parts = line.split()
            if len(parts) < 5:
                continue
            local = parts[1]
            if local.endswith(needle) or local.endswith(f"{needle}]"):
                try:
                    return int(parts[-1])
                except ValueError:
                    continue
        return None
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.settimeout(0.3)
        if sock.connect_ex(("127.0.0.1", port)) != 0:
            return None
    return -1


def process_info(pid: int | None) -> dict:
    if not pid or pid < 0:
        return {}
    if os.name != "nt":
        return {"pid": pid}
    try:
        out = subprocess.check_output(
            [
                "powershell",
                "-NoProfile",
                "-Command",
                (
                    f"$p=Get-CimInstance Win32_Process -Filter \"ProcessId={pid}\";"
                    f"$s=(Get-Process -Id {pid} -ErrorAction SilentlyContinue).StartTime;"
                    "@{pid=$p.ProcessId; cmd=$p.CommandLine; cwd=$p.ExecutablePath; start=$s} | ConvertTo-Json -Compress"
                ),
            ],
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        data = json.loads(out) if out.strip() else {}
        return data if isinstance(data, dict) else {"pid": pid}
    except (OSError, subprocess.CalledProcessError, json.JSONDecodeError):
        return {"pid": pid}


def http_get(url: str, timeout: float = 5.0) -> dict:
    started = time.perf_counter()
    try:
        with urllib.request.urlopen(url, timeout=timeout) as resp:
            body = resp.read()
            elapsed_ms = int((time.perf_counter() - started) * 1000)
            payload = None
            try:
                payload = json.loads(body.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError):
                payload = None
            summary = None
            if isinstance(payload, dict):
                summary = {
                    key: payload.get(key)
                    for key in ("ok", "service", "updated_at", "status")
                    if key in payload
                }
            return {
                "ok": 200 <= resp.status < 300,
                "status": resp.status,
                "ms": elapsed_ms,
                "bytes": len(body),
                "json": summary,
            }
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        return {"ok": False, "error": str(exc), "ms": int((time.perf_counter() - started) * 1000)}


def file_mtime(path: Path) -> str | None:
    if not path.is_file():
        return None
    return datetime.fromtimestamp(path.stat().st_mtime, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


_PY_SKIP_DIRS = {".venv", "__pycache__", "tests", "data", "scripts", "docs", "web", "var", ".git", "node_modules"}


def python_sources(*roots: Path) -> list[Path]:
    files: list[Path] = []
    for root in roots:
        if root.is_file() and root.suffix == ".py":
            files.append(root)
            continue
        if not root.is_dir():
            continue
        for path in root.rglob("*.py"):
            if any(part in _PY_SKIP_DIRS for part in path.parts):
                continue
            files.append(path)
    return files


def service_plan() -> list[dict]:
    runtime = runtime_config.load_runtime(ROOT) or {}
    products = runtime.get("products") if isinstance(runtime, dict) else {}
    shop = (products or {}).get("shop-intel") or {}
    news = (products or {}).get("news") or {}
    platform = runtime.get("platform") if isinstance(runtime, dict) else {}
    shop_port = shop.get("port") if isinstance(shop, dict) else None
    news_admin = news.get("admin_port") if isinstance(news, dict) else None
    platform_port = platform.get("admin_port") if isinstance(platform, dict) else None
    rows = [
        {
            "id": "news-serve",
            "port": 8765,
            "health": "http://127.0.0.1:8765/var/board.html",
            "cwd": str(ROOT / "products" / "global-news-central"),
            "start": [
                str(ROOT / "products" / "global-news-central" / ".venv" / "Scripts" / "python.exe"),
                "-B",
                "-m",
                "news_board",
                "serve",
            ],
            "code": [
                ROOT / "products" / "global-news-central" / "var" / "board.html",
                ROOT / "products" / "global-news-central" / "templates" / "board.html",
            ],
        },
        {
            "id": "news-admin",
            "port": news_admin,
            "health": f"http://127.0.0.1:{news_admin}/api/state" if news_admin else None,
            "cwd": str(ROOT / "products" / "global-news-central"),
            "start": [
                str(ROOT / "products" / "global-news-central" / ".venv" / "Scripts" / "python.exe"),
                "-B",
                "-m",
                "news_board",
                "admin",
            ],
            "code": python_sources(ROOT / "products" / "global-news-central" / "src"),
        },
        {
            "id": "shop-intel",
            "port": shop_port,
            "health": f"http://127.0.0.1:{shop_port}/api/health" if shop_port else None,
            "cwd": str(ROOT / "products" / "shop-intel"),
            "start": [
                sys.executable,
                "-m",
                "uvicorn",
                "app.main:app",
                "--host",
                "127.0.0.1",
                "--port",
                str(shop_port or ""),
            ],
            "code": python_sources(
                ROOT / "products" / "shop-intel" / "app",
                ROOT / "products" / "shop-intel" / "api",
                ROOT / "products" / "shop-intel" / "analytics",
                ROOT / "products" / "shop-intel" / "storage",
                ROOT / "products" / "shop-intel" / "collectors",
                ROOT / "products" / "shop-intel" / "discovery",
                ROOT / "products" / "shop-intel" / "fx",
                ROOT / "products" / "shop-intel" / "models.py",
            ),
        },
        {
            "id": "shell",
            "port": SHELL_PORT,
            "health": f"http://127.0.0.1:{SHELL_PORT}/var/shell.html",
            "cwd": str(ROOT),
            "start": [sys.executable, "-B", "-m", "http.server", str(SHELL_PORT), "--bind", "127.0.0.1"],
            "code": [ROOT / "var" / "shell.html", ROOT / "admin" / "index.html"],
        },
        {
            "id": "control-plane",
            "port": platform_port,
            "health": f"http://127.0.0.1:{platform_port}/api/v1/health" if platform_port else None,
            "cwd": str(ROOT),
            "start": [sys.executable, "-B", "services/control-plane/run.py"],
            "code": python_sources(
                ROOT / "services" / "control-plane" / "run.py",
                ROOT / "services" / "control-plane" / "oh_platform",
            ),
        },
        {
            "id": "shop-zombie",
            "port": ZOMBIE_SHOP_PORT,
            "health": f"http://127.0.0.1:{ZOMBIE_SHOP_PORT}/api/health",
            "cwd": None,
            "start": None,
            "code": [],
            "zombie": True,
        },
    ]
    return rows


def snapshot() -> dict:
    services = []
    for item in service_plan():
        port = item.get("port")
        pid = listening_pid(port) if isinstance(port, int) else None
        info = process_info(pid)
        health = http_get(item["health"]) if item.get("health") and pid else {"ok": False, "error": "not listening"}
        code_mtime = None
        for path in item.get("code") or []:
            stamp = file_mtime(path)
            if stamp and (code_mtime is None or stamp > code_mtime):
                code_mtime = stamp
        services.append(
            {
                "id": item["id"],
                "port": port,
                "listening": bool(pid),
                "pid": pid,
                "process": info,
                "health": health,
                "code_mtime_utc": code_mtime,
                "zombie": bool(item.get("zombie")),
                "start": item.get("start"),
                "cwd": item.get("cwd"),
            }
        )
    shop_port = next((row["port"] for row in services if row["id"] == "shop-intel"), None)
    overview = None
    if isinstance(shop_port, int):
        overview = http_get(f"http://127.0.0.1:{shop_port}/api/projects/ess/overview")
    return {
        "at": _now(),
        "runtime": runtime_config.load_runtime(ROOT),
        "services": services,
        "shop_overview_updated_at": ((overview or {}).get("json") or {}).get("updated_at")
        if overview
        else None,
        "shop_overview": overview,
    }


def print_status(payload: dict) -> None:
    print(json.dumps(payload, ensure_ascii=False, indent=2))


def child_env(item_id: str) -> dict[str, str]:
    env = os.environ.copy()
    if item_id == "shop-intel":
        for key in (
            "SHOP_INTEL_DB_PATH",
            "SHOP_INTEL_RAW_DIR",
            "SHOP_INTEL_DISABLE_WORKER",
        ):
            env.pop(key, None)
    return env


def wait_listen(port: int, timeout_s: float = 8.0) -> int | None:
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        pid = listening_pid(port)
        if pid:
            return pid
        time.sleep(0.25)
    return None


def restart(ids: list[str], yes: bool) -> int:
    plan = {item["id"]: item for item in service_plan()}
    unknown = [item for item in ids if item not in plan or plan[item].get("zombie")]
    if unknown:
        print("refuse restart for: " + ", ".join(unknown), file=sys.stderr)
        return 2
    for item_id in ids:
        item = plan[item_id]
        port = item.get("port")
        pid = listening_pid(port) if isinstance(port, int) else None
        print(f"{item_id}: port={port} pid={pid}")
        print("  stop: taskkill /PID <pid> /F" if pid else "  stop: not listening")
        print("  start: " + " ".join(item.get("start") or []))
        print("  cwd: " + str(item.get("cwd")))
    if not yes:
        print("dry-run only; re-run with --yes after explicit confirmation")
        return 0
    for item_id in ids:
        item = plan[item_id]
        port = item.get("port")
        pid = listening_pid(port) if isinstance(port, int) else None
        if pid:
            subprocess.check_call(["taskkill", "/PID", str(pid), "/F"])
            time.sleep(0.8)
        creation = 0
        if os.name == "nt":
            creation = subprocess.CREATE_NEW_PROCESS_GROUP | subprocess.DETACHED_PROCESS  # type: ignore[attr-defined]
        subprocess.Popen(
            item["start"],
            cwd=item["cwd"],
            env=child_env(item_id),
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            creationflags=creation,
        )
        new_pid = wait_listen(port) if isinstance(port, int) else None
        print(f"{item_id}: restarted pid={new_pid}")
        if item_id == "shop-intel" and new_pid:
            try:
                with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/health", timeout=5) as resp:
                    full = json.loads(resp.read().decode("utf-8"))
            except (urllib.error.URLError, TimeoutError, OSError, json.JSONDecodeError) as exc:
                print(f"shop-intel: health check failed: {exc}", file=sys.stderr)
                return 1
            if not full.get("db_is_production"):
                print(
                    f"shop-intel: refused non-production db {full.get('db_path')}",
                    file=sys.stderr,
                )
                return 1
            print(f"shop-intel: db_path={full.get('db_path')} production={full.get('db_is_production')}")
        if not new_pid:
            return 1
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Inspect local runtime services")
    parser.add_argument("--status", action="store_true", help="print process and health snapshot")
    parser.add_argument("--restart", nargs="+", metavar="ID", help="restart named services")
    parser.add_argument("--yes", action="store_true", help="actually restart; otherwise dry-run")
    args = parser.parse_args(argv)
    if args.restart:
        return restart(args.restart, args.yes)
    print_status(snapshot())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
