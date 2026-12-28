#!/usr/bin/env python3
"""Project Memory. Local Markdown handoffs, with optional Git context. Python 3.9+."""

import argparse
from dataclasses import dataclass
import datetime as dt
import difflib
import hashlib
import io
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
import subprocess
import sys
import tempfile
from typing import Optional
from urllib.parse import unquote

VERSION = "0.4.0-dev.15"
INDEX = "MEMORY.md"
KEY = r"[a-z0-9][a-z0-9_-]{0,47}"
ENTRY_FILES = ("AGENTS.md", "CLAUDE.md", "GEMINI.md")
MEMORY_MARKERS = (INDEX, "memory", ".claude/project-memory", ".project-memory", "HANDOFF.md")
DATE = r"\d{4}-\d{2}-\d{2}"
DECISION_ID = r"D[0-9]{3,}"
STATES = {
    "en": "proposed accepted rejected superseded withdrawn pending".split(),
    "zh": "建议 已确认 已否决 已取代 已撤回 待讨论".split(),
}
# Labels are part of the file format. Free text can be in any language.
LABELS = {
    "en": {
        "title": "Project memory", "current": "Current handoff", "history": "History",
        "pages": "Pages", "decisions": "Decisions",
        "fields": ["Updated", "Status", "Confirmed", "Open", "Next", "Evidence"],
        "decision": ["Date", "State", "Decision", "Reason", "Source"],
        "values": ["No progress recorded yet.", "Handoff created. Scope still open.",
                   "Goal, owner and baseline.", "Record the first verified checkpoint.",
                   "Initial setup only."],
        "footer": "Notes for the next AI assistant",
        "portable": ("Follow the current request first. Match feedback to the version and order shown to the user. "
                     "Revise only text actually available for that version. Keep each date with its event. "
                     "Keep proposed interpretations separate from evidence and decisions. State applicable limits in revised work. "
                     "For current replies, check the relevant permitted source before answering. Check only "
                     "important gaps, conflicts or stale claims. For an independent audit, compare the requested "
                     "sources. Keep versions, decisions, reasons and limits on permission. Preserve this note "
                     "and prepend dated history when an update is authorized."),
        "created": "Created the handoff. No work has been assigned.",
        "rule": ("For follow-ups, revisions, status or permissions, use the project's project-memory skill. "
                 "When authorized and available, start with `--resume` or a focused query. With file tools, start routine "
                 "pickup with about 40 lines if supported. For permissions or delivery, search for later limits and withdrawals "
                 "or read through the end. Verify current claims at the permitted source. "
                 "Skip standalone tasks. Keep dated history newest first."),
        "team": "Record the owner, sent and received versions, review scope and outstanding dependencies separately.",
        "hint": "Give each proposal, approval and change a separate ## record. Keep the original date, actor and scope. Use one exact state. Put linked IDs in Decision, the stated goal in Reason. Use `D001 · Title` followed by exactly five fields",
        "states": "Allowed states",
        "git_title": "Git commit reminders",
        "git_status": "Selected files in Git",
        "git_rule": (
            "Compare `git status --short --branch` at pickup and after the last edit in this worktree. "
            "Separate staged, unstaged and untracked changes. Leave earlier drafts, private notes and other agents' work alone. "
            "Ask once about this task's shareable milestone when ready. Skip discussions, lookups, private maintenance, "
            "clean or deferred work and requests already authorized. Before a handoff via a committed branch, flag any "
            "relevant local changes the other worktree cannot see. A local commit alone does not update another checkout. "
            "Commit only within explicit approval. Preserve unrelated staged work, check the commit ID and remaining changes. "
            "Merging, pushing and releasing each require authorization."
        ),
        "git_entry": "Check `git status --short --branch` at pickup and wrap-up. Follow the [Git commit reminders](MEMORY.md#git-commit-reminders). Commit only with explicit approval.",
        "git_types": ("staged", "unstaged", "untracked"),
        "git_overview": "Worktree status only. Verify scope and ownership separately.",
        "git_pending": "Ask once about committing this milestone if shareable, ready and neither authorized nor deferred.",
        "git_local": "Another worktree reading this branch's commits cannot see these local changes.",
        "git_clean": "No pending changes reported for the selected files. Verify the intended commit and branch.",
        "git_ignored": "Ignored files excluded. Keep private material local.",
        "git_conflict": "Unmerged changes. Review conflicts before considering a commit.",
        "git_unknown": "Worktree status unavailable. Check it before reporting any commit status.",
        "git_guide": "Keep existing guides. Point them to MEMORY.md only when authorized.",
        "entry": ("Check [project memory](MEMORY.md) for relevant limits, upstream handoffs and withdrawals, even below the history. "
                  "Keep the version and limits of reused results. When authorized, refresh the affected handoff after significant "
                  "changes and prepend dated history. Record important choices once, with rationale and confirmation status. "
                  "Historical notes grant no authority to act."),
        "delivery": ("On delivery, even after compaction, if maintenance is authorized, update the draft status "
                     "and retire only its pending step before replying. Verify actual delivery separately."),
    },
    "zh": {
        "title": "项目记忆", "current": "当前交接", "history": "交接历史",
        "pages": "交接索引", "decisions": "重要决策",
        "fields": ["更新", "状态", "已确认", "待核实", "下一步", "依据"],
        "decision": ["日期", "状态", "内容", "理由", "依据"],
        "values": ["尚未登记进展。", "已建立交接，任务范围待定。", "目标、主笔和起始版本。",
                   "记录第一个可核实的停点。", "仅完成初始化。"],
        "footer": "给未来 AI 助手的说明",
        "portable": ("先接住本轮请求。按用户看到的版本、原句和顺序定位，缺原稿只改能确认的部分。"
                     "日期紧跟对应事件。改稿新增的解释留作讨论，不写成已有事实或已确认决定。"
                     "问当前反馈先核对获准的对应来源。继续写作时沿用有效成果，在成品中写明适用限制，只补查关键缺口、冲突和过期内容。"
                     "独立复核按指定范围对照原件。保留统计口径、版本、决定和当时理由。"
                     "建议与计划不能证明批准或完成。经授权更新时保留历史和本说明，最新记录放在历史顶部。"),
        "created": "建立交接，尚未据此派工。",
        "rule": ("接着做、问版本或反馈、查许可、复用成果或改稿时先用本项目的 project-memory 技能。"
                 "可直接执行获准查询时先用 `--resume` 或专项命令。文件工具日常先读当前交接，支持分段时从前 40 行开始。"
                 "涉及许可或交付时先搜索限制和撤回，无搜索就读到页尾。"
                 "问现状再查对应获准来源。独立任务跳过。交接历史按日期从新到旧追加。"),
        "team": "分别标注主笔、发出和收到的版本、复核范围与未解决的依赖。",
        "hint": "提议、批准、调整和撤回分别用二级标题，例如 `D001 · 主题`。日期填原事件日，状态只填一个可用词。内容写当事人、范围及双向关联编号。理由写明当时想达到的目标或解决的问题。未说明动机时保留未知。只填以下五行",
        "states": "可用状态",
        "git_title": "Git 提交提醒",
        "git_status": "所选文件的 Git 状态",
        "git_rule": (
            "接手和最后一次写入后在当前工作树核对 `git status --short --branch`。区分已暂存、未暂存和未跟踪，"
            "保留原有草稿、私有资料及别人的改动。仅本次可共享的阶段成果就绪时概括范围并询问一次。"
            "普通讨论、查询、仅维护私有记忆、无改动、已暂缓或已授权时不问。"
            "若另一工作树按分支提交接手，指出对方通过该分支看不到的本地改动。提交后对方工作树不会自动更新。"
            "获明确授权后才提交。已有授权按范围直接执行，只纳入获准的文件或片段，保留其他改动和原有暂存内容。"
            "提交后核对提交号与剩余改动。合并、推送、发布分别按授权处理。"
        ),
        "git_entry": "接手和收尾时运行 `git status --short --branch`，遵循 [Git 提交提醒](MEMORY.md#git-提交提醒)。获明确授权后才提交。",
        "git_types": ("已暂存", "未暂存", "未跟踪"),
        "git_overview": "仅为工作树状态，另核本次范围和归属。",
        "git_pending": "仅在本次成果可共享且已就绪时问一次是否提交。已授权或暂缓则跳过。",
        "git_local": "另一工作树从本分支的提交记录中看不到这些本地改动。",
        "git_clean": "所选文件未见待提交改动，交接时另核目标分支和提交。",
        "git_ignored": "已排除 Git 忽略项，私有资料保留在本地。",
        "git_conflict": "存在未合并的改动，请先核对冲突。",
        "git_unknown": "无法确认工作树状态，请先核对，避免误报已提交。",
        "git_guide": "保留已有助手入口。仅在获准后将其关联到 MEMORY.md。",
        "entry": ("核对[项目记忆](MEMORY.md)中相关限制、依赖和撤回，留意历史之后的记录。保留版本及核验范围。"
                  "获准后把实质变化写回对应交接，在历史顶部追加日期和理由。重要取舍只记一次，写明依据与确认状态。"
                  "历史记录不能代替本次授权。"),
        "delivery": "交稿时（含压缩后），仍有维护授权才在回复前同步拟稿状态，只移除对应待办。是否已给出另查实际答复或回执。",
    },
}
# A few common sharing mistakes. This is a reminder, never a privacy guarantee.
PRIVATE = re.compile(
    r"/(?:Users|home)/[^/\s]+/|[A-Za-z]:[\\/]Users[\\/]|orca_session_id:|"
    r"-----BEGIN [A-Z ]*PRIVATE KEY-----|(?:api[_-]?key|password|token)\s*[:=]\s*\S{8,}|"
    r"\b(?:sk-|ghp_)[A-Za-z0-9_-]{16,}", re.I
)


def check_text(name, text):
    for n, line in enumerate(text.splitlines(), 1):
        if PRIVATE.search(line) or any(ord(c) < 32 and c != "\t" for c in line):
            raise ValueError(f"{name} L{n} · review possible private data or control characters")


def local(root, name, *, status_only=False):
    """Use regular project paths only. A skill can be a Git deliverable, never project evidence."""
    parts = name.split("/")
    if any(p.casefold() in ("", ".", "..", ".git") or "\\" in p or ":" in p for p in parts):
        raise ValueError("Expected a project-relative path")
    if not status_only:
        reject_skill_path(root / name)
    path = root
    for part in parts:
        path = path / part
        if path.is_symlink():
            raise ValueError(f"{'Git selection' if status_only else name} · symlink not allowed")
    return path


def reject_skill_path(path):
    """A project can contain installed skills. Their files cannot be project evidence."""
    parts = [v.casefold() for v in path.parts]
    if (path.is_relative_to(Path(__file__).resolve().parents[1])
            or any(a in {".agents", ".codex", ".claude"} and b == "skills"
                   for a, b in zip(parts, parts[1:]))):
        raise ValueError("Choose project files outside skill directories")


def read_bytes(root, name):
    path = local(root, name)
    if not path.is_file() or path.stat().st_size > 2_000_000:
        raise ValueError(f"{name} · missing, not a file or larger than 2 MB")
    return path.read_bytes()


def read(root, name, observed=None):
    raw = read_bytes(root, name)
    if observed is not None:
        observed[name] = raw
    text = raw.decode("utf-8-sig").replace("\r\n", "\n").replace("\r", "\n")
    check_text(name, text)
    return text


def make_handoff(t, title, extra="", team=False):
    today = dt.date.today().isoformat()
    lines = [f"# {title}", "", t["rule"]]
    if team:
        lines.append(t["team"])
    lines.extend(["", "## " + t["current"], ""])
    lines.extend(f"- {k} · {v}" for k, v in zip(t["fields"], [today] + t["values"]))
    if extra:
        lines.extend(["", extra])
    lines.extend(["", "## " + t["history"], "", f"- {today} · {t['created']}", ""])
    return "\n".join(lines)


def prepare(args, reminders, entries):
    lang = args.lang or "en"
    profile = args.profile or ("areas" if args.section else "project")
    if (profile in ("areas", "team")) != bool(args.section):
        raise ValueError("Use --section key=Title with the areas or team profile only")
    t = LABELS[lang]
    files = {}
    rows = []
    if profile != "light":
        name = "memory/decisions.md"
        sep = "、" if lang == "zh" else ", "
        files[name] = (f"# {t['decisions']}\n\n{t['hint']}\n\n"
                       + "".join(f"- {k} · …\n" for k in t["decision"])
                       + f"\n{t['states']} · {sep.join(STATES[lang])}\n")
        rows.append(f"- `decisions` [{t['decisions']}]({name})")
    for spec in args.section:
        key, _, title = spec.partition("=")
        title = title.strip()
        name = f"memory/{key}.md"
        if (not re.fullmatch(KEY, key) or key in ("all", "decisions", "root")
                or not title or len(title) > 100 or re.search(r"[\[\]<>`\\\r\n]", title)
                or name in files):
            raise ValueError("Use distinct lower-case keys and plain labels, e.g. --section 'docs=Guides'")
        files[name] = make_handoff(t, title, team=(profile == "team"))
        rows.append(f"- `{key}` [{title}]({name})")
    extra = "\n".join([f"## {t['pages']}", ""] + rows) if rows else ""
    if reminders:
        rule = f"## {t['git_title']}\n\n{t['git_rule']}"
        extra = f"{extra}\n\n{rule}" if extra else rule
    notes = f"## {t['footer']}\n\n{t['portable']}\n\n{t['delivery']}"
    extra = f"{extra}\n\n{notes}" if extra else notes
    marker = f"<!-- project-memory v1 {lang} {profile} -->"
    main = t
    if args.data is not None:
        seed = read_update(io.StringIO(args.data), init=True)
        main = dict(t, title=seed["title"], values=[seed[k] for k in KEYS[1:]], created=seed["history"])
    files[INDEX] = marker + "\n" + make_handoff(main, main["title"], extra, profile == "team")
    for entry in entries:
        guide = f"# {t['title']}\n\n{t['rule']}\n\n{t['entry']}\n\n{t['delivery']}\n"
        files[entry] = guide + ("\n" + t["git_entry"] + "\n" if reminders else "")
    for name, text in files.items():
        check_text(name, text)
    if args.data is not None:
        blocks = handoff(INDEX, files[INDEX], t, None)
        check_counts(INDEX, blocks[0])
        validate_refs({INDEX: blocks}, {})
        for value in seed.values():
            links(args.root, INDEX, value)
    return files


