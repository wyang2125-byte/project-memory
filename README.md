# Project Memory

**Let each AI do what it does best—and make every handoff effortless.**

**Pick up cleanly · Reuse what works · Edit precisely**

[简体中文](README.zh-CN.md) · [Download the dev.9 Skill](https://codeload.github.com/wyang2125-byte/project-memory/zip/b3f53681f24189c93c48f940cf6e89cdc6e77287) · [Documentation (Chinese)](https://github.com/wyang2125-byte/project-memory/blob/b3f53681f24189c93c48f940cf6e89cdc6e77287/docs/skill-v0.4.md) · [MIT License](LICENSE)

## 1. Why We Built This

AI is moving faster than ever.

New, capable models keep arriving, each with its own strengths. Without even realizing it, many of us have started matching different models to different parts of our work.

Here’s one way you might divide up the work on a research report.

| Model | Role |
| --- | --- |
| DeepSeek | Gathering and organizing source material at low cost |
| GPT | Data analysis, math, and structured reasoning |
| Claude | Reading long documents and cross-checking conclusions |
| Gemini | Tightening structure and polishing the final prose |

Everyone has their own setup, and model strengths will keep shifting over time.

With tools like Orca, Multica, and T3 making it easier to run multiple AI agents side by side, more and more people will coordinate several AIs across a single task—or an entire long-running project.

We want to hand the right piece of work to the right AI at the right time.

In practice, though, that creates a frustrating bottleneck.

**AIs are getting better at splitting the work—so why is the burden of handing it off still on you?**

## 2. Where Things Break Down

If you use AI for complex or long-running projects, these moments will probably feel familiar.

### The longer you chat, the “dumber” it seems to get

At the start of a conversation, the AI is sharp, accurate, and genuinely helpful.

As the thread stretches on, it starts forgetting earlier requirements, mixing up settled conclusions, and re-suggesting ideas you already ruled out.

Because of context limits and silent compression, even sticking with a single model can leave gaps in continuity. You want to open a fresh thread, but you hate losing everything you’ve built up so far.

### Switch to another AI, and you’re back at square one

Yesterday, you spent hours with GPT researching, weighing options, and locking in a direction.

Today, you want Claude to audit the findings and Gemini to polish the draft.

Before either of them can help, you find yourself answering the same questions all over again.

- What are we trying to build or figure out?
- What’s already done?
- Which sources were checked, and which conclusions can we trust as-is?
- Why did we choose this approach?
- Which ideas were already rejected?
- What happens next?

Every time you switch assistants, you pay that briefing tax again. Even without switching tools, changing models or adjusting reasoning depth can force you to re-explain and re-verify the same context.

### Paying twice for work that’s already done

The previous AI already read through the files, crunched the numbers, and laid out the analysis.

You only asked the next AI to turn those findings into an outline—yet it reopens every file, re-runs the analysis from scratch, and comes back with a conflicting take.

Or you say, “Revise the second point from the last version,” and it grabs the wrong draft—quietly rewriting sections you had already signed off on.

All that rework burns time, attention, and tokens. Worse, even after paying for it twice, the output still isn’t what you asked for.

**You brought AI in to save time—only to spend your time helping AI remember what you already did.**

That’s why we built Project Memory.

A single Skill won’t erase the differences between models or break past their context limits. What it *can* do is give your work a simple, portable memory layer—cutting down repetitive briefings and making handoffs between AIs feel natural.

## 3. How It Works

**Keep the memory with the project.**

Each project gets its own memory—maintained by your AI with your permission, and stored as plain Markdown files right inside the project directory.

Whichever tool or model you open next, as long as it can read that memory, it has a solid starting point to pick up the work.

### What’s inside project memory?

| Memory Layer | What It Tracks |
| --- | --- |
| Project Memory | What we’re doing and what the end goal is |
| Working Memory | What’s finished and where things currently stand |
| Discussion Memory | Options explored so far and the feedback you’ve given |
| Decision Memory | What was finally chosen—and why |
| Knowledge Memory | Reusable findings, verified facts, and lessons learned |

Your AI organizes and updates these notes as the project evolves. You can read, edit, or move them anytime.

### Three things we aim to get right

#### Pick up cleanly

Bring in a new AI and it can immediately follow the thread—what’s been done, why decisions were made, what’s still open, and which version of the draft you’re talking about.

> Pick up where we left off yesterday.

#### Reuse what works

Let past effort keep paying off. Completed research, verified numbers, and settled conclusions can be reused within their valid scope—only going back to raw sources when data changes, conflicts appear, or a claim needs fresh verification.

> Based on our last round of research, draft an outline for an internal briefing.

#### Edit precisely

Keeping track of versions, past feedback, and the reasoning behind decisions helps your AI understand exactly what you want to change—and what to leave alone.

> On the proposal from last time, update point #2 with what we just discussed and keep the rest unchanged.

A new assistant can use your saved records to find the right draft and the discussion behind it. To edit the wording, it also needs access to that version of the draft.

### A full handoff in action

```text
      DeepSeek gathers sources
                 ↓
       GPT analyzes & reasons
                 ↓
     Claude cross-checks findings
                 ↓
      Gemini polishes the draft
                 ↓
      You review & give feedback
```

At every stage, each AI can read the same project memory and, with your permission, update it as the work progresses.

Platforms like Orca and Multica handle running and scheduling agents. Project Memory helps those agents actually understand the project, inherit prior work, and carry it forward.

Even if you only use one AI, project memory lets you open a clean thread, switch models, or return weeks later without starting from scratch.

### Why Markdown?

- **Simple.** Plain text files—no database, no background server, no setup overhead.
- **Transparent.** You can see what the AI has saved in your project memory and fix anything that looks off.
- **Portable.** Move between devices, tools, or models, and your memory moves with the folder.
- **Yours.** You control the files—what gets saved and when it gets updated is always up to you.

## 4. Getting Started

### Option 1 · Install the Skill (Recommended)

You can install the current development build, **`0.4.0-dev.9`**, in your project for **Codex**, **Claude Code**, or **Google Antigravity**.

#### Step 1. Download and install

[Download the Project Memory Skill](https://codeload.github.com/wyang2125-byte/project-memory/zip/b3f53681f24189c93c48f940cf6e89cdc6e77287) and unzip it. Open a terminal in the extracted folder. You’ll need Python 3.9 or later.

Replace `../my-project` with the path to your existing project. Run **one** of the following commands to preview what the installer will add.

```bash
# Codex
python3 -B skills/project-memory/scripts/install.py --client codex --root "../my-project" --guide

# Claude Code
python3 -B skills/project-memory/scripts/install.py --client claude --root "../my-project"

# Google Antigravity
python3 -B skills/project-memory/scripts/install.py --client codex --root "../my-project" --skill-only
```

**Using Antigravity?** Antigravity and Codex share the same project skill directory, `.agents/skills/`. In dev.9, `--client codex` selects that directory and `--skill-only` leaves your project instructions alone. If you already have Project Memory in the project or in Antigravity’s global skills, check the location and version. You only need one copy of the same build.

Review the files and paths in the preview. To install, append `--apply --expect` and the preview ID shown by the installer to your original command, then run it again.

[Read the full installation guide (Chinese)](https://github.com/wyang2125-byte/project-memory/blob/b3f53681f24189c93c48f940cf6e89cdc6e77287/docs/skill-v0.4.md#安装到一个项目)

#### Step 2. Initialize your project memory

Open a new chat in your project and ask your AI for a preview.

> Use Project Memory to review the current project files and progress, and draft a project memory preview for me first.

Once the preview looks right, give it permission to save. If your project already has a `MEMORY.md`, you can pick up where you left off.

If your assistant doesn’t select the Skill automatically, enter `$project-memory` in Codex or `/project-memory` in Claude Code or the Antigravity CLI, followed by your request.

We tested the Skill in Antigravity CLI 1.6.4 with the [fictional Tides exhibition](https://github.com/wyang2125-byte/project-memory/blob/b3f53681f24189c93c48f940cf6e89cdc6e77287/examples/skill/exhibition/MEMORY.md) included in the download. To try it, copy `examples/skill/exhibition/` to a separate folder, use that folder as the target in step 1 and open it in Antigravity.

> /project-memory What was the second point in the draft we showed the curator? Why did we suggest it?

#### Step 3. Work as you normally would

Brainstorm, research, draft, revise, and make decisions like usual. Whenever you hit a milestone or lock in a key decision, ask your AI to update the memory.

> We’ve finalized today’s approach—record the decision and why we chose it in project memory.

#### Step 4. Hand off to another AI

Give the next assistant access to the same project memory and any supporting files it needs. If you switch devices or platforms, bring the relevant drafts and records along and keep their relative paths intact.

> Read the project memory and pick up where we left off.

That’s it.

### Option 2 · Use the Prompt Directly

If you mainly use AI in a browser or mobile app, you can use the standalone prompt.

[English Prompt (v0.3)](prompts/en.md) · [中文提示词](prompts/zh-CN.md)

Send the prompt to your AI to generate a structured project memory. Save the Markdown yourself, then share it with the next AI along with any source material it needs.

### Good to Know

- The Skill is read-only by default—updating memory always requires your approval and file write permissions.
- Closing a chat will not automatically save progress.
- Whether the Skill triggers automatically depends on the client and model.
- Project memory helps cut down rework, though actual time and token savings vary by task.
- Important facts and key decisions still need human review. Keep private project records and sensitive material out of this public repository.

[Command reference (Chinese)](https://github.com/wyang2125-byte/project-memory/blob/b3f53681f24189c93c48f940cf6e89cdc6e77287/skills/project-memory/references/usage.md) · [Evidence review](https://github.com/wyang2125-byte/project-memory/blob/b3f53681f24189c93c48f940cf6e89cdc6e77287/skills/project-memory/references/verification.md) · [Pre-release regression tests](tests/regression/README.md)

---

**AI will keep evolving, and we’ll keep moving to tools that fit us better.**

**Every switch should build on the work you’ve already done without making you start over.**
