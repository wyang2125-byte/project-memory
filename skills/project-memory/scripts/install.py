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


def entry(folder, name):
    return f"""# Project Memory · {version(SOURCE)}

涉及建档、项目接手、沿用调研、核对资料或更新记录，先用 Read 或 cat 直接读 ./{folder}/SKILL.md，再按需读取 ./MEMORY.md。只使用 {name}。禁止在父目录或技能目录搜索项目资料。
项目工具前缀为 python3 -B {folder}/scripts/project_memory.py --root . 。只读接手有未回信时核对相关收件记录。只依据已提供的事实。
先看建档内容就只给六项预览，不写文件。只讨论过目标不能认定已有初稿、已开始执行或新增发布条件。已明确要求保存时直接走工具预览、应用、检查。首次用 --init 传项目事实，记录进展用 --update，撤回决定用 --withdraw。勿直接编辑代替。没有实际工具的 Saved 回执，不得声称已保存。
无关请求无需调用，也无需打开项目文件。
"""


def checked_path(root, relative):
    current = root
    for part in Path(relative).parts:
        current = current / part
        if current.is_symlink():
            raise ValueError("Keep symlinks unchanged · " + relative)
    return current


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
    parser.add_argument("--guide", action="store_true", help="also create a missing project entry guide")
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--expect", metavar="ID")
    args = parser.parse_args()
    if args.apply != (args.expect is not None):
        parser.error("Use --apply --expect ID together")
    root = args.root.resolve(strict=True)
    if not root.is_dir() or root == Path.home() or root == root.parent or root.is_relative_to(SOURCE):
        raise ValueError("Choose a project folder outside the skill and user configuration")
    prefix, guide = CLIENTS[args.client]
    name = ALIAS if args.coexist else NAME
    folder = f"{prefix}/skills/{name}"
    checked_path(root, prefix + "/skills")
    if (root / guide).is_symlink() and args.guide:
        raise ValueError("Keep existing guide symlink unchanged")
    found = inventory(root, args.client)
    for _, path, v in found:
        print("Detected · " + path + " · " + v)
    print(f"Candidate · {args.client} · {version(SOURCE)} · {folder}/SKILL.md")
    files = {folder + "/" + f: data for f, data in runtime(name).items()}
    snippet = entry(folder, name).encode()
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
    if args.guide:
        guide_path = checked_path(root, guide)
        if guide_path.exists():
            if not guide_path.is_file() or guide_path.read_bytes() != snippet:
                print(snippet.decode())
                raise ValueError("Existing guide preserved · review the proposed lines separately")
        else:
            files[guide] = snippet
    if not files:
        print("No changes")
        return
    digest = hashlib.sha256(os.fsencode(root) + b"\0" + json.dumps(found).encode())
    for path, content in files.items():
        digest.update(path.encode() + b"\0" + hashlib.sha256(content).digest())
    if not args.apply:
        print("Preview only\n" + "\n".join(files))
        if args.guide:
            print(snippet.decode())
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
