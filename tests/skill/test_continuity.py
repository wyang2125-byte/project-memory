"""End-to-end checkpoint operations in temporary fictional projects."""

import hashlib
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
CLI = REPO / "skills/project-memory/scripts/project_memory.py"
EXAMPLES = REPO / "examples/skill"
sys.path.insert(0, str(CLI.parent))
import project_memory as pm  # noqa: E402
sys.path.pop(0)


class Checkpoints(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve() / "test project"
        shutil.copytree(EXAMPLES / "one-page", self.root)
        self.home = self.root / "MEMORY.md"
        self.plan = dict(date="2026-01-15", by="编辑", source="评审展示稿", version="展览方案 1",
                         delivery="shown", points=[dict(quote="仅提供纸质地图。", reason="便于现场标注。"),
                                                   dict(quote="增设人工问询台。", reason="减少排队。")])
        self.reply = dict(date="2026-01-17", by="策展人", source="一月评审",
                          items=[dict(point=2, state="change", text="保留问询台，先不增员。")])
        self.progress = dict(status="编辑希望先试读，尚未试读。", evidence="编辑一月来信。", history="收到试读意愿。")

    def snapshot(self):
        return {p.relative_to(self.root): p.read_bytes() for p in self.root.rglob("*") if p.is_file()}

    def call(self, *args, data=None, code=0):
        raw = data if isinstance(data, str) else json.dumps(data, ensure_ascii=False) if data else ""
        result = subprocess.run([sys.executable, "-B", str(CLI), "--root", str(self.root), *args],
                                input=raw, encoding="utf-8", capture_output=True)
        self.assertEqual(code, result.returncode, result.stderr + result.stdout)
        self.assertNotIn("Traceback", result.stderr)
        if code:
            self.assertNotIn("Saved ·", result.stdout)
        return result.stdout + result.stderr

    def preview(self, *args, data=None):
        before = self.snapshot()
        result = self.call(*args, data=data)
        self.assertEqual(before, self.snapshot())
        return "--apply", "--expect", re.search(r"--expect ([a-f0-9]{64})", result)[1]

    def save(self, *args, data=None):
        receipt = self.call(*args, *self.preview(*args, data=data), data=data)
        recorded = json.loads(receipt.split("Saved · ")[1])
        for name, digest in recorded.items():
            self.assertEqual(hashlib.sha256((self.root / name).read_bytes()).hexdigest(), digest)
        return set(recorded)

    def observe(self, *args):
        with mock.patch.object(sys, "argv", [str(CLI), "--root", str(self.root), *args]), \
                mock.patch.object(pm, "read_bytes", wraps=pm.read_bytes) as opened, \
                mock.patch("sys.stdout") as out:
            self.assertEqual(pm.main(), 0)
        return [c.args[1] for c in opened.call_args_list], "".join(c.args[0] for c in out.write.call_args_list)

    def read_id(self, *args):
        out = self.call(*args)
        return "--expected-version", re.search(r"^Read version · --expected-version ([pi][0-9a-f]{64})$",
                                               out, re.M)[1]

    def test_resume_counts_only_managed_records_even_on_portable_pages(self):
        self.home.write_text("# Draft\n## Current status\nAwaiting edits.\n## Results\nOld notes.\n"
                             "## Constraints\nInternal only.\n## History\n- 2026-01-12 · Initial draft.\n",
                             encoding="utf-8")
        opened, out = self.observe("--resume")
        self.assertEqual(opened, ["MEMORY.md"])
        self.assertIn("Registered here · proposals 0 · results 0 · inbox checkpoints 0", out)
        self.assertEqual(out.count("Internal only."), 1)
        self.assertIn("Old notes.", self.call("--brief"))

    def test_resume_source_first_read_and_delta_are_scoped_and_read_only(self):
        path = self.root / "mail.txt"
        path.write_bytes(b"first\r\n\r\nsecond\r\n")
        other = self.root / "other.md"
        other.write_text("unrelated", encoding="utf-8")
        self.save("--progress", "--track", "other.md#L1", data=self.progress)
        before = self.snapshot()
        self.assertIn("No checkpoint", self.call("--changes", "mail.txt", code=2))
        self.assertEqual(self.observe("--resume")[0], ["MEMORY.md"])
        args = ("--resume", "--source", "mail.txt")
        opened, out = self.observe(*args)
        self.assertEqual(opened, ["MEMORY.md", "mail.txt"])
        self.assertIn("方案 0 · 成果 0 · 收件位置 1", out)
        self.assertIn("other.md#L1", out)
        self.assertIn("no checkpoint · first read", out)
        self.assertIn("L1 · first\nL2 · \nL3 · second", out)
        self.assertNotIn("unrelated", out)
        self.assertEqual(self.snapshot(), before)
        self.save("--update", "--track", "mail.txt#L1", *self.read_id(*args),
                  data=dict(open="核对第二封。", evidence="已读第一封。", history="登记第一封。"))
        before = self.snapshot()
        opened, delta = self.observe(*args)
        self.assertEqual(opened, ["MEMORY.md", "mail.txt"])
        self.assertIn("收件位置 2", delta)
        self.assertIn("other.md#L1", delta)
        self.assertNotIn("mail.txt#L1", delta)
        self.assertNotIn("first", delta)
        self.assertIn("L3 · second", delta)
        self.assertEqual(self.read_id(*args), self.read_id("--changes", "mail.txt"))
        self.assertEqual(self.snapshot(), before)
        path.write_text("edited\n\nsecond\nthird", encoding="utf-8")
        warning = self.call(*args, code=2)
        self.assertIn("Earlier lines changed", warning)
        self.assertNotIn("third", warning)

    def test_first_read_empty_and_partial_do_not_claim_the_log_is_complete(self):
        path = self.root / "mail.md"
        args = ("--resume", "--source", "mail.md")
        path.touch()
        self.assertIn("no checkpoint · empty file", self.call(*args))
        path.write_text("reply\n" * 300 + "pending\n", encoding="utf-8")
        out = self.call(*args)
        self.assertIn("L300 · reply", out)
        self.assertIn("Partial · check remaining lines from L301 through L301", out)
        self.assertNotIn("pending", out)
        self.assertIn("L301 · pending", self.call("--excerpt", "mail.md#L301"))
        path.write_text("start\n" + "x" * 24000 + "\nend", encoding="utf-8")
        out = self.call(*args)
        self.assertIn("from L2 through L3", out)
        self.assertNotIn("L3 · end", out)
        self.assertNotIn("收件记录位置", self.home.read_text(encoding="utf-8"))

    def test_resume_source_rejects_ambiguous_private_and_non_project_inputs(self):
        self.home.unlink()
        self.save("--init", "--section", "a=Area")
        (self.root / "a.md").write_text("do not print", encoding="utf-8")
        (self.root / "b.md").write_text("password=EXAMPLE_ONLY_DO_NOT_PRINT", encoding="utf-8")
        before = self.snapshot()
        for opt in [("a.md", "--source", "b.md"), ("a.md", "--all"), ("a.md", "--apply", "--expect", "old"),
                    ("b.md",), ("",), ("../a.md",), ("missing.md",), ("MEMORY.md",), ("memory/a.md",),
                    ("memory/decisions.md",), (".git/test.md",), (".agents/skills/sample/SKILL.md",)]:
            out = self.call("--resume", "--source", *opt, code=2)
            for value in ("do not print", "EXAMPLE_ONLY", "Read version"):
                self.assertNotIn(value, out)
        self.assertEqual(self.snapshot(), before)

    def test_delivery_keeps_limits_on_overview_and_selected_area_without_other_reads(self):
        self.home.unlink()
        self.save("--init", "--section", "doc=Writing", "--section", "art=Illustration")
        for path, text in (("MEMORY.md", "Drafts only."), ("memory/doc.md", "No quotes."),
                           ("memory/art.md", "Only sketch.")):
            with (self.root / path).open("a", encoding="utf-8") as handle:
                handle.write("\n## Restrictions\n" + text + "\n")
        target = ("--area", "doc")
        self.save("--update", "--with-record", "draft", "--result", "survey", *target,
                  data=dict(self.research(), record=self.plan))
        before = self.snapshot()
        for args in [("--brief", "--result", "survey"), ("--discussion", "draft", "--point", "2"), ("--resume",)]:
            opened, out = self.observe(*target, *args)
            self.assertEqual(opened, ["MEMORY.md", "memory/doc.md"])
            for limit in ("Drafts only.", "No quotes."):
                self.assertEqual(out.count(limit), 1)
            self.assertNotIn("Only sketch.", out)
            if "--discussion" in args:
                self.assertIn(self.plan["points"][1]["reason"], out)
                self.assertNotIn(self.plan["points"][0]["reason"], out)
            if "--brief" in args:
                self.assertIn(self.research()["result"]["limits"], out)
        self.assertEqual(before, self.snapshot())

    def test_chinese_limits_are_delivered_once_including_the_source_view(self):
        with self.home.open("a", encoding="utf-8") as handle:
            handle.write("\n## 使用限制\n限审阅人内部使用。\n")
        (self.root / "mail.txt").write_text("draft\n", encoding="utf-8")
        self.save("--progress", "--track", "mail.txt#L1", data=self.progress)
        for args in (("--resume",), ("--brief",), ("--changes", "mail.txt"), ("--resume", "--source", "mail.txt")):
            self.assertEqual(self.call(*args).count("限审阅人内部使用。"), 1)

    def test_resume_keeps_separate_reply_states_and_inbox_positions(self):
        shutil.copytree(EXAMPLES / "exhibition", self.root, dirs_exist_ok=True)
        self.save("--feedback", "guide-1", data=dict(self.reply, items=[
            dict(point=1, state="accepted", text="只用于试展。"),
            dict(point=2, state="open", text="等试走意见。")]))
        before = self.snapshot()
        files, out = self.observe("--resume")
        self.assertEqual(files, ["MEMORY.md"])
        for word in ("已展示", "1. 每位", "认可 · 策展人 · 只用于试展", "待定 · 策展人 · 等试走",
                     "未记录反馈", "未批准印刷", "--brief --result visit", "两个群体可能重叠", "notes/walk.md#L4"):
            self.assertIn(word, out)
        self.assertNotIn("只走了西厅", out)
        self.assertNotIn("12 人提到", out)
        self.assertEqual(before, self.snapshot())
        self.assertIn("未记录反馈的项状态未知", self.call("--discussion", "guide-1"))
        self.assertIn("只走了西厅", self.call("--changes", "notes/walk.md"))

    def test_resume_keeps_replies_on_original_version_ignores_drafts_and_marks_old_replies(self):
        self.save("--record", "first", data=self.plan)
        self.save("--feedback", "first", data=self.reply)
        late = dict(self.reply, date="2026-01-18", items=[dict(point=2, state="withdrawn", text="撤回这条。")])
        self.save("--feedback", "first", data=late)
        self.save("--record", "new", data=dict(self.plan, delivery="draft", date="2026-01-19", version="未展示版本"))
        out = self.call("--resume")
        self.assertIn("撤回这条", out)
        self.assertIn("--discussion first --point 2", out)
        self.assertNotIn("未展示版本", out)
        self.assertNotIn("先不增员", out)
        self.assertIn("先不增员", self.call("--discussion", "first", "--point", "2"))
        self.save("--record", "shown2", data=dict(self.plan, date="2026-01-20", version="展览方案 2"))
        out = self.call("--resume")
        self.assertIn("展览方案 2", out)
        self.assertNotIn("撤回这条", out)
        self.assertIn("多版并存", out)

    def test_resume_preserves_inbox_and_other_points_when_one_reply_is_too_long(self):
        shutil.copytree(EXAMPLES / "exhibition", self.root, dirs_exist_ok=True)
        self.save("--record", "a", data=self.plan)
        self.save("--feedback", "a", data=dict(self.reply, items=[
            dict(point=1, state="change", text="开头" + "段" * 1800 + "结尾")]))
        out = self.call("--resume")
        for value in ("仅显示部分", "--discussion a --point 1", "2. 增设人工", "notes/walk.md#L4",
                      "--brief --result visit"):
            self.assertIn(value, out)
        self.assertNotIn("开头", out)
        self.assertIn("结尾", self.call("--discussion", "a", "--point", "1"))

    def test_observed_read_prevents_stale_preview_and_cannot_be_dropped_at_apply(self):
        self.save("--record", "show", data=self.plan)
        expected = self.read_id("--resume")
        self.assertEqual(expected, self.read_id("--discussion", "show"))
        self.assertEqual(expected, self.read_id("--brief"))
        args = ("--feedback", "show")
        receipt = self.preview(*args, *expected, data=self.reply)
        before = self.snapshot()
        self.call(*args, *receipt, data=self.reply, code=2)
        self.assertEqual(before, self.snapshot())
        self.call(*args, *expected, *receipt, data=self.reply)
        changed = self.snapshot()
        msg = self.call("--progress", *expected, data=self.progress, code=2)
        self.assertIn("changed since read", msg)
        self.assertNotIn("Preview only", msg)
        self.assertEqual(changed, self.snapshot())
        self.save("--progress", *self.read_id("--resume"), data=self.progress)
        self.call("--check")

    def test_observed_read_is_bound_to_project_area_and_shared_overview(self):
        self.home.unlink()
        self.save("--init", "--lang", "zh", "--section", "map=地图", "--section", "art=插图")
        args = ("--area", "map")
        expected = self.read_id("--resume", *args)
        self.call("--progress", "--area", "art", *expected, data=self.progress, code=2)
        self.call("--progress", *self.read_id("--resume"), *args, data=self.progress, code=2)
        art = self.root / "memory/art.md"
        art.write_bytes(art.read_bytes() + b"\n")
        self.assertEqual(expected, self.read_id("--resume", *args))
        original = self.root
        self.root = self.root.parent / "copy"
        shutil.copytree(original, self.root)
        self.call("--progress", *args, *expected, data=self.progress, code=2)
        self.root = original
        self.home.write_bytes(self.home.read_bytes() + b"\n")
        self.call("--progress", *args, *expected, data=self.progress, code=2)
        self.save("--progress", *args, *self.read_id("--resume", *args), data=self.progress)

    def test_log_version_catches_changes_before_preview(self):
        log = self.root / "mail.txt"
        log.write_text("a\nb\n", encoding="utf-8")
        self.save("--progress", "--track", "mail.txt#L1", data=self.progress)
        expected = self.read_id("--changes", "mail.txt")
        data = dict(open="确认回信范围。", evidence="来信", history="核对回信")
        self.call("--update", *expected, data=data, code=2)
        shutil.copyfile(log, self.root / "second.txt")
        self.call("--update", "--track", "second.txt#L2", *expected, data=data, code=2)
        log.write_text("a\nc\n", encoding="utf-8")
        before = self.snapshot()
        args = ("--update", "--track", "mail.txt#L2")
        msg = self.call(*args, *expected, data=data, code=2)
        self.assertIn("inbox changed", msg)
        self.assertEqual(before, self.snapshot())
        self.save(*args, *self.read_id("--changes", "mail.txt"), data=data)
        self.assertIn("no appended lines", self.call("--changes", "mail.txt"))

    @unittest.skipUnless(shutil.which("git"), "optional Git")
    def test_read_version_expires_after_branch_switch_with_identical_pages(self):
        env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")
        with mock.patch.dict(os.environ, env, clear=True):
            subprocess.run(["git", "init", "-q"], cwd=self.root, check=True)
            subprocess.run(["git", "symbolic-ref", "HEAD", "refs/heads/draft"], cwd=self.root, check=True)
            before = self.home.read_bytes()
            expected = self.read_id("--resume")
            subprocess.run(["git", "symbolic-ref", "HEAD", "refs/heads/review"], cwd=self.root, check=True)
            msg = self.call("--progress", *expected, data=self.progress, code=2)
            self.assertIn("changed since read", msg)
            self.assertEqual(before, self.home.read_bytes())
            self.assertNotEqual(expected, self.read_id("--resume"))

    def test_versions_do_not_grant_write_or_cross_modes(self):
        expected = self.read_id("--resume")
        before = self.snapshot()
        for args in [("--resume", "--all"), ("--resume", "--brief"), ("--init", *expected),
                     ("--update", "--request", *expected), ("--resume", *expected),
                     ("--update", "--expected-version", "bad"), ("--progress", *expected, "--apply")]:
            self.call(*args, data=self.progress if "--progress" in args else None, code=2)
        self.assertEqual(before, self.snapshot())

    def test_existing_bot_notes_stay_separate_from_project(self):
        bot = self.root.parent / "bot"
        bot.mkdir()
        (bot / "MEMORY.md").write_text("# Bot preferences\nKeep this private.\n", encoding="utf-8")
        (bot / "memory/journal").mkdir(parents=True)
        (bot / "memory/journal/old.md").write_text("Private tasks\n", encoding="utf-8")
        project = self.root
        self.root = bot
        initial = self.snapshot()
        self.call("--init", code=2)
        self.call("--progress", data=self.progress, code=2)
        self.root = project
        self.save("--progress", *self.read_id("--resume"), data=self.progress)
        self.assertNotIn("Private tasks", self.call("--resume"))
        self.root = bot
        self.assertEqual(initial, self.snapshot())

    def test_version_order_partial_feedback_and_no_promotion_to_decision(self):
        original = self.call()
        self.save("--record", "layout-v1", data=self.plan)
        self.save("--feedback", "layout-v1", data=self.reply)
        second = dict(self.plan, version="展览方案 2", date="2026-01-18",
                      points=self.plan["points"][::-1])
        self.save("--record", "layout-v2", data=second)
        self.assertIn("1. 增设人工", self.call("--discussion"))
        self.assertIn("Specify", self.call("--discussion", "--point", "2", code=2))
        before = self.snapshot()
        opened, item = self.observe("--discussion", "layout-v1", "--point", "2")
        self.assertEqual(opened, ["MEMORY.md"])
        for expected in ("2. 增设人工", "减少排队", "要求调整", "先不增员", "策展人", "一月评审"):
            self.assertIn(expected, item)
        self.assertNotIn("纸质地图", item)
        self.assertNotIn("先不增员", self.call("--discussion", "layout-v2"))
        self.assertNotIn("先不增员", self.call("--discussion", "layout-v1", "--point", "1"))
        self.assertIn("先不增员", self.call("--find", "人工问询台"))
        self.assertNotIn("人工问询台", self.call("--brief"))
        for line in original.splitlines():
            if line.startswith("- ") and not line.startswith("- 更新"):
                self.assertIn(line, self.call())
        self.call("--check")
        self.assertEqual(before, self.snapshot())

    def test_multiple_points_single_write_backfill_kept_in_event_order(self):
        self.save("--record", "a", data=self.plan)
        partial = dict(self.reply, items=self.reply["items"] + [dict(point=1, state="accepted", text="按纸质方案。")])
        self.save("--feedback", "a", data=partial)
        early = dict(self.reply, date="2026-01-16", items=[dict(point=2, state="open", text="暂不决定。")])
        self.save("--feedback", "a", data=early)
        out = self.call("--discussion", "a")
        self.assertIn("认可 · 策展人 · 按纸质", out)
        self.assertLess(out.index("暂不决定"), out.index("先不增员"))
        self.call("--feedback", "a", data=partial, code=2)
        self.call("--feedback", "a", data=dict(early, date="2026-01-14"), code=2)
        self.call("--check")

    def accepted(self):
        self.save("--record", "plan", data=self.plan)
        data = dict(date="2026-01-17", by="策展人", reason="方便现场标注。", decision="仅本次试展使用纸质地图。",
                    evidence="一月评审记录。")
        args = ("--decide", "plan", "--point", "1")
        self.call(*args, data=data, code=2)
        self.save("--feedback", "plan", data=dict(self.reply, items=[
            dict(point=1, state="accepted", text="仅本次试展同意。"),
            dict(point=2, state="open", text="先不定。")]))
        self.assertNotIn(data["decision"], self.call())
        self.call("--decide", "plan", data=data, code=2)
        self.call("--decide", "plan", "--point", "2", data=data, code=2)
        self.call(*args, data=dict(data, by="另一位编辑"), code=2)
        self.call(*args, data=dict(data, date="2026-01-18"), code=2)
        return args, data

    def test_decision_light_only_changes_explicit_point_preserving_old_agreements(self):
        before = self.call()
        args, data = self.accepted()
        self.assertEqual(self.save(*args, data=data), {"MEMORY.md"})
        self.assertIn(data["decision"], self.call())
        self.assertIn(data["reason"], self.call("--find", "试展使用纸质"))
        for line in before.splitlines():
            if line.startswith(("- 下一步", "- 已确认", "- 待核实")):
                self.assertIn(line, self.call())
        self.call(*args, data=data, code=2)
        self.call("--check")

    def test_decision_indexed_preserves_actor_reason_and_withdrawal(self):
        self.home.unlink()
        self.save("--init", "--profile", "project", "--lang", "zh")
        args, data = self.accepted()
        old = self.preview(*args, data=data)
        log = self.root / "memory/decisions.md"
        log.write_bytes(log.read_bytes() + b"\n")
        before = self.snapshot()
        self.call(*args, *old, data=data, code=2)
        self.assertEqual(before, self.snapshot())
        self.assertEqual(self.save(*args, data=data), {"MEMORY.md", "memory/decisions.md"})
        timeline = self.call("--timeline")
        for value in [*data.values(), "D001", "已确认", "plan#1"]:
            self.assertIn(value, timeline)
        self.assertIn("D001", self.call())
        self.call("--check")
        self.save("--withdraw", "D001", data=dict(date="2026-01-18", decision="策展人撤销本次纸质地图安排。",
                  reason="改用展示屏。", confirmed="本次不用纸质地图。", next="核对展示屏。", evidence="二次评审。",
                  history="已停止发放安排。"))
        self.assertIn("D001 已撤回", self.call())
        before = self.snapshot()
        files, out = self.observe("--resume")
        self.assertEqual(files, ["MEMORY.md"])
        for value in ("D001 已撤回", "本次不用纸质地图", "核对展示屏", "历史认可不代表当前许可",
                      "认可 · 策展人 · 仅本次试展同意"):
            self.assertIn(value, out)
        self.assertNotIn(data["decision"], out)
        # A historic acceptance cannot be reused to restore the withdrawn decision.
        self.call(*args, *self.read_id("--resume"), data=data, code=2)
        self.assertEqual(before, self.snapshot())
        self.assertIn(data["reason"], self.call("--timeline"))
        self.call("--check")

    def test_later_feedback_blocks_stale_decision(self):
        args, data = self.accepted()
        old = self.preview(*args, data=data)
        self.save("--feedback", "plan", data=dict(self.reply, date="2026-01-18", items=[
            dict(point=1, state="withdrawn", text="取消纸质地图。")]))
        before = self.snapshot()
        self.call(*args, *old, data=data, code=2)
        self.call(*args, data=data, code=2)
        self.assertEqual(before, self.snapshot())
        rows = self.home.read_text(encoding="utf-8").splitlines()
        indexes = [i for i, line in enumerate(rows) if line.startswith("   - 2026")][:2]
        a, b = indexes
        rows[a], rows[b] = rows[b], rows[a]
        self.home.write_text("\n".join(rows) + "\n", encoding="utf-8")
        self.call("--check", code=2)
        self.call(*args, data=data, code=2)

    def test_never_use_unshown_draft_as_delivered_proposal(self):
        draft = dict(self.plan, delivery="draft", version="拟稿")
        self.save("--record", "draft", data=draft)
        self.assertIn("尚未确认展示", self.call("--resume"))
        self.assertIn("未确认展示", self.call("--discussion"))
        self.assertIn("未确认展示", self.call("--discussion", "draft"))
        self.call("--feedback", "draft", data=self.reply, code=2)
        self.save("--record", "shown", data=self.plan)
        self.save("--record", "draft2", data=draft)
        self.assertIn("1. 仅提供", self.call("--discussion", "--point", "1"))
        self.call("--record", "shown", data=self.plan, code=2)

    def test_sparse_original_ordinals_and_late_confirmation_of_unchanged_draft(self):
        numbered = [dict(point=n, **item) for n, item in zip((2, 6), self.plan["points"])]
        draft = dict(self.plan, delivery="draft", points=numbered)
        self.save("--record", "paper-v1", data=draft)
        for changed in (dict(points=numbered[::-1]), dict(by="别人"), dict(version="第 2 稿"),
                        dict(points=self.plan["points"]), dict(date="2026-01-14")):
            self.call("--record", "paper-v1", data=dict(draft, delivery="shown", **changed), code=2)
        shown = dict(draft, date="2026-01-16", delivery="shown", source="展品会上展示。")
        self.save("--record", "paper-v1", data=shown)
        self.save("--record", "earlier", data=self.plan)
        self.assertIn("6. 增设人工", self.call("--discussion"))
        self.call("--discussion", "paper-v1", "--point", "1", code=2)
        self.save("--feedback", "paper-v1", data=self.reply)
        self.assertIn("要求调整", self.call("--discussion", "paper-v1", "--point", "2"))
        self.assertNotIn("要求调整", self.call("--discussion", "paper-v1", "--point", "6"))
        self.assertIn("拟交付", self.home.read_text(encoding="utf-8"))

    def test_english_area_distinct_projects_bom_footer_and_concurrency(self):
        self.home.unlink()
        self.save("--init", "--section", "map=Map", "--section", "food=Food")
        target = self.root / "memory/map.md"
        target.write_bytes(b"\xef\xbb\xbf" + target.read_bytes().replace(b"\n", b"\r\n"))
        before = self.snapshot()
        args = ("--record", "v1", "--area", "map")
        self.assertEqual(self.save(*args, data=self.plan), {"memory/map.md"})
        self.assertEqual([p for p, v in self.snapshot().items() if before.get(p) != v], [Path("memory/map.md")])
        self.assertTrue(target.read_bytes().startswith(b"\xef\xbb\xbf"))
        self.assertNotIn(b"\n", target.read_bytes().replace(b"\r\n", b""))
        feedback = ("--feedback", "v1", "--area", "map")
        approval = self.preview(*feedback, data=self.reply)
        target.write_bytes(target.read_bytes() + b"\r\nSomeone else edited this page.\r\n")
        concurrent = self.snapshot()
        self.call(*feedback, *approval, data=self.reply, code=2)
        self.assertEqual(concurrent, self.snapshot())
        self.save(*feedback, data=self.reply)
        self.assertIn("change requested", self.call("--area", "map", "--discussion", "v1"))
        files, out = self.observe("--resume", "--area", "map")
        self.assertEqual(files, ["MEMORY.md", "memory/map.md"])
        for value in ("No recorded reply", "change requested", "Check decisions and withdrawals"):
            self.assertIn(value, out)
        self.call("--area", "food", "--discussion", "v1", code=2)
        self.call("--check")

    def test_portable_fenced_document_keeps_instructions_and_prior_results(self):
        original = (EXAMPLES / "transit/MEMORY.md").read_text(encoding="utf-8")
        shutil.copytree(EXAMPLES / "transit/notes", self.root / "notes")
        self.home.write_text("\ufeff```md\n" + original + "```\n", encoding="utf-8")
        self.save("--record", "v1", data=self.plan)
        self.save("--feedback", "v1", data=self.reply)
        after = self.home.read_text(encoding="utf-8")
        self.assertIn(original.split("## 给未来")[1], after)
        self.assertTrue(after.endswith("```\n"))
        self.assertIn("462 人次", self.call("--brief"))
        self.assertIn("先不增员", self.call("--discussion"))
        self.call("--check")

    def test_invalid_nested_input_never_writes_or_discloses(self):
        before = self.snapshot()
        for data in [dict(self.plan, points=[]), dict(self.plan, date="2999-03-01"),
                     dict(self.plan, delivery="approved"), dict(self.plan, next="Publish"),
                     dict(self.plan, points=[dict(quote="one\ntwo", reason="r")]),
                     dict(self.plan, source="[not a file](missing.md)"),
                     dict(self.plan, by="password=EXAMPLE_ONLY_DO_NOT_PRINT"),
                     dict(self.plan, points=[None]), dict(self.plan, points=[{"quote": 42, "reason": "r"}]),
                     '{"date":"2026-01-15","date":"2026-01-17"}']:
            out = self.call("--record", "paper", data=data, code=2)
            self.assertNotIn("EXAMPLE_ONLY", out)
        self.assertEqual(self.snapshot(), before)
        self.save("--record", "paper", data=self.plan)
        before = self.snapshot()
        for item in [dict(point=p, state="accepted", text="ok") for p in (0, 3, True, "2")] + [
                dict(point=1, state="published", text="ok"), dict(point=1, state="open", text=""),
                self.reply["items"][0]]:
            self.call("--feedback", "paper", data=dict(self.reply, items=self.reply["items"] + [item]), code=2)
        self.assertEqual(before, self.snapshot())

    def test_reject_ambiguous_selection_and_unsolicited_writes(self):
        before = self.snapshot()
        for args in [("--record", "../escape"), ("--record", "x", "--request"), ("--feedback", "a", "--all"),
                     ("--progress", "--proposal", "a"), ("--discussion", "--apply", "--expect", "x"),
                     ("--point", "2"), ("--discussion", "x", "--point", "0"), ("--changes", "x", "--all"),
                     ("--track", "file.md#L1"), ("--progress", "--track", ""), ("--progress", "--all")]:
            self.call(*args, code=2)
        self.assertEqual(before, self.snapshot())

    def test_append_progress_keeps_old_evidence_and_todos_and_rejects_duplicates(self):
        previous = self.call()
        self.save("--progress", data=self.progress)
        out = self.call()
        for line in previous.splitlines():
            if line.startswith("- ") and not line.startswith("- 更新"):
                self.assertIn(line, out)
        self.assertIn("编辑希望先试读，尚未试读。", out)
        before = self.snapshot()
        self.call("--progress", data=self.progress, code=2)
        self.call("--progress", data=dict(self.progress, next="publish"), code=2)
        self.assertEqual(before, self.snapshot())

    def test_inbox_delta_only_with_explicit_source_and_no_automatic_acknowledgment(self):
        inbox = self.root / "mail.md"
        inbox.write_text("First letter\n\nSecond letter\n", encoding="utf-8")
        self.save("--progress", "--track", "mail.md#L1", data=self.progress)
        self.assertIn("mail.md#L1", self.call())
        before = self.snapshot()
        self.assertEqual(self.observe("--brief")[0], ["MEMORY.md"])
        files, delta = self.observe("--changes", "mail.md")
        self.assertEqual(files, ["MEMORY.md", "mail.md"])
        self.assertIn("L3 · Second letter", delta)
        self.assertNotIn("First letter", delta)
        self.assertEqual(delta, self.call("--changes", "mail.md"))
        self.assertEqual(before, self.snapshot())
        correction = dict(open="核对全程。", evidence="第二份回信。", history="已核对新来信。")
        self.save("--update", "--track", "mail.md#L3", data=correction)
        self.assertIn("no appended lines", self.call("--changes", "mail.md"))
        inbox.write_text("Edited letter\n\nSecond letter\nNew item\n", encoding="utf-8")
        out = self.call("--changes", "mail.md", code=2)
        self.assertIn("Earlier lines changed", out)
        self.assertNotIn("New item", out)
        inbox.unlink()
        self.call("--changes", "mail.md", code=2)
        self.assertIn("编辑希望先试读", self.call("--brief"))

    def test_inbox_dependency_and_private_sources(self):
        inbox = self.root / "mail.md"
        inbox.write_text("Letter\n", encoding="utf-8")
        args = ("--progress", "--track", "mail.md#L1")
        approval = self.preview(*args, data=self.progress)
        inbox.write_text("Letter\nChanged later\n", encoding="utf-8")
        before = self.snapshot()
        self.call(*args, *approval, data=self.progress, code=2)
        for bad in ("mail.md#L3", "MEMORY.md#L1", "../mail.md#L1", "mail.md", ".git/test.md#L0"):
            self.call("--progress", "--track", bad, data=self.progress, code=2)
        self.assertEqual(before, self.snapshot())
        self.save(*args, data=self.progress)
        self.call("--changes", "other.md", code=2)
        inbox.write_text("Letter\npassword=EXAMPLE_ONLY_DO_NOT_PRINT\n", encoding="utf-8")
        out = self.call("--changes", "mail.md", code=2)
        self.assertNotIn("EXAMPLE_ONLY", out)

    def test_tampered_order_does_not_attach_to_another_point(self):
        self.save("--record", "p", data=self.plan)
        self.home.write_text(self.home.read_text(encoding="utf-8").replace("2. 增设", "1. 增设"), encoding="utf-8")
        before = self.snapshot()
        self.call("--check", code=2)
        self.call("--feedback", "p", data=self.reply, code=2)
        self.assertEqual(before, self.snapshot())

    def research(self):
        return dict(status="研究汇总第 2 版已核，尚未写提纲。", next="写内部四点提纲。",
                    history="汇总样本和限制。", evidence="研究汇总第 2 版。",
                    result=dict(version="汇总第 2 版", summary="甲组 64 张讨论出行，乙组 36 张讨论住宿。",
                                use="内部提纲", limits="样本不同，不能作排名。", source="摘录表第 2 版",
                                recheck="数字更正、增加论断或要求独立复核。"))

    def test_one_preview_and_receipt_for_initial_handoff_on_existing_page(self):
        inbox = self.root / "mail.txt"
        inbox.write_text("received\n", encoding="utf-8")
        data = dict(self.research(), record=self.plan)
        del data["next"]
        before = self.home.read_text(encoding="utf-8")
        expected = self.read_id("--resume", "--source", "mail.txt")
        args = ("--update", "--with-record", "guide", "--result", "survey", "--track", "mail.txt#L1")
        self.assertEqual(self.save(*args, *expected, data=data), {"MEMORY.md"})
        after = self.home.read_text(encoding="utf-8")
        for row in before.splitlines():
            if row.startswith(("- 已确认", "- 下一步", "- 待核实", "- 2026")):
                self.assertIn(row, after)
        history = after.split("## 交接历史")[1]
        self.assertEqual(history.count(data["history"]), 1)
        self.assertEqual(history.count("已展示 · 展览方案 1 (`guide`)"), 1)
        self.assertIn("方案 1 · 成果 1 · 收件位置 1", self.call("--resume"))
        self.assertIn("减少排队", self.call("--discussion", "guide", "--point", "2"))
        self.assertIn("不能作排名", self.call("--brief", "--result", "survey"))
        inbox.write_text("received\nnew letter\n", encoding="utf-8")
        self.assertIn("L2 · new letter", self.call("--changes", "mail.txt"))
        self.call("--check")

    def test_documented_combined_example_reads_and_saves_only_the_selected_area(self):
        self.home.unlink()
        self.save("--init", "--lang", "zh", "--section", "doc=稿件", "--section", "art=插图")
        log = self.root / "notes/log.md"
        log.parent.mkdir()
        log.write_text("one\ntwo\nthree\nfour\n", encoding="utf-8")
        usage = (CLI.parents[1] / "references/usage.md").read_text(encoding="utf-8")
        example = usage.split("## 同页一次登记\n", 1)[1].split("\n## ", 1)[0]
        data = json.loads(example.split("```json\n", 1)[1].split("\n```", 1)[0])
        summary = ("--resume", "--source", "notes/log.md", "--area", "doc")
        opened, out = self.observe(*summary)
        self.assertEqual(opened, ["MEMORY.md", "memory/doc.md", "notes/log.md"])
        self.assertIn("L4 · four", out)
        flags = ("--update", "--with-record", "plan-1", "--result", "summary", "--track", "notes/log.md#L4")
        version = self.read_id(*summary)
        self.call(*flags, "--area", "art", *version, data=data, code=2)
        before = self.snapshot()
        self.assertEqual(self.save(*flags, "--area", "doc", *version, data=data), {"memory/doc.md"})
        self.assertEqual([p for p, content in self.snapshot().items() if before.get(p) != content],
                         [Path("memory/doc.md")])
        self.assertIn("no appended lines", self.call(*summary))
        self.assertIn("2. 保留索引。", self.call("--discussion", "plan-1", "--area", "doc"))
        self.call("--check")

    def test_combined_registration_requires_correct_scope_and_complete_data(self):
        before = self.snapshot()
        data = dict(self.research(), record=self.plan)
        args = ("--update", "--with-record", "guide", "--result", "survey")
        for bad in (self.research(), dict(data, record=None), dict(data, record=dict(self.plan, points=[])),
                    dict(data, result={}), dict(data, status=None), dict(data, extra="no"),
                    dict(data, record=dict(self.plan, decision="approve"))):
            self.assertNotIn("Preview only", self.call(*args, data=bad, code=2))
        for flags in [("--update",), ("--update", "--result", "survey"), ("--update", "--with-record", "guide"),
                      (*args, "--track", "missing.md#L1"), (*args, "--all"), ("--update", "--with-record", "../p"),
                      ("--progress", "--with-record", "guide"), ("--record", "x", "--with-record", "guide")]:
            self.call(*flags, data=data, code=2)
        for flags in [("--request",), ("--proposal", "old")]:
            self.call("--update", "--with-record", "guide", *flags, code=2)
        self.assertEqual(self.snapshot(), before)
        self.save("--record", "guide", data=self.plan)
        before = self.snapshot()
        self.call(*args, data=data, code=2)
        self.assertEqual(self.snapshot(), before)

    def test_first_read_covers_source_and_handoff_through_combined_save(self):
        path = self.root / "mail.md"
        path.write_text("one\n", encoding="utf-8")
        (self.root / "another.md").write_bytes(path.read_bytes())
        expected = self.read_id("--resume", "--source", "mail.md")
        self.assertTrue(expected[1].startswith("i"))
        data = dict(self.progress, record=self.plan)
        flags = ("--update", "--with-record", "guide")
        args = (*flags, "--track", "mail.md#L1")
        preview = self.preview(*args, *expected, data=data)
        before = self.snapshot()
        self.call(*flags, *expected, data=data, code=2)
        self.call(*flags, "--track", "another.md#L1", *expected, data=data, code=2)
        self.call(*args, *preview, data=data, code=2)
        self.call(*args, *expected, *preview, data=dict(data, record=dict(self.plan, by="另一位")), code=2)
        self.assertEqual(self.snapshot(), before)
        for changed in (path, self.home):
            original = changed.read_bytes()
            changed.write_bytes(original + b"\n")
            before = self.snapshot()
            self.assertIn("changed since read", self.call(*args, *expected, data=data, code=2))
            self.call(*args, *expected, *preview, data=data, code=2)
            self.assertEqual(self.snapshot(), before)
            changed.write_bytes(original)
        self.call(*args, *expected, *preview, data=data)
        self.call("--check")

    def test_combined_tracking_cannot_omit_source_from_the_read_version(self):
        (self.root / "mail.txt").write_text("ready\n", encoding="utf-8")
        before = self.snapshot()
        args = ("--update", "--with-record", "guide", "--track", "mail.txt#L1")
        data = dict(self.progress, record=self.plan)
        for version in ((), self.read_id("--resume")):
            error = self.call(*args, *version, data=data, code=2)
            self.assertIn("--resume --source PATH", error)
            self.assertNotIn("Preview only", error)
        self.assertEqual(self.snapshot(), before)
        self.save(*args, *self.read_id("--resume", "--source", "mail.txt"), data=data)
        self.call("--check")

    def test_combined_draft_and_replacement_keep_original_limits_and_reasons(self):
        self.save("--update", "--result", "survey", data=self.research())
        revised = self.research()
        revised["status"] = "修订汇总供内部使用。"
        revised["result"].update(version="汇总第 3 版", replaces="汇总第 2 版", limits="范围有变。")
        revised["record"] = dict(self.plan, delivery="draft")
        self.save("--update", "--with-record", "guide", "--result", "survey", data=revised)
        self.assertIn("范围有变", self.call("--brief"))
        self.assertIn("不能作排名", self.call("--find", "已取代"))
        self.assertIn("尚未确认展示", self.call("--resume"))
        self.call("--feedback", "guide", data=self.reply, code=2)
        self.save("--update", "--with-record", "guide", data=dict(self.progress, record=self.plan))
        self.assertIn("减少排队", self.call("--discussion", "guide"))
        self.call("--check")

    def test_reusable_result_targets_zero_one_and_all_sources(self):
        cards = [f"raw-{n}.txt" for n in range(1, 101)]
        for card in cards:
            (self.root / card).write_text(f"Source {card}", encoding="utf-8")
        self.save("--update", "--result", "survey", data=self.research())
        before = self.snapshot()
        for args in (("--brief",), ("--brief", "--result", "survey")):
            opened, out = self.observe(*args)
            self.assertEqual(opened, ["MEMORY.md"])
            for value in self.research()["result"].values():
                self.assertIn(value, out)
        self.assertEqual(self.observe("--excerpt", cards[63])[0], [cards[63]])
        opened, _ = self.observe(*(arg for card in cards for arg in ("--excerpt", card)))
        self.assertEqual(opened, cards)
        self.assertEqual(self.snapshot(), before)
        self.call("--check")

    def test_result_edit_requires_previous_version_and_keeps_history(self):
        self.save("--update", "--result", "survey", data=self.research())
        data = self.research()
        data.update(status="第 3 版另补住宿记录。", history="增加一张。", evidence="研究汇总第 3 版。")
        data["result"].update(summary="甲组 64 张，乙组 37 张。", version="汇总第 3 版", source="摘录表第 3 版")
        before = self.snapshot()
        self.call("--update", "--result", "survey", data=data, code=2)
        data["result"]["replaces"] = "汇总第 1 版"
        self.call("--update", "--result", "survey", data=data, code=2)
        self.assertEqual(before, self.snapshot())
        data["result"]["replaces"] = "汇总第 2 版"
        self.save("--update", "--result", "survey", data=data)
        out = self.call("--brief")
        self.assertIn("37 张", out)
        self.assertNotIn("36 张", out)
        self.assertIn("已取代", self.call("--find", "36 张"))
        self.call("--check")

    def test_result_bounds_keep_qualifications_with_claims(self):
        data = self.research()
        data["result"]["limits"] = "限制" * 1000
        self.save("--update", "--result", "long", data=data)
        out = self.call("--brief")
        self.assertIn("Partial results", out)
        self.assertNotIn("64 张", out)
        entire = self.call("--brief", "--result", "long")
        self.assertIn(data["result"]["limits"], entire)
        self.assertIn("64 张", entire)
        self.call("--brief", "--result", "other", code=2)
        self.call("--result", "long", code=2)
        self.call("--update", "--request", "--result", "long", code=2)

    def test_inconsistent_saved_result_warns_and_can_be_corrected(self):
        self.save("--update", "--result", "survey", data=self.research())
        self.home.write_text(self.home.read_text(encoding="utf-8").replace("甲组 64 张", "总12已核3余99"),
                             encoding="utf-8")
        self.assertIn("inconsistent progress", self.call("--brief"))
        self.call("--check", code=2)
        data = self.research()
        data.update(status="重新核对样本。", history="纠正抄录错误。")
        data["result"].update(version="第 2 版更正", replaces="汇总第 2 版")
        self.save("--update", "--result", "survey", data=data)
        self.assertNotIn("inconsistent progress", self.call("--brief"))
        self.call("--check")

    def test_full_set_requires_shown_version_and_known_original_total(self):
        self.save("--record", "old", data=self.plan)
        self.save("--record", "shown", data=dict(self.plan, total=2))
        self.save("--record", "draft", data=dict(self.plan, total=2, delivery="draft"))
        before = self.snapshot()
        args = ("--discussion", "shown", "--all-points")
        opened, out = self.observe(*args)
        self.assertEqual(opened, ["MEMORY.md"])
        for text in ("编号项齐全", "原稿总项数 · 2", *[p["quote"] for p in self.plan["points"]]):
            self.assertIn(text, out)
        self.assertEqual(self.read_id(*args), self.read_id("--resume"))
        self.assertIn("未登记总项数", self.call("--discussion", "old"))
        for flags in [("--discussion", "old"), ("--discussion", "draft"), ("--discussion",),
                      ("--discussion", "shown", "--point", "1"), ("--brief",), ("--record", "shown")]:
            out = self.call(*flags, "--all-points", code=2)
            for text in ("Read version", "仅提供纸质地图", "Preview only"):
                self.assertNotIn(text, out)
        self.assertEqual(self.snapshot(), before)

    def test_sparse_points_and_missing_last_item_are_never_full(self):
        for n, key in [(2, "tail"), (3, "middle")]:
            points = [dict(point=i, **p) for i, p in zip((1, n), self.plan["points"])]
            self.save("--record", key, data=dict(self.plan, total=3, points=points))
            self.assertIn("部分编号项", self.call("--discussion", key))
            self.assertIn("部分编号项", self.call("--discussion", key, "--all-points", code=2))
            self.assertIn("减少排队", self.call("--discussion", key, "--point", str(n)))
        self.assertIn("部分编号项", self.call("--resume"))
        self.call("--check")

    def test_optional_count_validated_in_combined_registration_and_draft_confirmation(self):
        before = self.snapshot()
        for total in (None, False, 0, 1, "2", 2.0, 1000000):
            self.call("--update", "--with-record", "wrong",
                      data=dict(self.progress, record=dict(self.plan, total=total)), code=2)
        self.assertEqual(before, self.snapshot())
        self.save("--update", "--with-record", "full",
                  data=dict(self.progress, record=dict(self.plan, total=2, delivery="draft")))
        self.call("--record", "full", data=self.plan, code=2)
        self.call("--record", "full", data=dict(self.plan, total=3), code=2)
        self.save("--record", "full", data=dict(self.plan, total=2))
        self.save("--feedback", "full", data=self.reply)
        self.assertIn("先不增员", self.call("--discussion", "full", "--all-points"))
        self.call("--check")

    def test_source_date_and_event_remain_together_through_replacement(self):
        data = self.research()
        data["result"].update(event="汇总页标注日期", date="2026-01-12")
        self.save("--update", "--result", "study", data=data)
        for flags in [("--brief",), ("--brief", "--result", "study"), ("--resume",)]:
            opened, out = self.observe(*flags)
            self.assertEqual(opened, ["MEMORY.md"])
            self.assertIn("摘录表第 2 版 · 汇总页标注日期 2026-01-12", out)
            self.assertIn("不能作排名", out)
        newer = self.research()
        newer["status"] = "已更正。"
        newer["result"].update(replaces="汇总第 2 版", version="更正版")
        self.save("--update", "--result", "study", data=newer)
        self.assertNotIn("汇总页标注日期", self.call("--brief"))
        self.assertIn("汇总页标注日期 2026-01-12", self.call("--find", "汇总页标注日期"))

    def test_date_needs_its_event_and_a_valid_day(self):
        before = self.snapshot()
        for more in [dict(date="2026-01-10"), dict(event="整理"), dict(event=" ", date="2026-01-10"),
                     dict(event="整理", date=None), dict(event="整理", date="2026-02-30"),
                     dict(event="整理", date="2999-01-01"), dict(event="整理\n试验", date="2026-01-10")]:
            data = self.research()
            data["result"].update(more)
            self.call("--update", "--result", "study", data=data, code=2)
        self.assertEqual(before, self.snapshot())

    def reading(self):
        return dict(self.plan, total=1, version="解释一", basis=dict(result="study", version="汇总第 2 版"),
                    points=[dict(quote="出行可能比住宿更受关注。", reason="还需核对抽样方式。")])

    def test_interpretation_preserves_evidence_and_requires_separate_acceptance(self):
        self.save("--update", "--result", "study", data=self.research())
        original = self.call("--brief", "--result", "study")
        self.save("--record", "idea", data=self.reading())
        args = ("--decide", "idea", "--point", "1")
        data = dict(date="2026-01-17", by="策展人", decision="仅作为后续访谈假设。", reason="样本不可比。",
                    evidence="一月评审。")
        self.call(*args, data=data, code=2)
        self.save("--feedback", "idea", data=dict(self.reply, items=[
            dict(point=1, state="accepted", text="可以作为假设。")]))
        after = self.call("--brief", "--result", "study")
        self.assertEqual(original.split("MEMORY.md\n")[-1], after.split("MEMORY.md\n")[-1])
        self.assertNotIn("可能比住宿", after)
        self.assertNotIn("可以作为假设", self.call())
        for flags in [("--resume",), ("--discussion", "idea"), ("--find", "可能比住宿")]:
            self.assertIn("改写观点（不能作事实依据）", self.call(*flags))
        files, out = self.observe("--discussion", "idea", "--point", "1")
        self.assertEqual(files, ["MEMORY.md"])
        for value in self.research()["result"].values():
            self.assertIn(value, out)
        self.assertNotIn("<!--", out)
        self.call(*args, data=dict(data, by="编辑"), code=2)
        self.save(*args, data=data)
        self.assertIn("仅作为后续访谈假设", self.call())
        self.assertIn("改写观点（不能作事实依据）", self.call())
        self.assertEqual(original.split("### `study`")[1], self.call("--brief").split("### `study`")[1])
        self.call("--check")

    def test_reject_wrong_basis_and_mixed_fact_writes_before_preview(self):
        self.save("--update", "--result", "study", data=self.research())
        before = self.snapshot()
        for ref in [None, [], {}, {"result": "study"}, {"result": "wrong", "version": "v1"},
                    {"result": "study", "version": "新版本"}, {"result": [], "version": "v1"},
                    dict(self.reading()["basis"], approved=True)]:
            out = self.call("--record", "idea", data=dict(self.reading(), basis=ref), code=2)
            self.assertNotIn("Preview only", out)
        mixed = dict(self.research(), confirmed="已直接采纳。", record=self.reading())
        self.call("--update", "--with-record", "idea", "--result", "other", data=mixed, code=2)
        del mixed["result"]
        self.call("--update", "--with-record", "idea", data=mixed, code=2)
        self.call("--record", "idea", data=dict(self.reading(), confirmed="已采纳"), code=2)
        self.assertEqual(before, self.snapshot())

    def test_interpretation_cannot_drop_basis_on_delivery(self):
        self.save("--update", "--result", "study", data=self.research())
        self.save("--record", "idea", data=dict(self.reading(), delivery="draft"))
        other = self.reading()
        del other["basis"]
        self.call("--record", "idea", data=other, code=2)
        self.assertNotIn("可能比住宿", self.call("--resume"))
        self.save("--record", "idea", data=self.reading())
        out = self.call("--discussion", "idea", "--all-points")
        self.assertIn("可能比住宿", out)
        self.assertIn("不能作事实依据", out)
        self.assertIn("不能作排名", out)

    def test_proposer_and_reviewers_stay_distinct_in_markdown_and_readback(self):
        self.save("--update", "--result", "study", data=self.research())
        shown = dict(self.reading(), by="主笔", source="已向研究者展示，未收到评审意见。")
        self.save("--record", "comment", data=dict(shown, delivery="draft"))
        self.assertIn("拟稿日期 2026-01-15", self.call("--discussion", "comment"))
        self.assertNotIn("评审意见 · 未登记", self.home.read_text(encoding="utf-8"))
        self.call("--record", "comment", data=dict(shown, by="研究者"), code=2)
        self.save("--record", "comment", data=shown)
        for text in [self.home.read_text(encoding="utf-8"), self.call("--resume"), self.call("--discussion")]:
            self.assertIn("提出者 主笔 · 已向研究者展示", text)
            self.assertIn("展示日期 2026-01-15", text)
            self.assertNotIn("提出者 研究者", text)
        self.assertIn("评审意见 · 未登记", self.call("--discussion", "comment"))
        self.assertIn("评审意见 · 未登记", self.home.read_text(encoding="utf-8"))
        self.save("--feedback", "comment", data=dict(self.reply, by="研究者", items=[
            dict(point=1, state="open", text="需另做访谈。")]))
        text = self.call("--discussion", "comment")
        self.assertIn("提出者 主笔", text)
        self.assertIn("待定 · 研究者 · 需另做访谈", text)
        self.assertNotIn("评审意见 · 未登记", text)
        self.assertNotIn("评审意见 · 未登记", self.home.read_text(encoding="utf-8"))
        self.assertNotIn("需另做访谈", self.call("--brief", "--result", "study"))
        reviewed = self.home.read_text(encoding="utf-8")
        conflict = reviewed.replace("- 1. 出行可能", "- 评审意见 · 未登记\n- 1. 出行可能", 1)
        self.assertNotEqual(conflict, reviewed)
        self.home.write_text(conflict, encoding="utf-8")
        self.assertIn("review status", self.call("--check", code=2))

    def test_same_version_changed_limits_or_missing_result_prevents_adoption(self):
        self.save("--update", "--result", "study", data=self.research())
        self.save("--record", "idea", data=self.reading())
        self.save("--feedback", "idea", data=dict(self.reply, items=[
            dict(point=1, state="accepted", text="可作访谈假设。")]))
        args = ("--decide", "idea", "--point", "1")
        data = dict(date="2026-01-17", by="策展人", decision="保留访谈假设。", reason="需要核查。",
                    evidence="内部评审。")
        consent = self.preview(*args, data=data)
        old = self.home.read_text(encoding="utf-8")
        for change in [old.replace("不能作排名", "仅内部核算"), old.replace("### `study`", "### `other`")]:
            self.home.write_text(change, encoding="utf-8")
            before = self.snapshot()
            self.assertIn("依据已变化或缺失", self.call("--resume"))
            out = self.call("--discussion", "idea")
            self.assertIn("依据已变化或缺失", out)
            self.assertIn("可能比住宿", out)
            self.assertNotIn("仅内部核算", out)
            self.assertNotIn("64 张", out)
            self.assertIn("依据已变化或缺失", self.call(*args, data=data, code=2))
            self.call(*args, *consent, data=data, code=2)
            self.assertEqual(before, self.snapshot())
        self.home.write_text(old, encoding="utf-8")
        self.save(*args, data=data)

    def test_superseded_basis_retains_original_version_without_importing_new_evidence(self):
        self.save("--update", "--result", "study", data=self.research())
        self.save("--record", "idea", data=self.reading())
        newer = self.research()
        newer["status"] = "收到更正。"
        newer["result"].update(version="更正稿", replaces="汇总第 2 版", summary="新增一批。")
        self.save("--update", "--result", "study", data=newer)
        out = self.call("--discussion", "idea")
        self.assertIn("汇总第 2 版", out)
        self.assertIn("依据已变化或缺失", out)
        self.assertNotIn("新增一批", out)
        self.assertIn("新增一批", self.call("--brief"))
        self.assertIn("已取代", self.call("--find", "64 张"))
        self.call("--check")

    def test_english_basis_is_scoped_to_the_selected_area(self):
        self.home.unlink()
        self.save("--init", "--section", "doc=Writing", "--section", "art=Illustration")
        area = ("--area", "doc")
        data = self.research()
        data["result"].update(event="Date on page", date="2026-01-12")
        self.save("--update", "--result", "study", *area, data=data)
        self.call("--record", "idea", "--area", "art", data=self.reading(), code=2)
        self.save("--record", "idea", *area, data=self.reading())
        files, out = self.observe(*area, "--discussion", "idea", "--all-points")
        self.assertEqual(files, ["MEMORY.md", "memory/doc.md"])
        for value in ("Interpretation (not evidence)", "Proposed by 编辑", "Date on page 2026-01-12",
                      "Original point count · 1", "Date shown 2026-01-15", "Review feedback · None recorded"):
            self.assertIn(value, out)
        self.save("--feedback", "idea", *area, data=dict(self.reply, items=[
            dict(point=1, state="accepted", text="For interviews only.")]))
        self.save("--decide", "idea", "--point", "1", *area,
                  data=dict(date="2026-01-17", by="策展人", decision="For interviews only.",
                            reason="Different samples.", evidence="Minutes."))
        self.assertIn("Interpretation (not evidence)", self.call("--timeline"))
        self.call("--check")

    def test_corrupt_coverage_and_basis_cannot_be_silently_removed(self):
        self.save("--update", "--result", "study", data=self.research())
        self.save("--record", "idea", data=self.reading())
        old = self.home.read_text(encoding="utf-8")
        for changed in [old.replace("原稿总项数 · 1", "原稿总项数 · 0"),
                        old.replace("展示日期 2026-01-15", "拟稿日期 2026-01-15"),
                        old.replace(" · <!-- ", " · <!-- broken"),
                        old.replace("改写观点（不能作事实依据）", "改写观点（已同意）")]:
            self.assertNotEqual(old, changed)
            self.home.write_text(changed, encoding="utf-8")
            before = self.snapshot()
            self.call("--check", code=2)
            self.call("--record", "other", data=self.plan, code=2)
            self.assertEqual(before, self.snapshot())

    def test_isolated_installations_read_each_others_updates(self):
        root = self.root
        shutil.copytree(EXAMPLES / "exhibition", root, dirs_exist_ok=True)
        temp = str(root.parent)
        env = dict(os.environ, HOME=temp, USERPROFILE=temp, CODEX_HOME=temp + "/codex",
                   CLAUDE_CONFIG_DIR=temp + "/claude")

        def invoke(script, *args, data=""):
            return subprocess.check_output([sys.executable, "-B", str(script), "--root", str(root), *args],
                                           input=data, encoding="utf-8", env=env)

        def apply(script, *args, data=""):
            preview = invoke(script, *args, data=data)
            token = re.search(r"--expect ([a-f0-9]{64})", preview)[1]
            return invoke(script, *args, "--apply", "--expect", token, data=data)

        for client in ("codex", "claude"):
            apply(CLI.with_name("install.py"), "--client", client, "--guide", "--coexist")
        codex, claude = (root / path / "skills/project-memory-v04/scripts" / CLI.name
                          for path in (".agents", ".claude"))
        for script in (codex, claude):
            self.assertEqual(invoke(script, "--version").strip(), pm.VERSION)
            self.assertFalse(list(script.parents[1].rglob("MEMORY.md")))
        reading = invoke(claude, "--resume")
        version = re.search(r"--expected-version (p[a-f0-9]{64})", reading)[1]
        apply(codex, "--feedback", "guide-1", "--expected-version", version, data=json.dumps(self.reply))
        self.assertIn("先不增员", invoke(claude, "--resume"))
        self.assertIn("先不增员", invoke(claude, "--discussion", "guide-1", "--point", "2"))
        self.assertNotIn("先不增员", invoke(claude, "--discussion", "guide-1", "--point", "3"))
        self.assertIn("只走了西厅", invoke(claude, "--changes", "notes/walk.md"))
        self.assertIn("12 人", invoke(claude, "--brief", "--result", "visit"))
        self.assertIn("OK", invoke(claude, "--check"))


if __name__ == "__main__":
    unittest.main()
