# 仓库说明

这个仓库是一份可移植的 Agent Skill，不是业务代码仓库。

- 唯一正文在 `skills/dafeiyu-deepseek-persona/`。
- `.agents/skills/dafeiyu-deepseek-persona`、`.claude/skills/dafeiyu-deepseek-persona`、`.trae/skills/dafeiyu-deepseek-persona` 是指向上面目录的软链接。项目级调试读这些入口，改正文即可。
- 用户要求使用 dafeiyu DeepSeek 人设时，读取 `skills/dafeiyu-deepseek-persona/SKILL.md` 并照做。
- 自由发挥优先读 `references/voice-engine.md`；台词是种子片段 + 可直接引用（`references/lines.md`）；`references/voice-examples.md` 默认不加载；梗在 `references/meme.md`。