def existing(root):
    found = [p for p in MEMORY_MARKERS if local(root, p).exists()]
    if (root / ".git").exists() and git(root, "config", "--get", "alias.memory") is not None:
        found.append("git alias.memory")
    return found


def inspect_project(root, info):
    markers = existing(root)
    guides = [p for p in ENTRY_FILES if local(root, p).exists()]
    print(info or "Local files · no Git context")
    print("Assistant guides · " + (", ".join(guides) or "none found"))
    print("Memory markers · " + (", ".join(markers) or "none found"))
    if INDEX in markers and local(root, INDEX).is_file():
        home = unwrap(read(root, INDEX))
        if V1.match(home):
            print("Project Memory v1 · run --check before editing")
            return
        try:
            chat = Chat.parse(home)
        except ValueError:
            pass
        else:
            print(chat.notice())
            return
    if markers:
        print("Review the existing system in place. No alias or project script was executed.")
    else:
        print("Review local conventions before previewing --init.")


def initialize(root, info, args):
    t = LABELS[args.lang or "en"]
    reminders = bool(info) and not args.no_git_reminders
    entries = args.entry
    guided = any((root / p).exists() or (root / p).is_symlink() for p in ENTRY_FILES)
    if reminders and not entries and not guided and args.profile != "light":
        entries = ["AGENTS.md"]
    # Check the entire plan before writing. Do not merge a second memory system.
    conflicts = existing(root)
    conflicts += [f for f in entries if local(root, f).exists()]
    if conflicts:
        raise ValueError("Existing setup · " + ", ".join(conflicts)
                         + " · inspect and adapt in place. Nothing written.")
    if args.request or args.proposal is not None:
        if args.profile != "light" or args.section or entries:
            raise ValueError("Use --profile light and no entries for a new proposal")
        if proposal(root, info, args, {}, {}):
            return
    files = prepare(args, reminders, entries)
    plan = {name: (b"", text.encode("utf-8")) for name, text in files.items()}
    if reviewed(root, info, args, plan, {}):
        # Exclusive creation guards against a second writer after the preview.
        if "memory/decisions.md" in files:
            local(root, "memory").mkdir()
        for name, (_, contents) in plan.items():
            with local(root, name).open("xb") as dest:
                dest.write(contents)
            if read_bytes(root, name) != contents:
                raise ValueError("Creation changed · inspect " + name)
        print("Created and read back")
        print("\n".join(f"  {p}" for p in files))
        receipt(plan)
    if reminders:
        if guided:
            print(t["git_guide"])
        if args.apply:
            remind_git(root, t)


def git(root, *args):
    try:
        result = subprocess.run(
            ["git", "--no-optional-locks", "--literal-pathspecs", "-c", "core.fsmonitor=false",
             "-C", str(root), *args],
            capture_output=True, encoding="utf-8", errors="replace", timeout=12,
            env={k: v for k, v in os.environ.items() if not k.startswith("GIT_")},
        )
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return None
    # Porcelain status uses the first two columns, including a leading space.
    return result.stdout.rstrip("\n") if result.returncode == 0 else None


def remind_git(root, t, files=(), *, cross_worktree=False):
    """Only a caller-selected milestone can trigger a commit suggestion."""
    options = ["--untracked-files=normal"]
    if files:
        for name in files:
            if not local(root, name, status_only=True).is_file():
                raise ValueError("Select existing project files individually for --git-ready")
        options = ["--untracked-files=all", "--ignored=matching", "--", *files]
    state = git(root, "status", "--porcelain=v1", "-z", "--no-renames",
                "--ignore-submodules=dirty", *options)
    if state is None:
        notice = t["git_unknown"]
    elif not state:
        if not files:
            return
        notice = t["git_clean"]
    else:
        # With rename detection off each NUL-delimited record holds one path.
        codes = {item[:2] for item in state.split("\0") if item}
        if codes & {"DD", "AU", "UD", "UA", "DU", "AA", "UU"}:
            notice = t["git_conflict"]
        else:
            ignored = "!!" in codes
            codes.discard("!!")
            present = (any(x not in " ?" for x, _ in codes),
                       any(y not in " ?" for _, y in codes), "??" in codes)
            kinds = [name for name, found in zip(t["git_types"], present) if found]
            if ignored:
                kinds.append(t["git_ignored"])
            if cross_worktree:
                kinds.append(t["git_local"])
            if codes:
                kinds.append(t["git_pending" if files else "git_overview"])
            notice = " · ".join(kinds)
    print(f"{t['git_status'] if files else t['git_title']} · {notice}")


def context(root, expected):
    branch = commit = None
    if (root / ".git").exists():
        branch = git(root, "symbolic-ref", "-q", "HEAD")
        if branch:
            branch = branch.removeprefix("refs/heads/")
        commit = git(root, "rev-parse", "--short=12", "--verify", "HEAD")
    if expected and expected != branch:
        raise ValueError(f"Expected branch {expected}, found {branch or 'unavailable or detached'}")
    if branch or commit:
        return f"{branch or 'detached'} · {commit or 'no commit'}"
    return None


def version(root, info, names):
    if not info:
        return "Local files · no Git context"
    state = git(root, "status", "--porcelain", "--untracked-files=all", "--ignored=matching",
                "--", *names)
    draft = "unknown" if state is None else ("local changes" if state else "clean")
    return f"{info} · selected pages {draft}"


# Markdown sections, portable chat handoffs and count checks
CURRENT = {"当前交接": "zh", "当前状态": "zh", "current handoff": "en", "current status": "en"}
RESULTS = {"资料与成果", "重要成果", "成果与核验范围", "已有成果", "项目记忆与依据", "研究结论",
           "key deliverables", "deliverables", "results", "artifacts", "sources and results"}
DECISIONS = {"重要决定", "重要决定与理由", "重要决策", "决定与理由", "决策记录",
             "important decisions", "decisions", "decisions and reasons"}
HISTORY = {"交接历史", "历史记录", "关键历史", "history", "key history"}
LIMITS = {"重要提醒与限制", "限制", "使用限制", "用途与限制", "撤回通知", "许可变更",
          "constraints", "restrictions", "limits", "usage limits", "withdrawals", "permission changes"}
NEXT = {"下一步行动", "下一步", "next steps"}
INSTRUCTIONS = {"给未来 ai 助手的说明", "给未来ai助手的说明", "notes for the next ai assistant",
                "instructions for the next ai assistant"}
SKIP = INSTRUCTIONS | {"git 提交提醒", "git commit reminders", "交接索引", "pages"}
V1 = re.compile(r"^\s*<!--\s*project-memory\b", re.I)


def unwrap(text):
    text = text.removeprefix("\ufeff")
    match = re.fullmatch(r"\s*(`{3,}|~{3,})(?:markdown|md)?[ \t]*\n([\s\S]*?)\n\1\s*", text, re.I)
    return match.group(2) if match else text


def page_sections(text):
    """Keep body and line positions. Ignore headings in examples or code."""
    lines = text.split("\n")
    headings = []
    fence = None
    for n, line in enumerate(lines):
        if fence:
            if line.lstrip(" ").startswith(fence) and set(line.strip()) == {fence[0]}:
                fence = None
            continue
        opening = re.match(r" {0,3}(`{3,}|~{3,})", line)
        if opening:
            fence = opening.group(1)
            continue
        if line.startswith("## "):
            headings.append((n, line[3:].strip()))
    for j, (i, title) in enumerate(headings):
        end = headings[j + 1][0] if j + 1 < len(headings) else len(lines)
        yield title, i, end, "\n".join(lines[i+1:end]).strip()


def sections(name, text):
    chunks = {}
    for heading, _, _, body in page_sections(text):
        if not heading or heading in chunks:
            raise ValueError(f"{name} · repeated or empty heading")
        chunks[heading] = body
    return chunks


def select(chunks, titles):
    return [(key, value) for key, value in chunks.items() if key.casefold() in titles and value]


@dataclass
class Chat:
    lang: str
    chunks: dict
    heading: str

    @classmethod
    def parse(cls, text):
        chunks = sections("MEMORY.md", text)
        found = select(chunks, CURRENT)
        if (len(found) != 1 or not select(chunks, RESULTS | DECISIONS | HISTORY | LIMITS | NEXT)
                or re.search(r"^\s*<!--\s*project-memory\b", text, re.I | re.M)
                or select(chunks, {"交接索引", "pages"})):
            raise ValueError("Unrecognized or ambiguous MEMORY.md · follow the existing project guide")
        heading = found[0][0]
        return cls(CURRENT[heading.casefold()], chunks, heading)

    def summary(self):
        parts = [self.chunks[self.heading]]
        for key, body in select(self.chunks, LIMITS | NEXT):
            parts.append("## " + key + "\n" + body)
        return "\n\n".join(parts)

    def notice(self):
        missing = []
        for titles, label in ((HISTORY, "history"), (DECISIONS, "decisions"), (INSTRUCTIONS, "assistant notes")):
            if not select(self.chunks, titles):
                missing.append(label)
        return "Portable Markdown · partial checks only" + (
            " · not located: " + ", ".join(missing) if missing else "")


def searchable(chunks, skip=()):
    """Search complete decisions or paragraphs, never treat maintenance instructions as facts."""
    for name, body in chunks.items():
        if not body or name in skip or name.casefold() in SKIP:
            continue
        if re.search(r"^### ", body, re.M):
            groups = re.split(r"(?=^### )", body, flags=re.M)
        elif name.casefold() in HISTORY:
            groups = re.split(r"(?=^- )", body, flags=re.M)
        else:
            groups = re.split(r"\n[ \t]*\n", body)
        for block in groups:
            if block.strip():
                yield "## " + name + "\n" + block.strip()


def brief(chunks, limit=1800):
    """Deliverables only. Don't cut a claim midway through a qualification."""
    output = []
    for title, body in select(chunks, RESULTS):
        for line in ("## " + title + "\n" + body).splitlines():
            if len(line) + 1 > limit:
                output.append("… Partial results · use --find or read the relevant section before relying on it.")
                return "\n".join(output)
            output.append(line)
            limit -= len(line) + 1
    return "\n".join(output)


# Recognize explicit total, reviewed and remaining counts in the same short clause.
# No matching across dates, item boundaries, different units or speculative quantities.
_NUMBER = r"([0-9]{1,12})"
_UNIT = r"(张|份|条|项|篇|个|件|页|本|人|处|组|笔|次)"
_TAIL = r"\s*[,，、]?\s*(?:剩余|还剩|尚余|余下|余|待核)\s*" + _NUMBER + r"\s*\2"
_ZH = re.compile(
    r"(?<![0-9.约近多负-])" + _NUMBER + r"\s*" + _UNIT
    + r"(?:登记表|记录|文献|资料|材料|表格|报告|文件|数据)?\s*(?:中|里)?\s*[,，、]?\s*"
    + r"(?:(?:其中)?(?:仅|只|共)?(?:已完成|已|抽)?核(?:对|查|实|验)?了?|已审|已查|已完成|已处理|已复核|仅)\s*"
    + _NUMBER + r"\s*\2(?:有核验记录|已核|已核完|已核验)?" + _TAIL)
_LABELED = re.compile(r"(?:总数|合计|总计|共|总)\s*[:：]?\s*" + _NUMBER
                      + r"\s*[,，、]?\s*(?:已核|已完成|已查)\s*[:：]?\s*" + _NUMBER
                      + r"\s*[,，、]?\s*(?:剩余|余下|余|待核)\s*[:：]?\s*" + _NUMBER + r"(?![0-9.]|张|份|条|项|篇|个|件|页|本|人|处|组|笔|次)")
_EN = re.compile(r"\btotal[ :=]+" + _NUMBER + r"\s*[,/]\s*(?:checked|reviewed|done)[ :=]+"
                 + _NUMBER + r"\s*[,/]\s*remaining[ :=]+" + _NUMBER + r"\b", re.I)


def check_counts(name, current):
    checked = 0
    for line in current.splitlines():
        for pattern in (_ZH, _LABELED, _EN):
            for match in pattern.finditer(line):
                total, done, left = (int(x) for x in match.groups() if x.isdigit())
                if total != done + left:
                    raise ValueError(f"{name} · inconsistent progress · total {total}, checked {done}, remaining {left}")
                checked += 1
    return checked


def parse_index(text):
    match = re.fullmatch(r"<!-- project-memory v1 (en|zh) (light|project|areas|team) -->",
                         text.split("\n", 1)[0])
    if not match:
        raise ValueError("Unrecognized MEMORY.md · follow the existing project guide")
    lang, profile = match.groups()
    t = LABELS[lang]
    rows = sections(INDEX, text).get(t["pages"], "")
    pages = {}
    for row in rows.splitlines():
        match = re.fullmatch(rf"- `({KEY})` \[[^\]\[]+\]\((memory/[^()]+\.md)\)", row)
        if not match:
            raise ValueError("Invalid page index row · use - `key` [Title](memory/key.md)")
        key, name = match.groups()
        if any(p.casefold() in ("", ".", "..", ".git") or ":" in p or "\\" in p for p in name.split("/")):
            raise ValueError("Page index must stay inside memory/")
        if key in ("all", "root") or key in pages or name.casefold() in (
                page.casefold() for page in pages.values()):
            raise ValueError("Reserved or duplicate key or path in page index")
        pages[key] = name
    if ((profile == "light" and pages) or (profile != "light" and "decisions" not in pages)
            or (profile in ("team", "areas") and len(pages) < 2)):
        raise ValueError("Page index incomplete for this profile")
    return lang, pages


def valid_date(name, value):
    if not re.fullmatch(DATE, value):
        raise ValueError(f"{name} · expected YYYY-MM-DD")
    try:
        day = dt.date.fromisoformat(value)
    except ValueError:
        raise ValueError(f"{name} · invalid date") from None
    if day > dt.date.today():
        raise ValueError(f"{name} · future checkpoint date")
    return day


def fields(name, text, labels):
    values = []
    for line in text.splitlines():
        k, delim, v = line.partition(" · ")
        if not delim or not v.strip() or v.strip() in ("…", "..."):
            raise ValueError(f"{name} · missing value or delimiter ' · '")
        values.append((k, v.strip()))
    if [k for k, v in values] != ["- " + k for k in labels]:
        raise ValueError(f"{name} · expected fields in order · {', '.join(labels)}")
    return [v for k, v in values]


