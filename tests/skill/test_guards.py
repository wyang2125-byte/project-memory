"""Install, isolation and write invariants. No model, network, Git or live install required."""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

REPO = Path(__file__).resolve().parents[2]
SCRIPTS = REPO / "skills/project-memory/scripts"
sys.path.insert(0, str(SCRIPTS))
import project_memory as pm  # noqa: E402
sys.path.pop(0)


class Guards(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name).resolve()
        self.root = self.base / "my project"
        self.root.mkdir()
        self.home = self.base / "home"
        self.env = dict(os.environ, HOME=str(self.home), USERPROFILE=str(self.home),
                        CODEX_HOME=str(self.home / "codex"), CLAUDE_CONFIG_DIR=str(self.home / "claude"),
                        PYTHONUTF8="1")

    def call(self, *args, tool="project_memory", code=0, root=None, stdin=""):
        result = subprocess.run([sys.executable, "-B", str(SCRIPTS / (tool + ".py")),
                                 "--root", str(root or self.root), *args],
                                cwd=self.base, input=stdin, capture_output=True, encoding="utf-8", env=self.env)
        self.assertEqual(code, result.returncode, result.stdout + result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        return result.stdout + result.stderr

    def snapshot(self):
        return {p.relative_to(self.base): p.read_bytes() if p.is_file() else None
                for p in self.base.rglob("*")}

    def preview(self, *args, **kwargs):
        before = self.snapshot()
        answer = self.call(*args, **kwargs)
        self.assertEqual(before, self.snapshot())
        return ("--apply", "--expect", re.search(r"--expect ([0-9a-f]{64})", answer)[1])

    def old(self, folder):
        (folder / "scripts").mkdir(parents=True)
        (folder / "SKILL.md").write_text("---\nname: project-memory\n---\n")
        (folder / "scripts/project_memory.py").write_text('VERSION = "0.3.1"\nraise SystemExit(9)\n')

    def test_legacy_conflict_never_executes_or_overwrites(self):
        for client in ("claude", "codex"):
            folder = self.home / client / "skills/project-memory"
            self.old(folder)
            before = self.snapshot()
            args = ["--client", client, "--guide"]
            out = self.call(*args, tool="install", code=2)
            self.assertIn("0.3.1", out)
            self.assertEqual(before, self.snapshot())
            args.append("--coexist")
            approval = self.preview(*args, tool="install")
            self.call(*args, *approval, tool="install")
            prefix, guide = (".agents", "AGENTS.md") if client == "codex" else (".claude", "CLAUDE.md")
            dest = self.root / prefix / "skills/project-memory-v04"
            self.assertIn(str(dest.relative_to(self.root).as_posix()), (self.root / guide).read_text(encoding="utf8"))
            self.assertIn("name: project-memory-v04\n", (dest / "SKILL.md").read_text(encoding="utf8"))
            self.assertIn("$project-memory-v04 ", (dest / "agents/openai.yaml").read_text(encoding="utf8"))
            self.assertEqual(set(f.name for f in dest.iterdir()), {"SKILL.md", "agents", "scripts", "references"})
            self.assertFalse(list(dest.rglob("MEMORY.md")))
            self.assertEqual([p.read_bytes() for p in (folder / "scripts").glob("*.py")],
                             [b'VERSION = "0.3.1"\nraise SystemExit(9)\n'])
            after = self.snapshot()
            self.assertIn("No changes", self.call(*args, tool="install"))
            self.assertEqual(self.snapshot(), after)

    def test_install_conflict_after_preview(self):
        args = ["--client", "codex"]
        approval = self.preview(*args, tool="install")
        self.old(self.home / ".agents/skills/project-memory")
        prior = self.snapshot()
        self.call(*args, *approval, tool="install", code=2)
        self.assertEqual(prior, self.snapshot())

    def test_mismatched_plan_and_existing_guide(self):
        args = ["--client", "claude", "--guide"]
        approval = self.preview(*args, tool="install")
        self.call(*args, "--coexist", *approval, tool="install", code=2)
        (self.root / "CLAUDE.md").write_text("user guide")
        before = self.snapshot()
        self.call(*args, *approval, tool="install", code=2)
        self.assertEqual(before, self.snapshot())
        self.call(*args[:-1], *self.preview(*args[:-1], tool="install"), tool="install")
        self.assertEqual((self.root / "CLAUDE.md").read_text(), "user guide")
        self.assertTrue((self.root / ".claude/skills/project-memory/SKILL.md").is_file())

    def test_claude_auto_rule_uses_installed_name_and_keeps_existing_instructions(self):
        self.old(self.home / "claude/skills/project-memory")
        guide = self.root / "CLAUDE.md"
        guide.write_bytes(b"Keep my project conventions.\r\n")
        args = ["--client", "claude", "--coexist"]
        rule = self.root / ".claude/rules/project-memory-v04.md"
        preview = self.call(*args, tool="install")
        self.assertIn(rule.relative_to(self.root).as_posix(), preview)
        self.assertFalse(rule.exists())
        self.call(*args, *self.preview(*args, tool="install"), tool="install")
        self.assertEqual(guide.read_bytes(), b"Keep my project conventions.\r\n")
        snippet = rule.read_text(encoding="utf8")
        self.assertIn(snippet, preview)
        name = re.search(r'skill="([^"]+)"', snippet)[1]
        entry = self.root / ".claude/skills" / name / "SKILL.md"
        self.assertEqual(name, "project-memory-v04")
        self.assertIn(entry.relative_to(self.root).as_posix(), snippet)
        self.assertIn("name: " + name + "\n", entry.read_text(encoding="utf8"))
        self.assertEqual(list(rule.parent.iterdir()), [rule])
        self.assertFalse((self.root / ".claude/settings.json").exists())
        installed = self.snapshot()
        self.assertIn("No changes", self.call(*args, tool="install"))
        self.assertEqual(installed, self.snapshot())

    def test_claude_skill_only_then_add_rule_with_fresh_approval(self):
        args = ["--client", "claude"]
        bare = args + ["--skill-only"]
        self.call(*bare, "--guide", tool="install", code=2)
        consent = self.preview(*bare, tool="install")
        self.call(*args, *consent, tool="install", code=2)
        self.assertFalse(list(self.root.iterdir()))
        self.call(*bare, *consent, tool="install")
        self.assertFalse((self.root / "CLAUDE.md").exists())
        self.assertFalse((self.root / ".claude/rules").exists())
        before = self.snapshot()
        consent = self.preview(*args, tool="install")
        self.call(*args, *consent, tool="install")
        rule = self.root / ".claude/rules/project-memory.md"
        after = self.snapshot()
        self.assertEqual(set(after) - set(before), {rule.relative_to(self.base), rule.parent.relative_to(self.base)})
        self.assertTrue(all(after[p] == content for p, content in before.items()))
        self.assertIn('skill="project-memory"', rule.read_text(encoding="utf8"))
        self.assertIn("No changes", self.call(*bare, tool="install"))
        self.assertEqual(after, self.snapshot())

    def test_claude_rule_collision_after_preview_preserves_everything(self):
        args = ["--client", "claude"]
        consent = self.preview(*args, tool="install")
        rule = self.root / ".claude/rules/project-memory.md"
        rule.parent.mkdir(parents=True)
        rule.write_bytes(b"Existing rule")
        before = self.snapshot()
        self.call(*args, *consent, tool="install", code=2)
        self.call(*args, "--guide", tool="install", code=2)
        self.assertEqual(self.snapshot(), before)

    def test_entry_modes_do_not_duplicate_unchanged_instructions(self):
        for first, second in ((["--guide"], []), ([], ["--guide"])):
            root = self.base / ("root" if first else "rule")
            root.mkdir()
            args = ["--client", "claude"]
            consent = self.preview(*args, *first, tool="install", root=root)
            self.call(*args, *first, *consent, tool="install", root=root)
            before = self.snapshot()
            self.assertIn("No changes", self.call(*args, *second, tool="install", root=root))
            self.assertEqual(self.snapshot(), before)
            self.assertEqual((root / "CLAUDE.md").exists(), bool(first))
            self.assertEqual((root / ".claude/rules/project-memory.md").exists(), not first)

    def test_codex_discovery_stays_skill_only_unless_guide_requested(self):
        args = ["--client", "codex", "--coexist"]
        self.call(*args, *self.preview(*args, tool="install"), tool="install")
        self.assertEqual(list(self.root.iterdir()), [self.root / ".agents"])
        args.append("--guide")
        self.call(*args, *self.preview(*args, tool="install"), tool="install")
        text = (self.root / "AGENTS.md").read_text(encoding="utf8")
        self.assertIn("$project-memory-v04", text)
        self.assertIn(".agents/skills/project-memory-v04/SKILL.md", text)
        self.assertNotIn(".claude/", text)

    @unittest.skipIf(os.name == "nt", "Symlink privileges")
    def test_claude_rule_does_not_follow_symlinks(self):
        outside = self.base / "outside"
        outside.mkdir()
        folder = self.root / ".claude"
        folder.mkdir()
        (folder / "rules").symlink_to(outside, target_is_directory=True)
        before = self.snapshot()
        self.call("--client", "claude", tool="install", code=2)
        self.assertEqual(self.snapshot(), before)
        self.assertFalse(list(outside.iterdir()))

    @unittest.skipIf(os.name == "nt", "Symlink privileges")
    def test_install_rejects_symlink_and_nonempty_target(self):
        args = ["--client", "codex", "--coexist"]
        self.home.mkdir()
        link = self.root / ".agents"
        link.symlink_to(self.home)
        self.call(*args, tool="install", code=2)
        self.assertFalse(list(self.home.iterdir()))
        link.unlink()
        self.old(self.root / ".agents/skills/project-memory-v04")
        before = self.snapshot()
        self.call(*args, tool="install", code=2)
        self.assertEqual(before, self.snapshot())

    def test_empty_project_cannot_borrow_nested_skill_records(self):
        for prefix in (".agents", ".claude", ".codex"):
            sample = self.root / prefix / "skills/old/examples/transit"
            sample.mkdir(parents=True)
            (sample / "MEMORY.md").write_text("unrelated example")
            before = self.snapshot()
            self.assertIn("none found", self.call("--inspect"))
            self.assertNotIn("unrelated example", self.call("--brief", code=2))
            self.call("--excerpt", (sample / "MEMORY.md").relative_to(self.root).as_posix(), code=2)
            self.call("--inspect", root=sample, code=2)
            self.assertEqual(before, self.snapshot())

    def test_init_binds_payload_project_and_files(self):
        facts = dict(title="Library", status="Draft", confirmed="Try first", open="Hours", next="Ask",
                     evidence="Minutes", history="Discussed the guide")
        data = json.dumps(facts)
        args = ["--init", "--profile", "light", "--data", data]
        other = self.base / "other"
        other.mkdir()
        token = self.preview(*args)
        before = self.snapshot()
        self.call(*args, "--apply", code=2)
        self.call(*args, *token, root=other, code=2)
        self.call(*args, "--entry", "CLAUDE.md", *token, code=2)
        self.call(*args[:-1], data.replace("Draft", "Final"), *token, code=2)
        self.call(*args[:-1], "{}", code=2)
        self.assertEqual(before, self.snapshot())
        self.call(*args, *token)
        self.call("--check")
        self.assertEqual([p.name for p in self.root.iterdir()], ["MEMORY.md"])
        text = (self.root / "MEMORY.md").read_text(encoding="utf8")
        for value in facts.values():
            self.assertIn(value, text)
        self.call(*args, *token, code=2)

    def project(self, lang="zh"):
        args = ["--init", "--lang", lang]
        self.call(*args, *self.preview(*args))
        self.index = self.root / pm.INDEX
        self.log = self.root / "memory/decisions.md"
        t = pm.LABELS[lang]
        values = ["2025-01-01", "已确认" if lang == "zh" else "accepted",
                  "Owner allowed review by two advisers.", "Technical advice.", "Original approval."]
        body = "\n".join(f"- {key} · {value}" for key, value in zip(t["decision"], values))
        self.log.write_bytes(self.log.read_bytes() + f"\n## D007 · Review\n\n{body}\n".encode())
        self.data = dict(date="2025-02-01", decision="Owner withdrew external review.", reason="Scope unclear.",
                         confirmed="Internal review only.", next="Wait for editor.", evidence="Owner's message.",
                         history="External review withdrawn due to scope.")
        self.args = ["--withdraw", "D007", "--data", json.dumps(self.data)]

    def test_withdraw_keeps_original_reason_and_history_and_checks_both_pages(self):
        self.project()
        self.log.write_bytes(b"\xef\xbb\xbf" + self.log.read_bytes().replace(b"\n", b"\r\n"))
        old = self.index.read_text(encoding="utf8").split("## 交接历史")[-1].strip()
        self.call(*self.args, *self.preview(*self.args))
        self.call("--check")
        result = self.call("--timeline")
        self.assertNotIn("! ", result)
        self.assertIn("已撤回", result)
        self.assertIn("D008", result)
        for original in ("2025-01-01", "Technical advice.", "Original approval.", "two advisers."):
            self.assertEqual(result.count(original), 1)
        self.assertIn("Scope unclear.", result)
        self.assertTrue(self.log.read_bytes().startswith(b"\xef\xbb\xbf"))
        self.assertNotIn(b"\n", self.log.read_bytes().replace(b"\r\n", b""))
        updated = self.index.read_text(encoding="utf8")
        self.assertIn(old, updated)
        self.assertIn("D007 → D008", updated)
        self.call(*self.args, code=2)

    def test_wrong_state_date_or_missing_scope_cannot_change_files(self):
        self.project("en")
        before = self.snapshot()
        for key, value in (("date", "2024-01-01"), ("date", "2999-01-01"), ("decision", "unknown D099"),
                           ("confirmed", "Handoff created. Scope still open."), ("next", ""), ("reason", None)):
            self.call(*self.args[:-1], json.dumps(dict(self.data, **{key: value})), code=2)
        self.call(*self.args, "--apply", code=2)
        self.call(*self.args, "--area", "demo", code=2)
        self.assertEqual(before, self.snapshot())
        self.call(*self.args, *self.preview(*self.args))
        self.assertIn("withdrawn", self.call("--timeline"))
        self.call("--check")

    def test_changed_either_page_and_busy_log_invalidate_write(self):
        self.project()
        for page in (self.index, self.log):
            token = self.preview(*self.args)
            page.write_bytes(page.read_bytes() + b"\n")
            before = self.snapshot()
            self.call(*self.args, *token, code=2)
            self.assertEqual(before, self.snapshot())
        token = self.preview(*self.args)
        self.log.with_name(".decisions.md.project-memory.lock").touch()
        before = self.snapshot()
        self.call(*self.args, *token, code=2)
        self.assertEqual(before, self.snapshot())

    def test_failed_second_replace_rolls_back_ours_but_preserves_external_edit(self):
        self.project()
        original = self.snapshot()
        pair = {p.relative_to(self.root).as_posix(): (p.read_bytes(), b"planned")
                for p in (self.index, self.log)}
        replace = os.replace
        for concurrent in (False, True):
            def fail_second(src, dst):
                if dst == self.log:
                    if concurrent:
                        self.index.write_bytes(b"newer edit")
                    raise OSError("simulated failure")
                replace(src, dst)
            with mock.patch.object(pm.os, "replace", side_effect=fail_second):
                with self.assertRaises(ValueError if concurrent else OSError):
                    pm.replace_pages(self.root, pair, {})
            if concurrent:
                original[self.index.relative_to(self.base)] = b"newer edit"
            self.assertEqual(self.snapshot(), original)

    def test_host_rejects_claimed_success_and_unrequested_model_edits(self):
        self.project()
        before = self.snapshot()
        request = json.loads(self.call("--update", "--request"))
        self.assertNotIn("Technical advice", str(request))
        args = ["--update", "--proposal", request["revision"]]
        data = dict(status="Editor acknowledged receipt.", evidence="Email.", history="Receipt.")
        for content in ("Saved", "{}", json.dumps(dict(data, next="Publish.")), json.dumps(dict(data, path="x"))):
            out = self.call(*args, stdin=content, code=2)
            self.assertNotIn("Saved ·", out)
        self.call(*args, "--apply", stdin=json.dumps(data), code=2)
        self.call("--update", "--request", "--apply", "--expect", "no", code=2)
        self.assertEqual(before, self.snapshot())
        token = self.preview(*args, stdin=json.dumps(data))
        out = self.call(*args, *token, stdin=json.dumps(data))
        for key in ("status", "evidence", "next"):
            self.assertIn(request["context"][key], self.call())
        self.assertIn("Editor acknowledged receipt.", self.call())
        self.assertIn(hashlib.sha256(self.index.read_bytes()).hexdigest(), out)
        self.call(*args, *token, stdin=json.dumps(data), code=2)

    def test_host_revision_rejects_concurrent_edit_before_preview(self):
        self.project()
        request = json.loads(self.call("--withdraw", "D007", "--request"))
        self.assertIn("Technical advice", request["context"]["original"])
        self.log.write_bytes(self.log.read_bytes() + b"\n")
        before = self.snapshot()
        self.call("--withdraw", "D007", "--proposal", request["revision"], stdin=json.dumps(self.data), code=2)
        self.assertEqual(before, self.snapshot())
        request = json.loads(self.call("--withdraw", "D007", "--request"))
        args = ["--withdraw", "D007", "--proposal", request["revision"]]
        reply = json.dumps(self.data)
        result = self.call(*args, *self.preview(*args, stdin=reply), stdin=reply)
        saved = json.loads(result.split("Saved · ")[1])
        self.assertEqual(set(saved), {"MEMORY.md", "memory/decisions.md"})
        for name in saved:
            self.assertEqual(hashlib.sha256((self.root / name).read_bytes()).hexdigest(), saved[name])
        self.call("--check")

    def test_host_init_proposal_can_create_only_one_file(self):
        args = ["--init", "--profile", "light"]
        self.call(*args, "--entry", "AGENTS.md", "--request", code=2)
        request = json.loads(self.call(*args, "--request"))
        self.assertFalse(request["context"])
        args.extend(["--proposal", request["revision"]])
        reply = json.dumps(dict(title="Guide", status="Draft", confirmed="Review", open="Audience",
                                next="Ask", evidence="User", history="Opened project"))
        token = self.preview(*args, stdin=reply)
        self.call(*args, *token, stdin=reply)
        self.assertEqual([p.name for p in self.root.iterdir()], ["MEMORY.md"])
        self.call("--check")

    def test_single_fenced_proposal_only_and_no_duplicate_progress(self):
        self.project()
        request = json.loads(self.call("--update", "--request"))
        args = ["--update", "--proposal", request["revision"]]
        prior = request["context"]
        data = dict(status=prior["status"], evidence="New letter.", history="Letter arrived.")
        self.call(*args, stdin=json.dumps(data), code=2)
        data["status"] += " Letter arrived."
        reply = "```json\n" + json.dumps(data) + "\n```"
        for bad in (reply + "\nSaved", reply + "\n" + reply, " " * 32768 + reply):
            self.call(*args, stdin=bad, code=2)
        self.call(*args, *self.preview(*args, stdin=reply), stdin=reply)
        text = self.call()
        self.assertEqual(text.count(prior["status"]), 1)
        self.assertIn("Letter arrived.", text)
        self.assertIn(prior["next"], text)

    def test_shared_source_link_and_withdrawal_visible_without_reading_log(self):
        self.project()
        self.data["evidence"] = "见[原批准](memory/decisions.md)。"
        self.data["confirmed"] = "内部编辑可继续审。"
        args = self.args[:-1] + [json.dumps(self.data)]
        self.call(*args, *self.preview(*args))
        self.call("--check")
        self.assertIn("D007 已撤回", self.call())
        self.assertIn("[原批准](memory/decisions.md)", self.call())
        log = self.log.read_text(encoding="utf8")
        self.assertNotIn("(memory/decisions.md)", log)
        self.assertIn("见原批准", log)

    def test_deployable_tree_has_no_demo_records_and_only_known_runtime_files(self):
        runtime = {f.relative_to(SCRIPTS.parent).as_posix() for f in SCRIPTS.parent.rglob("*")
                   if f.is_file() and "__pycache__" not in f.parts and not f.name.startswith(".")}
        args = ["--client", "claude"]
        self.call(*args, *self.preview(*args, tool="install"), tool="install")
        installed = self.root / ".claude/skills/project-memory"
        self.assertEqual({f.relative_to(installed).as_posix() for f in installed.rglob("*") if f.is_file()}, runtime)
        self.assertFalse(any(f.endswith("MEMORY.md") or f.startswith(("tests/", "examples/")) for f in runtime))
        for path in installed.rglob("*.md"):
            self.assertNotIn("周末步行指南", path.read_text(encoding="utf8"))
            self.assertNotIn("社区夜间巴士", path.read_text(encoding="utf8"))


if __name__ == "__main__":
    unittest.main()
