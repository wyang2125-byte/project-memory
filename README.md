# Project Memory

**Put each AI to work where it shines. Make every handoff easier.**

**Pick up where you left off · Reuse what works · Edit the right draft**

[简体中文](README.zh-CN.md) · [Download the dev.9 Skill](https://codeload.github.com/wyang2125-byte/project-memory/zip/b3f53681f24189c93c48f940cf6e89cdc6e77287) · [User guide (Chinese)](https://github.com/wyang2125-byte/project-memory/blob/b3f53681f24189c93c48f940cf6e89cdc6e77287/docs/skill-v0.4.md) · [MIT license](LICENSE)

## 1. Why we built Project Memory

AI is changing fast.

Each new model brings its own strengths. Many of us already choose a different assistant for each part of a job.

For a research report, you might divide the work like this.

| Model | What you might ask it to do |
| --- | --- |
| DeepSeek | Organize a large collection of source material while keeping costs down |
| GPT | Analyze the data, check the math and work through the reasoning |
| Claude | Read long papers and cross-check the findings |
| Gemini | Improve the structure and polish the writing |

Your choices might look different, and they’ll probably change as the models evolve.

Tools like Orca, Multica and T3 make it easier to work with several AI agents. We expect more people to put multiple assistants to work on the same research question, task or long-running project.

We want to be able to pick the right AI for the job at each stage.

In practice, that leaves us with a surprisingly difficult question.

**Once you’ve divided up the work, how do you hand it off?**

## 2. Where things go wrong

If you’ve worked with AI on a complex project over several days or weeks, some of this may sound familiar.

### The longer you chat, the more your assistant seems to forget

At first, your assistant follows your reasoning, gives accurate answers and even surprises you with a good idea or two.

As the conversation grows, it starts forgetting requirements, mixing up decisions and suggesting ideas you already ruled out.

Even with the same model, limits on how much of a conversation it can use at once can get in the way. When an app condenses a long chat, details that matter to you can get lost.

You’d like to start a fresh chat, but you don’t want to lose all that work.

### Switching assistants means explaining everything again

Yesterday, you spent hours with GPT researching a topic, weighing several approaches and settling on a direction.

Today, you want Claude to check the findings and Gemini to polish the report.

Before either can start, you find yourself answering the same questions all over again.

- What’s this project about?
- How far have we got?
- Which sources have we checked, and which findings can we use?
- Why did we choose this approach?
- Which ideas did we rule out?
- What should happen next?

You may have to do this every time you switch assistants. Even within one app, changing the model or its reasoning effort can mean explaining and confirming things again.

### Work you already finished gets done all over again

One assistant has read the sources, organized the data and completed the analysis.

All you want is an outline based on those findings. The next assistant reopens every source, starts the analysis from scratch and sometimes reaches a different conclusion.

Or you say, “Change the second point in the previous draft.” It picks the wrong version and rewrites passages you already approved.

That repetition takes time and attention. It also uses more tokens, which can cost you money. And after all that, you may still have to redo the work.

**We started using AI to save time. Somehow, we ended up spending it reminding AI what we’d already done.**

That’s why we built Project Memory.

A Skill can’t give every model the same abilities or expand its context window. But giving assistants a simple, shared way to remember a project can cut down on repeated work and make handoffs easier.

## 3. How it works

Project Memory starts with a simple idea.

**Keep the memory with the project.**

Each project gets its own record in ordinary Markdown files. With your permission, your AI assistant keeps those files up to date in the project folder.

Whatever tool or model you choose next, an assistant that can read those files has a place to start.

### What goes into project memory?

| Type of memory | What it captures |
| --- | --- |
| Project | What you’re trying to do and what success looks like |
| Progress | What’s finished and where the work stands |
| Discussion | Which proposals you’ve seen and what changes you requested |
| Decisions | What you chose and why |
| Knowledge | Which findings you can reuse and what you learned along the way |

Your assistant organizes these details as the project develops. You can read, correct or move them at any time.

### Three things we want to make easier

#### Pick up where you left off

A new assistant can see what you’ve done, why you did it and what’s still open. It can also tell which version of a proposal you’re discussing.

> Pick up where we left off yesterday.

#### Reuse what works

The research, figures and conclusions you’ve already checked can inform the next stage of work. The assistant can use them within their original scope and return to the relevant sources when data changes, findings conflict or a claim needs further verification.

> Turn our research into an outline for an internal briefing.

#### Edit the right draft

Keeping track of drafts, feedback and decisions helps the next assistant understand exactly what to change and what to leave alone.

> Revise the second point in the proposal you showed me last time, using the approach we just discussed. Keep everything else as it was.

The saved version and discussion help identify the right passage. To edit the wording precisely, the assistant also needs access to that draft.

### A handoff from start to finish

```text
   DeepSeek organizes the sources
                 ↓
       GPT analyzes the data
                 ↓
     Claude checks the findings
                 ↓
     Gemini polishes the report
                 ↓
     You review and give feedback
```

At each stage, the assistants can read the same project memory and update it with your permission.

Platforms like Orca and Multica can run agents and assign tasks. Project Memory helps the assistants understand the project, build on previous work and carry it forward.

Even if you use just one assistant, the same record can help you resume work after starting a fresh chat, switching models or taking a long break.

### Why Markdown?

- **Simple.** Plain text files work without a database or background service.
- **Transparent.** You can see and edit what your assistant remembers.
- **Portable.** The files travel with your project across devices, tools and models.
- **Yours.** You decide what to save, where to keep it and when to update it.

## 4. How to use it

### Option 1 · Install the Skill (recommended)

The current development build is **`0.4.0-dev.9`**. These instructions cover Codex, Claude Code and Google Antigravity.

#### Step 1. Download and install

[Download the Project Memory dev.9 archive](https://codeload.github.com/wyang2125-byte/project-memory/zip/b3f53681f24189c93c48f940cf6e89cdc6e77287), unzip it and open a terminal in the extracted folder. You’ll need Python 3.9 or later. No third-party packages are required.

Replace `../my-project` with the path to an existing project. Choose **one** command to preview the installation for your client.

```sh
# Codex
python3 -B skills/project-memory/scripts/install.py --client codex --root "../my-project" --guide

# Claude Code
python3 -B skills/project-memory/scripts/install.py --client claude --root "../my-project"

# Google Antigravity
python3 -B skills/project-memory/scripts/install.py --client codex --root "../my-project" --skill-only
```

**Using Antigravity?** Antigravity and Codex both load project skills from `.agents/skills/`. In dev.9, `--client codex` selects that shared directory and `--skill-only` installs just the Skill files, leaving your project instructions alone. If you already have `project-memory` in this project or in Antigravity’s global skills, check its location and version. You only need one copy of the same build.

Review the files and paths in the preview. To install, rerun your command with the exact `--apply --expect` arguments and preview ID printed by the installer. If you already have a Skill with the same name or an existing project guide, see the [installation options (Chinese)](https://github.com/wyang2125-byte/project-memory/blob/b3f53681f24189c93c48f940cf6e89cdc6e77287/docs/skill-v0.4.md#安装到一个项目).

#### Step 2. Create your first project memory

Open a fresh chat in the target project and ask for a preview.

> Use Project Memory to draft a handoff based on the project files and our progress so far. Show me a preview before saving.

Once you’ve checked it, give the assistant permission to save it. If your project already has a `MEMORY.md`, you can pick up where you left off.

If your assistant doesn’t select the Skill automatically, enter `$project-memory` in Codex or `/project-memory` in Claude Code or the Antigravity CLI, followed by your request.

We tested the Skill in Antigravity CLI 1.6.4 with the [fictional Tides exhibition](https://github.com/wyang2125-byte/project-memory/blob/b3f53681f24189c93c48f940cf6e89cdc6e77287/examples/skill/exhibition/MEMORY.md) included in the download. To try it, copy `examples/skill/exhibition/` to a separate folder, use that folder as the target in step 1 and open it in Antigravity.

> /project-memory What was the second point in the draft we showed the curator? Why did we suggest it?

#### Step 3. Work as usual

Discuss ideas, research, write, revise and make decisions as you normally would. At a milestone or after an important decision, ask your assistant to update the project memory.

> We’ve settled on a plan today. Record what we decided and why we chose it.

#### Step 4. Hand off to another assistant

Give the next assistant access to the same project memory and the files it needs. When moving to a different device or platform, bring the relevant drafts and records with you and preserve their relative paths.

> Read the project memory and pick up where we left off.

That’s it.

### Option 2 · Use a prompt in a regular chat

If you usually work in a web or mobile chat, you can use the prompt version.

[English prompt v0.3](prompts/en.md) · [中文提示词](prompts/zh-CN.md)

Send the prompt to your assistant and ask it to organize the project memory. Save the Markdown yourself. In your next chat, share that record and any source material the new assistant needs.

### A few things to keep in mind

- The Skill defaults to read-only use. Saving changes requires your permission and write access to the files.
- Closing a chat doesn’t automatically save progress.
- Automatic Skill selection depends on your client and model.
- Project memory can reduce repeated work. Results and token usage vary by task.
- Review important facts and decisions yourself. Keep private project records and sensitive material out of this public repository.

[Command reference (Chinese)](https://github.com/wyang2125-byte/project-memory/blob/b3f53681f24189c93c48f940cf6e89cdc6e77287/skills/project-memory/references/usage.md) · [Evidence review](https://github.com/wyang2125-byte/project-memory/blob/b3f53681f24189c93c48f940cf6e89cdc6e77287/skills/project-memory/references/verification.md) · [Pre-release regression tests](tests/regression/README.md)

---

**AI will keep evolving, and we’ll keep finding tools that suit us better.**

**We want every switch to build on the work we’ve already done.**
