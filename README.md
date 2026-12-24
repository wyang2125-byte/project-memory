# Project Memory

**Switch AI assistants and pick up where you left off.**

[Copy the prompt](prompts/en.md) · [Read a sample MEMORY.md](examples/en/MEMORY.md) · [中文指南](README.zh-CN.md) · [中文提示词](prompts/zh-CN.md)

Three weeks after sending out a draft, you open a fresh chat. Who read it? Why did you postpone publication? What still needs checking?

Project Memory helps you keep those answers in one Markdown file you control. The file also tells the next assistant how to maintain it. All you need is a chat and a text editor.

> **Prompt v0.3 · Public preview**
> The English and Chinese prompts, guides and fictional examples are available under the [MIT License](LICENSE).

## Try it in a minute

Copy [the stargazing guide's project memory](examples/en/MEMORY.md) into a fresh chat. Then send this message.

```text
It's May 11, 2026. The second reader replied. There is a ramp at the south gate, but they walked only half the route. They suggest publishing immediately. Pick up where we left off. Which notes are stale, and can we publish now?
```

Check the answer against three details.

- **Both readers have replied.** The note about waiting for the second reader is stale.
- **Half the route remains unchecked.** A ramp at the gate tells us little about the rest of the walk.
- **The author still needs to decide.** D002 replaced the plan to publish immediately. A reader recommended publication. The author has yet to approve it.

Try asking “Why did we change the plan?” The decision history should lead back to possible construction along the night route.

## Start your own project memory

1. **Set up.** Paste the [full prompt](prompts/en.md) into a conversation about your project. If you are starting fresh, add a short project description. Check the six points the assistant returns, correct any misunderstanding, then ask for the full document.
2. **Save.** Copy the approved text into a plain text file called `MEMORY.md`. Keep the maintenance instructions at the end. Save the actual drafts, images and reports separately and record where they live.
3. **Resume.** Paste or attach the latest copy in a new chat with any originals the task requires. Say “Pick up where we left off. Tell me where we stopped first.”
4. **Wrap up.** Say “Update the project memory. Let's stop here.” Review the changes and save the updated document yourself if the chat cannot write files.

For substantial changes, use two turns so you can check facts before the rewrite.

```text
Give me only the change list first. Separate decisions and reasons, actual changes to deliverables with evidence, and open work. Keep version numbers grounded in the records.
```

```text
Merge my confirmed changes into the previous memory. Keep earlier decisions, their original reasons and the maintenance instructions. Return the complete Markdown so I can save it.
```

## Before you save

Keep the previous copy for comparison. A model may overstate progress. Check three things before replacing your file.

- Both reports arrived. How far did each reader actually walk?
- You decided to add a map to draft 2. Has anyone edited the draft yet?
- Are the reasons for earlier decisions, unresolved questions and maintenance instructions still intact?

Share only material you are allowed to share. Review text and attachments for sensitive information. **Keep your own project memory in a location you control, outside this public repository.**

## For maintainers

Run the [pre-release regression tests](tests/regression/README.md) before each release. The v1 cases are in Chinese.
