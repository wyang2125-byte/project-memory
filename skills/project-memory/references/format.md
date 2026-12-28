# Portable Markdown format v1

The format below covers indexed v1 and single-page v1 files. For chat-created Markdown, targeted excerpts and guarded updates, see [the workflow guide](usage.md).

Use Python 3.9+ with its standard library. Replace the paths below. Run at a project root, or specify an existing directory with `--root`. The helper uses plain files and runs offline.

```sh
python3 /path/to/project-memory/scripts/project_memory.py --root ./example --init --lang zh --section notes=资料 --section product=产品
```

This previews a new setup. After approval repeat the exact command with `--apply --expect ID` using the reviewed preview ID. The default language is English. The default profile is `project` or, with sections, `areas`. Use `--profile light` for one file. Use `--profile team` with repeated `--section` options for multiple owners. To select assistant entry points, repeat `--entry AGENTS.md`, `--entry CLAUDE.md` or `--entry GEMINI.md`. Existing files are never replaced. If guides already exist, merge a short reference into the appropriate place only when authorized.

Use `--inspect` to check for common entry points. The helper declines initialization when it sees `MEMORY.md`, `memory/`, `HANDOFF.md`, `.project-memory`, `.claude/project-memory` or an existing Git memory alias. Read any existing system first. If creating files fails midway, inspect the reported paths before retrying. The helper never cleans up user files.

## Smallest working file

Use `--init --profile light` to see the v1 skeleton in the selected language. Keep its first line and field order. Substitute only verified project facts. For an initial handoff with real content, pass `--data` as described in [the workflow guide](usage.md).

Each current field occupies one line with a space on each side of `·`. Use ISO dates. Prepend history entries, newest first, and indent continuation lines. The summary date must cover the latest entry. Do not backdate an unverified change.

## Sections and decisions

Generated project, areas and team pages add a section above history in `MEMORY.md`.

```md
## Pages

- `decisions` [Decisions](memory/decisions.md)
- `docs` [Documentation](memory/docs.md)
```

In Chinese, the heading is `## 交接索引`. The index is the only page registry. Keys use lowercase ASCII letters, digits, hyphens or underscores, start with a letter or digit and have at most 48 characters. Keep `decisions` for decisions. `root` and `all` are reserved. To add an area, use an existing area page as a **format** example, write the new area's own facts and add one index row. To rename its file, update the link. Keep these Markdown files under `memory/`. No symlinks. The script never walks the directory looking for other notes.

Make each decision a separate level-two heading on the decision page. Use `D` followed by three or more digits. Copy the fields and state vocabulary from the generated page. The five fields in order are Date, State, Decision, Reason, Source (日期、状态、内容、理由、依据). Keep cross-references in Decision. Use a single allowed state and no extra fields.

Keep one record per event. If a proposal led to a narrower approval, retain the original proposal separately as `proposed` or `建议`. On a later reversal, preserve the original approval date, approver, scope and reason in the approved record. Update its status to `withdrawn` / `已撤回` or `superseded` / `已取代`. Give the change its own ID, date, author and reason. Link both ways in the decision text, using plain IDs. Use `rejected` / `已否决` only when a proposal was declined. For a light project, keep events in dated history without reserved IDs.

Only reference IDs that exist. Run `--timeline` for chronological review and `--find TEXT` to recover an original motive. If a proposal did not include its reason, say so. Keep the original reasoning separate from any inferred explanation.

## Reading and checking

Follow the project's own handoff process first. When the helper and the selected files are authorized and the command can run directly, start with `--resume` or a focused query. Avoid loading the same page again. The helper still reads complete local files to check their structure and bind the read version.

If commands require approval or fail to run, use permitted file tools. For routine pickup, start with the current handoff in `MEMORY.md` and any selected role page. Try the first 40 lines where supported, then complete the fields and relevant index entries. A past progress question may need only that much.

For permissions, role changes, revisions and delivery, search the relevant pages first for limits, upstream changes, receipts and withdrawals, including sections below History. Read matching passages in context. Without search, read the relevant pages through the end, continuing past any truncation. Whole-page readers can still open the required files. Leave affected actions on hold if evidence is incomplete.

