"""Offline behavior checks. The optional API tests use an in-process client."""
import json
from pathlib import Path
import unittest
from unittest.mock import patch

import inventory as inv

SAMPLE = Path(__file__).with_name("sample.py").read_bytes()


class InventoryTests(unittest.TestCase):
    def test_example_is_reproducible(self):
        report = inv.analyze(SAMPLE)
        self.assertEqual([i["name"] for i in report["items"]], [
            "above_average", "Gradebook", "Gradebook.record", "Gradebook.leaders", "read_scores"])
        self.assertEqual(sum(bool(i["summary"]) for i in report["items"]), 4)
        self.assertIn("async def read_scores", report["markdown"])
        self.assertEqual(report["markdown"], Path(__file__).with_name("sample.md").read_text("utf-8"))
        self.assertEqual(inv.page(report), Path(__file__).with_name("index.html").read_text("utf-8"))

    def test_top_level_statements_and_annotations_are_never_evaluated(self):
        data = b"import nonexistent_library\nraise RuntimeError\ndef run(x: missing() = unknown()): pass"
        item, = inv.scan(data)["items"]
        self.assertEqual(item["signature"], "def run(x: missing()=...)")
        self.assertEqual(item["line"], 3)

    def test_public_scope(self):
        self.assertEqual(inv.scan(b"from os import path\ndef _private(): pass")["items"], [])
        report = inv.scan(b"class C:\n    async def get(self):\n        def inner(): pass")
        self.assertEqual([i["name"] for i in report["items"]], ["C", "C.get"])

    def test_parameters(self):
        data = b"def sort(a, /, b=42, *args, c, d='abc', **opts) -> str: pass"
        self.assertEqual(inv.scan(data)["items"][0]["signature"],
                         "def sort(a, /, b=..., *args, c, d=..., **opts) -> str")

    def test_input_limits(self):
        for bad in (b"", b"\xff", b"\0", b"x" * (inv.LIMIT + 1), b"def f(): pass\n" * 201):
            with self.subTest(length=len(bad)), self.assertRaises(inv.SourceError):
                inv.scan(bad)
        with self.assertRaisesRegex(inv.SourceError, "line 2"):
            inv.scan(b"# comment\ndef missing(")
        with self.assertRaisesRegex(inv.SourceError, "syntax nodes"):
            inv.scan(b"x=1\n" * 4000)
        with self.assertRaisesRegex(inv.SourceError, "qualified name"):
            inv.scan(b"class " + b"A" * 250 + b":\n    def example(self): pass")

    def test_class_keywords(self):
        result = inv.scan(b"class Record(Base, metaclass=Meta): pass")
        self.assertEqual(result["items"][0]["signature"], "class Record(Base, metaclass=Meta)")

    def test_safe_report_rendering(self):
        unusual = "</script><b>example</b>" + chr(96)*4
        report = inv.analyze(('def f():\n    "' + unusual + '"').encode())
        self.assertIn(chr(96)*5 + "\n" + unusual, report["markdown"])
        html = inv.page(report)
        self.assertNotIn(unusual, html)
        payload = html.split('id="payload">', 1)[1].split("</script>", 1)[0]
        self.assertEqual(json.loads(payload)["report"], report)

    @patch("inventory.http.client.HTTPConnection")
    def test_no_network_by_default(self, connection):
        inv.analyze(SAMPLE)
        connection.assert_not_called()

    @patch("inventory.http.client.HTTPConnection")
    def test_model_receives_only_outline(self, connection):
        response = connection.return_value.getresponse.return_value
        response.status = 200
        response.read.return_value = b'{"response":"Review note"}'
        report = inv.analyze(SAMPLE, notes=True)
        self.assertIn("Review note", report["markdown"])
        body = json.loads(connection.return_value.request.call_args.args[2])
        self.assertIn("above_average", body["prompt"])
        self.assertNotIn("cutoff = mean", body["prompt"])
        self.assertTrue(connection.return_value.close.called)

    @patch("inventory.http.client.HTTPConnection")
    def test_local_model_failure(self, connection):
        connection.return_value.request.side_effect = OSError("private diagnostic")
        with self.assertRaisesRegex(inv.ModelError, "unavailable"):
            inv.analyze(SAMPLE, notes=True)
        self.assertTrue(connection.return_value.close.called)


try:
    from fastapi.testclient import TestClient
    import httpx
except ImportError:
    TestClient = None


@unittest.skipUnless(TestClient, "Install web requirements and httpx for HTTP tests")
class WebTests(unittest.TestCase):
    def setUp(self):
        from main import app
        self.client = TestClient(app)
        self.addCleanup(self.client.close)

    def test_home_and_both_formats(self):
        self.assertIn("API explorer", self.client.get("/").text)
        files = {"file": ("sample.py", SAMPLE)}
        result = self.client.post("/inspect", files=files)
        self.assertEqual(result.status_code, 200)
        self.assertEqual(result.json(), inv.analyze(SAMPLE))
        download = self.client.post("/generate-readme", files=files)
        self.assertEqual(download.text, result.json()["markdown"])
        self.assertIn("README.md", download.headers["content-disposition"])
        self.assertEqual(download.headers["cache-control"], "no-store")

    def test_invalid_uploads(self):
        for name, data, code in [("x.txt", SAMPLE, 422), ("x.py", b"def bad(", 422),
                                 ("x.py", b"x"*160000, 413)]:
            response = self.client.post("/inspect", files={"file": (name, data)})
            self.assertEqual(response.status_code, code)
        self.assertEqual(self.client.post("/inspect", headers={"Origin":"https://example.org"},
                                          files={"file": ("x.py", SAMPLE)}).status_code, 403)

    @patch("inventory.summarize", side_effect=inv.ModelError("Local notes unavailable."))
    def test_notes_failure_is_explicit(self, summarize):
        response = self.client.post("/inspect?notes=true", files={"file": ("x.py", SAMPLE)})
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json()["detail"], "Local notes unavailable.")


if __name__ == "__main__":
    unittest.main()
