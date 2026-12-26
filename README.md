# Project Memory

[简体中文](README.zh-CN.md) · [Download dev.9 source](https://codeload.github.com/wyang2125-byte/project-memory/zip/b3f53681f24189c93c48f940cf6e89cdc6e77287) · [View the Skill](https://github.com/wyang2125-byte/project-memory/blob/b3f53681f24189c93c48f940cf6e89cdc6e77287/skills/project-memory/SKILL.md) · [MIT license](LICENSE)

**Switch AI assistants and pick up where you left off.**

Project Memory is an AI Skill for long-running projects. With your permission, Codex or Claude Code records your progress, decisions and reasoning in Markdown files you control. After a model switch or context compression, the next assistant can read `MEMORY.md` and build on the work you’ve already done.

> **Current development build `0.4.0-dev.9`** · The Skill and installer live on [`dev/v0.4`](https://github.com/wyang2125-byte/project-memory/tree/dev/v0.4). The download above is pinned to dev.9 so collaborators can use the same build.

## Which “second point” did you mean?

> What was the second point in the version we showed the curator? Why did we suggest it?

In the fictional [Tides exhibition project](https://github.com/wyang2125-byte/project-memory/blob/b3f53681f24189c93c48f940cf6e89cdc6e77287/examples/skill/exhibition/MEMORY.md), the second point was to **add an information desk in the west hall** to help first-time visitors find their way. The team later moved it to the top of an internal draft. The handoff preserves the order the curator saw, so a new assistant can find the right item.

Now ask “Have both volunteers replied?” The handoff still lists one reply as pending. The [walkthrough notes](https://github.com/wyang2125-byte/project-memory/blob/b3f53681f24189c93c48f940cf6e89cdc6e77287/examples/skill/exhibition/notes/walk.md) contain a later reply from the second volunteer, who visited only the west hall. **Both volunteers replied. The route from the east hall to the west hall still needs checking.**

## Use it in your project

| Try asking | How the assistant picks up the work |
| --- | --- |
| “Turn our research into an internal outline.” | Reuse the findings and keep the limits on who or what the sample represents. Check the relevant source if figures conflict or a new claim needs support. |
| “Change only the second point. Keep the rest.” | Find the wording and numbering you saw. Flag gaps if the original text is missing. |
| “Save this explanation as an idea for discussion.” | Link the idea to the version of the evidence it draws on. Keep the original findings intact. |
| “Save our progress for today.” | Keep the decisions, reasons and open tasks. Check versions and preview changes before saving what you authorized. |

You control the Markdown and source files. When switching devices or platforms, give the next assistant access to the latest handoff and the files the task needs. Keep their relative paths intact. The Skill defaults to read-only use. Saving requires your permission and write access. Ask for an update at a milestone. Closing a chat won’t automatically save your progress.

## Try dev.9

### Explore a sample

[Download the source archive](https://codeload.github.com/wyang2125-byte/project-memory/zip/b3f53681f24189c93c48f940cf6e89cdc6e77287), unzip it and run these commands from the repository root with Python 3.9 or later. They use the standard library and only read local files. The sample records are in Chinese.

```sh
python3 -B skills/project-memory/scripts/project_memory.py --root examples/skill/exhibition --discussion guide-1 --point 2
python3 -B skills/project-memory/scripts/project_memory.py --root examples/skill/exhibition --changes notes/walk.md
```

The first command retrieves the second point and its rationale. The second shows feedback received since the last check.

### Install in one project

From the same directory, replace `../my-project` with the path to an existing project. Choose the command for your client to preview the installation.

```sh
# Codex
python3 -B skills/project-memory/scripts/install.py --client codex --root "../my-project" --guide

# Claude Code
python3 -B skills/project-memory/scripts/install.py --client claude --root "../my-project"
```

1. Review the paths and files. To install, rerun the same command with the exact `--apply --expect` arguments and preview ID printed by the installer. If you already have this Skill or a project guide, see the [installation options (Chinese)](https://github.com/wyang2125-byte/project-memory/blob/b3f53681f24189c93c48f940cf6e89cdc6e77287/docs/skill-v0.4.md#安装到一个项目).
2. Open a fresh chat in the target project. For a new handoff, ask “Draft a handoff from the project files. Show me a preview before saving.” Review it, then ask the assistant to save it. If you already have a handoff, try “Pick up where we left off.”
3. Automatic selection depends on your client and model. You can invoke the Skill explicitly with `$project-memory` in Codex or `/project-memory` in Claude Code.

**Before saving**, check the draft version, who said what, which event each date refers to, and what was authorized. The helper checks structure and versions. You still need to verify the facts. Keep your private project memory and sensitive files out of this public repository.

## Chat without file access

Use the [v0.3 prompt](prompts/en.md) in a regular chat. Paste the [stargazing example](examples/en/MEMORY.md) into a fresh conversation and ask “Why did we postpone publication?” When working on your own project, save the updated Markdown yourself.

[Command reference (Chinese)](https://github.com/wyang2125-byte/project-memory/blob/b3f53681f24189c93c48f940cf6e89cdc6e77287/skills/project-memory/references/usage.md) · [Evidence review](https://github.com/wyang2125-byte/project-memory/blob/b3f53681f24189c93c48f940cf6e89cdc6e77287/skills/project-memory/references/verification.md) · [Pre-release regression tests](tests/regression/README.md)
