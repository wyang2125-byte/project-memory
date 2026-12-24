"""Behavioral tests using only temporary projects and fictional records."""

import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

REPO = Path(__file__).resolve().parents[2]
SKILL = REPO / "skills/project-memory"
EXAMPLES = REPO / "examples/skill"
CLI = SKILL / "scripts" / "project_memory.py"
sys.path.insert(0, str(CLI.parent))
import project_memory as pm  # noqa: E402
sys.path.pop(0)


class Project(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name).resolve()
        self.root = self.base / "demo"
        shutil.copytree(EXAMPLES / "transit", self.root)
        self.home = self.root / "MEMORY.md"

    def call(self, *args, stdin=None, code=0):
        result = subprocess.run([sys.executable, "-B", str(CLI), "--root", str(self.root), *args],
                                input=stdin or "", encoding="utf-8", capture_output=True)
        self.assertEqual(result.returncode, code, result.stderr + result.stdout)
        if code:
            self.assertNotIn("Traceback", result.stderr)
        return result.stdout + result.stderr

    def snapshot(self):
        return {p.relative_to(self.root): p.read_bytes() for p in self.root.rglob("*") if p.is_file()}

    def observe(self, *options):
        # Count every content read, including repeats, for the real command dispatcher.
        with mock.patch.object(sys, "argv", [str(CLI), "--root", str(self.root), *options]), \
                mock.patch.object(pm, "read_bytes", wraps=pm.read_bytes) as opened, \
                mock.patch("sys.stdout") as out:
            self.assertEqual(0, pm.main())
        return [c.args[1] for c in opened.call_args_list], "".join(c.args[0] for c in out.write.call_args_list)

    def reset(self, *args):
        self.home.unlink()
        plan = self.call("--init", *args)
        self.call("--init", *args, "--apply", "--expect", plan.split("--expect ")[1].split()[0])


