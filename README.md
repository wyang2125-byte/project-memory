# Project Memory

**Let each AI do what it does best—and make every handoff effortless.**

**Pick up cleanly · Reuse what works · Edit precisely**

[简体中文](README.zh-CN.md) · [Quick install](#step-1-download-and-install) · [Documentation (Chinese)](skills/project-memory/references/usage.md) · [MIT License](LICENSE)

## 1. Why We Built This

AI is moving faster than ever.

New, capable models keep arriving, each with its own strengths. Without even realizing it, many of us have started matching different models to different parts of our work.

When putting together a research report or an academic paper, for example, your workflow might look something like this:

| Model | Role |
| --- | --- |
| DeepSeek | Gathering and organizing baseline literature at low cost |
| GPT | Data analysis, math, and structured reasoning |
| Claude | Reading long papers and cross-checking conclusions |
| Gemini | Tightening structure and polishing academic prose |

Everyone has their own setup, and model strengths will keep shifting over time.

With tools like Orca, Multica, and T3 making it easier to run multiple AI agents side by side, coordinating several AIs across a single research topic, a multi-stage task, or a long-running project is becoming everyday practice.

The goal is simple: hand the right piece of work to the right AI at the right time.

In practice, though, that creates a frustrating bottleneck:

**AIs are getting better at splitting the work—so why is the burden of handing it off still on you?**

## 2. Where Things Break Down

If you use AI for complex or long-running projects, these moments will probably feel familiar.

### 1. The longer you chat, the easier it loses the thread

At the start of a conversation, the AI is sharp, accurate, and genuinely helpful.

As the thread stretches on and automatic context compression kicks in, it starts forgetting earlier requirements, mixing up settled conclusions, and re-suggesting ideas you already ruled out.

You want to open a clean window, yet you hate losing everything you’ve built up so far.

### 2. Switch to another AI, and you’re back at square one

Yesterday, you spent hours with GPT running data checks, comparing model specifications, and locking in a research direction.

Today, you want Claude to audit the findings and Gemini to polish the manuscript. Open a new window, and you have to brief them all over again:

- What research question are we solving, and where do things stand?
- Which papers were already reviewed, and which findings can we cite as-is?
- Why did we choose this specification—and which hypotheses were already ruled out?
- What happens next?

Every time you switch assistants—or even just switch models or adjust reasoning depth in the same tool—you pay that briefing tax again.

### 3. Multiple AIs working in parallel fall out of sync

Suppose you’re advancing an empirical paper in Orca: one AI organizes the literature review, one runs the data analysis, and another drafts the manuscript.

In the morning, the data agent drops outlier samples and updates to **Results Table v6**. In the afternoon, you **put the Discussion section on hold**, while formatting checks on the Literature Review continue. That evening, the writing agent opens yesterday’s task list—and item one still says, “Draft the Discussion section from **Results Table v5**.”

When multiple agents work in parallel, misaligned context is the biggest risk. Most of the time, you just need straight answers to three questions: **Which version is current? Has the writing role received it? What can still move forward right now?**

### 4. Paying twice for work that’s already done

The previous AI already read dozens of papers and cleaned the dataset. You only asked the next AI to turn those verified findings into an outline—yet it reopens every raw file, re-runs the analysis from scratch, and overturns a data definition you already settled.

Or you say, “Revise the second point in the last Introduction draft,” and it grabs the wrong version—quietly rewriting a Methods section you had already signed off on.

All that rework burns time, attention, and tokens, with no guarantee the output matches what you asked for.

**You brought AI in to save time—only to spend your time helping AI remember what you already did.**

That’s why we built Project Memory.

A single Skill won’t erase the differences between models or break past their context limits. What it *can* do is give your work a simple, portable memory layer—cutting down repetitive briefings and making long-chat continuity and multi-AI handoffs feel natural.

## 3. How It Works

The core idea behind Project Memory fits in one sentence:

**Keep the memory with the project—not trapped inside a single chat.**

Each project gets its own dedicated memory, maintained by your AI with your permission and stored as plain Markdown files right inside your project directory. Whichever tool or model you open next, as long as it can read that file, it can pick up right where you left off.

```mermaid
flowchart TD
    subgraph Folder["Your Local Project Folder (plain files that move with the directory)"]
        direction LR
        Mem["MEMORY.md · Project Memory<br/>Goals / Progress / Discussions / Decisions / Findings"]
        Files["Project Source Files<br/>Literature / Results Tables / Manuscript Drafts"]
        Mem -.->|"Tracks versions, sources & limits"| Files
    end

    Pickup["Pick Up Work: Read current memory first, check raw files on demand<br/>(Pick up cleanly · Reuse what works · Edit precisely)"]
    Agents["Any AI Assistant or Fresh Chat Window<br/>Literature AI / Data Analysis AI / Manuscript AI"]
    User["You · Review outputs & update previews (open or edit files anytime)"]

    Mem -->|"1. Read-only by default"| Pickup
    Files -.->|"2. Check when verifying or editing"| Pickup
    Pickup --> Agents
    Agents -->|"3. Deliver work & update preview"| User
    User -->|"4. Approve before writing back"| Mem
```

### What’s inside project memory?

| Memory Layer | What It Tracks |
| --- | --- |
| Project Memory | What we’re researching or building, and what the end goal is |
| Working Memory | What’s finished and where things currently stand |
| Discussion Memory | Hypotheses or options explored so far, and the feedback you’ve given |
| Decision Memory | Which method or specification was chosen—and why |
| Knowledge Memory | Verified data, literature findings ready to reuse, and lessons learned |

Your AI organizes these notes as the project evolves. You can read, edit, or move them anytime.

### Three things we aim to get right

#### Pick up cleanly

Whether you open a fresh thread or bring in a new AI, the next assistant immediately understands the background, open tasks, and the exact draft or dataset version under discussion.

You can simply say:

> Pick up where we left off yesterday.

#### Reuse what works

Completed literature reviews, verified numbers, and settled conclusions can be reused within their valid scope—only going back to raw sources when samples change, conflicts appear, or a claim needs fresh verification.

You can simply say:

> Based on our verified findings from last time, draft an outline for the paper’s Introduction.

#### Edit precisely

By keeping track of versions, past feedback, and the reasoning behind decisions, your AI knows what to change and what to leave alone (verbatim edits still require access to the corresponding draft).

You can simply say:

> On the draft from last time, update point #2 with the specification we just discussed and keep the remaining sections unchanged.

### Two collaboration patterns: sequential relay & parallel roles

**1. Sequential relay across models**

```mermaid
flowchart LR
    D["DeepSeek<br/>Literature review"] --> G["GPT<br/>Data modeling"]
    G --> C["Claude<br/>Cross-check claims"]
    C --> M["Gemini<br/>Polish manuscript"]
    M --> U["Researcher<br/>Review & approve"]
```

At every stage, each AI reads from the same project memory and—once you approve—writes back new progress. Even if you stick with a single AI, you can recover cleanly after long-chat compression, a fresh window, or weeks away.

**2. Role handoffs within the same project (empirical paper example)**

```mermaid
flowchart LR
    subgraph Inputs["Three records in the same project index (v1)"]
        direction TB
        R1["Data Analysis role: Adopted Results Table v6"]
        R2["Manuscript role receipt: Confirmed Results Table v5"]
        R3["Latest decision: Hold Discussion; continue Lit Review checks"]
    end

    Verify["Writing assistant checks on pickup<br/>(dev.15 helper script)"]

    subgraph Output["Settle three questions before acting"]
        direction TB
        O1["Current version: Results Table v6"]
        O2["Confirmed receipt: v5 received; v6 unconfirmed"]
        O3["Next action: Hold Discussion; check Lit Review & verify v6"]
    end

    R1 --> Verify
    R2 --> Verify
    R3 --> Verify
    Verify --> O1
    Verify --> O2
    Verify --> O3
```

Platforms like Orca and Multica handle running agents, assigning tasks, and transferring files; Project Memory keeps roles within the same study aligned. When the analysis and writing roles share a v1 project index and register a direct dependency, the writing assistant sees upstream changes on pickup. If the analysis handoff changes again between preview and save, the script blocks the stale preview so the assistant can re-check first. (Solo workflows with one AI only need a single `MEMORY.md`—no role splitting required.)

### What’s new in dev.15 at a glance

| Everyday Situation | How dev.15 Handles It |
| --- | --- |
| **Project history keeps growing** | **[Focused on-demand reads](skills/project-memory/references/format.md#reading-and-checking)**. Starts with a compact handoff summary when script queries are permitted; reads in sections with file tools and opens raw sources only as needed; checks later corrections and withdrawals before permission-sensitive actions. (Files preloaded automatically by a host client cannot be intercepted by a Skill.) |
| **Long chat ends with outdated to-dos** | **[Pre-delivery progress sync](skills/project-memory/references/usage.md#从已有工作接着交付)**. When maintenance is authorized, the assistant checks the handoff before delivering, marks the matching item as prepared, and removes only that to-do; actual delivery is verified from the reply or a receipt. Casual discussion triggers no extra writes, and nothing listens in the background. |
| **Role handoffs in the same project** | **[Upstream change checks](skills/project-memory/references/format.md#pages)**. Separates “adopted version, confirmed receipt, and active permissions,” blocking stale saves when a registered direct dependency in the same v1 index changes (separate worktrees continue to follow the project’s branch workflow). |
| **Forgetting to commit shareable milestones** | **[Targeted Git reminders](skills/project-memory/references/format.md#commit-reminder-defaults)**. Asks once only when a shareable milestone from the current task is ready, and flags uncommitted local changes that another worktree reading from a branch cannot yet see. Skips casual Q&A and private memory notes; never commits or pushes automatically. |

### Why Markdown?

- **Simple.** Plain text files—no database, no background daemon, no setup overhead.
- **Transparent.** Everything the AI remembers is right in front of you to inspect or edit.
- **Portable.** Switch machines, clients, or models, and your memory travels with the folder.
- **Yours.** You hold the files—what gets recorded and when it updates is always your call.

## 4. Getting Started

### Option 1 · Install the Skill (Recommended)

The current development build, **`0.4.0-dev.15`**, supports **Codex, Claude Code, and Antigravity**. Quick install pulls from the default GitHub branch; available features depend on the version installed in your project.

```mermaid
flowchart LR
    S1["1. Install in project<br/>npx skills add"] --> S2["2. Initialize memory<br/>Preview & save MEMORY.md"]
    S2 --> S3["3. Run your research<br/>Approve updates at milestones"]
    S3 --> S4["4. Switch AI / new chat<br/>Pick up seamlessly"]
```

#### Step 1. Download and install

Open a terminal **in your project folder** and run the command below (requires [Node.js](https://nodejs.org/) 22.20+ and Git; bundled helper scripts require Python 3.9+):

```sh
npx skills add wyang2125-byte/project-memory
```

1. On first run, allow `npx` to download `skills` if prompted, and choose **Project** scope.
2. **Universal** covers Codex and Antigravity. If you use Claude Code, press Space to select **Claude Code** as well, then press Enter.
3. Choose **Symlink** (recommended) and confirm the target path (skip any prompts to install unrelated skills). If a `project-memory` skill already exists, check its version and path first to avoid overwriting local edits.

<details>
<summary>Install manually or pin dev.15</summary>

To use the exact build described on this page, download the [pinned dev.15 ZIP](https://github.com/wyang2125-byte/project-memory/releases/download/v0.4.0-dev.15/project-memory-0.4.0-dev.15.zip). Extract it, open a terminal in the folder containing `skills`, replace `../my-project` with the path to your project, and run one command to preview:

Other downloads · [Current main](https://codeload.github.com/wyang2125-byte/project-memory/zip/refs/heads/main) · [dev.9 archive](https://codeload.github.com/wyang2125-byte/project-memory/zip/b3f53681f24189c93c48f940cf6e89cdc6e77287)

```sh
# Codex
python3 -B skills/project-memory/scripts/install.py --client codex --root "../my-project" --guide

# Claude Code
python3 -B skills/project-memory/scripts/install.py --client claude --root "../my-project"

# Antigravity
python3 -B skills/project-memory/scripts/install.py --client codex --root "../my-project" --skill-only
```

Review the preview output, then append `--apply --expect` and the preview ID shown in the terminal to your original command and run it once more.

Quick install records the version in `skills-lock.json`; manual install can also add a project guide for Codex or a project rule for Claude Code. Codex and Antigravity share `.agents/skills/`, so one copy per project serves both. See the [installation guide (Chinese)](https://github.com/wyang2125-byte/project-memory/blob/b3f53681f24189c93c48f940cf6e89cdc6e77287/docs/skill-v0.4.md#安装到一个项目).

</details>

#### Step 2. Initialize your project memory

Start a new chat in your project, type the command for your client followed by a space, and add your request:

| Client | Command |
| --- | --- |
| Codex | `$project-memory` |
| Claude Code | `/project-memory` |
| Antigravity CLI | `/project-memory` |

> Review the project files and our progress so far. Show me a preview of the project memory before saving it.

Once the preview looks accurate, approve saving (projects that already have a `MEMORY.md` can pick up right away).

On first use, the assistant checks whether your project has a [pickup rule](skills/project-memory/references/usage.md#可选的项目入口) (answering your request first, then asking whether to add one while preserving existing instructions). Once added, you can simply say “Continue” in a fresh chat; automatic triggering still depends on the client and model, and if no prompt appears you can invoke the skill explicitly to check and preview the rule (with user-cache write access it prompts at most once per project and client; in read-only sessions it may ask again in a new chat).

#### Step 3. Work as you normally would

Review literature, run analyses, draft sections, and make decisions like usual. When you lock in a milestone, ask your AI to update the memory:

> We’ve finalized today’s sample filtering specification—record the decision and why we chose it in project memory.

In a long session, if you want the assistant to keep progress synced when decisions change or drafts are delivered, authorize it up front:

> You may maintain MEMORY.md during this session. Sync progress when decisions change or when delivering drafts; keep other files read-only.

#### Step 4. Hand off to another AI

Give the next assistant access to the same project memory and supporting files (when moving across devices or platforms, bring the relevant drafts and records along with their relative paths intact):

> Pick up where we left off. Which version are we using now? What changed since the last handoff? Briefly cite what you checked.

Locally, the helper returns a compact summary with long links folded and recognized restrictions visible, while flagging older handoffs, local commit mismatches, or new lines in a tracked inbox; status questions still verify against source files, and read-only queries never modify your memory.

It’s that simple.

<details>
<summary>Want a two-minute test drive? (Two-chat exercise / sample project)</summary>

**Option A · Test one task across two chats with an internal draft**

In the first chat, tell your assistant what to remember:

> Draft three is for internal lab discussion only. Keep the control-group example in point two of the Introduction so interdisciplinary collaborators can follow along. Next time, revise only the title. Record these notes in project memory—show me a preview first and wait for my approval before saving.

Approve saving, then open a second chat in the same project:

> Which draft are we using, and who is it for? Why did we keep the example in point two? Suggest three titles and leave the draft untouched.

Check whether the new chat recalls the audience restriction, the reason behind point two, and keeps its edits strictly to title suggestions.

**Option B · Try the ready-made Tides exhibition sample**

Copy the [fictional Tides exhibition folder](https://github.com/wyang2125-byte/project-memory/tree/b3f53681f24189c93c48f940cf6e89cdc6e77287/examples/skill/exhibition) out of the dev.9 archive, run Step 1 inside that folder, and ask your AI:

> What was the second point in the draft we showed the curator? Why did we suggest it?

</details>

#### Keeping Project Memory up to date

- **Release announcements**: Choose **Watch → Custom → Releases** at the top of the GitHub repository to get notified when a new [Release](https://github.com/wyang2125-byte/project-memory/releases) is published (routine code pushes won’t trigger announcements).
- **In-session checks on pickup**: When installed in a project via the official quick install following the default branch, assistants on dev.10+ can notify you on the first pickup of a new session (requires the assistant to run the check script; dev.9 installations need one manual upgrade first).

Neither option upgrades automatically. You can also ask your assistant directly at any time:

> Check for updates to Project Memory in this project. Tell me what changed and wait for my approval before upgrading.

<details>
<summary>Terminal commands and reminder settings</summary>

Check for updates from your project folder:

```sh
npx skills check -p project-memory
```

If local changes are reported inside the skill folder, review and back them up first. When ready, update only Project Memory in the current project:

```sh
npx skills update -p project-memory
```

Open a fresh chat to load the new version; your existing project memory needs no rebuilding. For manual, global, or pinned installations, verify against the original source.

Built-in checks require permission to run commands, access the network, and write to the user cache; they run at most once every seven days per user and installed version, without uploading any project files. Set `PROJECT_MEMORY_UPDATE_CHECK=0` to disable them. [Upgrade instructions (Chinese)](skills/project-memory/references/usage.md#升级项目内的-skill)

</details>

### Option 2 · Use the Prompt Directly

If you mainly use AI in a web browser or mobile app, you can use the zero-install standalone prompt instead:

[English Prompt (v0.3)](prompts/en.md) · [中文提示词](prompts/zh-CN.md)

Send the prompt to your AI to generate a project memory, save the resulting Markdown file, and share it along with any needed source materials whenever you start a new chat or switch to another AI.

### Good to Know

- The Skill is read-only by default—updating memory always requires your explicit approval and file write permissions.
- Closing a chat window does not automatically save progress.
- Automatic triggering from natural language depends on the client and model.
- Project memory helps cut down repetitive briefings and rework, though actual results and token usage vary by task.
- Important facts and key decisions still require human review. Please keep private project memories and sensitive materials out of this public repository.

[Command reference (Chinese)](skills/project-memory/references/usage.md) · [Evidence review](https://github.com/wyang2125-byte/project-memory/blob/b3f53681f24189c93c48f940cf6e89cdc6e77287/skills/project-memory/references/verification.md) · [Pre-release regression tests](tests/regression/README.md)

---

**AI will keep evolving, and we’ll keep moving to tools that fit us better.**

**Every switch should build on the work you’ve already done—without making you start over.**
