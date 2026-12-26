# Project Memory · 项目记忆

[English](README.md) · [下载 dev.9 源码包](https://codeload.github.com/wyang2125-byte/project-memory/zip/b3f53681f24189c93c48f940cf6e89cdc6e77287) · [查看 Skill](https://github.com/wyang2125-byte/project-memory/blob/b3f53681f24189c93c48f940cf6e89cdc6e77287/skills/project-memory/SKILL.md) · [MIT 许可](LICENSE)

**换一个 AI，接着上次的工作继续。**

Project Memory 是一款用于长期项目的 AI Skill。经你授权，Codex 或 Claude Code 可以把工作进度、决定和理由保存在你自己的 Markdown 文件里。换助手、换模型，或长对话被压缩后，助手可以从项目的 `MEMORY.md` 接手，沿用已有成果。

> **当前开发版 `0.4.0-dev.9`** · Skill 和安装脚本在 [`dev/v0.4` 分支](https://github.com/wyang2125-byte/project-memory/tree/dev/v0.4)。上方下载链接固定到 dev.9，方便不同助手使用同一版本。

## 换了助手，“第二点”还是原来那一条吗？

> 上次给策展人看的第二点是什么？当时为什么提这一条？

在虚构的[《潮汐展》导览项目](https://github.com/wyang2125-byte/project-memory/blob/b3f53681f24189c93c48f940cf6e89cdc6e77287/examples/skill/exhibition/MEMORY.md)中，策展人看过的第一稿把**在西厅增设问询台**列为第二点，方便初次到访的参观者找路。后来团队把这条提到了内部稿的第一位。按展示稿记录的顺序，换个助手也能找到你问的那一条。

你又问“试走的人都回复了吗？”这次要查[现场记录](https://github.com/wyang2125-byte/project-memory/blob/b3f53681f24189c93c48f940cf6e89cdc6e77287/examples/skill/exhibition/notes/walk.md)。上次交接时还在等乙的消息。后来乙回信了，但只走过西厅。**两人都已回复，东厅到西厅的路线仍待核实。**

## 用在自己的项目里

| 你可以直接说 | 助手如何接手 |
| --- | --- |
| “接着上次的调研，给我一份内部提纲。” | 沿用已有结论，保留样本范围和使用限制。数字矛盾或提出新论断时，再查对应原件。 |
| “只改第二点，其他照旧。” | 找到你看过的那版原文，按原编号修改。缺少原句时指出缺口。 |
| “这个解释先记下来，暂时别写进结论。” | 单独记下新观点，注明它依据的是哪一版材料，保留原有研究结论。 |
| “今天先到这里，保存进展。” | 在授权范围内更新交接，保留决定、理由和未完成事项。写入前用脚本检查版本和变更。 |

项目记忆和原稿由你保管。换设备或平台时，让新助手能读取最新交接和任务所需的材料，并保留相对路径。Skill 默认只读，保存需要你的授权和文件写入权限。建议在完成重要工作时让助手更新交接。关掉对话不会自动保存进度。

## 试用 dev.9

### 先看示例

[下载源码包](https://codeload.github.com/wyang2125-byte/project-memory/zip/b3f53681f24189c93c48f940cf6e89cdc6e77287)，解压后在仓库根目录运行以下命令。需要 Python 3.9 或以上版本，无需安装第三方库。示例使用虚构材料，命令只读本地文件。

```sh
python3 -B skills/project-memory/scripts/project_memory.py --root examples/skill/exhibition --discussion guide-1 --point 2
python3 -B skills/project-memory/scripts/project_memory.py --root examples/skill/exhibition --changes notes/walk.md
```

第一条查展示稿的第二点和理由。第二条查上次交接之后新收到的反馈。

### 安装到一个项目

在同一目录中，把 `../my-project` 换成已有项目的路径，按客户端任选一条预览安装。

```sh
# Codex
python3 -B skills/project-memory/scripts/install.py --client codex --root "../my-project" --guide

# Claude Code
python3 -B skills/project-memory/scripts/install.py --client claude --root "../my-project"
```

1. 核对预览中的目录和文件。确认后，在原命令末尾追加输出中的 `--apply --expect` 和预览编号，再运行一次。已有同名技能或项目指南时，先看[安装与兼容说明](https://github.com/wyang2125-byte/project-memory/blob/b3f53681f24189c93c48f940cf6e89cdc6e77287/docs/skill-v0.4.md#安装到一个项目)。
2. 在目标项目中新开对话。首次使用可以说“根据目前的项目资料，先给我一份交接预览，暂不保存”。核对后再让助手保存。已有项目记忆时，直接说“接着上次的工作继续”。
3. 自动调用取决于客户端和模型。需要时，在 Codex 中用 `$project-memory`，在 Claude Code 中用 `/project-memory`。

**保存前**，请核对原稿版本、发言人、日期对应的事件和授权范围。脚本可以检查结构和版本，事实判断仍需要人来把关。请勿把私人项目记忆或敏感材料上传到本公开仓库。

## 普通聊天与其他资料

没有文件工具也可以使用[中文提示词 v0.3](prompts/zh-CN.md)。把[《第一次看星星》示例](examples/zh-CN/MEMORY.md)贴进新对话，问“为什么推迟发布？”使用自己的资料时，请手动保存更新后的 Markdown。

[命令与写回格式](https://github.com/wyang2125-byte/project-memory/blob/b3f53681f24189c93c48f940cf6e89cdc6e77287/skills/project-memory/references/usage.md) · [核验方法（英文）](https://github.com/wyang2125-byte/project-memory/blob/b3f53681f24189c93c48f940cf6e89cdc6e77287/skills/project-memory/references/verification.md) · [发布前回归测试](tests/regression/README.md)