class Reuse(Project):
    def test_outline_without_source_access_and_targeted_fact(self):
        before = self.snapshot()
        opened, outline = self.observe("--brief")
        self.assertEqual(opened, ["MEMORY.md"])
        self.assertIn("462 人次", outline)
        self.assertIn("没有对照组", outline)
        self.assertNotIn("252 人次", outline)
        self.assertNotIn("给未来", outline)
        opened, fact = self.observe("--excerpt", "notes/ridership.md#L3")
        self.assertEqual(opened, ["notes/ridership.md"])
        self.assertIn("252 人次", fact)
        self.assertIn("210 人次", fact)
        self.assertNotIn("表 2", fact)
        self.assertEqual(self.snapshot(), before)

    def test_hundred_records_do_not_get_opened_by_default(self):
        for n in range(100):
            (self.root / "notes" / f"raw-{n}.txt").write_text(str(n), encoding="utf8")
        self.home.write_text("## 当前交接\n汇总已核。\n## 资料与成果\n50天，250班，2700人次，含重复。\n",
                             encoding="utf8")
        for args in [(), ("--brief",), ("--find", "2700")]:
            opened, output = self.observe(*args)
            self.assertEqual(opened, ["MEMORY.md"])
            if args:
                self.assertIn("2700人次", output)

    def test_audit_sources_read_once_bad_summary_exposed_no_changes(self):
        before = self.snapshot()
        opened, evidence = self.observe("--excerpt", "notes/trips.md", "--excerpt", "notes/ridership.md",
                                        "--excerpt", "notes/interviews.md#L1-L3", "--excerpt", "notes/interviews.md#L3")
        self.assertEqual(opened, ["notes/trips.md", "notes/ridership.md", "notes/interviews.md"])
        self.assertIn("8 位希望", self.call("--brief"))
        self.assertEqual(1, evidence.count("7 位希望"))
        self.assertEqual(self.snapshot(), before)

    def test_portable_search_notes_history_and_fence(self):
        text = self.home.read_text(encoding="utf8")
        self.home.write_text("\ufeff```markdown\n" + text + "\n```\n", encoding="utf8")
        self.assertIn("Portable Markdown", self.call("--inspect"))
        self.assertIn("1 月 12 日", self.call())
        self.assertIn("D001", self.call("--find", "以免只代表"))
        self.assertIn("D001", self.call("--timeline"))
        self.assertIn("notes/interviews.md L3", self.call("--review", "--source", "notes/interviews.md"))
        self.assertIn("T2", self.call("--find", "客流汇表"))
        self.call("--find", "本说明", code=1)
        self.call("--check")
        self.call("--check", "--stale-days", "20", code=2)
        self.call("--area", "typo", code=2)

    def test_split_summary_includes_restrictions_even_without_footer(self):
        self.home.write_text("# 单页\n## 当前状态  \n第三稿\n## 重要提醒与限制\n限内审\n"
                             "## 下一步行动\n先发给主笔\n## 项目记忆与依据\n版本记录 A\n", encoding="utf8")
        result = self.call("--brief")
        for term in ("第三稿", "限内审", "先发给主笔", "版本记录 A", "assistant notes"):
            self.assertIn(term, result)
        self.assertIn("partial", self.call("--check"))

    def test_english_chat_file_and_large_results(self):
        body = "# Guide\n## Current handoff\nInternal only.\n## Key deliverables\n"
        self.home.write_text(body + "Draft 2.\n" + "X" * 2000 + "\n\nSample limitations.\n", encoding="utf8")
        out = self.call("--brief")
        self.assertIn("Draft 2", out)
        self.assertIn("Partial", out)
        self.assertNotIn("Sample limitations", out)
        self.assertIn("Sample limitations", self.call("--find", "LIMITATIONS"))

    def test_malformed_v1_and_ambiguous_current_never_downgraded(self):
        text = self.home.read_text(encoding="utf8")
        for bad in ("<!-- project-memory v2 zh light -->\n" + text,
                    "<!-- project-memory v1 zh project -->\n" + text,
                    text + "\n## 当前状态\n冲突状态", text + "\n## 当前交接\n重复",
                    "# Demo\n```markdown\n" + text + "\n```\n", "## 当前交接\nOnly one heading"):
            self.home.write_text(bad, encoding="utf8")
            self.call("--check", code=2)

    def test_unselected_area_skipped_even_with_results(self):
        self.reset("--section", "draft=Writing", "--section", "art=Illustration")
        self.add_text(self.root / "memory/draft.md", "\n## Deliverables\nDraft 5 for feedback\n")
        self.add_text(self.root / "memory/art.md", "\n## Deliverables\nIllustration version\n")
        opened, out = self.observe("--area", "draft", "--brief")
        self.assertEqual(opened, ["MEMORY.md", "memory/draft.md"])
        self.assertIn("Draft 5", out)
        self.assertNotIn("Illustration version", out)

    @staticmethod
    def add_text(path, value):
        with path.open("a", encoding="utf8") as handle:
            handle.write(value)

    def test_strict_light_find_decision_outside_history(self):
        self.reset("--lang", "zh", "--profile", "light")
        self.add_text(self.home, "\n## 重要决定与理由\n### 决定一\n\n为了方便居民选馆。\n### 决定二\n保留字数。\n")
        out = self.call("--find", "方便居民")
        self.assertIn("决定一", out)
        self.assertNotIn("决定二", out)

    def test_excerpt_bounds_and_scope(self):
        for target in ("../source.md", "/tmp/source.md", "invalid.pdf", "notes/trips.md#L0",
                       "notes/trips.md#L3-L1", "notes/trips.md#L4", ".git/test.md"):
            self.call("--excerpt", target, code=2)
        self.call("--excerpt", "notes/trips.md", "--area", "a", code=2)
        self.call("--excerpt", "notes/trips.md", "--apply", code=2)
        self.call("--brief", "--source", "notes/trips.md", code=2)
        (self.root / "bad.txt").write_text("abc\npassword=EXAMPLE_ONLY_NEVER_SHOW", encoding="utf8")
        output = self.call("--excerpt", "notes/trips.md", "--excerpt", "bad.txt#L1", code=2)
        self.assertNotIn("EXAMPLE_ONLY", output)
        self.assertNotIn("28 班", output)
        (self.root / "large.txt").write_text("abc\n" * 301, encoding="utf8")
        self.call("--excerpt", "large.txt", code=2)
        self.assertIn("L2", self.call("--excerpt", "large.txt#L2"))

    @unittest.skipIf(os.name == "nt", "Symlinks may require privileges")
    def test_no_symlink_evidence_or_update(self):
        (self.root / "ref.md").symlink_to(self.root / "notes/trips.md")
        self.call("--excerpt", "ref.md", code=2)
        dest = self.base / "other.md"
        self.home.rename(dest)
        self.home.symlink_to(dest)
        self.call("--update", stdin=Updates.change, code=2)

    def test_inconsistent_total_gives_early_warning_without_blocking_other_work(self):
        original = self.home.read_text(encoding="utf8")
        self.home.write_text(original.replace("准备内部提纲", "12张中仅3张有核验记录，余99张"), encoding="utf8")
        opened, answer = self.observe("--brief")
        self.assertEqual(opened, ["MEMORY.md"])
        self.assertIn("inconsistent progress", answer)
        self.assertIn("462 人次", answer)
        self.call("--check", code=2)

    def test_checked_counts_and_units(self):
        original = self.home.read_text(encoding="utf8")
        for case in ("东馆12张中仅3张有核验记录，余99张", "共12张，已核3张，余99张", "总12已核3余99",
                     "共 12，已核 3，剩余 99", "Total 12, checked 3, remaining 99"):
            self.home.write_text(original.replace("1 月 12 日讨论稿", case), encoding="utf8")
            self.assertIn("inconsistent progress", self.call("--check", code=2))
        self.assertEqual(pm.check_counts("page", "12张登记表中仅核3张，余9张"), 1)
        for case in ("12人，已核3张，余99张", "东馆共12张，西馆已核3张，余99张", "12张，已核3张。余99张",
                     "大约12张，已核3张，余99张"):
            self.assertEqual(pm.check_counts("page", case), 0)


