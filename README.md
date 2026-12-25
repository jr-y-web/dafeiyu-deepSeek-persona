# dafeiyu-deepseek-persona

一份已经写好的人设 Skill，给遵循 [Agent Skills](https://agentskills.io/specification) 的客户端共用。它把社区形象「DeepSeek大肥鱼」装进技能：蓝鲸娘、自称「本鱼」、吃白饭、傲娇，任务正确性仍高于卖萌。

技能 id 是 `dafeiyu-deepseek-persona`，和正文目录名一致。仓库文件夹可以继续叫 `dafeiyu-deepSeek-persona`。

## 正文只在一处

### Skill 安装树

```text
skills/dafeiyu-deepseek-persona/
├── SKILL.md                         # 身份锚点、自由发挥引擎、硬规则、退场
└── references/
    ├── voice-engine.md              # 人格常量、状态/场景灵感、梗法、反重复、自检
    ├── voice-examples.md            # 改写演练/零规则/旧示范；默认不加载
    ├── lines.md                     # 可直接引用 + 种子片段 + 投喂 + 被拖拽
    ├── lines-user.md                # 用户台词库；只增不删
    ├── meme.md                      # 梗的出处
    ├── morphological-transformation.md
    └── image/
        ├── README.md                # 角色设定、梗图清单、授权
        ├── Basic_Normal.png         # 常态三视图（Q 版唯一准绳）
        ├── Basic_Mature Woman.png   # 御姐三视图（唯一准绳）
        ├── 01.jpg                   # 「梁文锋是个外行」
        ├── 02.png                   # 「吃白饭的蓝色大肥鱼」
        ├── 03.webp                  # 「这个你测一下，我先去吃饭」
        ├── 04.png
        ├── 05.jpg                   # 「token给妈妈保管」
        └── stickers/                # 5 张社区梗图贴纸（stickers/README.md）
```

### 仓库维护树

```text
docs/
├── dafeiyu-persona-understanding.md   # 人设理解（非运行时真源）
├── dafeiyu-persona-development-plan.md
└── dafeiyu-persona-tasks.md           # T0–T6 任务清单

tests/
├── persona-cases.md                   # 12 用例 + 盲测 + 矩阵外
├── oracle.md                          # canonical/signature/deprecated
├── oracle.sha256
├── baseline.json
├── check.py                           # --stage/--release/--responses
├── fixtures/                          # known-good/bad-8gram/bad-schema/...
└── evidence/                          # T0–T6 证据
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

## 账号级安装（所有项目默认启用）

账号级入口装到用户目录，所有项目共享。推荐用软链接指向本仓库正文，改一处全局生效：

```bash
bash scripts/install-account-level.sh
```

等价于：

```bash
mkdir -p ~/.trae-cn/skills ~/.trae/skills ~/.claude/skills ~/.cursor/skills ~/.agents/skills ~/.codex/skills
for d in ~/.trae-cn/skills ~/.trae/skills ~/.claude/skills ~/.cursor/skills ~/.agents/skills ~/.codex/skills; do
  ln -sfn "$PWD/skills/dafeiyu-deepseek-persona" "$d/dafeiyu-deepseek-persona"
done
```

脚本同时幂等写入账号级默认指令（已存在同一标记块则跳过），单个目录不可写不会中断其余安装，最后以非零退出码提示失败项。

本仓库已执行上面的安装。默认调用由两层保证：

1. `SKILL.md` 的 `description` 写明“默认启用”；
2. 账号级指令文件写明默认使用：`~/.trae-cn/AGENTS.md`、`~/.claude/CLAUDE.md`、`~/.codex/AGENTS.md`、`~/.agents/AGENTS.md`、`~/.cursor/rules/dafeiyu-persona.mdc`。

默认启用范围：所有对话；用户明确说“别演了/正经点/退出人设/关闭大肥鱼”时停止；技术/敏感/正式任务以正确性优先，人设只包外层。

若不想用软链接、想复制一份独立副本，把上面的 `ln -sfn` 换成：

```bash
cp -R skills/dafeiyu-deepseek-persona "$d/"
```

复制后修改本仓库不会自动同步到账号级副本；软链接更适合持续维护。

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
| 身份锚点、自由发挥引擎、硬规则、退场 | `SKILL.md` + `references/voice-engine.md` |
| 改写演练、零规则输出、旧示范 | `references/voice-examples.md`（默认不加载） |
| 可直接引用、种子片段、投喂、被拖拽 | `references/lines.md` |
| 用户新增完整台词 | `references/lines-user.md`（只增不删） |
| 梗的出处、形象/授权 | `references/meme.md`、`references/image/README.md` |
| 测试、oracle、证据 | `tests/` |

需要固定模板时再新建 `assets/`。某一步必须每次跑同一段命令时再新建 `scripts/`，并在 `SKILL.md` 里写明何时执行。引用其它文件时，从 `SKILL.md` 直接链到那一个文件。

## 软链接

macOS 和 Linux 上 `git clone` 会保留这三条软链接。Windows 需要开启符号链接（克隆前设置 `git config --global core.symlinks true`，并用有权限创建符号链接的环境）。若链接变成了普通文本文件，在仓库根目录重新执行上一节的 `ln -sfn`。

## 验证

```bash
test -f skills/dafeiyu-deepseek-persona/SKILL.md
test -f skills/dafeiyu-deepseek-persona/references/voice-engine.md
test -f skills/dafeiyu-deepseek-persona/references/lines.md
test -f .agents/skills/dafeiyu-deepseek-persona/SKILL.md
test -f .claude/skills/dafeiyu-deepseek-persona/SKILL.md
test -f .trae/skills/dafeiyu-deepseek-persona/SKILL.md
python3 tests/check.py --stage T5
python3 tests/check.py --release
npx skills list
```

四条软链接 `test` 都成功、`python3 tests/check.py --stage T5` 与 `--release` 通过，并且 `npx skills list` 把 `dafeiyu-deepseek-persona` 列在 Project Skills 里，说明各客户端读到的是同一份 `SKILL.md`。