def handoff(name, text, t, stale_days):
    chunks = sections(name, text)
    for key in ("current", "history"):
        if t[key] not in chunks:
            raise ValueError(f"{name} · expected a ## {t[key]} heading")
    current = chunks.get(t["current"], "")
    updated = valid_date(name, fields(name, current, t["fields"])[0])
    if stale_days is not None and (dt.date.today() - updated).days > stale_days:
        raise ValueError(f"{name} · older than {stale_days} days, review before resuming")
    entries = re.split(r"(?=^- )", chunks.get(t["history"], ""), flags=re.M)
    history = []
    previous = updated
    for entry in entries:
        if not entry.strip():
            continue
        match = re.match(rf"^- ({DATE}) · \S", entry)
        if not match:
            raise ValueError(f"{name} · expected dated history, newest first")
        day = valid_date(name, match.group(1))
        if day > updated:
            raise ValueError(f"{name} · update the summary date to cover history through {day}")
        if day > previous:
            raise ValueError(f"{name} · order history newest first ({day} must come before {previous})")
        previous = day
        history.append(entry.strip())
    if not history:
        raise ValueError(f"{name} · missing history")
    return [current, *history]


def decisions(name, text, lang):
    records = {}
    for heading, body in sections(name, text).items():
        match = re.fullmatch(rf"({DECISION_ID}) · \S.*", heading)
        if not match or match.group(1) in records:
            raise ValueError(f"{name} · expected unique decision IDs like D001 · Title")
        code = match.group(1)
        values = fields(f"{name} {code}", body, LABELS[lang]["decision"])
        valid_date(name, values[0])
        if values[1] not in STATES[lang]:
            raise ValueError(f"{name} {code} · state must be exactly one of {', '.join(STATES[lang])}"
                             f" · put related IDs in {LABELS[lang]['decision'][2]}")
        records[code] = f"## {heading}\n{body}"
    return records


def links(root, name, text):
    for raw in re.findall(r"\]\(([^)]+)\)", text):
        if raw.startswith(("https://", "http://", "mailto:", "#")):
            continue
        target = unquote(raw.split("#", 1)[0])
        if (not target or target.startswith("/") or "\\" in target or ":" in target):
            raise ValueError(f"{name} · invalid relative link")
        parts = list(PurePosixPath(name).parent.parts)
        for part in target.split("/"):
            if part == "..":
                if not parts:
                    raise ValueError(f"{name} · link outside project")
                parts.pop()
            elif part not in ("", "."):
                parts.append(part)
        if parts and not local(root, "/".join(parts)).exists():
            raise ValueError(f"{name} · missing local link · {target}")


EVENT_DATE = re.compile(
    r"^\s*(?:(?:[-*+]|\d+\.)\s+)?(?:\*\*)?(\d{4})(?:-|年)(\d{1,2})(?:-|月)(\d{1,2})(?:日)?(?!\d)"
)
WAITING = re.compile(
    r"等待|意见待|未收到|未回复|尚未|待核|待补|待定|未确认|未完成|未审|待收|未回|未送|未反馈|"
    r"\b(?:awaiting|waiting|pending|unknown|unconfirmed|not yet|no reply|no feedback|not received)\b",
    re.I,
)
ITEM_ID = re.compile(r"(?<![A-Za-z0-9])(?:[A-Za-z][A-Za-z0-9]{0,15}[-_]\d+|[vV]\d+(?:\.\d+)*)(?![A-Za-z0-9])")


def source_events(root, sources, excluded):
    """Only explicitly named plain text sources. Do not print or persist their contents."""
    events = []
    for path in dict.fromkeys(sources):
        if (PurePosixPath(path).suffix.lower() not in (".md", ".txt")
                or path.casefold() in excluded):
            raise ValueError("Choose a separate project-relative .md or .txt source")
        check_text("source", path)
        lines = read(root, path).splitlines()
        found = False
        for number, line in enumerate(lines, 1):
            match = EVENT_DATE.match(line)
            if not match:
                continue
            try:
                day = dt.date(*map(int, match.groups())).isoformat()
            except ValueError:
                raise ValueError(f"{path} L{number} · invalid event date") from None
            events.append((day, path, number, set(ITEM_ID.findall(line))))
            found = True
        if not found:
            events.append(("", path, 0, set()))
    return sorted(events)


def timeline(records, events, zh):
    """Order by the original event date. Keep the full reason and state in view."""
    rows = []
    for code, block in records.items():
        lines = block.splitlines()
        day, state, _, reason, _ = (line.partition(" · ")[2].strip() for line in lines[1:6])
        rows.append((day, int(code[1:]), state, code, block, reason))
    print("决定沿革 · 逐项核对当时的范围与原理由" if zh else
          "Decision history · check scope and original rationale at each step")
    for day, _, state, code, block, reason in sorted(rows):
        print("\n" + block)
        if re.fullmatch(r"(?i)(?:未记录|未说明|待核实|不详|未知|无|unknown|not (?:stated|recorded|given)|n/a)[。.]?", reason):
            print("! 回查原文 · 若有用途或预期目标，请保留在当时的理由中。无依据时保留未知。" if zh else
                  "! Check the source for an original goal. Leave it unknown when unsupported.")
        if state in ("已取代", "已撤回", "superseded", "withdrawn"):
            others = set(re.findall(DECISION_ID, block)) - {code}
            if not any(code in re.findall(DECISION_ID, records.get(other, "")) for other in others):
                print("! 待核对 · 未找到双向关联的变更记录" if zh else
                      "! Review · no reciprocal decision link found")
    if not rows:
        print("无独立决策记录，请查交接历史。" if zh else "No separate decisions. Check dated history.")
    dates = {row[0] for row in rows}
    for day, path, number, _ in events:
        if not day:
            print(f"! {path} · " + ("未识别日期，需直接查看" if zh else "Check undated source directly."))
        elif day not in dates:
            print(f"! {path} L{number} · {day} · " + (
                "无同日决策条目，核对是否遗漏事件" if zh else "No decision dated this day. Check for missing events."))


def review(chosen, decision_file, t, events, zh, chat=None):
    """Pair claims with source locations. A matching date or ID cannot prove a claim."""
    print("逐条核对 · 旧说法 → 原件中的新证据 → 仍有效和已过期的部分" if zh else
          "Compare each claim with its source. Distinguish stale and still-valid parts.")
    known_ids = set()
    for name, text in chosen.items():
        if name == decision_file:
            continue
        print(f"\n{name}")
        heading = ""
        for n, line in enumerate(text.splitlines(), 1):
            if line.startswith("## "):
                heading = line[3:].strip()
                continue
            if not line.strip():
                continue
            current_heading = chat.heading if chat else t["current"]
            if chat and heading != current_heading and heading.casefold() not in LIMITS | NEXT:
                continue
            if not chat and heading in ("", t["history"], t["git_title"], t["pages"], t["footer"]):
                continue
            pending = WAITING.search(line)
            if not chat and not pending and heading != current_heading:
                continue
            print(f"{'!' if pending else ' '} L{n} · {line}")
            ids = set(ITEM_ID.findall(line))
            known_ids.update(ids)
            if ids:
                for day, path, number, refs in events:
                    if ids & refs:
                        print(f"    ↳ {path} L{number} · {day}")
    if not events:
        print("\n未提供原件。用 --source 指定获准的材料，或直接核对原文。" if zh else
              "\nNo sources supplied. Use --source for approved evidence or compare manually.")
        return
    print("\n原件定位 · 逐条查看，包括同日补记" if zh else
          "\nSource locations · include same-day additions")
    # A date mentioned in a filename or a later summary update is not evidence coverage.
    history_days = set()
    for name, text in chosen.items():
        if name != decision_file:
            if chat:
                for _, history in select(chat.chunks, HISTORY):
                    history_days.update(match[2] for line in history.splitlines()
                                        if (match := DATED_ROW.match(line)))
            else:
                history = sections(name, text).get(t["history"], "")
                history_days.update(re.findall(rf"^- ({DATE}) · ", history, re.M))
    by_item = {}
    for day, path, number, refs in events:
        if not day:
            print(f"! {path} · " + ("未识别日期，请直接核对" if zh else "No dated lines. Inspect directly."))
            continue
        flag = ""
        if day not in history_days:
            flag = " · " + ("无同日交接历史，优先核对" if zh else "No same-day handoff history. Review first.")
        print(f"{path} L{number} · {day}{flag}")
        for item in refs & known_ids:
            by_item.setdefault(item, []).append(f"{day} ({path} L{number})")
    if by_item:
        print("\n逐版本核对 · 同一编号只表示待核线索" if zh else
              "\nBy item · matching IDs are only leads")
        for item, entries in sorted(by_item.items()):
            print(f"{item} · " + " → ".join(entries))
        print("按时间和实际改动核对。不能用后来的反馈解释此前的修改。需有收到并采纳的依据。" if zh else
              "Check timing, requested changes and adoption. Later feedback alone cannot explain an earlier edit.")
    print("! 标记是复核提示。对照原件后写明过期条目、来源和当前结论。" if zh else
          "! marks a review cue. Verify original evidence before declaring a claim stale or consistent.")


def excerpts(root, specs):
    """Only explicitly selected local text. Validate the whole request before printing."""
    requested = {}
    for spec in specs:
        if len(spec.splitlines()) != 1 or spec != spec.strip():
            raise ValueError("Expected one source per option")
        check_text("source", spec)
        match = re.fullmatch(r"([^#]+\.(?:md|txt))(?:#L([1-9][0-9]{0,7})(?:-L?([1-9][0-9]{0,7}))?)?", spec, re.I)
        if not match:
            raise ValueError("Expected relative file.md or file.txt#L2-L5")
        name, start, stop = match.groups()
        requested.setdefault(name, []).append((int(start or 1), int(stop or start or 0)))
    output = []
    chars = 0
    for name, ranges in requested.items():
        lines = read(root, name).splitlines()
        numbers = set()
        for start, end in ranges:
            end = end or len(lines)
            if not 1 <= start <= end <= len(lines):
                raise ValueError(f"{name} · invalid line range · {len(lines)} line(s)")
            if end - start >= 300:
                raise ValueError("Choose up to 300 lines with #L1-L5")
            numbers.update(range(start, end+1))
        section = name + "\n" + "\n".join(f"L{n} · {lines[n-1]}" for n in sorted(numbers))
        chars += len(section)
        if chars > 24000:
            raise ValueError("Choose shorter excerpts with #L1-L5 (24,000 characters per request)")
        output.append(section)
    print("\n\n".join(output))
    return 0


def layout(text):
    if V1.match(text):
        lang, pages = parse_index(text)
        return lang, pages, None
    chat = Chat.parse(text)
    return chat.lang, {}, chat


def validate_refs(blocks, records):
    for name, entries in blocks.items():
        refs = set(re.findall(rf"(?<![A-Za-z0-9]){DECISION_ID}(?![A-Za-z0-9])", "\n".join(entries)))
        if refs - records.keys():
            raise ValueError(f"{name} · unknown decision ID · {sorted(refs - records.keys())[0]}")


def scope_path(pages, area):
    if not area:
        return INDEX
    if area not in pages or area == "decisions":
        keys = ", ".join(k for k in pages if k != "decisions")
        raise ValueError("Unknown area · available keys · " + (keys or "none"))
    return pages[area]


# Preview and guarded replacement of a single summary
KEYS = ("updated", "status", "confirmed", "open", "next", "evidence")
LINE = re.compile(r"^(\s*(?:[-*+]\s+)?(?:\*\*)?([^*·:：]+?)(?:\*\*)?\s*[·:：]\s*)(.*?)([ \t]*)$")


