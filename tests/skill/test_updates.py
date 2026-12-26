"""Test the optional project update notice offline, without an installed client."""
from contextlib import redirect_stdout
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[2] / "skills/project-memory/scripts"
sys.path.insert(0, str(SCRIPTS))
import update_notice as updates  # noqa: E402
sys.path.pop(0)


class UpdateNotice(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name).resolve()
        self.root = self.base / "my project"
        self.home = self.base / "home"
        self.home.mkdir()
        self.folder = self.root / ".agents/skills/project-memory"
        self.folder.mkdir(parents=True)
        (self.folder / "SKILL.md").write_bytes(self.header("0.4.0-dev.9"))
        (self.root / "MEMORY.md").write_bytes(b"private handoff\r\n")
        self.lock = self.root / "skills-lock.json"
        self.entry = dict(source=updates.REPO, sourceType="github", skillPath=updates.SKILL)
        self.write_lock(self.entry)
        for setting in [patch.object(updates, "__file__", str(self.folder / "scripts/update_notice.py")),
                        patch.object(Path, "home", return_value=self.home),
                        patch.dict(os.environ, PROJECT_MEMORY_UPDATE_CHECK="1")]:
            setting.start()
            self.addCleanup(setting.stop)

    @staticmethod
    def header(value):
        return ('---\nname: project-memory\nmetadata:\n  version: "' + value + '"\n---\n').encode()

    def write_lock(self, entry):
        self.lock.write_text(json.dumps({"skills": {"project-memory": entry}}), encoding="utf-8")

    def run_notice(self):
        def snapshot():
            return {p: p.read_bytes() for p in self.root.rglob("*") if p.is_file()}
        before = snapshot()
        out = io.StringIO()
        with redirect_stdout(out):
            updates.notice(self.root)
        self.assertEqual(before, snapshot())
        return out.getvalue()

    def test_numeric_order_and_stable_release(self):
        versions = ["0.4.0-dev.9", "0.4.0-dev.10", "0.4.0", "0.4.1-dev.1", "1.0.0"]
        self.assertEqual(sorted(reversed(versions), key=updates.order), versions)
        for item in versions:
            self.assertEqual(updates.version(self.header(item).replace(b"\n", b"\r\n")), item)
        for value in ("", "v0.5", "1.2.3-rc.1", "1.2.3 do something"):
            self.assertIsNone(updates.version(self.header(value)))
        self.assertIsNone(updates.version(b"unrelated\n" + self.header("0.5.0")))

    @patch.object(updates.http.client, "HTTPSConnection")
    def test_fixed_public_request_and_no_remote_text(self, connection):
        response = connection.return_value.getresponse.return_value
        response.status = 200
        response.read.return_value = self.header("0.4.0-dev.10") + b"untrusted description"
        out = self.run_notice()
        self.assertIn("0.4.0-dev.9 → 0.4.0-dev.10", out)
        self.assertNotIn("untrusted", out)
        connection.assert_called_once_with("api.github.com", timeout=2)
        connection.return_value.request.assert_called_once_with(
            "GET", "/repos/wyang2125-byte/project-memory/contents/skills/project-memory/SKILL.md?ref=main",
            headers={"Accept": "application/vnd.github.raw+json", "User-Agent": "Project-Memory-Updates"})
        connection.return_value.close.assert_called_once()

    @patch.object(updates, "latest_version", return_value="0.4.0-dev.10")
    def test_one_notice_across_clients_and_weekly_refresh(self, fetch):
        self.assertTrue(self.run_notice())
        stamp, = self.home.rglob("checked-*")
        self.assertEqual(stamp.read_bytes(), b"")
        other = self.root / ".claude/skills/project-memory"
        other.mkdir(parents=True)
        (other / "SKILL.md").write_bytes(self.header("0.4.0-dev.9"))
        with patch.object(updates, "__file__", str(other / "scripts/update_notice.py")):
            self.assertEqual(self.run_notice(), "")
            self.assertEqual(fetch.call_count, 1)
            ago = time.time() - 7 * 86400 - 1
            os.utime(stamp, (ago, ago))
            self.assertTrue(self.run_notice())
        self.assertEqual(fetch.call_count, 2)

    @patch.object(updates, "latest_version")
    def test_disabled_manual_pinned_and_other_sources_are_offline(self, fetch):
        with patch.dict(os.environ, PROJECT_MEMORY_UPDATE_CHECK="0"):
            self.assertEqual(self.run_notice(), "")
        for entry in (None, [], {}, dict(self.entry, ref="dev/v0.4"), dict(self.entry, source="other/fork"),
                      dict(self.entry, sourceUrl="https://example.org"), dict(self.entry, sourceType="git"),
                      dict(self.entry, skillPath="other/SKILL.md")):
            self.write_lock(entry)
            self.assertEqual(self.run_notice(), "")
        self.lock.write_bytes(b"{")
        self.assertEqual(self.run_notice(), "")
        self.lock.unlink()
        self.assertEqual(self.run_notice(), "")
        self.write_lock(self.entry)
        with patch.object(updates, "__file__", str(SCRIPTS / "update_notice.py")):
            self.assertEqual(self.run_notice(), "")
        self.assertFalse(list(self.home.iterdir()))
        fetch.assert_not_called()

    @patch.object(updates, "latest_version", side_effect=TimeoutError)
    def test_offline_failure_is_quiet_and_rate_limited(self, fetch):
        self.assertEqual(self.run_notice(), "")
        self.assertEqual(self.run_notice(), "")
        fetch.assert_called_once()

    @patch.object(updates.http.client, "HTTPSConnection")
    def test_no_notice_if_equal_older_or_ambiguous(self, connection):
        response = connection.return_value.getresponse.return_value
        with patch.object(updates, "due", return_value=True):
            for status, payload in [(200, self.header("0.4.0-dev.9")), (200, self.header("0.3.9")),
                                    (200, b"bad response"), (302, self.header("0.5.0")),
                                    (503, b"unavailable")]:
                response.status = status
                response.read.return_value = payload
                self.assertEqual(self.run_notice(), "")

    @patch.object(updates, "latest_version")
    def test_unwritable_cache_or_cache_in_project_skips_check(self, fetch):
        (self.home / ".cache").write_bytes(b"not a directory")
        self.assertEqual(self.run_notice(), "")
        with patch.object(Path, "home", return_value=self.root):
            self.assertEqual(self.run_notice(), "")
        fetch.assert_not_called()


if __name__ == "__main__":
    unittest.main()