| Option | Scope |
| --- | --- |
| No option | Current summary and available keys |
| `--resume` | Current handoff, inbox checkpoints, recent replies and result scopes. Folds long link targets on large evidence lines. Optional `--area KEY` selects one task page. No external source opens by default |
| `--resume --full` | Restore original evidence links and the larger activity summary before replacing a field or following a source |
| `--resume --stale-days 7` | Warn about v1 summaries older than seven days without blocking pickup. The default is 30 days. The separate `--check --stale-days` remains strict |
| `--resume --source notes/log.md` | Also check one explicitly permitted local inbox. Start at line 1 if unregistered, otherwise verify the recorded prefix and show only new lines. Does not advance the checkpoint |
| `--inspect` | Known memory markers and assistant guides. Does not invoke the project's alias or any project scripts |
| `--area docs` | Summary plus the docs handoff |
| `--all` | All current handoffs in this project |
| `--brief` | Selected summaries plus available results from the same pages. Opens no source documents |
| `--brief --result ID` | Summary and one current result including its use, limitations and recheck conditions |
| `--discussion [ID]` | A presentation and replies in original order. Add `--point N` for one original number |
| `--discussion ID --all-points` | Only return a shown version with all numbered points from 1 to the recorded total. This does not verify the full wording of a document |
| `--record ID` | Preview a draft or a shown version with ordered proposals and their original reasons |
| `--feedback ID` | Preview dated feedback on selected points of a shown version. Does not change permissions |
| `--decide ID --point N` | Separately record an explicit decision tied to one acceptance, matching the actor and event date |
| `--progress` | Append only new status and evidence with dated history on a standard six-field summary |
| `--update --result ID` | Preview a summary change and a result together. Replacements require the exact prior version |
| `--update --with-record ID` | Include a presentation in the same direct summary update. Put the usual `--record` object under `record`. Can combine with `--result` and `--track` on the same page. With `--track`, the matching inbox read version is required. Keeps a separate presentation history entry |
| `--track notes/log.md#L5` | Include the last reviewed line in a direct `--update` or `--progress` |
| `--changes notes/log.md` | Verify the recorded prefix and show only appended lines in a named local file. Never advances the checkpoint |
| `--excerpt notes/trips.md#L3` | Return a permitted local source excerpt. Repeat to combine ranges and files |
| `--find "D001"` | Matching current, history, decision and other project text blocks, ignoring case |
| `--update` | Preview one page update from JSON on stdin. Supply the same input and add `--apply --expect ID` for an authorized write |
| `--expected-version ID` | Pass the same read version at preview and application. Required with upstream links and for `--with-record` together with `--track` |
| `--depends-on KEY[:RESULT]` | Repeat with `--resume --area KEY` and the matching direct `--update` to bind authorized handoffs from the same v1 index |
| `--drop-dependency KEY[:RESULT]` | Use on both read and update only when explicitly retiring an existing link. Omits that source from this read |
| `--withdraw ID` | Preview changes to the overview and an accepted v1 decision together. See [the workflow guide](usage.md) |
| `--timeline --source minutes.md` | Chronological decision records, missing reciprocal links on withdrawn or superseded choices, and source dates with no separate decision |
| `--review --source deliveries.md` | Current claims and waiting items, with page line numbers and possible matching source locations |
| `--verify` | Append to an authorized `--apply --expect ID` for an existing handoff. Runs the same full `--check` after read-back and `Saved`, including after an area edit. If the audit fails, the edit remains saved. Inspect before doing anything else. Setup and previews do not accept this flag |
| `--check` | Validate all registered pages, dates, decision IDs and states, recognized progress counts, common private markers and simple relative Markdown links |
| `--git-ready FILE` | Check only the selected shareable milestone files. Repeat for each existing project-relative file. Add `--cross-worktree` when the recipient relies on a branch's committed version |
| `--check --stale-days 30` | Also flag pages last updated more than 30 days ago |
| `--expect-branch main` | Require that branch. Stops in a non-Git folder or detached checkout |

`--find`, `--review` and `--check` take `--area` to restrict the memory pages to the overview, selected area and shared decisions. `--timeline` covers shared decisions. The overview's own links are still checked for existence during `--check`. Exit codes are 0 for success including review cues, 1 for no search match and 2 for invalid input or a failed structural check.

The managed section summary in `--resume` shares a target of 800 characters with the selected handoff, with a minimum budget of 440 for activity. The handoff itself, separate limits and explicitly requested source lines can exceed this target. Use `--full` for the original evidence line and a 1,600-character activity budget. Both modes bind the read version to the complete pages. Never copy a folded line back into the project.

After an edit to an existing handoff, the helper returns the updated summary and a fresh page read version before the final `Saved` receipt. Reuse that `p` version for the same page while the full summary is available. After compaction or a conflict, read the affected handoff again. A new inbox checkpoint still needs its own `i` version. A save receipt verifies the files only. Check the actual reply or delivery record separately.

