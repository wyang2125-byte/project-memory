# Choosing a project structure

Start with a concrete recovery question. For a report it might be “Which version did the reviewer actually see?” For a long-running initiative it could be “Why did we postpone the trial, and what would allow it to start?”

## Scope the design

Inspect only the requested project and permitted examples. Identify the outcome, active work, decision maker, audience, artifacts, source of truth, access boundaries and who maintains each page. Reuse the language and naming already in use. Pick the smallest structure that answers the recovery questions.

| Situation | Starting point | Expand when needed |
| --- | --- | --- |
| Short task, single deliverable | `light`, one current summary and dated history | Add a decision log when choices need revisiting |
| Ongoing project | `project`, summary and a decision log | Add an area when its updates obscure the project summary |
| Several streams of work | `areas`, shared overview and pages by topic | Give a deliverable its own record when it has an independent owner or review cycle |
| Multiple owners or parallel roles | `team`, shared overview and handoffs per role | Track requests, versions and review outcomes separately. Use branches only when the project benefits from them |

Use `--section` with the actual topics or roles. For the last two profiles, the helper creates an index and one handoff per key. The team profile adds explicit delivery guidance. It creates no accounts, branches or automation.

For new Git worktrees, include [commit reminders](format.md#commit-reminder-defaults) in the project handoff by default. Preserve the project's entry points and any stricter release or data rules. For a manual setup, include the same routine in the chosen assistant guide. For plain folders skip this step.

For a larger program, separate durable knowledge, ongoing operations and time-bounded projects. A reusable claim belongs in one topic note with evidence and limitations. A delivery record points to the specific snapshot used. A small register of projects can list owner, state, current dependency and a relative link. Candidate work stays explicitly unassigned until selected. Create only the pages that have a job to do.

## Adapt an existing project

1. Inventory the existing entry points, local conventions, automations, aliases and records. Check the baseline and uncommitted changes. Explain what can stay, the gaps and the minimum proposed changes.
2. Map each important fact to one owner and page. Prefer adding a missing link or field over introducing another memory store. Retain working commands and guides. Record any mismatch between paths, active branches and scripts.
3. For authorized backfill, extract dated facts from specified sources. Record who proposed or confirmed them, conflicting reports and exactly which version was inspected. Label retrospective entries with both event date and verification date. Keep originals where they are. Do not assume access to private accounts or chat history.
4. Change only agreed files. Recheck links, native commands, uncommitted status and a realistic recovery question. If changing tools, test in an isolated empty project and an already populated one. Explain how to undo the changes.

## Multiple owners

Assign one writer per handoff. The coordinator keeps shared decisions. Before any update, reread the latest page so overlapping edits survive. Use the following as a plain history entry when it helps.

```md
- 2026-01-12 · Review requested for the glossary, draft 3.
  - Writer → Reviewer · Sent draft 3 for terminology review only.
  - Reviewer → Writer · Acknowledged receipt. Review outcome pending.
  - Next · Writer waits for the annotated version before freezing terms.
```

A cross-branch report should give each side's branch, version and evidence. Another checkout's uncommitted edits are invisible to the local reader. Only use a different branch or workspace if authorized. Cite its committed snapshot or explicitly label an authorized draft. Missing replies stay unknown. A permission to inspect is independent of permission to merge or distribute.

## Audit and improve

Ask a fresh reader to recover the latest version, a reversed choice and the next dependency with no hint about the expected answers. Compare the first response against the records before offering corrections. Keep the result and limits of the check separate from ordinary project history. This test is optional and needs no permanent bot.

A useful transferable lesson has a trigger, a tested response, evidence of the outcome and limits on reuse. Keep private facts in the source project. Update a shared template only when that change is in scope. Avoid automatic propagation of template changes to existing projects.
