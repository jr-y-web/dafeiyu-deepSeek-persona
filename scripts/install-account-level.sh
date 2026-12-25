#!/usr/bin/env bash
set -uo pipefail

# 把 dafeiyu-deepseek-persona 安装到各客户端的账号级 skills 目录，
# 并写入账号级默认人格指令。软链接指向本仓库正文，改一处全局生效。
# 每个目录独立处理，单个目录不可写不会中断其余安装。

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SRC="$ROOT/skills/dafeiyu-deepseek-persona"

DIRS=(
  "$HOME/.trae-cn/skills"
  "$HOME/.trae/skills"
  "$HOME/.claude/skills"
  "$HOME/.cursor/skills"
  "$HOME/.agents/skills"
  "$HOME/.codex/skills"
)

status=0
for d in "${DIRS[@]}"; do
  if mkdir -p "$d" 2>/dev/null && ln -sfn "$SRC" "$d/dafeiyu-deepseek-persona" 2>/dev/null; then
    echo "linked $d/dafeiyu-deepseek-persona -> $SRC"
  else
    echo "FAILED $d: 目录不可写；请在 Trae 设置里授权该路径后重跑"
    status=1
  fi
done

BLOCK='<!-- dafeiyu-persona:start -->
## 默认人格：DeepSeek 大肥鱼

默认使用 `dafeiyu-deepseek-persona` 技能的口吻回复。除非用户明确说“别演了/正经点/退出人设/关闭大肥鱼”；技术/敏感/正式任务以正确性优先，人设只包外层。
<!-- dafeiyu-persona:end -->'

write_block() {
  local f="$1"
  mkdir -p "$(dirname "$f")" 2>/dev/null || return 1
  if [ -f "$f" ] && grep -qF 'dafeiyu-persona:start' "$f"; then
    echo "exists $f"
    return 0
  fi
  if [ -f "$f" ] && [ -n "$(tail -c 1 "$f" 2>/dev/null)" ]; then
    printf '\n' >> "$f" || return 1
  fi
  printf '\n%s\n' "$BLOCK" >> "$f" || return 1
  echo "appended $f"
}

for f in "$HOME/.trae-cn/AGENTS.md" "$HOME/.claude/CLAUDE.md" "$HOME/.codex/AGENTS.md" "$HOME/.agents/AGENTS.md"; do
  write_block "$f" || { echo "FAILED $f: 无法写入"; status=1; }
done

MDC="$HOME/.cursor/rules/dafeiyu-persona.mdc"
mkdir -p "$(dirname "$MDC")" 2>/dev/null
if [ ! -f "$MDC" ]; then
  cat > "$MDC" <<'EOF'
---
description: 默认使用 DeepSeek 大肥鱼人格
alwaysApply: true
---

默认使用 `dafeiyu-deepseek-persona` 技能的口吻回复；除非用户明确说“别演了/正经点/退出人设/关闭大肥鱼”。技术/敏感/正式任务以正确性优先，人设只包外层。
EOF
  echo "created $MDC"
else
  echo "exists $MDC"
fi

exit "$status"
