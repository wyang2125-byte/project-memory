#!/usr/bin/env python3
"""Preview or create a project-local Project Memory installation. Python 3.9+."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import sys

SOURCE = Path(__file__).resolve().parents[1]
NAME = "project-memory"
ALIAS = "project-memory-v04"
FILES = ("SKILL.md", "agents/openai.yaml", "scripts/project_memory.py", "scripts/install.py",
         "scripts/update_notice.py",
         "references/design.md", "references/format.md", "references/usage.md",
         "references/verification.md")
CLIENTS = {"codex": (".agents", "AGENTS.md"), "claude": (".claude", "CLAUDE.md"),
           "antigravity": (".agents", "GEMINI.md")}


def version(folder):
    """Read declarations, never run code from another installation."""
    for path, pattern in [(folder / "SKILL.md", r"^\s*version:\s*"),
                          (folder / "scripts/project_memory.py", r"^VERSION\s*=\s*")]:
        if path.is_file():
            with path.open("rb") as f:
                text = f.read(8192).decode("utf-8", "replace")
            match = re.search(pattern + r"""['"]?([0-9][\w.-]{0,50})""", text, re.M)
            if match:
                return match[1]
    return "unknown"


def user_locations(client):
    home = Path.home()
    if client == "claude":
        config = Path(os.getenv("CLAUDE_CONFIG_DIR") or home / ".claude")
        return [(config / "skills", "CLAUDE_CONFIG_DIR/skills")]
    paths = [(home / ".agents/skills", "~/.agents/skills")]
    if client == "codex":
        default = home / ".codex"
        paths.append((Path(os.getenv("CODEX_HOME") or default) / "skills", "CODEX_HOME/skills"))
    return paths


def locations(root, client):
    prefix = CLIENTS[client][0]
    paths = [(root / prefix / "skills", prefix + "/skills")]
    for parent in root.parents:
        if parent == Path.home():
            break
        paths.append((parent / prefix / "skills", "ancestor-%d/%s/skills" % (len(paths), prefix)))
        if (root / ".git").exists() or (parent / ".git").exists():
            break
    return paths + user_locations(client)


def inventory(root, client):
    found = []
    for parent, display in locations(root, client):
        for name in (NAME, ALIAS):
            folder = parent / name
            if folder.exists() or folder.is_symlink():
                found.append((name, display + "/" + name, version(folder)))
    return found


def global_source(client, name):
    """Only the running user installation may generate a path-free entry."""
    return any((folder / name).resolve() == SOURCE for folder, _ in user_locations(client))


def runtime(name):
    bundle = {}
    for file in FILES:
        path = SOURCE / file
        if not path.is_file() or path.resolve() != path:
            raise ValueError("Expected a regular runtime file · " + file)
        text = path.read_text(encoding="utf-8")
        if file == "SKILL.md":
            text = re.sub(r"^name: project-memory(?:-v04)?$", "name: " + name, text, count=1, flags=re.M)
        if file == "agents/openai.yaml":
            text = re.sub(r"\$project-memory(?:-v04)?\b", "$" + name, text)
        bundle[file] = text.encode()
    v = version(SOURCE)
    if v == "unknown" or ('VERSION = "' + v + '"').encode() not in bundle["scripts/project_memory.py"]:
        raise ValueError("Skill and helper versions differ")
    if ("\nname: " + name + "\n").encode() not in bundle["SKILL.md"]:
        raise ValueError("Unexpected skill name")
    return bundle


def entry(client, folder, name):
    """Point to the selected installation without embedding a user's home path."""
    path = f"./{folder}/SKILL.md" if folder else None
    if client == "claude":
        fallback = (f'If unavailable or shadowed, Read `{path}`.' if path
                    else 'If the skill is unavailable, use the project handoff directly.')
        action = (f'First call Skill(skill="{name}"). {fallback} '
                  'Check the relevant permitted source for current status.\n'
                  '简答或查进度时，每个问题只答一句。只引用同一对象、同一事项的证据，'
                  '省略其他计划、旁项和补充背景。引用用文件名和关键原句，默认不写行号。'
                  '只读时用“查到”说明变化，不称已更新记录。')
    elif not path:
        command = "/" if client == "antigravity" else "$"
        action = (f"先按技能清单读取全局 `{command}{name}` 的正文。"
                  "找不到技能时仍按本项目交接继续。")
    elif client == "antigravity":
        action = f"先用文件阅读工具读取本项目的 `/{name}` 正文 `{path}`。"
    else:
        action = f"先读取本项目的 `${name}` 正文 `{path}`。"
    return f"""# Project Memory

只在依赖项目时启用，包括“继续”“上次第二点”“反馈收齐了吗”“现在用哪版”、查许可、复用调研、改稿和维护记忆。独立任务、只处理给定文字或明确不查项目时，跳过技能和项目资料。
{action}
沿用本项目专用流程。能直接执行获准查询就先用 `--resume` 或专项命令，不重复读整页。只能读文件时，日常接手先分段取根目录 MEMORY.md 的当前交接（约前 40 行），按需补读。涉及许可、换岗、改稿或交稿，先在相关页搜索限制、依赖和撤回，无搜索就读到页尾。只支持整页时仅打开必要文件。
当前进展、版本、许可和反馈先查对应获准来源。逐人判断是否回复，再单独判断是否执行、验证或获准。优先用文件名和原句说明依据，未经核对不报行号。只答所问，省略旁项。问原理由只用该项所附理由，不从别处推测原因。改稿取展示版原文，保留用途限制。只读或预览不保存，维护需授权。
压缩后继续交付时也要核对成品、进度和下一步。仍获准维护时，交稿前同步拟稿状态，只移除对应待办。已交付另查实际答复或回执。
"""


def checked_path(root, relative):
    current = root
    for part in Path(relative).parts:
        current = current / part
        if current.is_symlink():
            raise ValueError("Keep symlinks unchanged · " + relative)
    return current


def guide_text(root, relative):
    """Only inspect known, small project guides. Never follow arbitrary imports."""
    path = checked_path(root, relative)
    try:
        info = path.lstat()
    except FileNotFoundError:
        return None
    if not stat.S_ISREG(info.st_mode) or info.st_size > 128 * 1024:
        raise ValueError("Review project guide")
    text = path.read_text(encoding="utf-8-sig")
    if "\0" in text:
        raise ValueError("Review project guide")
    return text


def has_pickup(text):
    # A link to the repository or a heading alone is not a loading instruction.
    return "<!-- project-memory global -->" in text or bool(re.search(
        r"(?<![\w./-])[$/]project-memory(?:-v04)?\b|"
        r"Skill\(\s*skill\s*=\s*['\"]project-memory(?:-v04)?['\"]|"
        r"(?:先读|先用|读取|打开|调用|接手|\bread\b|\buse\b|\bload\b)"
        r".{0,90}(?:MEMORY\.md|project[- ]memory)(?![a-z0-9_-])", text, re.I))


def entry_status(root, client, name):
    """Return a hint, never the project's text or an instruction to write."""
    guide = CLIENTS[client][1]
    target = f".claude/rules/{name}.md" if client == "claude" else guide
    paths = ["AGENTS.override.md", guide] if client == "codex" else [target]
    if client == "claude":
        paths.extend([guide, ".claude/CLAUDE.md", "CLAUDE.local.md"])
    occupied = False
    for relative in paths:
        try:
            text = guide_text(root, relative)
        except (OSError, ValueError):
            return "review", relative
        if text is None:
            continue
        if has_pickup(text):
            return "ready", relative
        if relative == "AGENTS.override.md" and text.strip():
            return "merge", relative
        if relative == target:
            occupied = True
        # Claude projects often share a single guide with Codex.
        if client == "claude" and relative in (guide, ".claude/CLAUDE.md", "CLAUDE.local.md"):
            prefix = r"\.\./" if relative.startswith(".claude/") else r"(?:\./)?"
            if re.search(r"(?m)^[ \t]*@" + prefix + r"AGENTS\.md[ \t]*$", text) and "AGENTS.md" not in paths:
                paths.append("AGENTS.md")
    return ("merge" if occupied else "missing"), target


def first_offer(root, client):
    """Reserve one prompt per project/client. A restricted cache is optional."""
    key = hashlib.sha256(os.fsencode(root) + b"\0" + client.encode()).hexdigest()
    try:
        cache = Path.home().resolve() / ".cache/project-memory"
        if cache.resolve() != cache or cache.is_relative_to(root):
            return True
        cache.mkdir(mode=0o700, parents=True, exist_ok=True)
        try:
            (cache / ("offered-" + key)).touch(mode=0o600, exist_ok=False)
        except FileExistsError:
            return False
    except (OSError, RuntimeError):
        pass
    return True


def plan_entry(root, client, folder, name, mode, files):
    """Offer one local loading hint without replacing a project's own instructions."""
    if mode == "skill-only" or (client != "claude" and mode == "auto"):
        print("Skill discovery only · no project instructions will be added")
        return
    snippet = entry(client, folder, name).encode()
    guide = CLIENTS[client][1]
    rule = f".claude/rules/{name}.md"
    target = guide if mode == "guide" else rule
    matched = None
    for relative in ([guide, rule] if client == "claude" else [guide]):
        path = checked_path(root, relative)
        if not path.exists():
            continue
        if path.is_file() and path.stat().st_size == len(snippet) and path.read_bytes() == snippet:
            matched = relative
            continue
        # A separate rule can coexist with an unrelated root guide.
        if relative == target or relative == rule or not path.is_file():
            print(snippet.decode())
            raise ValueError("Existing instructions preserved · review " + relative + " or use --skill-only")
    if matched:
        print("Project instructions already match · " + matched)
        return
    files[target] = snippet
    print("Project instructions · " + target)
    print(snippet.decode())


def create(root, files):
    """Exclusive creation, leaving all preexisting files and guides alone."""
    created = []
    try:
        for relative, content in files.items():
            path = checked_path(root, relative)
            path.parent.mkdir(parents=True, exist_ok=True)
            with checked_path(root, relative).open("xb") as dest:
                created.append((path, content))
                dest.write(content)
            if path.read_bytes() != content:
                raise ValueError("Read-back failed · " + relative)
    except BaseException:
        for path, content in reversed(created):
            if not path.is_symlink() and path.is_file() and path.read_bytes() == content:
                path.unlink()
        raise


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--root", type=Path, required=True, help="existing project directory")
    parser.add_argument("--client", choices=CLIENTS, required=True)
    parser.add_argument("--coexist", action="store_true", help="use a separate project-memory-v04 name")
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--check-entry", action="store_true",
                        help="check the current client's project rules without changing the project")
    action.add_argument("--entry-only", action="store_true",
                        help="add just a missing guide or rule for the installed skill")
    parser.add_argument("--once", action="store_true",
                        help="with --check-entry, remember the first offer in the user cache")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--guide", dest="entry", action="store_const", const="guide",
                      help="use a missing root AGENTS.md, CLAUDE.md or GEMINI.md as the entry")
    mode.add_argument("--skill-only", dest="entry", action="store_const", const="skill-only",
                      help="install only skill files, without the default Claude project rule")
    parser.set_defaults(entry="auto")
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--expect", metavar="ID")
    args = parser.parse_args()
    if args.once and not args.check_entry:
        parser.error("Use --once with --check-entry")
    if args.check_entry and (args.entry != "auto" or args.apply or args.expect is not None):
        parser.error("Check project rules separately from installation")
    if args.entry_only:
        if args.entry == "skill-only":
            parser.error("--entry-only cannot be combined with --skill-only")
        if args.client != "claude":
            args.entry = "guide"
    if args.apply != (args.expect is not None):
        parser.error("Use --apply --expect ID together")
    root = args.root.resolve(strict=True)
    if not root.is_dir() or root == Path.home() or root == root.parent or root.is_relative_to(SOURCE):
        raise ValueError("Choose a project folder outside the skill and user configuration")
    prefix, _ = CLIENTS[args.client]
    name = ALIAS if args.coexist else NAME
    if args.check_entry:
        status, where = entry_status(root, args.client, name)
        if args.once and status in ("missing", "merge") and not first_offer(root, args.client):
            status = "seen"
        print(status + " · " + where)
        return
    folder = f"{prefix}/skills/{name}"
    checked_path(root, prefix + "/skills")
    # Entry-only requests use the exact installation, not an inventory of other projects.
    found = [] if args.entry_only else inventory(root, args.client)
    for _, path, v in found:
        print("Detected · " + path + " · " + v)
    bundle = runtime(name)
    files = {folder + "/" + f: data for f, data in bundle.items()}
    target = root / folder
    if args.entry_only:
        # Skills CLI may link the Claude installation to the same project's .agents copy.
        if args.client == "claude" and target.is_symlink():
            canonical = checked_path(root, f".agents/skills/{name}")
            if target.resolve(strict=True) != canonical:
                raise ValueError("Expected a project-local skill link")
            target = canonical
        if not target.is_symlink() and not target.exists() and global_source(args.client, name):
            folder = None
        elif (target.is_symlink() or not target.is_dir() or
              any(checked_path(target, f).read_bytes() != data for f, data in bundle.items())):
            raise ValueError("Expected a matching installed skill before adding instructions")
        files.clear()
        status, where = entry_status(root, args.client, name)
        if status == "ready":
            print("Project instructions already present · " + where + "\nNo changes")
            return
        if status == "review" or where == "AGENTS.override.md":
            raise ValueError("Review existing instructions · " + where)
    else:
        identical = (target.is_dir() and not target.is_symlink()
                     and all(not f.is_symlink() and (f.is_dir() or f.relative_to(root).as_posix() in files)
                             for f in target.rglob("*"))
                     and all((root / f).is_file() and (root / f).read_bytes() == data for f, data in files.items()))
        if any(n == name and (where != folder or not identical) for n, where, _ in found):
            hint = "Use --coexist for an isolated local name." if name == NAME else "Choose a clean project."
            raise ValueError("Name conflict · no changes. " + hint)
        if identical:
            files.clear()
            print("Runtime already matches")
    location = folder + "/SKILL.md" if folder else "global skill"
    print(f"Candidate · {args.client} · {version(SOURCE)} · {location}")
    plan_entry(root, args.client, folder, name, args.entry, files)
    if not files:
        print("No changes")
        return
    digest = hashlib.sha256(os.fsencode(root) + b"\0" + json.dumps(
        [args.client, args.entry, args.entry_only, version(SOURCE), found]).encode())
    if args.entry_only:
        for content in bundle.values():
            digest.update(hashlib.sha256(content).digest())
    for path, content in files.items():
        digest.update(path.encode() + b"\0" + hashlib.sha256(content).digest())
    if not args.apply:
        print("Preview only\n" + "\n".join(files))
        print("Apply after review · --apply --expect " + digest.hexdigest())
        return
    if args.expect != digest.hexdigest():
        raise ValueError("Install plan changed · preview again")
    create(root, files)
    installed = next(iter(files)) if args.entry_only else folder
    print("Installed and verified · " + installed + " · " + version(SOURCE))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError) as error:
        print(f"project-memory · {error}", file=sys.stderr)
        sys.exit(2)
