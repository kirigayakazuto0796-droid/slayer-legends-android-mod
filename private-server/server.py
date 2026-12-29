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
SNAPSHOT_NAME = re.compile(r"^[0-9]{8}T[0-9]{12}Z\.json$")
SCHEMA_VERSION = 1


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def migrate_envelope(value: dict) -> dict:
    """Normalize legacy plain-object profiles into the current storage envelope."""
    if "schema_version" not in value:
        return {"schema_version": SCHEMA_VERSION, "updated_at": utc_now(), "profile": value}
    version = value.get("schema_version")
    if type(version) is int and version == SCHEMA_VERSION and isinstance(value.get("profile"), dict):
        return value
    raise ValueError(f"Unsupported profile schema version: {version}")


def atomic_json_write(target: Path, value: dict):
    target.parent.mkdir(parents=True, exist_ok=True)
    temp = target.with_suffix(target.suffix + ".tmp")
    temp.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(temp, target)


def make_handler(data_dir: Path):
    data_dir.mkdir(parents=True, exist_ok=True)
    lock = threading.RLock()

    class Handler(BaseHTTPRequestHandler):
        server_version = "SlayerPrivateBackend/0.2"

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
                    "ok": True, "service": "slayer-private-backend-scaffold",
                    "api_version": 1, "game_protocol_implemented": False,
                })
            match = re.fullmatch(r"/api/v1/profiles/([A-Za-z0-9_-]{1,64})", path)
            if match:
                try:
                    target = self.profile_path(match.group(1))
                except ValueError as exc:
                    return self.send_json(400, {"error": str(exc)})
                with lock:
                    if not target.exists():
                        return self.send_json(404, {"error": "profile_not_found"})
                    try:
                        stored = json.loads(target.read_text(encoding="utf-8"))
                        envelope = migrate_envelope(stored)
                        if envelope != stored:
                            atomic_json_write(target, envelope)
                    except (OSError, json.JSONDecodeError, ValueError):
                        return self.send_json(500, {"error": "profile_unreadable_or_unsupported_schema"})
                return self.send_json(200, {"profile": envelope})

            match = re.fullmatch(r"/api/v1/profiles/([A-Za-z0-9_-]{1,64})/snapshots", path)
            if match:
                profile_id = match.group(1)
                directory = data_dir / "snapshots" / profile_id
                with lock:
                    items = sorted(p.name for p in directory.glob("*.json") if SNAPSHOT_NAME.fullmatch(p.name)) if directory.exists() else []
                return self.send_json(200, {"snapshots": items})
            return self.send_json(404, {"error": "not_found"})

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
            envelope = {"schema_version": SCHEMA_VERSION, "updated_at": utc_now(), "profile": profile}
            with lock:
                atomic_json_write(target, envelope)
            return self.send_json(200, {"ok": True, "updated_at": envelope["updated_at"]})

        def do_POST(self):
            path = unquote(urlsplit(self.path).path)
            match = re.fullmatch(r"/api/v1/profiles/([A-Za-z0-9_-]{1,64})/snapshots", path)
            if match:
                try:
                    profile_id = match.group(1)
                    target = self.profile_path(profile_id)
                    confirmation = self.read_json()
                    if confirmation.get("confirm") is not True:
                        return self.send_json(400, {"error": "confirmation_required"})
                except ValueError as exc:
                    return self.send_json(400, {"error": str(exc)})
                with lock:
                    if not target.exists():
                        return self.send_json(404, {"error": "profile_not_found"})
                    try:
                        envelope = migrate_envelope(json.loads(target.read_text(encoding="utf-8")))
                    except (OSError, json.JSONDecodeError, ValueError):
                        return self.send_json(500, {"error": "profile_unreadable"})
                    snapshots = data_dir / "snapshots" / profile_id
                    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
                    snapshot = snapshots / f"{stamp}.json"
                    atomic_json_write(snapshot, {"schema_version": SCHEMA_VERSION, "created_at": utc_now(), "profile": envelope})
                return self.send_json(201, {"ok": True, "snapshot": snapshot.name})

            match = re.fullmatch(r"/api/v1/profiles/([A-Za-z0-9_-]{1,64})/restore/([^/]+)", path)
            if match:
                profile_id, snapshot_name = match.groups()
                if not SNAPSHOT_NAME.fullmatch(snapshot_name):
                    return self.send_json(400, {"error": "invalid_snapshot_name"})
                target = self.profile_path(profile_id)
                snapshot = data_dir / "snapshots" / profile_id / snapshot_name
                try:
                    confirmation = self.read_json()
                    if confirmation.get("confirm") is not True:
                        return self.send_json(400, {"error": "confirmation_required"})
                except ValueError as exc:
                    return self.send_json(400, {"error": str(exc)})
                with lock:
                    if not snapshot.is_file():
                        return self.send_json(404, {"error": "snapshot_not_found"})
                    try:
                        saved = json.loads(snapshot.read_text(encoding="utf-8"))
                        if saved.get("schema_version") != SCHEMA_VERSION:
                            raise ValueError("Unsupported snapshot schema")
                        envelope = migrate_envelope(saved["profile"])
                    except (OSError, json.JSONDecodeError, KeyError, AttributeError, ValueError):
                        return self.send_json(500, {"error": "snapshot_unreadable"})
                    envelope = {**envelope, "updated_at": utc_now()}
                    atomic_json_write(target, envelope)
                return self.send_json(200, {"ok": True, "restored": snapshot_name})
            return self.send_json(404, {"error": "not_found"})

    return Handler


def main():
    parser = argparse.ArgumentParser(description="Local private backend scaffold")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--data", type=Path, default=Path("private-server/data"))
    args = parser.parse_args()
    if not 1 <= args.port <= 65535:
        parser.error("--port must be between 1 and 65535")
    if args.host not in ("127.0.0.1", "localhost", "::1"):
        print("WARNING: unauthenticated development scaffold; do not expose publicly.")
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
