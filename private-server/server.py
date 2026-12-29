#!/usr/bin/env python3
"""Local-only JSON backend scaffold; not an implementation of the game's API."""
from __future__ import annotations

import argparse
import json
import os
import re
import threading
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlsplit

MAX_BODY = 1_048_576
PROFILE_ID = re.compile(r"^[A-Za-z0-9_-]{1,64}$")


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def make_handler(data_dir: Path):
    data_dir.mkdir(parents=True, exist_ok=True)
    lock = threading.RLock()

    class Handler(BaseHTTPRequestHandler):
        server_version = "SlayerPrivateBackend/0.1"

        def log_message(self, fmt, *args):
            # Avoid logging request bodies or profile contents.
            super().log_message(fmt, *args)

        def send_json(self, status: int, payload: dict):
            raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(raw)

        def read_json(self):
            try:
                length = int(self.headers.get("Content-Length", "0"))
            except ValueError:
                raise ValueError("Invalid Content-Length")
            if length <= 0 or length > MAX_BODY:
                raise ValueError("Body must be between 1 byte and 1 MiB")
            raw = self.rfile.read(length)
            try:
                value = json.loads(raw.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError):
                raise ValueError("Body must be valid UTF-8 JSON")
            if not isinstance(value, dict):
                raise ValueError("JSON body must be an object")
            return value

        def profile_path(self, profile_id: str) -> Path:
            if not PROFILE_ID.fullmatch(profile_id):
                raise ValueError("Invalid profile id")
            return data_dir / f"{profile_id}.json"

        def do_GET(self):
            path = unquote(urlsplit(self.path).path)
            if path == "/healthz":
                return self.send_json(200, {
                    "ok": True,
                    "service": "slayer-private-backend-scaffold",
                    "api_version": 1,
                    "game_protocol_implemented": False,
                })
            match = re.fullmatch(r"/api/v1/profiles/([A-Za-z0-9_-]{1,64})", path)
            if not match:
                return self.send_json(404, {"error": "not_found"})
            try:
                target = self.profile_path(match.group(1))
            except ValueError as exc:
                return self.send_json(400, {"error": str(exc)})
            with lock:
                if not target.exists():
                    return self.send_json(404, {"error": "profile_not_found"})
                try:
                    profile = json.loads(target.read_text(encoding="utf-8"))
                except (OSError, json.JSONDecodeError):
                    return self.send_json(500, {"error": "profile_unreadable"})
            return self.send_json(200, {"profile": profile})

        def do_PUT(self):
            path = unquote(urlsplit(self.path).path)
            match = re.fullmatch(r"/api/v1/profiles/([A-Za-z0-9_-]{1,64})", path)
            if not match:
                return self.send_json(404, {"error": "not_found"})
            try:
                target = self.profile_path(match.group(1))
                profile = self.read_json()
            except ValueError as exc:
                return self.send_json(400, {"error": str(exc)})
            # Store an opaque local profile; do not synthesize game currency,
            # purchases, rewards, authentication, or server-authoritative state.
            envelope = {"schema_version": 1, "updated_at": utc_now(), "profile": profile}
            with lock:
                temp = target.with_suffix(".json.tmp")
                temp.write_text(json.dumps(envelope, ensure_ascii=False, indent=2), encoding="utf-8")
                os.replace(temp, target)
            return self.send_json(200, {"ok": True, "updated_at": envelope["updated_at"]})

        def do_POST(self):
            path = unquote(urlsplit(self.path).path)
            match = re.fullmatch(r"/api/v1/profiles/([A-Za-z0-9_-]{1,64})/snapshots", path)
            if not match:
                return self.send_json(404, {"error": "not_found"})
            try:
                profile_id = match.group(1)
                target = self.profile_path(profile_id)
                payload = self.read_json()
            except ValueError as exc:
                return self.send_json(400, {"error": str(exc)})
            snapshots = data_dir / "snapshots" / profile_id
            snapshots.mkdir(parents=True, exist_ok=True)
            stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
            snapshot = snapshots / f"{stamp}.json"
            temp_snapshot = snapshot.with_suffix(".json.tmp")
            temp_snapshot.write_text(json.dumps({"schema_version": 1, "created_at": utc_now(), "payload": payload},
                                                ensure_ascii=False, indent=2), encoding="utf-8")
            os.replace(temp_snapshot, snapshot)
            return self.send_json(201, {"ok": True, "snapshot": snapshot.name})

    return Handler


def main():
    parser = argparse.ArgumentParser(description="Local private backend scaffold")
    parser.add_argument("--host", default="127.0.0.1",
                        help="Bind address; keep 127.0.0.1 unless you deliberately configure LAN access")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--data", type=Path, default=Path("private-server/data"))
    args = parser.parse_args()
    if not 1 <= args.port <= 65535:
        parser.error("--port must be between 1 and 65535")
    if args.host not in ("127.0.0.1", "localhost", "::1"):
        print("WARNING: non-loopback bind exposes this unauthenticated development scaffold to your network.")
        print("Do not expose it to the public internet.")
    server = ThreadingHTTPServer((args.host, args.port), make_handler(args.data))
    print(f"Local backend listening at http://{args.host}:{args.port}")
    print(f"Data directory: {args.data.resolve()}")
    print("This scaffold is not yet compatible with the game's unknown API protocol.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping server...")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