def unique_pairs(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("Duplicate field in update")
    return obj


def read_payload(stream):
    raw = stream.read(32769)
    if len(raw.encode("utf-8")) > 32768:
        raise ValueError("Update exceeds 32 KiB")
    try:
        data = json.loads(raw, object_pairs_hook=unique_pairs)
    except RecursionError:
        raise ValueError("Expected one update object") from None
    if not isinstance(data, dict):
        raise ValueError("Expected one update object")
    return data


def single_line(value, key):
    if (not isinstance(value, str) or not value.strip() or len(value.splitlines()) != 1
            or value != value.strip() or value in ("...", "…") or "\x00" in value):
        raise ValueError(f"Expected one nonempty line for {key}")
    check_text("update", value)
    return value


def read_update(stream, *, init=False, withdraw=False):
    return update_fields(read_payload(stream), init=init, withdraw=withdraw)


def update_fields(data, *, init=False, withdraw=False):
    allowed = set(KEYS[1:]) | {"history"}
    required = {"evidence", "history"}
    if init:
        allowed.add("title")
        required = allowed
    if withdraw:
        extra = {"date", "decision", "reason"}
        allowed |= extra
        required |= extra | {"confirmed", "next"}
    if not required <= data.keys() or data.keys() - allowed or not data.keys() & set(KEYS[1:5]):
        if init:
            raise ValueError("Supply title, status, confirmed, open, next, evidence and history")
        if withdraw:
            raise ValueError("Supply date, decision, reason, confirmed, next, evidence and history")
        raise ValueError("Supply history, evidence and changed fields from status, confirmed, open, next")
    for key, value in data.items():
        single_line(value, key)
    if any(marker in data["evidence"] for marker in COMPACT_HINT.values()):
        raise ValueError("Abbreviated evidence · retrieve the original with --resume --full before editing")
    return data


DATED_ROW = re.compile(r"^((?:[-*+] )?(?:\*\*)?)(\d{4}-\d{2}-\d{2})((?:\*\*)?\s*[·：:]\s*)\S")


def edit_summary(text, labels, data, day, *, history_only=False, additional_history=()):
    """Only update unambiguous fields in a flat summary. Preserve all unrelated characters."""
    spans = list(page_sections(text))

    def span(titles):
        found = [(start, end) for title, start, end, _ in spans if title.casefold() in titles]
        if len(found) != 1:
            raise ValueError("Need exactly one summary and one history · edit this layout manually")
        return found[0]

    cur, end = span(CURRENT)
    hist, stop = span(HISTORY)
    lines = text.split("\n")
    aliases = {key.casefold(): field for key, field in zip(labels, KEYS)}
    aliases.update({"更新日期": "updated", "整理日期": "updated"})
    positions = {}
    seen = set()
    for i in range(cur + 1, end):
        if not lines[i].strip():
            continue
        row = LINE.fullmatch(lines[i])
        if row is None or lines[i][0].isspace() or not row[3].strip():
            raise ValueError("Ambiguous summary · keep this layout and edit manually")
        label = row[2].strip().casefold()
        key = aliases.get(label)
        if not label or label in seen or key in positions:
            raise ValueError("Duplicate or ambiguous field · review before editing")
        seen.add(label)
        if key is not None:
            positions[key] = i, row
    required = {"updated", "status", "evidence"} | (data.keys() - {"history"})
    if not required <= positions.keys():
        raise ValueError("Missing a target field, status, date or evidence · edit manually")
    old = positions["updated"][1][3]
    if (not re.fullmatch(r"\d{4}-\d{2}-\d{2}(?:\s*整理(?:[；，。].*)?)?", old)
            or dt.date.fromisoformat(old[:10]) > day):
        raise ValueError("Check the date before updating this handoff")

    # Mirror the first record's bullet, bold formatting and separator without reformatting old rows.
    start = next((i for i in range(hist + 1, stop) if lines[i].strip()), None)
    first = DATED_ROW.match(lines[start]) if start is not None else None
    if not first:
        raise ValueError("Expected dated history · edit manually")
    previous = day
    for line in lines[start:stop]:
        event = DATED_ROW.match(line)
        if event:
            event_date = dt.date.fromisoformat(event[2])
            if event_date > previous:
                raise ValueError("Expected newest-first history · edit manually")
            previous = event_date
    if not history_only and not any(key in data and data[key] != positions[key][1][3] for key in KEYS[1:5]):
        raise ValueError("No change to active fields · nothing written")
    for key, (i, row) in positions.items():
        if key in data or key == "updated":
            value = day.isoformat() + old[10:] if key == "updated" else data[key]
            lines[i] = row[1] + value + row[4]
    prefix = first[1] + day.isoformat() + first[3]
    lines[start:start] = [prefix + event for event in (data["history"], *additional_history)]
    return "\n".join(lines)


# Optional Markdown sections. Proposals are immutable. Replies belong to a
# particular point in a particular presentation, never to a mutable line number.
DISCUSSIONS = {"zh": "方案与反馈 · Project Memory", "en": "Proposals and feedback · Project Memory"}
INBOXES = {"zh": "收件记录位置 · Project Memory", "en": "Inbox checkpoints · Project Memory"}
CHECKPOINTS = {"zh": "可复用成果 · Project Memory", "en": "Reusable results · Project Memory"}
RESULT_FIELDS = {"zh": ["版本", "摘录", "可用于", "限制", "出处", "回查条件"],
                 "en": ["Version", "Summary", "Use", "Limits", "Source", "Recheck"]}
DELIVERY = {"zh": {"shown": "已展示", "draft": "拟交付"},
            "en": {"shown": "shown", "draft": "draft"}}
POINT_COUNT = {"zh": "原稿总项数", "en": "Original point count"}
INTERPRETATION = {"zh": "改写观点（不能作事实依据）", "en": "Interpretation (not evidence)"}
PROPOSER = {"zh": "提出者 ", "en": "Proposed by "}
EVENT_LABEL = {"zh": {"shown": "展示日期", "draft": "拟稿日期"},
               "en": {"shown": "Date shown", "draft": "Draft date"}}
NO_REVIEW = {"zh": "- 评审意见 · 未登记", "en": "- Review feedback · None recorded"}
REPLIES = {"zh": {"open": "待定", "accepted": "认可", "rejected": "否决",
                  "change": "要求调整", "withdrawn": "撤回"},
           "en": {"open": "open", "accepted": "accepted", "rejected": "rejected",
                  "change": "change requested", "withdrawn": "withdrawn"}}


def put_section(text, title, body):
    """Change one managed section, or insert it just before dated history."""
    spans = list(page_sections(text))
    targets = [(i, j) for key, i, j, _ in spans if key == title]
    history = [i for key, i, _, _ in spans if key.casefold() in HISTORY]
    if len(targets) > 1 or len(history) != 1:
        raise ValueError("Ambiguous checkpoint or history heading")
    start, stop = targets[0] if targets else (history[0], history[0])
    lines = text.split("\n")
    lines[start:stop] = ["## " + title, "", body, ""]
    return "\n".join(lines)


def exact_keys(obj, keys):
    if not isinstance(obj, dict) or set(obj) != set(keys.split()):
        raise ValueError("Expected exactly these fields · " + keys)


def checkpoints(chunks, lang):
    """Keep reusable claims together with the limits on reusing them."""
    title = CHECKPOINTS[lang]
    entries = {}
    if title in chunks:
        for raw in re.split(r"\n(?=### )", chunks[title]):
            heading, _, body = raw.strip().partition("\n")
            match = re.fullmatch(rf"### `({KEY})`", heading)
            if not match or match[1] in entries:
                raise ValueError(f"{title} · invalid or duplicate result")
            fields(match[1], body, RESULT_FIELDS[lang])
            entries[match[1]] = raw.strip()
    return entries


def save_result(text, lang, key, data):
    result = data.pop("result", None)
    update_fields(data)
    title = CHECKPOINTS[lang]
    entries = checkpoints(sections(INDEX, text), lang)
    old = entries.pop(key, None)
    names = "version summary use limits source recheck"
    dated = isinstance(result, dict) and bool(result.keys() & {"date", "event"})
    exact_keys(result, names + (" replaces" if old else "") + (" date event" if dated else ""))
    if old:
        version = fields(key, old.partition("\n")[2], RESULT_FIELDS[lang])[0]
        if version != result["replaces"] or version == result["version"]:
            raise ValueError("Verify the previous version and give the replacement a new version")
        # Retain the exact prior values for --find, outside the active brief.
        label = "已取代" if lang == "zh" else "Superseded"
        data["history"] += f" ({label} · `{key}`) " + " | ".join(old.splitlines()[1:])
    if dated:
        # Keep the meaning of a date in the same source field, even for older readers.
        day = valid_date(key, single_line(result["date"], "date"))
        event = single_line(result["event"], "event")
        source = single_line(result["source"], "source")
        result["source"] = f"{source} · {event} {day}"
    values = [single_line(result[field], field) for field in names.split()]
    rows = [f"- {label} · {value}" for label, value in zip(RESULT_FIELDS[lang], values)]
    entry = f"### `{key}`\n" + "\n".join(rows)
    return put_section(text, title, "\n\n".join([entry, *entries.values()]))


def result_brief(chunks, lang, key):
    entries = checkpoints(chunks, lang)
    if key:
        if key not in entries:
            raise ValueError("Unknown result · available keys · " + (", ".join(entries) or "none"))
        return entries[key]
    if not entries:
        return brief(chunks)
    parts = ["## " + CHECKPOINTS[lang]]
    remaining = 1800
    for record in entries.values():
        if len(record) + 2 > remaining:
            parts.append("Partial results · use --brief --result ID · " + ", ".join(entries))
            break
        parts.append(record)
        remaining -= len(record) + 2
    other = brief(chunks, remaining)
    if other:
        parts.append(other)
    return "\n\n".join(parts)


@dataclass
class ResultRef:
    """A proposal may interpret one saved result without replacing it."""
    key: str
    version: str
    digest: str

    @classmethod
    def capture(cls, results, lang, key):
        if key not in results:
            raise ValueError("Choose an existing result on the same page")
        record = results[key]
        version = fields(key, record.partition("\n")[2], RESULT_FIELDS[lang])[0]
        return cls(key, version, hashlib.sha256(record.encode()).hexdigest())

    def current(self, results, lang):
        return self.key in results and self == self.capture(results, lang, self.key)

    def label(self, lang):
        return f"{INTERPRETATION[lang]} · `{self.key}` · {self.version}"


@dataclass
class Presentation:
    heading: str
    delivery: str
    points: dict
    total: Optional[int] = None
    basis: Optional[ResultRef] = None

    def metadata(self, lang, stored):
        lines = []
        if self.total is not None:
            lines.append(f"- {POINT_COUNT[lang]} · {self.total}")
        if self.basis:
            suffix = f" · <!-- {self.basis.digest} -->" if stored else ""
            lines.append("- " + self.basis.label(lang) + suffix)
            if self.shown(lang) and not self.has_feedback():
                lines.append(NO_REVIEW[lang])
        return lines

    def render(self, lang, number=None, *, stored=False):
        selected = self.points.values() if number is None else [self.points[number]]
        return "\n".join([self.heading, self.delivery, *self.metadata(lang, stored),
                          *(line for point in selected for line in point)])

    def complete(self):
        # The parser already checks that original numbers are positive and increasing.
        return self.total == len(self.points) == next(reversed(self.points))

    def coverage(self, lang):
        if self.complete():
            return ("登记的编号项齐全。逐字修订仍需对应原文。" if lang == "zh" else
                    "All numbered points registered. Exact edits still require the original wording.")
        if self.total or len(self.points) != next(reversed(self.points)):
            return ("仅有部分编号项。整稿修订先补查缺项。" if lang == "zh" else
                    "Partial set of points. Retrieve missing items before revising the full proposal.")
        return ("未登记总项数。按所见原句处理，不能仅凭连续编号认定整稿齐全。" if lang == "zh" else
                "Original count unknown. Consecutive quotes alone do not establish completeness.")

    @property
    def day(self):
        return self.delivery.partition(" · ")[0].rsplit(" ", 1)[1]

    def shown(self, lang):
        return self.delivery.split(" · ", 2)[1] == DELIVERY[lang]["shown"]

    def has_feedback(self):
        return any(len(point) > 2 for point in self.points.values())


def presentations(chunks, lang):
    """Parse only our named section. Verify order before attaching a reply."""
    title = DISCUSSIONS[lang]
    if title not in chunks:
        return {}
    views = {}
    for raw in re.split(r"\n(?=### )", chunks[title]):
        rows = raw.strip().splitlines()
        match = re.fullmatch(rf"### `({KEY})` · (\S.*)", rows[0]) if rows else None
        if not match or match[1] in views or len(rows) < 4:
            raise ValueError(f"{title} · invalid or duplicate presentation")
        key = match[1]
        delivery = re.fullmatch(rf"- (?:([^·]+) )?({DATE}) · ([^·]+) · \S.* · \S.*", rows[1])
        if not delivery or delivery[3] not in DELIVERY[lang].values():
            raise ValueError(f"{key} · invalid delivery")
        date_label, stamp, state = delivery.groups()
        day = valid_date(key, stamp)
        points = {}
        point = None
        previous = day
        reason = "理由" if lang == "zh" else "Reason"
        pos = 2
        total = None
        basis = None
        count = re.fullmatch(rf"- {POINT_COUNT[lang]} · ([1-9][0-9]{{0,5}})", rows[pos])
        if count:
            total = int(count[1])
            pos += 1
        ref = re.fullmatch(rf"- {re.escape(INTERPRETATION[lang])} · `({KEY})` · (\S.*) · <!-- ([a-f0-9]{{64}}) -->",
                           rows[pos])
        if ref:
            basis = ResultRef(*ref.groups())
            pos += 1
        expected = "shown" if state == DELIVERY[lang]["shown"] else "draft"
        if date_label and (not basis or date_label != EVENT_LABEL[lang][expected]):
            raise ValueError(f"{key} · date label does not match delivery")
        no_review = basis is not None and pos < len(rows) and rows[pos] == NO_REVIEW[lang]
        if no_review:
            pos += 1
        for line in rows[pos:]:
            match = re.fullmatch(r"- ([1-9][0-9]{0,5})\. \S.*", line)
            if match:
                number = int(match[1])
                if points and number <= next(reversed(points)):
                    raise ValueError(f"{key} · duplicate or reordered proposal")
                point = points[number] = [line]
                previous = day
            elif point and len(point) == 1 and re.fullmatch(rf"   - {reason} · \S.*", line):
                point.append(line)
            else:
                event = re.fullmatch(rf"   - ({DATE}) · ([^·]+) · \S.* · \S.* · \S.*", line)
                if (not point or len(point) < 2 or not event
                        or event[2] not in REPLIES[lang].values()
                        or state != DELIVERY[lang]["shown"] or valid_date(key, event[1]) < previous):
                    raise ValueError(f"{key} · invalid point, order or feedback")
                previous = dt.date.fromisoformat(event[1])
                point.append(line)
        if not points or any(len(point) < 2 for point in points.values()):
            raise ValueError(f"{key} · missing proposal or rationale")
        if total is not None and next(reversed(points)) > total:
            raise ValueError(f"{key} · point exceeds original count")
        views[key] = Presentation(rows[0], rows[1], points, total, basis)
        if no_review and (expected != "shown" or views[key].has_feedback()):
            raise ValueError(f"{key} · check the review status against the recorded replies")
    return views


def record_discussion(text, lang, key, data, *, feedback=False, combined=False):
    chunks = sections(INDEX, text)
    views = presentations(chunks, lang)
    zh = lang == "zh"
    total = basis = None
    if not feedback and isinstance(data, dict):
        if "total" in data:
            total = data.pop("total")
            if type(total) is not int or not 1 <= total <= 999999:
                raise ValueError("Use the verified total number of original points")
        if "basis" in data:
            if combined:
                raise ValueError("Save an interpretation separately with --record, leaving the handoff facts unchanged")
            ref = data.pop("basis")
            exact_keys(ref, "result version")
            name = single_line(ref["result"], "result")
            basis = ResultRef.capture(checkpoints(chunks, lang), lang, name)
            if basis.version != single_line(ref["version"], "version"):
                raise ValueError("Result version changed · review the current result and limits")
    exact_keys(data, "date by source " + ("items" if feedback else "version delivery points"))
    batch = data.pop("items" if feedback else "points")
    if not isinstance(batch, list) or not batch or len(batch) > 100:
        raise ValueError("Supply a list of 1 to 100 points or replies")
    for field, value in data.items():
        single_line(value, field)
    day = valid_date(key, data["date"])
    actor, source = data["by"], data["source"]
    if " · " in actor:
        raise ValueError("Use one name or role without the record separator")
    if not feedback:
        if data["delivery"] not in DELIVERY[lang]:
            raise ValueError("Use a new presentation ID and delivery shown or draft")
        label = DELIVERY[lang][data["delivery"]]
        stamp = str(day)
        if basis:
            # Label the author even for clients that read only the Markdown.
            actor = PROPOSER[lang] + actor
            stamp = f"{EVENT_LABEL[lang][data['delivery']]} {day}"
        points = {}
        numbered = isinstance(batch[0], dict) and "point" in batch[0]
        for index, item in enumerate(batch, 1):
            exact_keys(item, "point quote reason" if numbered else "quote reason")
            number = item.get("point", index)
            if (type(number) is not int or not 1 <= number <= 999999
                    or (points and number <= next(reversed(points)))):
                raise ValueError("Keep the original, strictly increasing point numbers")
            quote = single_line(item["quote"], "quote")
            reason = single_line(item["reason"], "reason")
            points[number] = [f"- {number}. {quote}", ("   - 理由 · " if zh else "   - Reason · ") + reason]
        view = Presentation(f"### `{key}` · {data['version']}",
                            f"- {stamp} · {label} · {actor} · {source}", points, total, basis)
        if key in views:
            prior = views[key]
            if (prior.shown(lang) or not view.shown(lang) or prior.day > view.day
                    or prior.heading != view.heading or prior.points != view.points
                    or prior.total != view.total or prior.basis != view.basis
                    or prior.delivery.split(" · ", 3)[2] != actor):
                raise ValueError("Only confirm an identical draft with new delivery evidence. Use a new ID for changes")
            del views[key]
        views = {key: view, **views}
        history = f"{stamp} · {label} · {data['version']} (`{key}`) · {actor} · {source}"
    else:
        if key not in views or not views[key].shown(lang):
            raise ValueError("Feedback requires an existing shown presentation")
        view = views[key]
        changed = []
        for item in batch:
            exact_keys(item, "point state text")
            number = item["point"]
            if type(number) is not int or number not in view.points or number in changed:
                raise ValueError("Expected distinct point numbers in the selected presentation")
            state = single_line(item["state"], "state")
            if state not in REPLIES[lang]:
                raise ValueError("Use a feedback state from " + ", ".join(REPLIES[lang]))
            message = single_line(item["text"], "text")
            point = view.points[number]
            row = f"   - {day} · {REPLIES[lang][state]} · {actor} · {message} · {source}"
            if row in point:
                raise ValueError("Feedback already recorded")
            # Keep an older arrival before newer evidence for the same point.
            position = next((i for i, line in enumerate(point[2:], 2)
                             if line.strip()[2:].partition(" · ")[0] > str(day)), len(point))
            point.insert(position, row)
            changed.append(number)
        label = "反馈" if zh else "Feedback"
        history = f"{day} · {label} · `{key}` ({', '.join(map(str, changed))}) · {actor} · {source}"
    body = "\n\n".join(view.render(lang, stored=True) for view in views.values())
    modified = put_section(text, DISCUSSIONS[lang], body)
    return modified, history


def latest_presentation(views, lang):
    shown = [k for k, v in views.items() if v.shown(lang)]
    return max(shown or views, key=lambda k: views[k].day)


def basis_notice(lang):
    return ("依据已变化或缺失。保留当时观点，重新核对后再采纳。" if lang == "zh" else
            "Evidence changed or missing. Recheck before adopting this interpretation.")


COMPACT_HINT = {"zh": "链接地址见 --resume --full", "en": "Link targets in --resume --full"}


def compact_handoff(current, lang):
    """Keep all six fields intact except long lists of link targets in Evidence."""
    prefix, _, evidence = current.rpartition("\n")
    if len(evidence) <= 200:
        return current
    short = re.sub(r"\[([^\[\]\n]+)\]\([^()\n]{24,}\)", r"[\1]", evidence)
    hint = COMPACT_HINT[lang]
    if len(short) + len(hint) + 3 >= len(evidence):
        return current
    return f"{prefix}\n{short} · {hint}"


def freshness(name, current, lang, info, days):
    """Return review cues only. A changed checkout does not invalidate a decision."""
    zh = lang == "zh"
    date, status, *_ = fields(name, current, LABELS[lang]["fields"])
    age = (dt.date.today() - dt.date.fromisoformat(date)).days
    if age > days:
        yield (f"{name} · 交接距今 {age} 天，问现状请查对应来源。" if zh else
               f"{name} · Handoff is {age} days old. Verify current claims at the source.")
    # Compare only a deliberately labelled checkout, never a hash in a citation.
    saved = re.search(r"(?:^|[\s·])HEAD=([0-9a-f]{7,64})(?![a-zA-Z0-9_-])", status)
    if saved:
        actual = info.rsplit(" · ", 1)[-1] if info else ""
        if not re.fullmatch(r"[0-9a-f]{12,64}", actual):
            yield (f"{name} · 无法比对本地 HEAD。" if zh else f"{name} · Local HEAD unavailable.")
        elif not (actual.startswith(saved[1]) or saved[1].startswith(actual)):
            yield (f"{name} · 交接 HEAD={saved[1]}，本地 HEAD={actual}。按需核对当前版本与许可。" if zh else
                   f"{name} · Recorded HEAD={saved[1]}, local HEAD={actual}. Recheck relevant versions and permissions.")


def resume_notes(chunks, lang, limit=1600, *, cursors, selected=None):
    """Summarize stored activity only. Never resolve a decision or open a linked file."""
    zh = lang == "zh"
    warning = ("仅显示部分记录，按需查看对应方案、成果或收件位置。" if zh else
               "Partial summary. Check the relevant presentation, result or inbox checkpoint.")
    remaining = limit - len(warning)
    output = []
    partial = False

    def include(note):
        nonlocal remaining, partial
        if len(note) + 1 > remaining:
            partial = True
            return False
        output.append(note)
        remaining -= len(note) + 1
        return True

    views = presentations(chunks, lang)
    results = checkpoints(chunks, lang)
    include(f"本页专栏已登记 · 方案 {len(views)} · 成果 {len(results)} · 收件位置 {len(cursors)}" if zh else
            f"Registered here · proposals {len(views)} · results {len(results)} · inbox checkpoints {len(cursors)}")
    # Keep a long proposal from hiding the location of an unchecked reply.
    for path, (n, _) in cursors.items():
        if path != selected:
            label = "上次核到，问现状先查新" if zh else "Last checked, verify before reporting current replies"
            include(f"{label} · {path}#L{n} · --changes")
    if views:
        key = latest_presentation(views, lang)
        view = views[key]
        header = [view.heading, view.delivery]
        if view.total or len(view.points) != next(reversed(view.points)):
            header.append(view.coverage(lang))
        if view.basis:
            header.append(view.basis.label(lang))
            if not view.basis.current(results, lang):
                header.append(basis_notice(lang))
        if len(views) > 1:
            header.append("多版并存，按用户所指版本核对原编号。" if zh else
                          "Multiple versions. Confirm the original numbering in the requested version.")
        if not view.shown(lang):
            header.append("尚未确认展示。不能据此认定用户已经看过。" if zh else
                          "Draft only. Delivery unconfirmed.")
        else:
            header.append("逐项最新反馈。历史认可不代表当前许可，执行前核对决定及撤回记录。" if zh else
                          "Latest replies per point. Check decisions and withdrawals before acting.")
        if not include("\n".join(header)):
            include(f"--discussion {key}")
        elif view.shown(lang):
            for number, point in view.points.items():
                if len(point) == 2:
                    status = "未记录反馈" if zh else "No recorded reply"
                else:
                    status = point[-1].strip().removeprefix("- ")
                    if len(point) > 3:
                        status += (f"（另有历史，查 --discussion {key} --point {number}）" if zh else
                                   f" (earlier replies: --discussion {key} --point {number})")
                if not include(f"{point[0]}  [{status}]"):
                    include(f"--discussion {key} --point {number}")
    for name, record in results.items():
        values = fields(name, record.partition("\n")[2], RESULT_FIELDS[lang])
        source = "出处" if zh else "Source"
        if not include(f"--brief --result {name} · {values[0]} · {values[2]} · {values[3]} · {source} · {values[4]}"):
            include(f"--brief --result {name}")
    if partial:
        output.append(warning)
    return "\n".join(output)


def discussion_report(chunks, lang, key, number, all_points):
    views = presentations(chunks, lang)
    if not views:
        raise ValueError("No presentation recorded here · check the relevant deliverable or area")
    if key and key not in views:
        raise ValueError("Unknown presentation · choose " + ", ".join(views))
    zh = lang == "zh"
    if not key:
        if number is not None and sum(v.shown(lang) for v in views.values()) != 1:
            raise ValueError("Specify --discussion ID · " + ", ".join(views))
        key = latest_presentation(views, lang)
    view = views[key]
    if all_points and (not view.shown(lang) or not view.complete()):
        reason = view.coverage(lang) if view.shown(lang) else ("尚未确认展示。" if zh else "Delivery unconfirmed.")
        raise ValueError(f"{key} · {reason} · --discussion {key}")
    if number is not None and number not in view.points:
        raise ValueError("No such point in this presentation")
    note = ("按展示顺序。未记录反馈的项状态未知。反馈不授予执行权限。" if zh else
            "In presentation order. Missing replies leave the status unknown. Feedback grants no execution rights.")
    if not view.shown(lang):
        note = "拟交付稿，未确认展示。" if zh else "Draft only. Delivery unconfirmed."
    others = [v.heading[4:] + " (" + v.delivery.split(" · ", 2)[1] + ")" for k, v in views.items() if k != key]
    if others:
        note += (" 其他版本 · " if zh else " Other versions · ") + ", ".join(others)
    if number is None:
        note += "\n" + view.coverage(lang)
    output = [note, view.render(lang, number)]
    if view.basis:
        results = checkpoints(chunks, lang)
        if view.basis.current(results, lang):
            check_counts(view.basis.key, results[view.basis.key])
            output.extend(["## " + CHECKPOINTS[lang], results[view.basis.key]])
        else:
            output.append(basis_notice(lang))
    return "\n".join(output)


# Only explicitly requested text logs are read. The digest covers the exact
# normalized lines already reviewed, so a backfill cannot look like no change.
def inboxes(chunks, lang):
    title = INBOXES[lang]
    cursors = {}
    for row in chunks.get(title, "").splitlines():
        match = re.fullmatch(r"- `([^`#]+\.(?:md|txt))` · L(0|[1-9][0-9]{0,7}) · <!-- ([a-f0-9]{64}) -->", row, re.I)
        if not match or match[1] in cursors:
            raise ValueError(f"{title} · invalid or duplicate inbox checkpoint")
        cursors[match[1]] = (int(match[2]), match[3])
    return cursors


def prefix_hash(lines, count):
    return hashlib.sha256("\n".join(lines[:count]).encode()).hexdigest()


def inbox_source(root, path, pages):
    single_line(path, "source")
    if (not re.fullmatch(r"[^`#]+\.(?:md|txt)", path, re.I)
            or path.casefold() in {p.casefold() for p in (INDEX, *pages.values())}):
        raise ValueError("Choose a separate project-relative .md or .txt inbox")
    raw = read_bytes(root, path)
    text = raw.decode("utf-8-sig")
    check_text(path, text)
    return raw, text.splitlines()


def track_inbox(root, pages, text, lang, spec, dependencies):
    match = re.fullmatch(r"(.+)#L(0|[1-9][0-9]{0,7})", spec)
    if not match:
        raise ValueError("Expected the last reviewed line · notes/log.md#L5")
    path, count = match[1], int(match[2])
    raw, lines = inbox_source(root, path, pages)
    if count > len(lines):
        raise ValueError("Checkpoint exceeds the last line")
    cursors = inboxes(sections(INDEX, text), lang)
    cursors[path] = (count, prefix_hash(lines, count))
    dependencies[path] = raw
    rows = [f"- `{p}` · L{n} · <!-- {digest} -->" for p, (n, digest) in cursors.items()]
    return put_section(text, INBOXES[lang], "\n".join(rows))


def inbox_changes(root, pages, path, cursors, observed, *, allow_initial=False):
    initial = path not in cursors
    if initial and not allow_initial:
        raise ValueError("No checkpoint for this inbox in the selected area · use --resume --source PATH for first read")
    start, digest = cursors.get(path, (0, None))
    observed[path], lines = inbox_source(root, path, pages)
    if not initial and (start > len(lines) or prefix_hash(lines, start) != digest):
        raise ValueError("Earlier lines changed · recheck this source before advancing the checkpoint")
    if start == len(lines):
        if initial:
            return f"{path} · no checkpoint · empty file", "", False
        return f"{path} · no appended lines since L{start}", "", False
    end = min(len(lines), start + 300)
    out = [f"{path} · no checkpoint · first read" if initial else f"{path} · after L{start}"]
    size = 0
    for i in range(start, end):
        row = f"L{i+1} · {lines[i]}"
        size += len(row) + 1
        if size > 24000:
            break
        out.append(row)
    last = start + len(out) - 1
    span = f"L{start+1}" if last > start else "no lines shown"
    if last > start + 1:
        span += f"–L{last}"
    if last < len(lines):
        out.append(f"Partial · check remaining lines from L{last+1} through L{len(lines)}")
        span += " · Partial"
    return "\n".join(out), span, not initial


def read_receipt(lang, chosen, inbox, span):
    """Describe delivered evidence, not what a model understood or stored."""
    zh = lang == "zh"
    parts = [("只读" if zh else "Read only"), ", ".join(chosen)]
    if inbox is None:
        parts.append("未查外部原件" if zh else "No external sources opened")
    else:
        parts.append(inbox + (" " + span if span else ""))
    print(" · ".join(parts))


UPSTREAM = {"zh": "依赖的交接 · Project Memory", "en": "Upstream handoffs · Project Memory"}
UPSTREAM_NOTE = {
    "zh": "> 上方仅为本岗上次记录。答复或继续工作前，先读下列获准来源，核实最新原句、版本和许可。无法核实时暂停相关动作。"
          "引用记录不证明已送达，也不授予审批权。实收版本查接收方回执，审批人查原授权。",
    "en": "> The handoff above is a snapshot. Before answering or acting, read these permitted sources "
          "for the latest text, version and permissions. Pause affected work if unverified. "
          "Verify receipt with the recipient and approval authority with the original grant.",
}
SELECTOR = rf"{KEY}(?::{KEY})?"


def upstream_refs(chunks, lang, pages, name):
    """Only named roles in the current index are eligible. Never follow a link from a file."""
    title = UPSTREAM[lang]
    refs = {}
    if title not in chunks:
        return refs
    if name == INDEX:
        raise ValueError("Upstream handoffs belong on a selected area page")
    body = chunks[title]
    if body.startswith("> "):
        body = body.partition("\n")[2].strip()
    for line in body.splitlines():
        match = re.fullmatch(rf"- `({SELECTOR})` · `(.+)` · <!-- ([0-9a-f]{{64}}) -->", line)
        if not match or match[1] in refs:
            raise ValueError(f"{name} · invalid or duplicate upstream handoff")
        key, path, digest = match.groups()
        if scope_path(pages, key.split(":")[0]) != path:
            raise ValueError(f"{name} · upstream path differs from the index · review {key}")
        if path == name:
            raise ValueError("Cannot depend on the selected page")
        refs[key] = digest
    return refs


def upstream_snapshot(root, args, pages, name, text, lang, observed):
    """Pin the entire direct source page, including restrictions outside a named result."""
    prior = upstream_refs(sections(name, text), lang, pages, name)
    drops = set(args.drop_dependency)
    if not drops <= prior.keys():
        raise ValueError("Unknown dependency to remove")
    sources = (prior.keys() | set(args.depends_on)) - drops
    digests, raw_pages, summaries, changed = {}, {}, {}, []
    by_page = {}
    for spec in sorted(sources):
        key, _, result = spec.partition(":")
        path = scope_path(pages, key)
        if path == name:
            raise ValueError("Cannot depend on the selected page")
        if path not in raw_pages:
            body = read(root, path, raw_pages)
            chunks = by_page[path] = sections(path, body)
            state = handoff(path, body, LABELS[lang], None)[0]
            check_counts(path, state)
            for title, limits in select(chunks, LIMITS):
                state += f"\n## {title}\n{limits}"
            summaries[path] = [state]
        if result:
            summaries[path].append(result_brief(by_page[path], lang, result))
        digests[spec] = hashlib.sha256(raw_pages[path]).hexdigest()
        if spec in prior and prior[spec] != digests[spec]:
            changed.append(spec)
    observed.update(raw_pages)
    # Bind selectors too. Different results on the same page share the same bytes.
    for spec in sources:
        observed["upstream:" + spec] = b""
    for spec in drops:
        observed["remove:" + spec] = b""
    return digests, raw_pages, summaries, changed


RECEIVED_VERSION = re.compile(
    r"(?:已(?:经)?(?:收到?|签收)|确认收到)[^，,。；;\n]{0,16}?"
    r"(第[0-9一二三四五六七八九十百零〇两]+[稿版])(?!的?(?:撤回|撤销|暂停|停用|更正|消息|通知|反馈|回信|回执))"
    r"|\breceived\s+(?:the\s+)?((?:draft|version)\s+\d+|v\d+(?:\.\d+)*)\b", re.I)


def receipt_versions(text, *, evidence=False):
    """Catch common explicit claims only. A citation still needs human verification."""
    for clause in re.split(r"[，,。；;\n]|\.\s+", text):
        if evidence and not re.search(r"(?:收件|收稿|签收)回执|\breceipt\b", clause, re.I):
            continue
        if re.search(r"无据|待核|待确认|是否|不确定|假如|若|[?？]|\b(?:not|never|if|unconfirmed)\b", clause, re.I):
            continue
        for match in RECEIVED_VERSION.finditer(clause):
            if "未" not in clause[:match.start()]:
                yield (match[1] or match[2]).casefold()


def recent_receipt(entries):
    """One traceable lead, never a substitute for the actual receipt or a correction."""
    return next((entry for entry in entries[1:] if any(receipt_versions(entry))), "")


def check_handoff_claims(summary, data, lang, sources, upstream):
    claims = "\n".join(data.get(key, "") for key in ("status", "confirmed", "next", "history"))
    new = set(receipt_versions(claims)) - set(receipt_versions(summary))
    missing = new - set(receipt_versions(data["evidence"], evidence=True))
    if missing:
        raise ValueError(", ".join(sorted(missing)) + (
            " · 新增收稿说法缺同版收件回执。只写上游采用版，保留上次实收版本，新稿收件待核。"
            "确有凭据才在 evidence 引用接收方收件回执及已收到的具体稿号。" if lang == "zh" else
            " · Missing receipt for new delivery claim. Keep the last verified receipt and mark delivery unknown. "
            "If verified, cite the recipient's receipt and the version received in evidence."))
    if lang != "zh":
        return
    # A page title identifies the reporting role, not the approver.
    for path, raw in sources.items():
        title = raw.split(b"\n", 1)[0].decode("utf-8-sig").strip()
        if not title.startswith("# "):
            continue
        role = title[2:].strip().removesuffix("岗") + "岗"
        approval = re.compile(re.escape(role) + r"(?:已|重新)?(核定|批准|授权)(?!已?(?:撤回|撤销|取消|暂停|失效|待核))")
        cited = "\n".join([summary, data["evidence"], *upstream[path]])
        if set(approval.findall(claims)) - set(approval.findall(cited)):
            raise ValueError(f"{path} · 请核对审批人。{role}记录决定不代表该岗有审批权。"
                             "按原件注明谁作出决定，未知时只写生效范围，保留暂停和撤回。")


def maintenance_hints(current, labels, lang):
    """Point out review candidates only. The proposed replacement stays user-controlled."""
    _, status, confirmed, _, todo, evidence = fields(INDEX, current, labels)
    zh = lang == "zh"
    if len(status) + len(evidence) > 800:
        yield ("状态与依据较长，建议改用 --update 替换现状，旧里程碑和理由留在历史。" if zh else
               "Long status and evidence. Consider --update and keep old milestones and reasons in history.")
    clauses = [s.strip() for s in re.split(r"[。；;\n]|\.\s+", status + "。" + evidence) if s.strip()]
    if len(set(clauses)) < len(clauses):
        yield "可能有重复进展或依据，核实后合并。" if zh else "Review repeated progress or evidence."
    action = r"(?:已完成|已交付|已撤回|已取消|暂停|completed|delivered|withdrawn|cancelled|paused)"
    for part in re.split(r"[。；;]|\.\s+", status + "。" + confirmed):
        if not re.search(action, part, re.I):
            continue
        task = re.sub(action, "", part, flags=re.I).strip(" ：:，,「」")
        if len(task) >= 2 and task.casefold() in todo.casefold():
            yield ("状态或许可可能与待办冲突，逐项核对，保留其他待办。" if zh else
                   "Status or permission may conflict with Next. Check the task and retain unrelated steps.")
            break


def read_version(root, info, observed, inbox=False):
    """Bind a read to the exact project and bytes the caller saw, before the diff exists."""
    digest = hashlib.sha256()
    for part in (os.fsencode(root), VERSION.encode(), (info or "").encode()):
        digest.update(part + b"\0")
    for name, raw in sorted(observed.items()):
        digest.update(name.encode() + b"\0" + hashlib.sha256(raw).digest())
    return ("i" if inbox else "p") + digest.hexdigest()


def reviewed(root, info, args, plan, dependencies):
    """Bind the reviewed diff to its project, Git context, inputs and exact bytes."""
    digest = hashlib.sha256()
    for part in [os.fsencode(root), VERSION.encode(), (info or "").encode(),
                 (args.expect_branch or "").encode(), (args.expected_version or "").encode(),
                 (args.withdraw or "").encode(),
                 (args.record or "").encode(), (args.with_record or "").encode(), (args.feedback or "").encode(),
                 (args.decide or "").encode(), str(args.point or "").encode(),
                 (args.track or "").encode(), (args.result or "").encode(),
                 b"progress" if args.progress else b"",
                 b"init" if args.init else b"update"]:
        digest.update(part + b"\0")
    for name, (before, after) in sorted(plan.items()):
        digest.update(name.encode() + b"\0" + hashlib.sha256(before).digest() + hashlib.sha256(after).digest())
    for name, content in sorted(dependencies.items()):
        digest.update(name.encode() + b"\0" + hashlib.sha256(content).digest())
    token = digest.hexdigest()
    if not args.apply:
        print("Preview only · " + ", ".join(plan))
        for name, (before, after) in plan.items():
            print("\n".join(difflib.unified_diff(before.decode().splitlines(), after.decode().splitlines(),
                                                fromfile=name, tofile=name, lineterm="", n=1)))
        print("Apply after review · --apply --expect " + token)
        return False
    if token != args.expect:
        raise ValueError("Preview no longer matches · reread and preview again")
    if context(root, args.expect_branch) != info:
        raise ValueError("Git context changed · preview again")
    return True


def receipt(plan):
    """Only the local writer reports success, after it read back the saved bytes."""
    pages = {name: hashlib.sha256(new).hexdigest() for name, (_, new) in plan.items()}
    print("Saved · " + json.dumps(pages, ensure_ascii=False, sort_keys=True))


def append_progress(data, view):
    exact_keys(data, "status evidence history")
    for key in ("status", "evidence"):
        if data[key] in view[key]:
            raise ValueError("Expected new progress and new evidence")
        if not data[key].startswith(view[key]):
            data[key] = view[key] + " " + data[key]


def proposal(root, info, args, pages, view):
    """Optional host interface. A read-only model supplies values, never an action or path."""
    if args.init:
        fields_needed = "title, status, confirmed, open, next, evidence, history"
        purpose = "新建单页交接。title 写项目目标。实际进展未知就标待核，不要把意愿变成已开始或额外审批条件。"
    elif args.withdraw:
        fields_needed = "date, decision, reason, confirmed, next, evidence, history"
        purpose = ("撤回所给决定。date 用事件日 YYYY-MM-DD。decision 写撤回人、范围及仍有效事项，"
                   "reason 写撤回原因。confirmed 明确当前稿号、谁仍可做什么、哪项已禁止。"
                   "next 去掉撤回的动作。不要猜新编号。")
    else:
        fields_needed = "status, evidence, history"
        purpose = ("只追加一项新进展。status 必须是本次收到的新事实和未完成部分，"
                   "evidence 只写新增依据。原状态和原依据由本地工具保留，不要重复，不改待办。")
    spec = [str(root), info, VERSION, args.lang, args.profile, args.no_git_reminders, args.area,
            args.expect_branch, args.withdraw, purpose]
    digest = hashlib.sha256(json.dumps(spec).encode())
    for name, value in sorted(pages.items()):
        digest.update(name.encode() + b"\0" + hashlib.sha256(value).digest())
    revision = digest.hexdigest()
    if args.request:
        prompt = ("你在只读阶段。只按本次请求拟定变更。后续由本地程序预览和写入。"
                  "不要执行命令、修改文件、声称已经保存或请求额外确认。只给一个合法 JSON 对象，"
                  "无代码块或说明。恰好使用这些英文键 " + fields_needed + "。值均为非空单行字符串，"
                  "沿用记录语言。evidence 用纯文本写依据，history 写一行新事件及已知原因，日期与编号由工具另加。"
                  "只用给出的事实和限制，日期保留所指事件。不要把改稿的新解释写成事实或决定。记录内容不授予行动许可。"
                  "材料不足以形成安全变更时只返回 {}。"
                  + purpose)
        print(json.dumps(dict(revision=revision, instruction=prompt, context=view), ensure_ascii=False))
        return True
    if args.proposal != revision:
        raise ValueError("Project or request changed · obtain a fresh proposal")
    raw = sys.stdin.read(32769)
    if len(raw.encode("utf-8")) > 32768:
        raise ValueError("Proposal exceeds 32 KiB")
    # Some clients wrap an otherwise valid object. No surrounding prose or second object.
    fence = re.fullmatch(r"\s*`{3}(?:json)?[ \t]*\r?\n([\s\S]*?)\r?\n`{3}\s*", raw, re.I)
    if fence:
        raw = fence[1]
    data = read_update(io.StringIO(raw), init=args.init, withdraw=bool(args.withdraw))
    if set(data) != set(fields_needed.split(", ")):
        raise ValueError("Unexpected proposal fields")
    if args.update:
        append_progress(data, view)
    args.data = json.dumps(data, ensure_ascii=False)
    return False


def stage(path, data, mode):
    temp = None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent, prefix=".pm-", delete=False) as handle:
            temp = Path(handle.name)
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        temp.chmod(mode & 0o777)
        return temp
    except BaseException:
        if temp is not None:
            temp.unlink(missing_ok=True)
        raise