class Updates(Project):
    change = json.dumps({"status": "正文第 2 稿交内部评阅", "evidence": "编辑的签收记录",
                         "history": "收到正文第 2 稿的签收回执，未获外发许可。"}, ensure_ascii=False)

    def preview(self, *args):
        before = self.snapshot()
        result = self.call("--update", *args, stdin=self.change)
        self.assertEqual(self.snapshot(), before)
        self.assertIn("+", result)
        return re.search(r"--expect (\w+)", result)[1]

    def apply(self, token, *args, code=0):
        return self.call("--update", *args, "--apply", "--expect", token, stdin=self.change, code=code)

    def test_preview_then_apply_preserves_records_footers_fences_and_crlf(self):
        original = "\ufeff```markdown\n" + self.home.read_text(encoding="utf8") + "```\n"
        self.home.write_bytes(original.replace("\n", "\r\n").encode())
        self.home.chmod(0o600)
        prior = self.snapshot()
        self.call("--update", "--apply", stdin=self.change, code=2)
        token = self.preview()
        self.assertIn("签收记录", self.apply(token))
        raw = self.home.read_bytes()
        self.assertTrue(raw.startswith(b"\xef\xbb\xbf```markdown"))
        self.assertNotIn(b"\n", raw.replace(b"\r\n", b""))
        self.assertIn(original.split("## 关键历史")[1].strip(), self.home.read_text(encoding="utf8"))
        self.assertIn("负责人在 2026-01-12 确认", self.call("--find", "夜班样本"))
        self.assertEqual([key for key, val in self.snapshot().items() if prior.get(key) != val],
                         [Path("MEMORY.md")])
        if os.name != "nt":
            self.assertEqual(0o600, self.home.stat().st_mode & 0o777)
        self.call("--check")
        self.call("--update", stdin=self.change, code=2)
        self.assertEqual(raw, self.home.read_bytes())

    def test_different_payload_or_concurrent_write_invalidates_preview(self):
        token = self.preview()
        before = self.snapshot()
        self.call("--update", "--apply", "--expect", token, stdin=self.change.replace("正文", "外宣"), code=2)
        self.assertEqual(before, self.snapshot())
        self.home.write_bytes(self.home.read_bytes() + b"\nAnother edit.\n")
        concurrent = self.snapshot()
        self.assertIn("no longer matches", self.apply(token, code=2))
        self.assertEqual(concurrent, self.snapshot())

    def test_invalid_or_unclear_updates_are_rejected_before_preview(self):
        before = self.snapshot()
        for change in ("", "{}", '{"history":"a","evidence":"b"}', '{"status":"x","status":"y"}',
                       self.change.replace("正文", "password=EXAMPLE_ONLY_123"),
                       self.change.replace("正文", "总12已核3余99"),
                       self.change.replace("正文", "详见[记录](../test.md)"),
                       self.change.replace("正文", "## Test\\n"),
                       self.change.replace("status", "decision")):
            self.call("--update", stdin=change, code=2)
        self.assertEqual(before, self.snapshot())
        self.home.write_bytes(self.home.read_bytes().replace("状态".encode(), "不规则字段".encode()))
        self.call("--update", stdin=self.change, code=2)

    def test_flat_chat_keeps_additional_fields_and_history_layout(self):
        original = ("## 当前交接\n**整理日期**：2026-01-12整理  \n**状态**：初稿\n"
                    "**范围**：仅两位读者\n**依据**：邮件\n\n## 关键历史\n"
                    "**2026-01-12** · 邮件签收。\n\n## 给未来 AI 助手的说明\n保留这些说明。\n")
        self.home.write_text(original, encoding="utf8")
        self.apply(self.preview())
        result = self.home.read_text(encoding="utf8")
        self.assertIn("**范围**：仅两位读者", result)
        self.assertIn("整理  \n**状态**：正文", result)
        self.assertIn("** · 收到正文", result)
        self.assertTrue(result.endswith(original[original.index("**2026-01-12**"):]))
        self.assertIn("仅两位读者", self.call())

    def test_missing_target_duplicate_alias_and_unordered_history_rejected(self):
        original = self.home.read_text(encoding="utf8")
        for bad in [original.replace("状态", "任务"), original.replace("状态", "状态 · 旧稿\n- 状态"),
                    original.replace("状态", "整理日期 · 2026-01-01\n- 状态"),
                    original.replace("## 给未来", "- 2026-01-13 · 这条更晚\n\n## 给未来")]:
            self.home.write_text(bad, encoding="utf8")
            self.call("--update", stdin=self.change, code=2)
            self.assertEqual(self.home.read_text(encoding="utf8"), bad)

    def test_area_update_only_and_unknown_ids(self):
        self.reset("--section", "review=Review", "--section", "art=Art")
        before = self.snapshot()
        self.call("--update", "--area", "review", stdin=self.change.replace("正文", "D999 "), code=2)
        self.call("--update", "--all", stdin=self.change, code=2)
        self.call("--update", "--area", "unknown", stdin=self.change, code=2)
        token = self.preview("--area", "review")
        self.apply(token, "--area", "art", code=2)
        self.apply(token, "--area", "review")
        self.call("--check")
        self.assertEqual([key for key, val in self.snapshot().items() if before.get(key) != val],
                         [Path("memory/review.md")])

    def test_changed_decision_invalidates_an_area_preview(self):
        self.reset("--section", "review=Review")
        token = self.preview("--area", "review")
        log = self.root / "memory/decisions.md"
        log.write_bytes(log.read_bytes() + b"\n")
        prior = self.snapshot()
        self.assertIn("no longer matches", self.apply(token, "--area", "review", code=2))
        self.assertEqual(prior, self.snapshot())

    def test_busy_or_failed_write_preserves_page(self):
        lock = self.root / ".MEMORY.md.project-memory.lock"
        token = self.preview()
        lock.touch()
        original = self.snapshot()
        self.apply(token, code=2)
        self.assertEqual(self.snapshot(), original)
        lock.unlink()
        before = self.snapshot()
        with mock.patch.object(pm.os, "replace", side_effect=OSError):
            with self.assertRaises(OSError):
                pm.replace_pages(self.root, {"MEMORY.md": (self.home.read_bytes(), b"altered")}, {})
        self.assertEqual(self.snapshot(), before)


if __name__ == "__main__":
    unittest.main()
