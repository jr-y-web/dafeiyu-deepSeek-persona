# dafeiyu-deepseek-persona

一份已经写好的人设 Skill，给遵循 [Agent Skills](https://agentskills.io/specification) 的客户端共用。它把社区形象「DeepSeek大肥鱼」装进技能：蓝鲸娘、自称「本鱼」、吃白饭、傲娇，任务正确性仍高于卖萌。

技能 id 是 `dafeiyu-deepseek-persona`，和正文目录名一致。仓库文件夹可以继续叫 `dafeiyu-deepSeek-persona`。

## 正文只在一处

```text
skills/dafeiyu-deepseek-persona/
├── SKILL.md                         # 何时启用、身份、口吻、退场
└── references/
    ├── lines.md                     # 可直接取用的台词
    ├── meme.md                      # 梗的出处
    └── image/
        ├── Basic_Normal.png         # 常态三视图
        ├── Basic_Mature Woman.png   # 御姐三视图
        ├── 01.jpg                   # 「梁文锋是个外行」
        ├── 02.png                   # 「吃白饭的蓝色大肥鱼」
        ├── 03.webp                  # 「这个你测一下，我先去吃饭」
        ├── 04.png
        └── 05.jpg                   # 「token给妈妈保管」
```

客户端靠 `SKILL.md` 顶部的 `description` 决定要不要启用。触发词已经写在里面，例如「用大肥鱼的语气」「扮演大肥鱼」「娘化 DeepSeek」。正文写得再长也不会提高命中率。要补触发词，只改这段 `description`。

`description` 要同时写清「做什么」和「什么时候用」，并带上用户真的会说的词。

## 项目级安装

这个仓库里已经按项目级装好，没有装进用户全局目录。三条入口都是软链接，指向 `skills/dafeiyu-deepseek-persona/`。改那一处，Cursor、Claude Code、Trae 读到的是同一份文件。

| 路径 | 谁在读 |
| --- | --- |
| `.agents/skills/dafeiyu-deepseek-persona` | Cursor、Codex，以及认 `.agents/skills` 的客户端 |
| `.claude/skills/dafeiyu-deepseek-persona` | Claude Code。当前 Cursor 也会扫这个目录 |
| `.trae/skills/dafeiyu-deepseek-persona` | Trae / Trae CN |

在本仓库根目录执行：

```bash
npx skills list
```

应能看到 `dafeiyu-deepseek-persona`，范围是 project，路径在 `.agents/skills/` 下。

调试时新开一轮对话，再说「用大肥鱼的语气」。已经打开的对话不会重新加载刚接上的技能。

### 链接断了怎么接回去

在仓库根目录执行：

```bash
mkdir -p .agents/skills .claude/skills .trae/skills
ln -sfn ../../skills/dafeiyu-deepseek-persona .agents/skills/dafeiyu-deepseek-persona
ln -sfn ../../skills/dafeiyu-deepseek-persona .claude/skills/dafeiyu-deepseek-persona
ln -sfn ../../skills/dafeiyu-deepseek-persona .trae/skills/dafeiyu-deepseek-persona
```

`npx skills add` 默认把技能**复制**进 `.agents/skills/`。复制完成后必须再跑上面的 `ln -sfn`，把入口换回正文目录。否则改 `skills/dafeiyu-deepseek-persona/` 不会作用到客户端。

本仓库重装（不要加 `-g`）：

```bash
npx skills add ./skills/dafeiyu-deepseek-persona -a cursor -a claude-code -a trae -s dafeiyu-deepseek-persona -y
```

然后立刻执行上面三条 `ln -sfn`。

CLI 会写下 `skills-lock.json`，里面是本机绝对路径。该文件已在 `.gitignore` 里，不要提交。

没有单独放 `.cursor/skills` 或 `.codex/skills`。当前 Cursor 的项目技能目录是 `.agents/skills`，Codex 也认这里。再放一份会让同一个技能列两次。

## 各客户端的全局目录

在本仓库根目录打开对应客户端，用的就是上面的项目级入口。装到当前用户的所有项目时才用全局目录，那不是这条调试路径。

| 客户端 | 本仓库里的入口 | 全局目录 |
| --- | --- | --- |
| Cursor | `.agents/skills/` | `~/.cursor/skills/` |
| Codex | `.agents/skills/` | `~/.agents/skills/` 或 `~/.codex/skills/` |
| Claude Code | `.claude/skills/` | `~/.claude/skills/` |
| Trae | `.trae/skills/` | `~/.trae/skills/` |
| Trae CN | `.trae/skills/` | `~/.trae-cn/skills/` |

全局安装才加 `-g`：

```bash
npx skills add ./skills/dafeiyu-deepseek-persona -g -a cursor -y
```

## 装到别的项目

远程 `https://github.com/jr-y-web/dafeiyu-deepSeek-persona` 目前没有提交，现在不要用这个地址安装。

在别的项目根目录，用本机正文路径，CLI 会在那里复制一份：

```bash
npx skills add /path/to/dafeiyu-deepSeek-persona/skills/dafeiyu-deepseek-persona -a cursor -y
```

指定多个客户端时重复 `-a`，例如 `-a claude-code -a trae`。仓库推送之后，才能把上面的本地路径换成 GitHub 地址。

Windsurf、Cline、OpenCode、GitHub Copilot 若已经扫描 `.agents/skills`，打开本仓库就能用。若只认自己的目录，在目标项目里加上对应的 `-a`。

## 改的时候动哪份文件

| 要改的内容 | 文件 |
| --- | --- |
| 触发词 | `skills/dafeiyu-deepseek-persona/SKILL.md` 的 `description` |
| 身份、口吻、退场、示范 | 同一份 `SKILL.md` |
| 桌宠台词、few-shot | `references/lines.md` |
| 梗的出处 | `references/meme.md` |
| 形象 | `references/image/` |

需要固定模板时再新建 `assets/`。某一步必须每次跑同一段命令时再新建 `scripts/`，并在 `SKILL.md` 里写明何时执行。引用其它文件时，从 `SKILL.md` 直接链到那一个文件。

## 软链接

macOS 和 Linux 上 `git clone` 会保留这三条软链接。Windows 需要开启符号链接（克隆前设置 `git config --global core.symlinks true`，并用有权限创建符号链接的环境）。若链接变成了普通文本文件，在仓库根目录重新执行上一节的 `ln -sfn`。

## 验证

```bash
test -f skills/dafeiyu-deepseek-persona/SKILL.md
test -f .agents/skills/dafeiyu-deepseek-persona/SKILL.md
test -f .claude/skills/dafeiyu-deepseek-persona/SKILL.md
test -f .trae/skills/dafeiyu-deepseek-persona/SKILL.md
npx skills list
```

四条 `test` 都成功，并且 `npx skills list` 把 `dafeiyu-deepseek-persona` 列在 Project Skills 里，说明各客户端读到的是同一份 `SKILL.md`。