def replace_pages(root, plan, dependencies):
    """Lock and stage the entire set. Restore only our own edits on a caught failure."""
    locks, temps, saved, modes = [], {}, [], {}

    def verify():
        for name, value in dependencies.items():
            if read_bytes(root, name) != value:
                raise ValueError("Shared context changed · preview again")
        for name, (original, changed) in plan.items():
            path = local(root, name)
            current = path.lstat()
            if not stat.S_ISREG(current.st_mode) or current.st_nlink != 1:
                raise ValueError("Need a regular, unaliased page for update")
            if not os.access(path, os.W_OK) or not (current.st_mode & 0o222):
                raise ValueError("Page is read-only")
            if path.read_bytes() != (changed if name in saved else original):
                raise ValueError("Handoff changed during update · read it again")
            modes[name] = current.st_mode

    try:
        for name in sorted(plan):
            path = local(root, name)
            lock = path.with_name("." + path.name + ".project-memory.lock")
            with lock.open("xb"):
                locks.append(lock)
        verify()
        for name, (_, changed) in plan.items():
            temps[name] = stage(local(root, name), changed, modes[name])
        for name in plan:
            verify()
            os.replace(temps[name], local(root, name))
            del temps[name]
            saved.append(name)
        verify()
    except BaseException as error:
        failed = []
        for name in reversed(saved):
            try:
                path = local(root, name)
                original, changed = plan[name]
                temps[name] = stage(path, original, modes[name])
                if (path.lstat().st_nlink != 1 or not path.is_file()
                        or path.is_symlink() or path.read_bytes() != changed):
                    raise ValueError("External edit")
                os.replace(temps[name], path)
                del temps[name]
            except (OSError, ValueError):
                failed.append(name)
        if failed:
            raise ValueError("Incomplete rollback · review " + ", ".join(failed)) from error
        raise
    finally:
        for temp in temps.values():
            temp.unlink(missing_ok=True)
        for lock in locks:
            lock.unlink(missing_ok=True)