Zero counts refer only to registered entries on the selected page. Long entries are omitted as a whole with a partial-summary notice. Look up the specific point or result when needed. When a point has no recorded reply, its status is unknown. A reply accepting a proposal can remain in the history after a withdrawal. Check the current decision and authorization before acting. Carry applicable limits into the deliverable itself.

Handoff reads with `--resume`, `--brief`, `--discussion` and `--changes` include these level-two headings on selected pages and their direct upstream handoffs. English matches ignore case.

- Restrictions, Constraints, Limits, Usage limits, Withdrawals, Permission changes
- 重要提醒与限制、限制、使用限制、用途与限制、撤回通知、许可变更

Check custom sections, corrections in ordinary history, separate decisions and source files as needed. The summary cannot establish permission.

Optionally record the local Git checkout in Status as a separate token like `HEAD=abcdef123456`. On resume, the helper compares the recorded prefix with the displayed local commit. A mismatch, age warning or appended line is a cue to verify the relevant source. The helper does not fetch a remote, infer an artifact version or grant permission. The read receipt identifies pages and any returned inbox range. It never advances a checkpoint or confirms that an assistant used the evidence correctly.

A saved line number shows the last reviewed position. For current replies check the relevant permitted log first. The inbox output is separate from the summary and limited to 300 lines and about 24,000 characters. Both inbox reads validate the whole file. If earlier lines changed, recheck the affected source. If output is partial, read the remaining relevant ranges with `--excerpt` before drawing conclusions. Track only the last consecutive line actually reviewed. An unchanged file alone cannot prove that no one replied elsewhere.

### Checking a read before an edit

Keep the complete read version from the first relevant read. A `p` version from plain `--resume`, `--discussion` or `--brief` without `--all` covers the overview, the selected task page and its direct upstream selectors and pages. An `i` version from `--changes` or `--resume --source` also covers the entire selected inbox. Use it with `--track` on that same file. Both versions include the project location, helper version and available Git branch and commit context. Unread files, including a separate decision log, fall outside this initial check.

With `--expected-version ID`, a mismatch stops the edit before a preview is issued. Review the changed material and revise the proposed update. Direct edits of linked pages require this parameter, including when adding or retiring links. On other pages, omitting it skips the initial check. The preview still has its own required ID for `--apply --expect ID`. This second check covers the proposed changes and their dependencies, including a decision log when used. Retain the read version if supplied at preview. Neither ID establishes permission or verifies the meaning of a change. Initial setup and the separate `--request` / `--proposal` workflow do not accept read versions. The host workflow binds existing dependencies to the proposal revision and cannot change or reaffirm links.

On v1 area pages, `Upstream handoffs · Project Memory` (依赖的交接 · Project Memory) records direct selectors, project-relative paths from the index and page fingerprints. Area reads with `--resume`, `--brief`, `--discussion` and `--changes` include registered upstream summaries, usage limits and any selected result. Read versions bind whole pages, even for one result. Only read authorized pages. File-only clients should open those sources before acting. There are no transitive reads or background sync.

