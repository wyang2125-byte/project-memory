# Decision history and evidence review

For a focused question, compare just the affected claim, owner and version. The review steps below cover an explicit request to check records or trace decisions. For ordinary writing use the result and its stated limits.

## Trace a decision when the reasoning or authorization matters

If reconstructing a timeline or recording a change, use the following guidance. For portable chat files, keep the existing layout and identifiers. The strict five-field schema applies to indexed v1 decisions.

1. Read the relevant primary records. Build the timeline **before** summarizing. Record each evidenced proposal, acceptance, revision, withdrawal or reversal separately with the existing ID scheme. On a light page use separate dated history items. Keep the actor, exact scope, original reason and source locator at the time of each event. If the reason was never supplied, label it unknown.
2. Preserve the original approval date and motive even if the decision later changes. Write who approved it in the original content. Mark the prior state superseded/withdrawn, link both ways to the later event and record the change reason there. Rejected means never approved. Revoking one action does not cancel the underlying goal.
3. v1 多页项目的决策页严格沿用五行。状态只填一个枚举词，编号、替代关系写在「内容」。未获批准的提议单独记「建议」。先批准后撤销，旧条目保留原批准日、批准人及范围，状态用「已撤回」或「已取代」。把原文里的预期用途、希望达到的目标写进「理由」，例如「当时目标是……，其他原因未说明」。没有任何依据再写待核实。另建变更条目，写新范围、日期与新理由。当前交接的更新日是整理日期，不能早于历史首条。
4. Run `--timeline --source "relative/decision-notes.md"` for a dated source. Read relevant lines, resolve missing dates and link warnings, and search an **original rationale** via `--find TEXT`. A matching date alone cannot establish coverage. Report the chronology when asked why. 建档验收时，逐项查原文中的目的是否进了原决定的「理由」字段。若有明确用途却写成“未记录”，修正后重查。没有依据的动机不要补造。

## Review stale evidence within the requested scope

- Run `--review --source "relative/log.md"` for a permitted dated log. Repeat `--source` for additional authorized text files. Use `--area KEY` when appropriate. The tool lists handoff claims and source locations. Portable mode shows the current summary only. Line numbers start at the first line of Markdown inside any outer code fence. Read the actual relevant entries, including same-day and backfilled evidence. Never assume the latest file modification date is the latest event.
- Compare each in-scope claim on the relevant pages with the latest evidence for the same item. For an unresolved claim check whether any part has been satisfied. Separate receipt, partial comments, completed review, permission and publication. Compare like with like. Different versions at different stages can both be correct.
- **Check cause and sequence before replying.** Match the date, revision, requested change and evidence of adoption. A shared topic or date cannot prove a causal link. Later feedback cannot explain an earlier edit without separate evidence of earlier delivery and adoption. Distinguish the event date from its logging date. Never turn silence into proof of inactivity, an unsent draft into an assigned next step, or a suggestion into an order.
- 中文核对时先按版本列出动作日期与反馈日期。凡写“根据某意见修改”，都要有原文证明该意见当时已收到、确实采纳且改动吻合。缺证据时拆成两件事，明说关联未证实。工作分工无法证明是否开工。只写原文明确的依赖，其余标待核实。回复前也检查结尾和概括是否误加了因果。
- For an explicit discrepancy report, separate **Stale records and discrepancies / 过期与差异** from the remaining tasks. For each difference give the old page and wording, new dated evidence with path, what is now true and what remains open. A newer partial result makes a blanket “none received” stale even if the rest is pending. Do not label compatible facts as conflicts. Report any discrepancies between how decisions were logged and what the source says. If none are found, name the comparisons and limits.
- State the verified checkpoint, current restrictions and who must do what next. Label suggestions and uncertain dependencies. Stop after reporting on read-only tasks. Unavailable evidence stays unverified.