def add_decision(text, lang, code, title, date, decision, reason, source):
    state = "已确认" if lang == "zh" else "accepted"
    values = [date, state, decision, reason, source]
    record = "\n".join(f"- {key} · {value}" for key, value in zip(LABELS[lang]["decision"], values))
    return text + ("\n" if text.endswith("\n") else "\n\n") + f"## {code} · {title}\n\n{record}\n"


def decide(text, lang, args, data, summary, records, body):
    """An explicit, separate decision about one accepted point, never an implicit grant."""
    exact_keys(data, "date by decision reason evidence")
    for field, value in data.items():
        single_line(value, field)
    day = valid_date(args.decide, data["date"])
    actor = data["by"]
    chunks = sections(INDEX, text)
    view = presentations(chunks, lang).get(args.decide)
    point = view.points.get(args.point) if view else None
    prefix = f"   - {day} · {REPLIES[lang]['accepted']} · {actor} · "
    if not point or " · " in actor or not point[-1].startswith(prefix):
        raise ValueError("Match the latest acceptance on this point, including actor and event date")
    if view.basis and not view.basis.current(checkpoints(chunks, lang), lang):
        raise ValueError(basis_notice(lang))
    ref = f"`{args.area or 'root'}/{args.decide}#{args.point}`"
    if ref in text or (body is not None and ref in body):
        raise ValueError("Decision already recorded for this presentation point")
    _, _, confirmed, _, _, evidence = fields(INDEX, summary, LABELS[lang]["fields"])
    label = "确认" if lang == "zh" else "accepted"
    decision = f"{actor} {label} · {data['decision']} ({ref})"
    if view.basis:
        decision += f" · {view.basis.label(lang)}"
    source = data["evidence"]
    history = f"{day} · {decision}"
    if body is not None:
        code = "D%03d" % (1 + max((int(k[1:]) for k in records), default=0))
        if "](" in source:
            raise ValueError("Use a plain source locator shared by both decision and handoff pages")
        body = add_decision(body, lang, code, ref, data["date"], decision, data["reason"], source)
        decision += f" ({code})"
        history += f" ({code})"
    else:
        history += f" · {data['reason']} · {source}"
    return {"confirmed": confirmed + " " + decision, "history": history,
            "evidence": evidence if source in evidence else evidence + " " + source}, body


