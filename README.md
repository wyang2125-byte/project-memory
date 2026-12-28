# Project Memory

**Let each AI do what it does best—and make every handoff effortless.**

**Pick up cleanly · Reuse what works · Edit precisely**

[简体中文](README.zh-CN.md) · [Quick install](#step-1-download-and-install) · [Documentation (Chinese)](https://github.com/wyang2125-byte/project-memory/blob/b3f53681f24189c93c48f940cf6e89cdc6e77287/docs/skill-v0.4.md) · [MIT License](LICENSE)

## 1. Why We Built This

AI is moving faster than ever.

New, capable models keep arriving, each with its own strengths. Without even realizing it, many of us have started matching different models to different parts of our work.

When putting together a research report, for example, your workflow might look something like this:

| Model | Role |
|---|---|
| DeepSeek | Gathering and organizing source material at low cost |
| GPT | Data analysis, math, and structured reasoning |
| Claude | Reading long documents and cross-checking conclusions |
| Gemini | Tightening structure and polishing the final prose |

Everyone has their own setup, and model strengths will keep shifting over time.

With tools like Orca, Multica, and T3 making it easier to run multiple AI agents side by side, more and more people will coordinate several AIs across a single task—or an entire long-running project.

The goal is simple: hand the right piece of work to the right AI at the right time.

In practice, though, that creates a frustrating bottleneck.

**AIs are getting better at splitting the work—so why is the burden of handing it off still on you?**

## 2. Where Things Break Down

If you use AI for complex or long-running projects, these moments will probably feel familiar.

### The longer you chat, the "dumber" it seems to get

At the start of a conversation, the AI is sharp, accurate, and genuinely helpful.

As the thread stretches on, it starts forgetting earlier requirements, mixing up settled conclusions, and re-suggesting ideas you already ruled out.

Because of context limits and silent compression, even sticking with a single model can leave gaps in continuity. You want to open a fresh thread, but you hate losing everything you’ve built up so far.

### Switch to another AI, and you’re back at square one

Yesterday, you spent hours with GPT researching, weighing options, and locking in a direction.

Today, you want Claude to audit the findings and Gemini to polish the draft.

Before either of them can help, you have to explain the whole project all over again:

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

Or you say, "Revise the second point from the last version," and it grabs the wrong draft—quietly rewriting sections you had already signed off on.

All that rework burns time, attention, and tokens. Worse, even after paying for it twice, the output still isn't what you asked for.

**You brought AI in to save time—only to spend your time helping AI remember what you already did.**

That’s why we built Project Memory.

A single Skill won’t erase the differences between models or break past their context limits. What it *can* do is give your work a simple, portable memory layer—cutting down repetitive briefings and making handoffs between AIs feel natural.

## 3. How It Works

The idea behind Project Memory is straightforward:

**Keep the memory with the project.**

Each project gets its own memory—maintained by your AI with your permission, and stored as plain Markdown files right inside the project directory.

Whichever tool or model you open next, as long as it can read that memory, it has a solid starting point to pick up the work.

### What’s inside project memory?

| Memory Layer | What It Tracks |
|---|---|
| Project Memory | What we’re doing and what the end goal is |
| Working Memory | What’s finished and where things currently stand |
| Discussion Memory | Options explored so far and the feedback you’ve given |
| Decision Memory | What was finally chosen—and why |
| Knowledge Memory | Reusable findings, verified facts, and lessons learned |

Your AI organizes and updates these notes as the project evolves. You can read, edit, or move them anytime.

### Three things we aim to get right

#### Pick up cleanly

Bring in a new AI and it can immediately follow the thread—what’s been done, why decisions were made, what’s still open, and which version of the draft you’re talking about.

You can simply say:

> Pick up where we left off yesterday.

#### Reuse what works

Let past effort keep paying off. Completed research, verified numbers, and settled conclusions can be reused within their valid scope—only going back to raw sources when data changes, conflicts appear, or a claim needs fresh verification.

You can simply say:

> Based on our last round of research, draft an outline for an internal briefing.

#### Edit precisely

By keeping track of versions, past feedback, and the reasoning behind decisions, your AI knows exactly what you want to change—and what to leave alone.

You can simply say:

> On the proposal from last time, update point #2 with what we just discussed and keep the rest unchanged.

Even with a different assistant, it can locate the right draft and context from your saved records.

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

````

At every stage, each AI reads from the same project memory and—once you approve—updates it with new progress.

Platforms like Orca and Multica handle running and scheduling agents. Project Memory helps those agents actually understand the project, inherit prior work, and carry it forward.

Even if you only use one AI, project memory lets you open a clean thread, switch models, or return weeks later without starting from scratch.

### Why Markdown?

- **Simple.** Plain text files—no database, no background server, no setup overhead.
- **Transparent.** You can see everything the AI remembers and fix anything that looks off.
- **Portable.** Move between devices, tools, or models, and your memory moves with the folder.
- **Yours.** You control the files—what gets saved and when it gets updated is always up to you.

## 4. Getting Started

### Option 1 · Install the Skill (Recommended)

The development build in this folder, **`0.4.0-dev.15`**, supports **Codex, Claude Code, and Antigravity**. Quick install uses the default GitHub branch. Check the installed version for feature availability.

#### Step 1. Download and install

Open a terminal **in your project folder** and run the command below. You’ll need [Node.js](https://nodejs.org/) 22.20 or later and Git.

```sh
npx skills add wyang2125-byte/project-memory
```

1. If prompted, let `npx` download `skills`. Choose **Project** to install in the current folder.
2. **Universal** covers Codex and Antigravity. If you use Claude Code, make sure **Claude Code** is also selected. Press Space to toggle a selection and Enter to confirm.
3. If asked for an installation method, choose **Symlink**. Review the location and confirm. You can skip any offers to install other skills.

If you already have a skill named `project-memory`, check its location and version first to avoid overwriting local changes. The bundled scripts require Python 3.9 or later.

<details>
<summary>Install manually or pin dev.9</summary>

Download the [current source](https://codeload.github.com/wyang2125-byte/project-memory/zip/refs/heads/main) or the [pinned dev.9 archive](https://codeload.github.com/wyang2125-byte/project-memory/zip/b3f53681f24189c93c48f940cf6e89cdc6e77287). Unzip it and open a terminal in the extracted folder. Replace `../my-project` with the path to your existing project and run one command to preview the installation.

```sh
# Codex
python3 -B skills/project-memory/scripts/install.py --client codex --root "../my-project" --guide

# Claude Code
python3 -B skills/project-memory/scripts/install.py --client claude --root "../my-project"

# Antigravity
python3 -B skills/project-memory/scripts/install.py --client codex --root "../my-project" --skill-only
```

Review the preview. Append `--apply --expect` and the preview ID shown by the installer to your original command, then run it again.

The quick install records the version in `skills-lock.json`. The manual installer can also add a project guide for Codex or a project rule for Claude Code. Codex and Antigravity share `.agents/skills/`, so one copy per project serves both. See the [installation guide (Chinese)](https://github.com/wyang2125-byte/project-memory/blob/b3f53681f24189c93c48f940cf6e89cdc6e77287/docs/skill-v0.4.md#安装到一个项目).

</details>

#### Step 2. Initialize your project memory

Start a new chat in your project. Type the command for your client, followed by your request.

| Client | Command |
| --- | --- |
| Codex | `$project-memory` |
| Claude Code | `/project-memory` |
| Antigravity CLI | `/project-memory` |

> Review the project files and our progress so far. Show me a draft of the project memory before saving it.

Once the preview looks right, give your assistant permission to save it. If your project already has a `MEMORY.md`, you can pick up where you left off.

Starting with dev.12, the skill asks the assistant to check for a project rule on first use. If one is missing, the assistant should answer your request first and ask whether to add a rule. You can decline and keep working. Adding a rule requires your permission and preserves existing instructions. With permission to write to the user cache, the script offers setup once per project and client. In read-only sessions the assistant may ask again in a new chat.

Try saying “Continue” in a fresh chat. Automatic selection still depends on the client and model. Claude Code sometimes checks for a rule but skips the question. If you see no prompt, invoke the skill explicitly and ask it to check for a [project rule](skills/project-memory/references/usage.md#可选的项目入口) and preview a missing one without saving it.

Want to try it first? Copy the entire [fictional Tides exhibition folder](https://github.com/wyang2125-byte/project-memory/tree/b3f53681f24189c93c48f940cf6e89cdc6e77287/examples/skill/exhibition) out of the dev.9 archive, run step 1 in that folder, and ask your assistant a question.

> What was the second point in the draft we showed the curator? Why did we suggest it?

#### Step 3. Work as you normally would

Brainstorm, research, draft, revise, and make decisions like usual. Whenever you hit a milestone or lock in a key decision, ask your AI to update the memory.

> We’ve finalized today’s approach—record the decision and why we chose it in project memory.

For a long conversation, you can give the assistant permission to keep progress current.

> You may maintain MEMORY.md during this chat. Update it when decisions change or you deliver work. Keep other files read-only.

With dev.15, agents in the same project can [link handoffs](skills/project-memory/references/format.md) across roles. If a source changes, review the affected task before saving or delivering. Links work within one v1 index. Separate checkouts still follow the project’s own workflow. Single-page projects need no setup.

In Git projects, the assistant [asks about committing](skills/project-memory/references/format.md#commit-reminder-defaults) when this task has a shareable milestone ready. It skips discussions, lookups and private memory updates. For handoffs through a branch, it flags local changes that another worktree cannot see in the commit history. The skill never commits or pushes automatically.

Starting with dev.13, the skill asks the assistant to check the draft against the handoff before replying. With permission, it marks the draft as prepared and removes just the matching to-do. Discussion and repeat requests with no changes need no write. After an interruption, the actual reply or a receipt can establish delivery. This depends on the client and model. The skill has no background listener. Existing handoffs and project rules still work. See [delivery and maintenance](skills/project-memory/references/usage.md#从已有工作接着交付).

#### Step 4. Hand off to another AI

Give the next assistant access to the same project memory and any supporting files it needs. If you switch devices or platforms, bring the relevant drafts and records along and keep their relative paths intact.

> Pick up where we left off. Which version are we using now? What changed since the handoff? Briefly cite what you checked.

In dev.15, the assistant [chooses how much to read](skills/project-memory/references/format.md#reading-and-checking) based on the tools and permissions available. If it can run an authorized query directly, it starts with a summary or a specific item. With file tools alone, it reads the current handoff in sections, then looks up relevant limits, role updates, originals and receipts. Permission checks include later corrections and withdrawals. Whole-page readers still work. The skill cannot intercept files a client loads automatically.

The helper reads selected files locally, folds long links in the summary and keeps recognized restrictions visible. It flags older handoffs, mismatches with a recorded local commit and additions to a selected inbox. Check the relevant sources before reporting current status. Read-only queries leave the handoff untouched.

#### Keeping Project Memory up to date

Choose **Watch → Custom → Releases** on GitHub to get [release announcements](https://github.com/wyang2125-byte/project-memory/releases). **You decide when to upgrade.**

If you used the quick install for dev.9, you’ll need to start the first upgrade yourself. Starting with dev.10, your assistant can let you know about updates when you resume a project. You can also ask for a check at any time.

> Check for updates to Project Memory in this project. Tell me what changed and wait for my approval before upgrading.

<details>
<summary>Terminal commands and reminder settings</summary>

Check for updates from your project folder.

```sh
npx skills check -p project-memory
```

If the Skill has local changes, review and back them up first. When you’re ready, update just Project Memory in this project.

```sh
npx skills update -p project-memory
```

Start a new chat to load the new version. Keep your existing project memory. For manual, global, or pinned installations, check the original installation source first.

Reminders require permission to run shell commands, access the network, and write to the user cache. The reminder checks the public version at most once a week per user and installed version. No project content is sent. Set `PROJECT_MEMORY_UPDATE_CHECK=0` to turn reminders off. [Upgrade instructions (Chinese)](skills/project-memory/references/usage.md#升级项目内的-skill)

</details>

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

[Command reference (Chinese)](skills/project-memory/references/usage.md) · [Evidence review](https://github.com/wyang2125-byte/project-memory/blob/b3f53681f24189c93c48f940cf6e89cdc6e77287/skills/project-memory/references/verification.md) · [Pre-release regression tests](tests/regression/README.md)

---

**AI will keep evolving, and we’ll keep moving to tools that fit us better.**

**Every switch should build on the work you’ve already done without making you start over.**
