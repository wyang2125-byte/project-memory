#!/usr/bin/env python3
"""Preview or create a project-local Project Memory installation. Python 3.9+."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import sys

SOURCE = Path(__file__).resolve().parents[1]
NAME = "project-memory"
ALIAS = "project-memory-v04"
FILES = ("SKILL.md", "agents/openai.yaml", "scripts/project_memory.py", "scripts/install.py",
         "scripts/update_notice.py",
         "references/design.md", "references/format.md", "references/usage.md",
         "references/verification.md")
CLIENTS = {"codex": (".agents", "AGENTS.md"), "claude": (".claude", "CLAUDE.md")}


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


def locations(root, client):
    prefix = CLIENTS[client][0]
    paths = [(root / prefix / "skills", prefix + "/skills")]
    for parent in root.parents:
        if parent == Path.home():
            break
        paths.append((parent / prefix / "skills", "ancestor-%d/%s/skills" % (len(paths), prefix)))
        if (root / ".git").exists() or (parent / ".git").exists():
            break
    if client == "codex":
        paths.append((Path.home() / ".agents/skills", "~/.agents/skills"))
        default = Path.home() / ".codex"
        paths.append((Path(os.getenv("CODEX_HOME") or default) / "skills", "CODEX_HOME/skills"))
    else:
        default = Path.home() / ".claude"
        paths.append((Path(os.getenv("CLAUDE_CONFIG_DIR") or default) / "skills", "CLAUDE_CONFIG_DIR/skills"))
    return paths


def inventory(root, client):
    found = []
    for parent, display in locations(root, client):
        for name in (NAME, ALIAS):
            folder = parent / name
            if folder.exists() or folder.is_symlink():
                found.append((name, display + "/" + name, version(folder)))
    return found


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
    """Identify the local skill before the agent starts looking for project facts."""
    path = f"./{folder}/SKILL.md"
    if client == "claude":
        action = (f'First tool call must be Skill(skill="{name}"). '
                  f'If the Skill tool is unavailable, Read `{path}` first. '
                  'For project context, call Read on `./MEMORY.md` after Skill. The skill contains no project text.\n'
                  '问反馈现状或是否收齐时，读完 MEMORY.md 后，下一步必须用 Read 打开对应的获准来源，再作答。'
                  '用本次读到的相关原句说明结论。只说证据覆盖的人和事项，其他人进度未知。只有旧记录时说明目前未知。\n'
                  '只提意见时按原编号简述改动与保留项。要整稿时，取齐该版原句后直接交新版，首行带上原有用途和权限限制。'
                  '保留未改的原句，不补地点、日期或理由。'
                  '只读答复不要声称已记录、已更新或已保存。')
    else:
        action = f"先读取本项目的 `${name}` 正文 `{path}`。"
    return f"""# Project Memory · {version(SOURCE)}

用户接着讨论、直接提修改意见、问原来某条的理由时，哪怕只有一句话、没有贴原文或点名文件，也先接手本项目，再回答。沿用调研、查反馈与许可、核实矛盾、建档维护时同样启用。独立任务、只处理给定文字、明确不查项目时跳过，不加载也不读项目资料。
{action}
先加载再取材料，已有同版原文就复用。改稿前核对展示版、原编号、改动和保留项。缺原句只补读对应获准材料，仍缺就说明缺口，不能捏造整稿。问原因只答原理由。问当前反馈先查获准的对应记录，提纲不查无关来源。
把用途限制写进成品。保留原文中日期所指事件和结论的确定程度。保留机器人自己的记忆。预览不写，授权维护才保存。改稿新增的解释仅作待审观点，不写成既有事实。意愿和计划不能证明完成或批准。
"""


def checked_path(root, relative):
    current = root
    for part in Path(relative).parts:
        current = current / part
        if current.is_symlink():
            raise ValueError("Keep symlinks unchanged · " + relative)
    return current


def plan_entry(root, client, folder, name, mode, files):
    """Offer one local loading hint without replacing a project's own instructions."""
    if mode == "skill-only" or (client == "codex" and mode == "auto"):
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
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--guide", dest="entry", action="store_const", const="guide",
                      help="use a missing root AGENTS.md or CLAUDE.md as the entry")
    mode.add_argument("--skill-only", dest="entry", action="store_const", const="skill-only",
                      help="install only skill files, without the default Claude project rule")
    parser.set_defaults(entry="auto")
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--expect", metavar="ID")
    args = parser.parse_args()
    if args.apply != (args.expect is not None):
        parser.error("Use --apply --expect ID together")
    root = args.root.resolve(strict=True)
    if not root.is_dir() or root == Path.home() or root == root.parent or root.is_relative_to(SOURCE):
        raise ValueError("Choose a project folder outside the skill and user configuration")
    prefix, _ = CLIENTS[args.client]
    name = ALIAS if args.coexist else NAME
    folder = f"{prefix}/skills/{name}"
    checked_path(root, prefix + "/skills")
    found = inventory(root, args.client)
    for _, path, v in found:
        print("Detected · " + path + " · " + v)
    print(f"Candidate · {args.client} · {version(SOURCE)} · {folder}/SKILL.md")
    files = {folder + "/" + f: data for f, data in runtime(name).items()}
    target = root / folder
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
    plan_entry(root, args.client, folder, name, args.entry, files)
    if not files:
        print("No changes")
        return
    digest = hashlib.sha256(os.fsencode(root) + b"\0" + json.dumps([args.entry, found]).encode())
    for path, content in files.items():
        digest.update(path.encode() + b"\0" + hashlib.sha256(content).digest())
    if not args.apply:
        print("Preview only\n" + "\n".join(files))
        print("Apply after review · --apply --expect " + digest.hexdigest())
        return
    if args.expect != digest.hexdigest():
        raise ValueError("Install plan changed · preview again")
    create(root, files)
    print("Installed and verified · " + folder + " · " + version(SOURCE))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError) as error:
        print(f"project-memory · {error}", file=sys.stderr)
        sys.exit(2)