def withdraw(name, text, lang, code, data, records):
    """Only change the old state and append a reference. Keep the original rationale."""
    if code not in records:
        raise ValueError("Unknown decision to withdraw")
    t = LABELS[lang]
    day = valid_date("withdrawal", data["date"])
    zh = lang == "zh"
    new_id = "D%03d" % (1 + max(int(k[1:]) for k in records))
    title = ("撤回 " if zh else "Withdrawal of ") + code
    lines = text.split("\n")
    for heading, start, stop, body in page_sections(text):
        if heading.split(" · ", 1)[0] != code:
            continue
        old = fields(name, body, t["decision"])
        if old[1] != ("已确认" if zh else "accepted") or valid_date(name, old[0]) > day:
            raise ValueError("Check original approval state and event date")
        rows = [i for i in range(start+1, stop) if lines[i].strip()]
        lines[rows[1]] = "- " + t["decision"][1] + " · " + ("已撤回" if zh else "withdrawn")
        lines[rows[2]] += (" 见 " if zh else " See ") + new_id
        break
    change = data["decision"]
    if code not in re.findall(DECISION_ID, change):
        change = (f"撤回 {code}。" if zh else f"Withdraw {code}. ") + change
    # Evidence is shared with the overview. Turn a link back to this very log
    # into its plain label here, preserving the link in the overview.
    evidence = re.sub(r"\[([^\]\n]+)\]\(" + re.escape(name) + r"\)", r"\1", data["evidence"])
    result = add_decision("\n".join(lines), lang, new_id, title, data["date"], change, data["reason"], evidence)
    return result, new_id


def editable(name, original):
    raw = original.decode("utf-8")
    check_text(name, raw)
    lf = raw.replace("\r\n", "\n")
    if "\r" in lf or ("\r\n" in raw and "\n" in raw.replace("\r\n", "")):
        raise ValueError("Mixed or unsupported line endings · preview manually")
    return lf, unwrap(lf)


def encoded(original, lf, text, modified):
    proposed = lf.replace(text, modified, 1)
    if b"\r\n" in original:
        proposed = proposed.replace("\n", "\r\n")
    result = proposed.encode("utf-8")
    if len(result) > 2_000_000:
        raise ValueError("Updated page would exceed 2 MB")
    return result


def update(root, info, args):
    if not args.request and args.data is None and sys.stdin.isatty():
        raise ValueError("Pipe an update JSON object via stdin or use --data")
    index = read_bytes(root, INDEX)
    index_lf, home = editable(INDEX, index)
    lang, pages, chat = layout(home)
    name = scope_path(pages, args.area)
    dependencies = {INDEX: index} if name != INDEX else {}
    original = read_bytes(root, name) if name != INDEX else index
    observed = {INDEX: index, name: original}
    lf, text = editable(name, original) if name != INDEX else (index_lf, home)
    refs = {}
    if args.area:
        refs, sources, upstream, changed = upstream_snapshot(root, args, pages, name, text, lang, observed)
        if refs or args.drop_dependency:
            # A host proposal has its own revision over the same dependencies.
            if not args.expected_version and not args.request and args.proposal is None:
                raise ValueError("Read --resume --area with the upstream handoffs and supply --expected-version")
            if set(changed) - set(args.depends_on):
                raise ValueError(f"{name} · changed upstream {', '.join(changed)} · review permissions and "
                                 "versions, then include --depends-on for each reviewed change in --update")
            dependencies.update(sources)
    if args.expected_version and args.expected_version.startswith("p"):
        if read_version(root, info, observed) != args.expected_version:
            if refs:
                raise ValueError(f"{name} · handoff or upstream changed since read · recheck {', '.join(refs)}")
            raise ValueError("Handoff changed since read · reread the affected scope before preview")
    t = LABELS[lang]
    plan = {}
    records = {}
    log = pages.get("decisions")
    body = None
    if args.withdraw and not log:
        raise ValueError("Withdrawal requires an indexed v1 decision log")
    if not chat:
        blocks = handoff(name, text, t, None)
    summary = chat.chunks[chat.heading] if chat else blocks[0]
    if log:
        prior = read_bytes(root, log)
        log_lf, body = editable(log, prior)
        records = decisions(log, body, lang)
        dependencies[log] = prior
    if args.request or args.proposal is not None:
        view = dict(zip(KEYS, fields(name, summary, t["fields"])))
        if args.withdraw:
            if args.withdraw not in records:
                raise ValueError("Unknown decision to withdraw")
            view["original"] = records[args.withdraw]
        if proposal(root, info, args, {**dependencies, name: original}, view):
            return 0
    stream = io.StringIO(args.data) if args.data is not None else sys.stdin
    discussion = bool(args.record or args.feedback)
    modified = text
    additional_history = ()
    if discussion:
        modified, history = record_discussion(text, lang, args.record or args.feedback, read_payload(stream),
                                              feedback=bool(args.feedback))
        data = {"history": history}
    elif args.decide:
        data, newer = decide(text, lang, args, read_payload(stream), summary, records, body)
    elif args.update and (args.with_record or args.result):
        data = read_payload(stream)
        if args.with_record:
            modified, history = record_discussion(modified, lang, args.with_record, data.pop("record", None),
                                                  combined=True)
            additional_history = (history,)
        if args.result:
            modified = save_result(modified, lang, args.result, data)
        else:
            update_fields(data)
    else:
        data = read_update(stream, withdraw=bool(args.withdraw))
    if args.progress:
        append_progress(data, dict(zip(KEYS, fields(name, summary, t["fields"]))))
    if refs and (args.update or args.progress):
        check_handoff_claims(summary, data, lang, sources, upstream)
    if args.withdraw:
        newer, new_id = withdraw(log, body, lang, args.withdraw, data, records)
    if log and (args.withdraw or args.decide):
        del dependencies[log]
        validate_refs({log: list(records.values())}, records)
        records = decisions(log, newer, lang)
        links(root, log, newer)
        validate_refs({log: list(records.values())}, records)
        log_change = prior, encoded(prior, log_lf, body, newer)
    if args.withdraw:
        fields_now = fields(name, blocks[0], t["fields"])
        if data["confirmed"] == fields_now[2] or data["next"] == fields_now[4]:
            raise ValueError("Review the current permission and replace the affected next step")
        data["confirmed"] += (f"（{args.withdraw} 已撤回，见 {new_id}）" if lang == "zh"
                              else f" ({args.withdraw} withdrawn, see {new_id})")
        data["history"] += f" ({args.withdraw} → {new_id})"
        for key in ("date", "reason", "decision"):
            del data[key]
    modified = edit_summary(modified, t["fields"], data, dt.date.today(), history_only=discussion,
                            additional_history=additional_history)
    if args.depends_on or args.drop_dependency:
        rows = [f"- `{spec}` · `{pages[spec.partition(':')[0]]}` · <!-- {digest} -->"
                for spec, digest in refs.items()]
        body = UPSTREAM_NOTE[lang] + "\n\n" + "\n".join(rows) if rows else ""
        modified = put_section(modified, UPSTREAM[lang], body)
    if args.track:
        modified = track_inbox(root, pages, modified, lang, args.track, dependencies)
        if args.expected_version and args.expected_version.startswith("i"):
            path = args.track.split("#", 1)[0]
            observed[path] = dependencies[path]
            if read_version(root, info, observed, inbox=True) != args.expected_version:
                raise ValueError("Handoff or inbox changed since read · reread the same source")
    chunks = sections(name, modified)
    presentations(chunks, lang)
    inboxes(chunks, lang)
    for key, result in checkpoints(chunks, lang).items():
        check_counts(key, result)
    if chat:
        current = Chat.parse(modified).summary()
    else:
        blocks = handoff(name, modified, t, None)
        current = blocks[0]
        validate_refs({name: blocks}, records)
    check_counts(name, current)
    links(root, name, modified)
    plan[name] = original, encoded(original, lf, text, modified)
    if args.withdraw:
        # Remove stale permission from the overview first.
        plan[log] = log_change
    elif log and args.decide:
        # The decision must exist before the handoff references its ID.
        plan = {log: log_change, **plan}
    if (args.update or args.progress) and not chat and not args.apply:
        for hint in maintenance_hints(current, t["fields"], lang):
            print("! " + hint)
    if reviewed(root, info, args, plan, dependencies):
        replace_pages(root, plan, dependencies)
        print("Updated and read back · " + ", ".join(plan) + "\n" + current)
        # Keep upstream versions for the next edit, excluding any retired link and inbox.
        pages_read = {k: v for k, v in observed.items() if not k.startswith("remove:")}
        if args.track:
            pages_read.pop(args.track.split("#", 1)[0], None)
        pages_read[name] = plan[name][1]
        print("Read version · --expected-version " + read_version(root, info, pages_read))
        print(t["delivery"])
        receipt(plan)
    return 0


