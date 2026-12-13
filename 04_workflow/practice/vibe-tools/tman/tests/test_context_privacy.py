import asyncio
import builtins
import hashlib
import json
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

from support import *
from tman.context import ContextReader, _resource_path
from tman.privacy import blocked_file, digest_parts, redact, redact_json, safe_context, validate_recommendation


class PrivacyTests(unittest.TestCase):
    def test_secret_values_and_goals_are_masked(self):
        values = ["API_KEY=TEST_FAKE_SECRET", 'password = "TEST_FAKE_SECRET"',
                  "access_token: 'TEST_FAKE_SECRET'", "Bearer TEST_FAKE_SECRET",
                  "sk-TESTFAKESECRET123", "ghp_TESTFAKESECRET123"]
        for value in values:
            with self.subTest(value=value):
                self.assertNotIn("TEST_FAKE_SECRET", redact(value))
                self.assertNotIn("TESTFAKESECRET", redact(value))
                self.assertIn("***", redact(value))
        self.assertEqual(redact_json({"api_key": "ordinary-secret"}), {"api_key": "***"})

    def test_private_key_blocks_and_sensitive_files(self):
        self.assertEqual(redact("-----BEGIN PRIVATE KEY-----\nsecret\n-----END PRIVATE KEY-----"), "***")
        for path in (".env", ".env.local", "private.pem", "id_ed25519", ".aws/credentials", "cert.p12"):
            self.assertTrue(blocked_file(Path(path)))
        self.assertFalse(blocked_file(Path("src/main.py")))

    def test_fingerprint_uses_filtered_values_and_length_prefixes(self):
        first = safe_context(goal="API_KEY=FIRST_PRIVATE_VALUE")
        second = safe_context(goal="API_KEY=SECOND_PRIVATE_VALUE")
        self.assertEqual(first.fingerprint, second.fingerprint)
        self.assertNotEqual(digest_parts("ab", "c"), digest_parts("a", "bc"))
        self.assertNotEqual(safe_context(goal="one").fingerprint, safe_context(goal="two").fingerprint)
        self.assertNotEqual(safe_context(file_path="/a", cursor_line=1, snippet="x").fingerprint,
                            safe_context(file_path="/a", cursor_line=2, snippet="x").fingerprint)

    def test_recommendation_executable_and_shell_rules(self):
        for command in ("curl https://example.invalid", "target file", "env tar -tf a", "sudo tar -tf a",
                        "tar; curl x", "tar | cat", "tar && ls", "tar $(ls)", "tar `ls`",
                        "tar > out", "tar <(ls)", "tar\nls", "tar\x00", "tar 'unclosed"):
            with self.subTest(command=command):
                self.assertEqual(validate_recommendation(command, "tar").error.code, "INVALID_RESPONSE")
        self.assertEqual(validate_recommendation("tar -tf 'file name.tar'", "tar").value, "tar -tf 'file name.tar'")

    def test_non_file_uris_and_remote_file_authorities_are_rejected(self):
        for value in ("https://example.invalid/x", "vscode-remote://host/x", "file://evil.invalid/etc/a",
                      "file:///tmp/a?query", "file:///tmp/a%00b", {"scheme": "https", "path": "/tmp/a"}):
            self.assertIsNone(_resource_path(value))
        self.assertEqual(_resource_path("file:///tmp/file%20name.py"), Path("/tmp/file name.py"))


class ContextTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.storage = self.root / "workspaceStorage"
        self.workspace = self.storage / "one"
        self.workspace.mkdir(parents=True)
        self.file = self.root / "main.py"
        self.file.write_text("\n".join(f"line {i}" for i in range(1, 121)))

    def database(self, file=None, line=83.39, state=None):
        file = file or self.file
        state = state or {"activeEditor": {"resource": file.as_uri(), "options": {"selection": {"startLineNumber": line}}}}
        db = self.workspace / "state.vscdb"
        with sqlite3.connect(db) as connection:
            connection.execute("CREATE TABLE IF NOT EXISTS ItemTable (key TEXT, value TEXT)")
            connection.execute("DELETE FROM ItemTable")
            connection.execute("INSERT INTO ItemTable VALUES (?, ?)", ("editorpart.state", json.dumps(state)))
        connection.close()
        return db

    async def test_decimal_cursor_read_only_db_and_maximum_thirty_lines(self):
        db = self.database()
        before = hashlib.sha256(db.read_bytes()).hexdigest()
        result = await ContextReader(self.storage).collect("password=FAKE_PRIVATE_VALUE")
        self.assertTrue(result.is_ok)
        self.assertEqual(result.value.cursor_line, 83)
        self.assertEqual(len(result.value.snippet.splitlines()), 30)
        self.assertIn("line 83", result.value.snippet)
        self.assertNotIn("FAKE_PRIVATE_VALUE", str(result.value))
        self.assertEqual(hashlib.sha256(db.read_bytes()).hexdigest(), before)

    async def test_cursor_clamping_and_unicode_path(self):
        self.file = self.root / "한글 파일.py"
        self.file.write_text("first\nlast")
        self.database(line=99999)
        result = await ContextReader(self.storage).collect("goal")
        self.assertEqual(result.value.cursor_line, 2)
        self.assertEqual(result.value.snippet, "first\nlast")
        self.database(line=-20)
        self.assertEqual((await ContextReader(self.storage).collect("")).value.cursor_line, 1)

    async def test_multiple_workspaces_and_unidentified_active_file_use_goal_only(self):
        db = self.database()
        other = self.storage / "two"
        other.mkdir()
        (other / "state.vscdb").write_bytes(db.read_bytes())
        result = await ContextReader(self.storage).collect("goal")
        self.assertIsNone(result.value.file_path)
        self.assertEqual(result.value.goal, "goal")
        (other / "state.vscdb").unlink()
        self.database(state={"groups": [{"id": 1, "editors": []}]})
        result = await ContextReader(self.storage).collect("goal")
        self.assertIsNone(result.value.file_path)

    async def test_sensitive_file_and_symlink_are_not_opened(self):
        secret = self.root / ".env.local"
        secret.write_text("API_KEY=NEVER_READ_THIS_MARKER")
        alias = self.root / "ordinary.py"
        alias.symlink_to(secret)
        for selected in (secret, alias):
            self.database(file=selected)
            real_open = __import__("os").open
            def guarded(path, *args, **kwargs):
                if Path(path).resolve() == secret.resolve():
                    self.fail("sensitive file must not be opened")
                return real_open(path, *args, **kwargs)
            with patch("tman.context.os.open", guarded):
                result = await ContextReader(self.storage).collect("goal")
            self.assertIsNone(result.value.snippet)
            self.assertIsNone(result.value.file_path)
            self.assertEqual(result.warnings[0].code, "CONTEXT_REDACTED")

    async def test_corrupt_db_missing_file_invalid_numbers_and_decoding_fallback(self):
        db = self.database()
        db.write_bytes(b"not a database")
        result = await ContextReader(self.storage).collect("API_KEY=PRIVATE_FAKE_VALUE")
        self.assertIsNone(result.value.file_path)
        self.assertNotIn("PRIVATE_FAKE_VALUE", str(result))
        db.unlink()
        self.database(file=self.root / "missing.py")
        self.assertIsNone((await ContextReader(self.storage).collect("goal")).value.file_path)
        for invalid in (True, "nan", "inf", "not-a-number"):
            self.database(line=invalid)
            self.assertIsNone((await ContextReader(self.storage).collect("goal")).value.file_path)
        self.file.write_bytes(b"\xff\x00")
        self.database()
        self.assertIsNone((await ContextReader(self.storage).collect("goal")).value.file_path)

    async def test_serialized_grid_group_mru_and_editor_value_adapter(self):
        state = {"activeGroup": 7, "serializedGrid": {"root": {"children": [{"data": {
            "id": 7, "mru": [1, 0], "editors": [
                {"value": json.dumps({"resource": "https://wrong.invalid"})},
                {"value": json.dumps({"resourceJSON": {"scheme": "file", "path": str(self.file)},
                                     "options": {"selection": {"startLineNumber": 42}}})}]}}]}}}
        self.database(state=state)
        result = await ContextReader(self.storage).collect("goal")
        self.assertEqual(result.value.cursor_line, 42)
        self.assertEqual(result.value.file_path, str(self.file.resolve()))

    async def test_database_symlink_outside_storage_is_not_opened(self):
        db = self.database()
        outside = self.root / "outside.vscdb"
        outside.write_bytes(db.read_bytes())
        db.unlink()
        db.symlink_to(outside)
        with patch("tman.context.sqlite3.connect", side_effect=AssertionError("must not connect")):
            result = await ContextReader(self.storage).collect("goal")
        self.assertIsNone(result.value.file_path)
        self.assertEqual(result.warnings[0].code, "CONTEXT_UNAVAILABLE")
