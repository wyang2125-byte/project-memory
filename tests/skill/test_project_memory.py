"""Exercise the public CLI against isolated, disposable projects."""

import datetime as dt
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

REPO = Path(__file__).resolve().parents[2]
SKILL = REPO / "skills/project-memory"
EXAMPLES = REPO / "examples/skill"
CLI = SKILL / "scripts" / "project_memory.py"
TODAY = dt.date.today().isoformat()
D001 = f"""
## D001 · Scope

- Date · {TODAY}
- State · accepted
- Decision · The editor limited the first trial to volunteers.
- Reason · Rights review is still pending.
- Source · Editorial meeting.
"""


class ProjectTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name).resolve()
        self.root = self.base / "my test project"
        self.root.mkdir()
        self.home = self.root / "MEMORY.md"
        self.log = self.root / "memory/decisions.md"
        self.env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        self.env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1",
                        PYTHONUTF8="1")

    def run_cli(self, *args, code=0, cwd=None, auto=False):
        cmd = [sys.executable, "-B", str(CLI)]
        if not auto:
            cmd.extend(["--root", str(self.root)])
        result = subprocess.run(cmd + list(args), cwd=cwd or self.root,
                                capture_output=True, encoding="utf-8", env=self.env)
        self.assertEqual(code, result.returncode, result.stderr + result.stdout)
        return result.stdout + result.stderr

    def init(self, *options):
        plan = self.run_cli("--init", *options)
        self.run_cli("--init", *options, "--apply", "--expect", plan.split("--expect ")[1].split()[0])
        self.run_cli("--check")

    def append(self, path, value):
        with path.open("a", encoding="utf-8") as f:
            f.write(value)

    def replace(self, file, old, new):
        value = file.read_text(encoding="utf-8")
        self.assertIn(old, value)
        file.write_text(value.replace(old, new), encoding="utf-8")

    def git(self, *args):
        return subprocess.check_output(["git", "-c", "user.name=Example",
                                        "-c", "user.email=example@example.invalid",
                                        "-c", "commit.gpgsign=false", *args],
                                       cwd=self.root, env=self.env, encoding="utf-8").strip()

    def test_no_git_no_dependencies(self):
        self.env["PATH"] = ""
        self.init("--lang", "zh", "--profile", "light")
        self.assertEqual(list(self.root.iterdir()), [self.home])
        self.replace(self.home, "尚未登记进展。", "第二版已交付。")
        self.assertIn("第二版已交付", self.run_cli(auto=True))
        self.run_cli("--expect-branch", "main", code=2)

    def test_plain_folder_has_no_git_setup(self):
        self.init("--lang", "zh")
        self.assertEqual({p.name for p in self.root.iterdir()}, {"MEMORY.md", "memory"})
        self.assertNotIn("git status", self.home.read_text(encoding="utf-8"))
        self.assertNotIn("Git 提交提醒", self.run_cli("--check"))

    def test_preview_is_read_only_and_init_is_explicit(self):
        plan = self.run_cli("--init", "--entry", "AGENTS.md", "--section", "book=Book")
        self.assertIn("memory/book.md", plan)
        self.run_cli("--apply", code=2)
        self.run_cli("--init", "--expect-branch", "main", code=2)
        self.assertEqual(list(self.root.iterdir()), [])

    def test_external_examples_are_self_contained(self):
        for example in ("one-page", "guide"):
            self.root = EXAMPLES / example
            self.run_cli("--check")
            self.run_cli("--all")
        found = self.run_cli("--find", "D002")
        self.assertIn("已取代", found)
        self.assertIn("已确认", found)
        self.assertIn("轮椅", found)
        self.assertIn("第二份反馈", self.run_cli("--area", "walk"))

    def test_timeline_orders_backfill_and_keeps_each_original_reason(self):
        self.root = EXAMPLES / "guide"
        output = self.run_cli("--timeline", "--source", "notes/meeting.md")
        self.assertLess(output.index("## D003"), output.index("## D001"))
        self.assertLess(output.index("## D001"), output.index("## D002"))
        self.assertIn("第一批读者", output)
        self.assertIn("周末前", output)
        self.assertIn("施工", output)
        self.assertNotIn("! ", output)

    def test_timeline_flags_missing_day_and_broken_reverse_link(self):
        self.init()
        self.append(self.log, D001.replace("accepted", "withdrawn")
                    .replace("volunteers.", "volunteers. See D002."))
        self.append(self.log, D001.replace("D001", "D002"))
        source = self.root / "minutes.md"
        source.write_text("# Meeting\n- 2020-02-17 Proposal not in the log.\n", encoding="utf-8")
        output = self.run_cli("--timeline", "--source", "minutes.md")
        self.assertIn("minutes.md L2", output)
        self.assertIn("no reciprocal", output)
        self.assertNotIn("Proposal not in the log", output)
        self.replace(self.log, "## D002 · Scope", "## D002 · Replaces D001")
        self.assertNotIn("no reciprocal", self.run_cli("--timeline"))
        self.append(self.log, D001.replace("D001", "D003").replace("Scope", "D099"))
        self.run_cli("--timeline", code=2)

    def test_timeline_prompts_for_unverified_motive_without_inventing(self):
        self.init("--lang", "zh")
        self.append(self.log, f"""
## D012 · 临时安排

- 日期 · {TODAY}
- 状态 · 建议
- 内容 · 主编提议先试用。
- 理由 · 未记录。
- 依据 · 当日讨论。
""")
        before = self.log.read_bytes()
        self.assertIn("回查原文", self.run_cli("--timeline"))
        self.assertEqual(before, self.log.read_bytes())
        self.replace(self.log, "未记录。", "预期目标是减少返工。")
        self.assertNotIn("回查原文", self.run_cli("--timeline"))

    def test_review_pairs_dated_evidence_and_keeps_files_unchanged(self):
        self.init("--lang", "zh", "--section", "a=校对", "--section", "b=插图")
        topic = self.root / "memory/a.md"
        self.replace(topic, "尚未登记进展。", "TASK-71 尚未收到意见。")
        self.append(topic, "\n## 交付清单\n\n- 补件 · 未回复\n")
        self.append(self.root / "memory/b.md", f"- {TODAY} · token=EXAMPLE_UNREAD\n")
        source = self.root / "现场 说明.md"
        source.write_text("# 记录\n2021年3月4日　TASK-71 原文A\n"
                          "2021-03-04 TASK-71 原文B\n2021-03-05 TASK-710 原文C\n",
                          encoding="utf-8")
        other = self.root / "delivery.txt"
        other.write_text("2021-03-06 TASK-71 correction", encoding="utf-8")
        before = {p: p.stat().st_mtime_ns for p in self.root.rglob("*")}
        result = self.run_cli("--review", "--area", "a", "--source", source.name,
                              "--source", other.name)
        self.assertIn("TASK-71 尚未收到", result)
        self.assertIn("补件 · 未回复", result)
        self.assertIn("↳ 现场 说明.md L2 · 2021-03-04", result)
        self.assertIn("↳ 现场 说明.md L3", result)
        self.assertNotIn("↳ 现场 说明.md L4", result)
        self.assertIn("↳ delivery.txt L1", result)
        self.assertNotIn("原文", result)
        self.assertNotIn("correction", result)
        self.assertEqual(before, {p: p.stat().st_mtime_ns for p in self.root.rglob("*")})

    def test_stale_example_passes_structure_but_review_points_to_latest_entry(self):
        self.root = EXAMPLES / "guide"
        self.run_cli("--check")
        result = self.run_cli("--review", "--source", "notes/returns.md")
        self.assertIn("另一位试走者尚未回复", result)
        self.assertIn("notes/returns.md L7 · 2026-01-16 · 无同日交接历史", result)
        self.assertNotIn("来信", result)

    def test_source_scope_and_private_markers_fail_before_printing(self):
        self.init()
        p = self.root / "minutes.md"
        p.write_text("2023-01-01 password=NEVER_EMIT_THIS", encoding="utf-8")
        (self.base / "outside.md").write_text("2023-01-01 outside", encoding="utf-8")
        self.run_cli("--init", "--source", p.name, code=2)
        for mode in ("--review", "--timeline"):
            for name in (p.name, "../outside.md", "memory/decisions.md", "MEMORY.md",
                         "wrong.pdf", "/outside.txt", "unknown.md"):
                out = self.run_cli(mode, "--source", name, code=2)
                self.assertNotIn("NEVER_EMIT_THIS", out)
                self.assertNotIn("No progress recorded", out)
        if os.name != "nt":
            (self.root / "redirect.md").symlink_to(self.base / "outside.md")
            self.run_cli("--review", "--source", "redirect.md", code=2)

    def test_review_keeps_versions_separate_and_shows_an_earlier_edit(self):
        self.init("--profile", "light")
        self.replace(self.home, "No progress recorded yet.", "Proof-8 open. Proof-9 local.")
        path = self.root / "archive.txt"
        path.write_text("2020-02-03 Proof-8 note X-99\n2020-02-01 Proof-8 copy\n"
                        "2020-02-02 Proof-9 draft\n", encoding="utf-8")
        report = self.run_cli("--review", "--source", path.name)
        self.assertIn("Proof-8 · 2020-02-01 (archive.txt L2) → 2020-02-03 (archive.txt L1)", report)
        self.assertIn("Proof-9 · 2020-02-02 (archive.txt L3)", report)
        self.assertNotIn("X-99", report)

    def test_review_covers_undated_and_invalid_entries(self):
        self.init("--profile", "light")
        self.assertIn("No sources supplied", self.run_cli("--review"))
        path = self.root / "log.txt"
        path.write_text("Undated note", encoding="utf-8")
        self.assertIn("Inspect directly", self.run_cli("--review", "--source", path.name))
        self.assertIn("undated", self.run_cli("--timeline", "--source", path.name))
        path.write_text("2021-09-31 invalid", encoding="utf-8")
        self.run_cli("--review", "--source", path.name, code=2)

    def test_entry_points_to_skill_but_ordinary_recovery_works_without_it(self):
        self.init("--entry", "CLAUDE.md", "--section", "art=Art")
        guide = (self.root / "CLAUDE.md").read_text(encoding="utf-8")
        self.assertIn("project-memory", guide)
        self.assertIn("(MEMORY.md)", guide)
        self.assertIn("memory/art.md", self.run_cli("--area", "art"))

    def test_existing_project_reader_keeps_guide_and_history(self):
        self.init("--lang", "zh", "--section", "write=写作", "--section", "review=审阅")
        self.replace(self.home, "尚未登记进展。", "第 3 稿已送达，审阅意见待收。")
        self.append(self.log, f"""
## D001 · 首轮试读

- 日期 · {TODAY}
- 状态 · 已确认
- 内容 · 负责人决定仅向志愿者发出第 3 稿。
- 理由 · 等待版权许可。
- 依据 · 负责人确认，公开试读是编辑的早期提议。
""")
        self.append(self.root / "memory/review.md", f"- {TODAY} · 审阅人签收，未回复意见。详见 D001。\n")
        self.run_cli("--check")
        self.assertIn("审阅意见待收", self.run_cli())
        self.assertIn("等待版权许可", self.run_cli("--find", "志愿者"))
        self.assertIn("未回复意见", self.run_cli("--area", "review", "--find", "D001"))

    def test_guide_collision_checked_before_writes(self):
        old = self.root / "CLAUDE.md"
        old.write_text("Local rules", encoding="utf-8")
        self.run_cli("--init", "--entry", "CLAUDE.md", "--entry", "GEMINI.md", code=2)
        self.assertEqual(list(self.root.iterdir()), [old])
        self.init("--entry", "AGENTS.md", "--entry", "GEMINI.md")
        self.assertEqual(old.read_text(), "Local rules")
        self.assertIn("MEMORY.md", (self.root / "AGENTS.md").read_text(encoding="utf-8"))
        self.assertIn("GEMINI.md", self.run_cli("--inspect"))

    def test_preserve_existing_memory(self):
        self.home.write_text("Original setup", encoding="utf-8")
        self.assertIn("existing system", self.run_cli("--inspect"))
        self.run_cli("--init", code=2)
        self.run_cli("--check", code=2)
        self.assertEqual(self.home.read_text(), "Original setup")
        self.assertFalse(self.log.exists())

    def test_detect_existing_system_without_index(self):
        (self.root / ".claude/project-memory").mkdir(parents=True)
        self.run_cli("--init", code=2)
        self.assertFalse(self.home.exists())

    def test_reject_bad_keys_and_duplicates(self):
        for key in ("", "all", "root", "decisions", "../away", "docs", "docs/notes", "文档"):
            self.run_cli("--init", "--section", "docs=One",
                         "--section", key + "=Two", code=2)
        self.run_cli("--init", "--profile", "team", code=2)
        self.run_cli("--init", "--section", "docs=Bad]()", code=2)
        self.assertEqual(list(self.root.iterdir()), [])

    def test_find_full_records_and_keep_reply_context(self):
        self.init("--profile", "team", "--section", "review=Review", "--section", "edit=Editing")
        review = self.root / "memory/review.md"
        self.append(review, f"- {TODAY} · Receipt of revision three\n  - Approval pending under D001.\n")
        self.append(self.log, D001)
        self.run_cli("--check")
        self.assertIn("Approval pending", self.run_cli("--find", "RECEIPT"))
        result = self.run_cli("--area", "review", "--find", "D001")
        self.assertIn("revision three", result)
        self.assertIn("Rights review", result)
        self.assertNotIn("revision three", self.run_cli("--area", "edit", "--find", "D001"))
        self.run_cli("--find", "unrelated needle", code=1)
        self.run_cli("--find", " ", code=2)
        self.run_cli("--area", "typo", code=2)

    def test_selection_and_rename_come_from_index(self):
        self.init("--lang", "zh", "--section", "dev=开发", "--section", "art=插图")
        dev = self.root / "memory/dev.md"
        moved = dev.with_name("开发记录.md")
        self.replace(dev, "尚未登记进展。", "插画草稿通过验证。")
        dev.rename(moved)
        self.run_cli("--check", code=2)
        self.replace(self.home, "memory/dev.md", "memory/开发记录.md")
        self.run_cli("--check")
        self.assertIn("插画草稿", self.run_cli("--all"))
        self.assertNotIn("插画草稿", self.run_cli("--area", "art"))
        self.replace(self.home, "`art`", "`dev`")
        self.run_cli("--check", code=2)

    def test_multiple_decisions_and_missing_reference(self):
        self.init()
        self.append(self.home, f"- {TODAY} · See D001.\n")
        self.run_cli("--check", code=2)
        self.append(self.log, D001)
        self.run_cli("--check")
        self.append(self.log, D001.replace("Scope", "Audience"))
        self.run_cli("--check", code=2)
        self.replace(self.log, "D001 · Audience", "D002 · Audience")
        self.run_cli("--check")
        self.replace(self.log, "accepted", "maybe")
        self.run_cli("--check", code=2)

    def test_missing_or_empty_fields(self):
        self.init()
        self.replace(self.home, "- Next · Record the first verified checkpoint.", "- Next · ")
        self.run_cli("--check", code=2)
        self.run_cli(code=2)

    def test_history_dates_and_stale_pages(self):
        self.init()
        old = (dt.date.today() - dt.timedelta(days=45)).isoformat()
        self.replace(self.home, TODAY, old)
        self.run_cli("--check", "--stale-days", "30", code=2)
        self.run_cli("--check", "--stale-days", "45")
        self.append(self.home, f"- {TODAY} · Newer than summary.\n")
        self.run_cli("--check", code=2)
        self.replace(self.home, TODAY, "2025-02-30")
        self.run_cli("--check", code=2)

    def test_no_private_data_in_output_or_unselected_reads(self):
        self.init("--section", "a=Writing", "--section", "b=Editing")
        self.append(self.root / "memory/b.md", f"- {TODAY} · password=EXAMPLE_ONLY_DO_NOT_PRINT\n")
        self.run_cli("--area", "a", "--check")
        for options in (("--all",), ("--check",), ("--find", "EXAMPLE")):
            result = self.run_cli(*options, code=2)
            self.assertNotIn("EXAMPLE_ONLY_DO_NOT_PRINT", result)
            self.assertNotIn("No progress recorded", result)

    def test_local_links_and_path_boundaries(self):
        self.init("--section", "art=Art")
        notes = self.root / "memory/art.md"
        self.append(notes, f"- {TODAY} · [Draft](../notes%20v2.md#draft)\n")
        self.run_cli("--check", code=2)
        (self.root / "notes v2.md").touch()
        self.run_cli("--check")
        self.replace(notes, "../notes%20v2.md", "../../elsewhere")
        (self.base / "elsewhere").touch()
        self.run_cli("--check", code=2)
        self.replace(self.home, "memory/art.md", "memory/../MEMORY.md")
        self.run_cli("--all", code=2)

    @unittest.skipIf(os.name == "nt", "symlink creation may require Windows privileges")
    def test_no_following_symlinks_or_writing_through_them(self):
        outside = self.base / "outside"
        outside.mkdir()
        redirect = self.root / "memory"
        redirect.symlink_to(outside, target_is_directory=True)
        self.run_cli("--init", code=2)
        self.assertEqual(list(outside.iterdir()), [])
        redirect.unlink()
        self.init()
        self.log.rename(outside / self.log.name)
        self.log.symlink_to(outside / self.log.name)
        self.run_cli("--check", code=2)
        self.run_cli("--find", "trial", code=2)

    @unittest.skipUnless(shutil.which("git"), "optional Git")
    def test_git_subfolder_local_snapshot_and_detached(self):
        self.git("init", "-q")
        self.git("symbolic-ref", "HEAD", "refs/heads/work")
        self.init("--expect-branch", "work")
        folder = self.root / "memory"
        self.assertIn("local changes", self.run_cli(cwd=folder, auto=True))
        self.git("add", "MEMORY.md", "memory/decisions.md")
        self.git("commit", "-qm", "Example handoff")
        self.assertIn("clean", self.run_cli("--check", cwd=folder, auto=True))
        self.run_cli("--expect-branch", "other", code=2)
        self.run_cli("--init", cwd=folder, auto=True, code=2)
        self.assertFalse((folder / "MEMORY.md").exists())
        self.append(self.log, D001)
        self.assertIn("local changes", self.run_cli("--find", "volunteers", auto=True))
        self.assertIn("clean", self.run_cli(auto=True))
        self.git("checkout", "--detach", "-q")
        self.run_cli("--expect-branch", "work", code=2)
        self.assertIn("detached", self.run_cli())

    @unittest.skipUnless(shutil.which("git"), "optional Git")
    def test_git_setup_defaults_and_preserves_index(self):
        self.git("init", "-q")
        (self.root / "prior.txt").write_text("already staged", encoding="utf-8")
        self.git("add", "prior.txt")
        prior = self.git("ls-files", "--stage")
        config = self.git("config", "--local", "--list")
        plan = self.run_cli("--init", "--lang", "zh")
        self.assertIn("AGENTS.md", plan)
        self.assertFalse(self.home.exists())
        self.assertFalse((self.root / "AGENTS.md").exists())
        result = self.run_cli("--init", "--apply", "--lang", "zh", "--expect", plan.split("--expect ")[1].split()[0])
        self.assertIn("已暂存 · 未跟踪", result)
        self.assertIn("git status --short --branch", self.home.read_text(encoding="utf-8"))
        self.assertIn("MEMORY.md#git-提交提醒", (self.root / "AGENTS.md").read_text(encoding="utf-8"))
        self.assertEqual(prior, self.git("ls-files", "--stage"))
        self.assertEqual(config, self.git("config", "--local", "--list"))
        self.assertEqual("", self.git("rev-list", "--all"))

    @unittest.skipUnless(shutil.which("git"), "optional Git")
    def test_reminders_include_work_outside_selected_pages_without_names(self):
        self.git("init", "-q")
        self.init("--section", "writing=Writing")
        draft = self.root / "unpublished.txt"
        draft.write_text("private contents", encoding="utf-8")
        (self.root / ".gitignore").write_text("ignored/\n", encoding="utf-8")
        self.git("add", "MEMORY.md", "AGENTS.md", "memory", draft.name, ".gitignore")
        self.git("commit", "-qm", "Initial")
        (self.root / "ignored").mkdir()
        (self.root / "ignored/cache").touch()
        self.assertNotIn("Git commit reminders", self.run_cli("--check"))
        self.append(draft, "changed")
        states = self.run_cli("--area", "writing")
        self.assertIn("selected pages clean", states)
        self.assertIn("Git commit reminders · unstaged ·", states)
        self.git("add", draft.name)
        self.assertIn("Git commit reminders · staged ·", self.run_cli())
        self.append(draft, "changed again")
        (self.root / "private-name.txt").touch()
        before = self.git("status", "--porcelain=v1")
        index = self.git("ls-files", "--stage")
        for options in ((), ("--area", "writing"), ("--all",), ("--check",)):
            out = self.run_cli(*options)
            self.assertIn("staged · unstaged · untracked", out)
            for token in (draft.name, "private-name", "private contents"):
                self.assertNotIn(token, out)
        self.assertEqual(before, self.git("status", "--porcelain=v1"))
        self.assertEqual(index, self.git("ls-files", "--stage"))
        self.assertEqual("1", self.git("rev-list", "--count", "HEAD"))

    @unittest.skipUnless(shutil.which("git"), "optional Git")
    def test_git_preserves_existing_guides_and_allows_explicit_entries(self):
        self.git("init", "-q")
        old = self.root / "CLAUDE.md"
        old.write_text("Project-specific workflow", encoding="utf-8")
        self.assertNotIn("AGENTS.md", self.run_cli("--init"))
        self.run_cli("--init", "--entry", "CLAUDE.md", code=2)
        self.assertFalse(self.home.exists())
        self.init("--profile", "team", "--section", "edit=Edit", "--entry", "GEMINI.md")
        self.assertFalse((self.root / "AGENTS.md").exists())
        self.assertEqual(old.read_text(encoding="utf-8"), "Project-specific workflow")
        self.assertIn("MEMORY.md#git-commit-reminders",
                      (self.root / "GEMINI.md").read_text(encoding="utf-8"))
        self.assertIn("untracked", self.run_cli("--area", "edit"))

    @unittest.skipUnless(shutil.which("git"), "optional Git")
    def test_light_reminders_stay_on_one_page_and_in_one_worktree(self):
        self.git("init", "-q")
        self.init("--profile", "light", "--lang", "zh")
        self.assertEqual({p.name for p in self.root.iterdir()}, {".git", "MEMORY.md"})
        self.assertIn("未跟踪", self.run_cli("--check"))
        self.git("add", "MEMORY.md")
        self.git("commit", "-qm", "First")
        second = self.base / "second"
        self.git("worktree", "add", "--detach", "-q", str(second))
        (second / "draft.txt").touch()
        self.assertNotIn("Git 提交提醒", self.run_cli())
        self.assertIn("未跟踪", self.run_cli(cwd=second, auto=True))

    @unittest.skipUnless(shutil.which("git"), "optional Git")
    def test_no_retroactive_changes_or_setup_without_consent(self):
        self.git("init", "-q")
        self.run_cli("--no-git-reminders", code=2)
        self.init("--no-git-reminders")
        self.assertFalse((self.root / "AGENTS.md").exists())
        self.assertNotIn("git status", self.home.read_text(encoding="utf-8"))
        self.assertNotIn("Git commit reminders", self.run_cli("--check"))
        old = self.home.read_bytes()
        self.run_cli("--init", code=2)
        self.assertEqual(old, self.home.read_bytes())
        self.assertFalse((self.root / "AGENTS.md").exists())
        self.assertIn("selected pages local changes", self.run_cli())

    @unittest.skipUnless(shutil.which("git"), "optional Git")
    def test_conflicts_are_flagged_without_a_commit_prompt(self):
        self.git("init", "-q")
        self.init("--profile", "light")
        draft = self.root / "draft.txt"
        draft.write_text("base\n", encoding="utf-8")
        self.git("add", "MEMORY.md", draft.name)
        self.git("commit", "-qm", "Base")
        branch = self.git("branch", "--show-current")
        self.git("checkout", "-qb", "other")
        for label in ("other", branch):
            self.git("checkout", "-q", label)
            draft.write_text(label + "\n", encoding="utf-8")
            self.git("commit", "-qam", "Edit")
        with self.assertRaises(subprocess.CalledProcessError):
            self.git("merge", "--no-edit", "other")
        before = self.git("ls-files", "--unmerged")
        self.assertTrue(before)
        result = self.run_cli("--check")
        self.assertIn("Unmerged changes", result)
        self.assertNotIn("Ask about ready work", result)
        self.assertNotIn("draft.txt", result)
        self.assertEqual(before, self.git("ls-files", "--unmerged"))

    @unittest.skipUnless(shutil.which("git"), "optional Git")
    def test_unfamiliar_alias_is_never_invoked(self):
        self.git("init", "-q")
        self.git("config", "--local", "alias.memory", "!echo run > marker")
        self.assertIn("alias.memory", self.run_cli("--inspect"))
        self.run_cli("--init", code=2)
        self.assertFalse((self.root / "marker").exists())
        self.assertFalse(self.home.exists())

    @unittest.skipUnless(shutil.which("git") and os.name != "nt", "optional POSIX Git alias")
    def test_optional_git_shortcut_in_subfolder(self):
        self.git("init", "-q")
        self.init("--lang", "zh", "--section", "docs=文档")
        self.env.update(HOME=str(self.base), PATH=str(Path(sys.executable).parent) + os.pathsep + self.env["PATH"])
        dest = self.base / ".agents/skills/project-memory/scripts"
        dest.mkdir(parents=True)
        shutil.copyfile(CLI, dest / CLI.name)
        self.git("config", "--local", "alias.memory",
                 '!python3 -B "$HOME/.agents/skills/project-memory/scripts/project_memory.py"')
        self.assertIn("OK", self.git("memory", "--check"))
        self.root = self.root / "memory"
        self.assertIn("memory/docs.md", self.git("memory", "--area", "docs"))


if __name__ == "__main__":
    unittest.main()