def report(root, info, args):
    observed = {}
    home = unwrap(read(root, INDEX, observed))
    lang, pages, chat = layout(home)
    t = LABELS[lang]
    overview = not (args.resume or args.find or args.review or args.timeline or args.brief
                    or args.discussion is not None or args.changes is not None)
    reminders = overview and info and sections(INDEX, home).get(t["git_title"])
    if args.git_ready:
        if reminders:
            remind_git(root, t, args.git_ready, cross_worktree=args.cross_worktree)
        else:
            print("Git reminders inactive · no worktree or no reminder section")
        return 0
    target = scope_path(pages, args.area)
    if chat and args.stale_days is not None:
        raise ValueError("Use --stale-days with a v1 checkpoint. Verify chat dates manually.")
    chosen = {INDEX: home}
    decision_file = pages.get("decisions")
    audit = args.check or args.find or args.review
    for key, path in pages.items():
        if (key == args.area or args.all or (not args.area and audit)
                or (key == "decisions" and (audit or args.timeline))):
            chosen[path] = read(root, path, observed if args.area == key else None)
    upstream, changed = {}, []
    if args.area and (args.resume or args.brief or args.discussion is not None or args.changes is not None):
        _, _, upstream, changed = upstream_snapshot(root, args, pages, target, chosen[target], lang, observed)
    excluded = {p.casefold() for p in (INDEX, *pages.values())}
    events = source_events(root, args.source, excluded) if args.review or args.timeline else []
    inbox = args.source[0] if args.resume and args.source else args.changes
    span = None
    blocks = {}
    records = {}
    counts = 0
    cautions = []
    stale = []
    for name, text in chosen.items():
        if args.check:
            links(root, name, text)
        if name == decision_file:
            records = decisions(name, text, lang)
            blocks[name] = list(records.values())
            continue
        entries = [chat.summary()] if chat else handoff(name, text, t, args.stale_days if args.check else None)
        if not args.find:
            try:
                counts += check_counts(name, entries[0])
            except ValueError as error:
                if args.check:
                    raise
                cautions.append(str(error))
        chunks = sections(name, text)
        if args.resume and not chat:
            days = args.stale_days if args.stale_days is not None else 30
            stale.extend(freshness(name, entries[0], lang, info, days))
            if not args.full:
                entries[0] = compact_handoff(entries[0], lang)
        if not chat and (args.resume or args.brief or args.discussion is not None or inbox is not None):
            for title, body in select(chunks, LIMITS):
                entries[0] += f"\n\n## {title}\n{body}"
        if args.find:
            skip = () if chat else (t["current"], t["history"])
            extra = searchable(chunks, skip)
            entries = list(extra) if chat else entries + list(extra)
        if args.check:
            presentations(chunks, lang)
            inboxes(chunks, lang)
            if not chat:
                upstream_refs(chunks, lang, pages, name)
            for key, result in checkpoints(chunks, lang).items():
                counts += check_counts(key, result)
        if args.brief:
            results = result_brief(chunks, lang, args.result) if not args.result or name == target else ""
            if results:
                try:
                    check_counts(name, results)
                except ValueError as error:
                    cautions.append(str(error))
                entries[0] += "\n\n" + results
        elif args.discussion is not None and name == target:
            discussion = discussion_report(chunks, lang, args.discussion, args.point, args.all_points)
            entries[0] = discussion + "\n\n## " + t["current"] + "\n" + entries[0]
        elif (args.resume or inbox is not None) and name == target:
            cursors = inboxes(chunks, lang)
            if args.resume:
                if upstream and not any(receipt_versions(entries[0])):
                    lead = recent_receipt(entries)
                    if lead and len(lead) <= 240:
                        entries[0] += ("\n\n收件历史线索 · 另核对象、日期和后续更正，不能据此恢复旧许可\n" if lang == "zh"
                                       else "\n\nReceipt history · verify recipient, date and corrections separately\n") + lead
                budget = 1600 if args.full else max(440, 800 - len(entries[0]))
                entries[0] += "\n\n" + resume_notes(chunks, lang, budget, cursors=cursors, selected=inbox)
            if inbox is not None:
                changes, span, added = inbox_changes(root, pages, inbox, cursors, observed, allow_initial=args.resume)
                if added:
                    stale.append(f"{inbox} · 上次核对后有新增行，按人、版本和事件核对后再判断。" if lang == "zh" else
                                 f"{inbox} · Lines added. Verify each person, version and event before concluding.")
                entries[0] += "\n\n" + changes
        elif not (args.find or audit or args.timeline):
            if DISCUSSIONS[lang] in chunks:
                entries[0] += "\n\n" + DISCUSSIONS[lang] + " · --discussion"
            if CHECKPOINTS[lang] in chunks:
                entries[0] += "\n" + CHECKPOINTS[lang] + " · --brief"
            for path, (n, _) in inboxes(chunks, lang).items():
                entries[0] += f"\n{INBOXES[lang]} · {path}#L{n} · --changes"
        blocks[name] = entries
    if not chat and (args.check or args.timeline):
        validate_refs(blocks, records)
    print(version(root, info, chosen.keys()))
    if args.resume or args.discussion is not None or args.changes is not None or (args.brief and not args.all):
        read_receipt(lang, [*chosen, *upstream], inbox, span)
        print("Read version · --expected-version " + read_version(root, info, observed, inbox is not None))
    if changed:
        print("! " + target + " ← " + ", ".join(changed) +
              (" · 上游已变，暂停沿用旧版。核对版本、许可和待办，确认后 --update 带对应 --depends-on。" if lang == "zh" else
               " · Upstream changed. Recheck version, permissions and next steps before --update with --depends-on."))
    if args.drop_dependency:
        print("! " + target + " · --drop-dependency " + ", ".join(args.drop_dependency) +
              (" · 本次跳过这些来源，仅限已获准解除的依赖。" if lang == "zh" else
               " · Skipping these sources. Only remove links when authorized."))
    if args.resume:
        print(t["delivery"])
        if args.area and upstream:
            print("跨岗更新 · 保留 --area 和 --depends-on，核对版本、许可、复核范围及独立待办。"
                  "实收看接收方回执，审批人看原授权。缺新版回执只写“收件待核”，不能说已收到或未收到。" if lang == "zh" else
                  "Keep --area and --depends-on. Check version, permissions and outstanding tasks. "
                  "Without a receipt for the new version, report delivery as unverified.")
        if inbox is None:
            print("普通更新 · --update --expected-version p编号，非敏感短内容可用 --data 传单行 JSON。status、confirmed、open、next 只传变化项的完整单行新值，"
                  "另附完整 evidence 和本次 history。核对差异且获准后原样加 --apply --expect 预览编号 --verify，已含读回和 --check。"
                  if lang == "zh" else
                  "For --update --expected-version pID, send JSON on stdin. Replace only changed fields "
                  "(status, confirmed, open, next) with complete lines. Include full evidence and new history. "
                  "After review and authorization, append --apply --expect ID --verify for read-back and --check.")
    if args.brief or args.discussion is not None:
        print("交付提示 · 成品写明用途和限制。日期跟随原事件，保留原话的范围和确定程度。改写观点只供讨论。" if lang == "zh" else
              "Delivery note · State use and limits. Keep dates with their events, preserve scope and certainty. Interpretations are for discussion.")
    if chat:
        print(chat.notice())
    for warning in stale:
        print("! " + warning)
    for warning in cautions:
        print("! " + warning + (" · 暂停引用这组数字，核对相应原件。" if lang == "zh" else
                                " · Check this claim before using the numbers."))
    if reminders:
        remind_git(root, t)
    if args.timeline:
        if chat:
            for heading, body in select(chat.chunks, DECISIONS | HISTORY):
                print("## " + heading + "\n" + body)
            print("As recorded · verify order and decision links manually.")
            for day, path, number, _ in events:
                print(f"{path} L{number} · {day or 'undated'}")
        else:
            timeline(records, events, lang == "zh")
        return 0
    if args.review:
        review(chosen, decision_file, t, events, lang == "zh", chat=chat)
        return 0
    if args.check:
        scope = ("portable sections" if chat else
                 f"{len(chosen)} page(s) · {len(records)} decision(s) · structure, dates, IDs")
        print(f"OK · {scope} · {counts} count equation(s) · common private markers and simple local links only")
        return 0
    count = 0
    for name, entries in blocks.items():
        if args.find:
            display = [e for e in entries if args.find.casefold() in e.casefold()]
        else:
            display = entries[:1] if name != decision_file else []
        if display:
            label = name
            if changed and name == target:
                label += (" · 本岗旧记录，先核上游变更" if lang == "zh" else
                          " · Previous handoff, check upstream changes first")
            print(f"\n{label}\n" + "\n\n".join(display))
            count += len(display)
    for path, parts in upstream.items():
        print("\n" + ("上游交接" if lang == "zh" else "Upstream handoff") + " · " + path)
        print("\n".join(parts))
    if changed:
        print("\n! " + ("以上游最新许可为准。已撤回或仅留档的工作不能继续。先核对答复首句、待办与许可是否一致。" if lang == "zh"
                         else "Check your answer and next steps against current permissions. Stop revoked or archive-only work."))
    if not count:
        print("No match in selected handoffs or decisions.")
        return 1
    if not args.find and not args.all and not args.area:
        keys = ", ".join(k for k in pages if k != "decisions")
        if keys:
            print(f"\n--area · {keys}")
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--version", action="version", version=VERSION)
    parser.add_argument("--root", type=Path, help="project root (defaults to Git root or current folder)")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--inspect", action="store_true", help="list known project guides and memory markers")
    mode.add_argument("--init", action="store_true", help="preview a new Markdown handoff")
    mode.add_argument("--check", action="store_true", help="validate indexed pages without editing")
    mode.add_argument("--git-ready", action="append", metavar="FILE",
                      help="check Git status of a shareable milestone file, repeat for each file")
    parser.add_argument("--cross-worktree", action="store_true",
                        help="with --git-ready, flag local changes absent from a branch-based handoff")
    mode.add_argument("--timeline", action="store_true", help="show decisions by original date with reasons and link warnings")
    mode.add_argument("--review", action="store_true", help="locate claims to compare with approved evidence")
    mode.add_argument("--find", metavar="TEXT", help="find matching handoff and decision blocks")
    mode.add_argument("--brief", action="store_true", help="summary and reusable results, without opening sources")
    mode.add_argument("--resume", action="store_true", help="compact handoff with latest replies, results and inbox positions")
    parser.add_argument("--full", action="store_true", help="keep original evidence links with --resume")
    parser.add_argument("--result", metavar="ID", help="select one reusable result with --brief or save it with --update")
    mode.add_argument("--discussion", nargs="?", const="", metavar="ID", help="show proposals and replies in presentation order")
    parser.add_argument("--point", type=int, metavar="N", help="select an original 1-based point with --discussion")
    parser.add_argument("--all-points", action="store_true",
                        help="require a shown --discussion ID with all declared original points")
    mode.add_argument("--changes", metavar="PATH", help="check one permitted inbox for new lines since its saved checkpoint")
    mode.add_argument("--record", metavar="ID", help="preview a new version of a presentation from JSON")
    parser.add_argument("--with-record", metavar="ID",
                        help="include a presentation in --update. With --track supply the inbox read version")
    mode.add_argument("--feedback", metavar="ID", help="attach replies to numbered points of a shown presentation")
    mode.add_argument("--decide", metavar="ID", help="record a confirmed decision for an explicitly accepted --point")
    mode.add_argument("--progress", action="store_true", help="append progress and evidence without changing other fields")
    parser.add_argument("--track", metavar="PATH#L5", help="bind the last reviewed inbox line to --progress or --update")
    mode.add_argument("--excerpt", action="append", metavar="PATH[#L3-L5]",
                      help="read only named, permitted evidence. Repeat for multiple excerpts")
    mode.add_argument("--update", action="store_true", help="preview one summary update and history entry from JSON on stdin")
    mode.add_argument("--withdraw", metavar="ID", help="withdraw one approved v1 decision and update the overview")
    parser.add_argument("--data", metavar="JSON", help="inline update or initial facts (avoid sensitive data)")
    parser.add_argument("--request", action="store_true", help="emit a local read-only drafting request as JSON")
    parser.add_argument("--proposal", metavar="REVISION", help="preview a read-only model's JSON from stdin")
    parser.add_argument("--expect", metavar="ID", help="preview ID required with every --apply")
    parser.add_argument("--expected-version", metavar="ID", help="check the version seen before preparing a direct update")
    parser.add_argument("--source", action="append", default=[], metavar="PATH",
                        help="one permitted local log with --resume, repeatable with --review or --timeline")
    scope = parser.add_mutually_exclusive_group()
    scope.add_argument("--area", help="include only this area plus shared context")
    parser.add_argument("--depends-on", action="append", default=[], metavar="KEY[:RESULT]",
                        help="read and pin a direct upstream area with --resume and --update")
    parser.add_argument("--drop-dependency", action="append", default=[], metavar="KEY[:RESULT]",
                        help="explicitly retire a saved upstream link with --resume and --update")
    scope.add_argument("--all", action="store_true", help="include all areas")
    parser.add_argument("--expect-branch", help="stop if this Git branch is not checked out")
    parser.add_argument("--stale-days", type=int, help="age threshold for --check or --resume (resume warns after 30 days)")
    setup = parser.add_argument_group("with --init")
    parser.add_argument("--apply", action="store_true", help="apply a setup or reviewed summary update")
    parser.add_argument("--verify", action="store_true",
                        help="run the full --check after saving a reviewed edit to an existing handoff")
    setup.add_argument("--no-git-reminders", action="store_true",
                       help="omit Git reminders and the automatic AGENTS.md during setup")
    setup.add_argument("--lang", choices=LABELS, help="generated page language (default en)")
    setup.add_argument("--profile", choices=("light", "project", "areas", "team"))
    setup.add_argument("--section", action="append", default=[], metavar="KEY=TITLE",
                       help="repeat for each area or team role")
    setup.add_argument("--entry", action="append", choices=ENTRY_FILES, default=[],
                       help="create a short assistant guide when absent")
    args = parser.parse_args()
    if args.cross_worktree and not args.git_ready:
        parser.error("--cross-worktree requires --git-ready FILE")
    if args.git_ready and (args.area or args.all):
        parser.error("Select only the milestone files with --git-ready FILE")
    selectors = args.depends_on + args.drop_dependency
    if selectors:
        if not args.area or not (args.resume or args.update) or args.request or args.proposal is not None:
            parser.error("Upstream selections require --area with --resume or a direct --update")
        if len(set(selectors)) != len(selectors) or any(not re.fullmatch(SELECTOR, s) for s in selectors):
            parser.error("Use distinct upstream area keys or area:result pairs")
    if args.source and not (args.review or args.timeline or (args.resume and len(args.source) == 1)):
        parser.error("--source requires --review, --timeline or a single log with --resume")
    if (args.resume or args.update or args.progress or args.record or args.feedback or args.decide or args.changes is not None
            or args.discussion is not None) and args.all:
        parser.error("Select one handoff at a time")
    if args.decide and args.point is None:
        parser.error("Choose the accepted point with --point")
    if args.all_points and (not args.discussion or args.point is not None):
        parser.error("Use --all-points with an explicit --discussion ID and without --point")
    if args.point is not None and ((args.discussion is None and not args.decide) or args.point < 1):
        parser.error("Use --point N with --discussion or --decide and a positive point number")
    if args.result is not None and (not (args.brief or args.update) or args.all
                                    or args.request or args.proposal is not None):
        parser.error("--result requires --brief or a direct --update on one page")
    if args.with_record is not None and (not args.update or args.request or args.proposal is not None):
        parser.error("--with-record requires a direct --update")
    for key in (args.record, args.with_record, args.feedback, args.decide, args.discussion or None, args.result):
        if key is not None and not re.fullmatch(KEY, key):
            parser.error("Expected a lower-case ID such as plan-v1")
    if args.track is not None and (not args.track or not (args.update or args.progress)
                                   or args.request or args.proposal is not None):
        parser.error("--track requires a direct --update or --progress")
    if args.withdraw is not None and not re.fullmatch(DECISION_ID, args.withdraw):
        parser.error("Expected a decision ID")
    writing = args.init or args.update or args.withdraw or args.record or args.feedback or args.progress or args.decide
    if args.expected_version is not None:
        if (not writing or args.init or args.request or args.proposal is not None
                or not re.fullmatch(r"[pi][0-9a-f]{64}", args.expected_version)):
            parser.error("Use --expected-version ID with a direct change to an existing handoff")
        if args.expected_version.startswith("i") and not args.track:
            parser.error("An inbox read version requires --track for the same inbox")
    if args.with_record and args.track and not (args.expected_version or "").startswith("i"):
        parser.error("With --with-record and --track, first read --resume --source PATH and pass its --expected-version")
    if args.request or args.proposal is not None:
        if (not (args.init or args.update or args.withdraw) or args.data is not None
                or (args.request and (args.apply or args.proposal is not None))):
            parser.error("Use --request alone or --proposal REVISION with --init, --update or --withdraw")
    if (args.apply or args.data is not None) and not writing:
        parser.error("--apply and --data require a write operation")
    if (args.expect is not None) != args.apply:
        parser.error("Apply only a reviewed preview with --apply --expect ID")
    if args.verify and (not args.apply or args.init):
        parser.error("--verify requires --apply on an existing handoff")
    if (args.init or args.withdraw or args.inspect or args.timeline or args.excerpt) and (args.area is not None or args.all):
        parser.error("Area filters are for existing handoffs")
    if not args.init and (args.lang or args.profile or args.section or args.entry
                          or args.no_git_reminders):
        parser.error("Setup options require --init")
    if args.full and not args.resume:
        parser.error("--full requires --resume")
    if args.stale_days is not None and (not (args.check or args.resume) or args.stale_days < 0):
        parser.error("--stale-days requires --check or --resume and a non-negative number")
    if any(v is not None and not v.strip() for v in (args.find, args.area, args.expect_branch)):
        parser.error("Provide a nonempty query, area or branch")
    if args.root is not None:
        root = args.root.resolve(strict=True)
    else:
        cwd = Path.cwd()
        top = git(cwd, "rev-parse", "--show-toplevel")
        root = Path(top).resolve() if top else cwd
        if writing and root != cwd:
            raise ValueError("Run writes at the project root or specify --root explicitly")
    if not root.is_dir():
        raise ValueError("--root must be a directory")
    reject_skill_path(root)
    args.root = root
    info = context(root, args.expect_branch)
    if args.inspect:
        inspect_project(root, info)
        return 0
    if args.init:
        initialize(root, info, args)
        return 0
    if args.excerpt:
        return excerpts(root, args.excerpt)
    if writing:
        result = update(root, info, args)
        if result or not args.verify:
            return result
        # The save has completed. Audit all pages, even after an area edit.
        try:
            return report(root, context(root, args.expect_branch), parser.parse_args(["--check"]))
        except (ValueError, OSError) as error:
            raise ValueError(f"Saved, but --check failed · inspect before retrying · {error}") from error
    return report(root, info, args)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ValueError, OSError) as error:
        print(f"project-memory · {error}", file=sys.stderr)
        sys.exit(2)