Use dev.15 or newer for all writers on linked pages. If a source changed, check the affected task, permission and evidence before explicitly reaffirming that selector with `--depends-on` in a new update. Apply rechecks dependencies, but does not lock other roles against later edits. Keep the last verified delivery separate from a newly adopted version. For a new receipt claim, cite the actual recipient's receipt and matching version in one clause of `evidence`, e.g. “editor's receipt confirms they received draft 4”. The script checks some common phrasings only. Verify the source separately. Use the original project workflow for separate checkouts. See [handoffs](usage.md#同一项目内换岗).

Other optional sections use the headings `Proposals and feedback`, `Reusable results` and `Inbox checkpoints` (方案与反馈、可复用成果、收件记录位置), each followed by ` · Project Memory`. The writer inserts them before history only when requested. Keep IDs unique within their section. Point numbers follow the version the user saw, including any gaps. Reusing a draft ID for a confirmed delivery requires the same heading, author, quotes, reasons and order. Use a new ID for a revised version. Source paths in inbox checkpoints are relative to the project root. Only an explicit source selection opens a log. See [input examples](usage.md) for the fields and limits.

### Original coverage and interpretation

When known from the original, an optional positive integer `total` on a presentation records its original point count. Never infer it from a selection. Missing counts are valid for older records. Even with a count, use the actual source for exact textual edits.

A standalone `--record` can include `basis` with the exact `result` key and `version` of an existing result on the selected page. It stores an interpretation, leaving the evidence and decisions intact. The reference includes a digest of the complete saved result, including its limits. If the result changes or disappears, review the evidence again before using a new proposal. The old discussion remains readable, but `--decide` rejects the stale reference. Confirming an unchanged draft preserves the original count and reference. The optional count and interpretation rows follow the delivery line in that order. Use dev.9 or newer for managed sections containing these rows. Existing files need no migration.

The interpretation's `by` field names the proposer. Record any known audience in `source`. The date label describes drafting or showing, without dating the underlying idea. A shown interpretation without replies carries a “None recorded” line. The first actual reply replaces that line with feedback under the relevant point. An optional `date` and `event` pair on a result keeps a documented date attached to its meaning in the existing source line. Use the recorded label. A date on a source alone establishes no completion or collection date.

## Comparing evidence

Both `--review` and `--timeline` work without sources. For a cross-check pass `--source path` once per approved project-relative UTF-8 `.md` or `.txt` file (up to 2 MB per file). The tool only opens named sources. It prints line locations and dates from them, without copying their text into the handoff. Avoid sensitive paths. The CLI recognizes lines starting with dates like `2026-01-12` or `2026年1月12日`, optionally after a list marker. It shows possible matches for identifiers like `DOC-13` or `v2`. Manually inspect undated entries and other formats.

Review every relevant entry, even when the same date already appears. An absent date can mean a missed event or an unrelated note. It does not prove a conflict. Use the event date and matching item to compare each active statement with the primary evidence. Report outdated text, its page, the new source location, the correction and what remains unresolved. Compatible facts from different stages can both stand. Review and inspection commands never update files. An authorized update is a separate action.

The review groups source locations chronologically under matching identifiers that already appear in the selected handoff. A reviewer might comment on an older draft after a new one is saved. Verify when the suggestion reached the author and what actually changed before claiming it was adopted.

Git context is optional. Without `--root`, the reader uses the Git root when available, otherwise the current folder. Run setup from the intended root. The helper does not fetch, commit, configure aliases, write logs or read other worktrees. No check can establish truth, permission or complete redaction. Simple inline links are checked for local existence only. Use simple relative paths, with no parentheses or link titles. URL targets and anchors are not verified. Files over 2 MB should be split into short handoffs and separate references.

## Commit reminder defaults

At a recognized Git worktree root, all profiles add a nonempty `## Git commit reminders` (Chinese `## Git 提交提醒`) section to the main `MEMORY.md`. This section enables the helper's worktree reminder. For manual setup, keep the corresponding heading in the [minimal example](#smallest-working-file). No migration is needed for older v1 files without it.

The default guide is `AGENTS.md` when no recognized guide exists, no explicit entries were requested and the profile is not `light`. An explicit entry includes a link to the reminder section. Use `--no-git-reminders` with `--init` to omit the section and automatic guide. Plain folders keep the original Markdown-only setup. Preview the file list before applying.

The version line describes selected handoff pages. After creation, on a plain overview and on `--check`, the helper reports worktree categories for context without suggesting a commit. Focused queries such as `--resume` skip that extra worktree scan. Skip commit questions during discussion, lookup and private memory maintenance. Compare the initial and final status. Leave pre-existing drafts and others' changes alone. Review ownership and partial edits separately.

When a shareable milestone is ready, an assistant can run `--git-ready report.md --git-ready memory/author.md` if both files belong in that handoff. This read-only check reports categories without filenames. It excludes ignored files from suggestions. Check deletions and renames separately. With `--cross-worktree`, flag uncommitted work unavailable through the agreed branch. Check the actual branch and commit before claiming availability. A commit does not refresh another checkout or establish receipt.

Ask once per ready milestone. Respect deferrals, existing authorization and project rules. If status is unknown or conflicted, resolve the uncertainty first. The helper cannot determine ownership, readiness, private scope or past responses. It keeps no reminder history and never stages, commits or pushes.

## Optional Git shortcut

Use this only for a project already initialized with this format and when a repository-local shortcut is requested. In that project, check `git config --get-all alias.memory` and `git help -a` for a preexisting command. Keep any existing command. If you installed the skill in `~/.agents/skills/project-memory` and no command exists, the following POSIX shell example keeps the helper outside the repository.

```sh
git config --local alias.memory '!python3 -B "$HOME/.agents/skills/project-memory/scripts/project_memory.py"'
git memory --check
git memory
```

Adapt the location for other installations. The alias belongs to the local repository and can affect its other worktrees. A fresh clone needs a new shortcut or the Python command. To undo only this addition, confirm the alias still matches the one you set, then use `git config --local --unset alias.memory`.
