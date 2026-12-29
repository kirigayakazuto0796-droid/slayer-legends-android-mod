import json
import tempfile
import threading
import unittest
from http.server import ThreadingHTTPServer
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError

from server import make_handler, MAX_BODY


class BackendTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.httpd = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(self.root))
        self.thread = threading.Thread(target=self.httpd.serve_forever, daemon=True)
        self.thread.start()
        self.base = f"http://127.0.0.1:{self.httpd.server_port}"

    def tearDown(self):
        self.httpd.shutdown()
        self.httpd.server_close()
        self.thread.join(timeout=2)
        self.tmp.cleanup()

    def request_json(self, path, method="GET", payload=None):
        data = None if payload is None else json.dumps(payload).encode()
        req = Request(self.base + path, data=data, method=method,
                      headers={"Content-Type": "application/json"} if data else {})
        with urlopen(req) as response:
            return response.status, json.loads(response.read())

    def request_raw(self, path, payload):
        req = Request(self.base + path, data=payload, method="PUT",
                      headers={"Content-Type": "application/json"})
        with urlopen(req) as response:
            return response.status, json.loads(response.read())

    def confirm(self, path, method="POST"):
        return self.request_json(path, method, {"confirm": True})

    def test_health(self):
        status, body = self.request_json("/healthz")
        self.assertEqual(status, 200)
        self.assertFalse(body["game_protocol_implemented"])

    def test_profile_round_trip(self):
        payload = {"nickname": "local-test", "progress": {"level": 12}}
        self.request_json("/api/v1/profiles/test_1", "PUT", payload)
        status, body = self.request_json("/api/v1/profiles/test_1")
        self.assertEqual(status, 200)
        self.assertEqual(body["profile"]["profile"], payload)
        self.assertEqual(body["profile"]["schema_version"], 1)

    def test_legacy_profile_migrates_on_read(self):
        legacy = {"nickname": "old-save", "level": 4}
        (self.root / "legacy.json").write_text(json.dumps(legacy), encoding="utf-8")
        status, body = self.request_json("/api/v1/profiles/legacy")
        self.assertEqual(status, 200)
        self.assertEqual(body["profile"]["schema_version"], 1)
        self.assertEqual(body["profile"]["profile"], legacy)

    def test_unknown_schema_rejected(self):
        (self.root / "future.json").write_text(json.dumps({"schema_version": 99, "profile": {}}), encoding="utf-8")
        with self.assertRaises(HTTPError) as err:
            urlopen(self.base + "/api/v1/profiles/future")
        self.assertEqual(err.exception.code, 500)

    def test_missing_profile(self):
        with self.assertRaises(HTTPError) as err:
            urlopen(self.base + "/api/v1/profiles/missing")
        self.assertEqual(err.exception.code, 404)

    def test_reject_path_traversal(self):
        req = Request(self.base + "/api/v1/profiles/..%2F..%2Fsecret", method="GET")
        with self.assertRaises(HTTPError) as err:
            urlopen(req)
        self.assertEqual(err.exception.code, 404)

    def test_reject_invalid_json(self):
        with self.assertRaises(HTTPError) as err:
            self.request_raw("/api/v1/profiles/badjson", b"{not-json")
        self.assertEqual(err.exception.code, 400)

    def test_reject_non_object_json(self):
        with self.assertRaises(HTTPError) as err:
            self.request_raw("/api/v1/profiles/notobject", b"[1,2,3]")
        self.assertEqual(err.exception.code, 400)

    def test_reject_oversized_body(self):
        # Send only the oversized Content-Length header. Sending a full 1 MiB+
        # body races the server's early rejection and can cause BrokenPipeError.
        import http.client
        conn = http.client.HTTPConnection("127.0.0.1", self.httpd.server_port)
        try:
            conn.request(
                "PUT", "/api/v1/profiles/large", body=None,
                headers={"Content-Length": str(MAX_BODY + 1),
                         "Content-Type": "application/json"},
            )
            response = conn.getresponse()
            self.assertEqual(response.status, 400)
            response.read()
        finally:
            conn.close()

    def test_snapshot_list_and_restore(self):
        self.request_json("/api/v1/profiles/snap_1", "PUT", {"progress": {"stage": 7}})
        _, created = self.confirm("/api/v1/profiles/snap_1/snapshots")
        name = created["snapshot"]
        self.request_json("/api/v1/profiles/snap_1", "PUT", {"progress": {"stage": 99}})
        _, listing = self.request_json("/api/v1/profiles/snap_1/snapshots")
        self.assertIn(name, listing["snapshots"])
        _, restored = self.confirm(f"/api/v1/profiles/snap_1/restore/{name}")
        self.assertTrue(restored["ok"])
        _, profile = self.request_json("/api/v1/profiles/snap_1")
        self.assertEqual(profile["profile"]["profile"]["progress"]["stage"], 7)

    def test_snapshot_requires_explicit_confirmation(self):
        self.request_json("/api/v1/profiles/confirm_1", "PUT", {"value": 1})
        with self.assertRaises(HTTPError) as err:
            self.request_json("/api/v1/profiles/confirm_1/snapshots", "POST", {"confirm": False})
        self.assertEqual(err.exception.code, 400)

    def test_restore_requires_explicit_confirmation(self):
        self.request_json("/api/v1/profiles/confirm_2", "PUT", {"value": 1})
        _, created = self.confirm("/api/v1/profiles/confirm_2/snapshots")
        with self.assertRaises(HTTPError) as err:
            self.request_json(
                f"/api/v1/profiles/confirm_2/restore/{created['snapshot']}",
                "POST", {"confirm": False},
            )
        self.assertEqual(err.exception.code, 400)

    def test_restore_rejects_invalid_snapshot_name(self):
        with self.assertRaises(HTTPError) as err:
            self.confirm("/api/v1/profiles/demo/restore/../../secret.json")
        self.assertIn(err.exception.code, (400, 404))


if __name__ == "__main__":
    unittest.main()
