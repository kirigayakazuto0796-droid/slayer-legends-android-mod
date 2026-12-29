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
        self.httpd = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(Path(self.tmp.name)))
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

    def test_health(self):
        status, body = self.request_json("/healthz")
        self.assertEqual(status, 200)
        self.assertFalse(body["game_protocol_implemented"])

    def test_profile_round_trip(self):
        payload = {"nickname": "local-test", "progress": {"level": 12}}
        status, _ = self.request_json("/api/v1/profiles/test_1", "PUT", payload)
        self.assertEqual(status, 200)
        status, body = self.request_json("/api/v1/profiles/test_1")
        self.assertEqual(status, 200)
        self.assertEqual(body["profile"]["profile"], payload)
        self.assertEqual(body["profile"]["schema_version"], 1)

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
        payload = b" " + (b"x" * MAX_BODY)
        with self.assertRaises(HTTPError) as err:
            self.request_raw("/api/v1/profiles/large", payload)
        self.assertEqual(err.exception.code, 400)

    def test_snapshot_creation(self):
        status, body = self.request_json("/api/v1/profiles/snap_1/snapshots",
                                          "POST", {"progress": {"stage": 7}})
        self.assertEqual(status, 201)
        snapshot = Path(self.tmp.name) / "snapshots" / "snap_1" / body["snapshot"]
        self.assertTrue(snapshot.is_file())
        saved = json.loads(snapshot.read_text(encoding="utf-8"))
        self.assertEqual(saved["schema_version"], 1)
        self.assertEqual(saved["payload"]["progress"]["stage"], 7)


if __name__ == "__main__":
    unittest.main()
