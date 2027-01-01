"""Offline unit tests: no network, database or bucket needed."""
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

SCRIPTS = Path(__file__).resolve().parents[1] / "agent/skills/research-vault/scripts"
sys.path.insert(0, str(SCRIPTS))
import research_db as rdb

STORAGE_ENV = {
    "AWS_ACCESS_KEY_ID": "test-id",
    "AWS_SECRET_ACCESS_KEY": "test-secret",
    "AWS_ENDPOINT_URL_S3": "https://storage.example.test",
    "AWS_REGION": "us-east-2",
}


class SourceKeyTests(unittest.TestCase):
    def test_key_is_stable_and_distinct_per_url(self):
        key = rdb.source_key_for("https://example.com/a?b=1")
        self.assertEqual(key, rdb.source_key_for("https://example.com/a?b=1"))
        self.assertNotEqual(key, rdb.source_key_for("https://example.com/a?b=2"))
        self.assertRegex(key, r"^research/[0-9a-f]{64}$")


class StorageClientTests(unittest.TestCase):
    def test_missing_config_names_the_variables(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            with self.assertRaises(SystemExit) as ctx:
                rdb.get_storage()
        self.assertIn("AWS_ENDPOINT_URL_S3", str(ctx.exception))

    def test_presigned_url_is_path_style_sigv4(self):
        with mock.patch.dict(os.environ, STORAGE_ENV, clear=True):
            url = rdb.presign_source("research/abc", expires_in=60)
        self.assertTrue(
            url.startswith(f"https://storage.example.test/{rdb.SOURCE_BUCKET}/research/abc?")
        )
        self.assertIn("X-Amz-Algorithm=AWS4-HMAC-SHA256", url)
        self.assertNotIn("test-secret", url)


class LoadSourceTests(unittest.TestCase):
    def test_file_bytes_are_kept_verbatim(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "note.md"
            path.write_bytes("  héllo\n".encode())
            source = rdb.load_file(str(path))
        self.assertEqual(source.body, "  héllo\n".encode())
        self.assertEqual(source.text, "héllo")
        self.assertEqual(source.content_type, "text/markdown")

    def test_crlf_is_normalized_only_in_text(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "note.txt"
            path.write_bytes(b"one\r\n\r\ntwo")
            source = rdb.load_file(str(path))
        self.assertEqual(source.body, b"one\r\n\r\ntwo")
        self.assertEqual(source.text, "one\n\ntwo")

    def test_fetch_keeps_html_and_extracts_text(self):
        html = b"<html><script>x()</script><p>Body text</p></html>"
        resp = mock.Mock(
            content=html, text=html.decode(), headers={"Content-Type": "text/html; charset=utf-8"}
        )
        with mock.patch.object(rdb.requests, "get", return_value=resp):
            source = rdb.fetch_url("https://example.com")
        self.assertEqual(source.body, html)
        self.assertEqual(source.text, "Body text")
        self.assertEqual(source.content_type, "text/html; charset=utf-8")


class ConnectionTests(unittest.TestCase):
    def _connect(self, ready):
        calls = []
        with (
            mock.patch.dict(os.environ, {"DATABASE_URL": "pooled", "DATABASE_URL_UNPOOLED": "direct"}, clear=True),
            mock.patch.object(rdb.psycopg, "connect", side_effect=lambda url, **kw: calls.append(url) or mock.MagicMock()),
            mock.patch.object(rdb, "schema_ready", return_value=ready),
            mock.patch.object(rdb, "init_schema", side_effect=lambda conn: calls.append("init")),
            mock.patch.object(rdb, "register_vector", side_effect=lambda conn: calls.append("register")),
        ):
            rdb.get_conn()
        return calls

    def test_fresh_database_creates_schema_directly_before_registering_vector(self):
        self.assertEqual(self._connect(ready=False), ["pooled", "direct", "init", "register"])

    def test_existing_schema_skips_ddl(self):
        self.assertEqual(self._connect(ready=True), ["pooled", "register"])


if __name__ == "__main__":
    unittest.main()
