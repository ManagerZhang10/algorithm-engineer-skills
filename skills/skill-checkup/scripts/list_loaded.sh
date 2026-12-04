#!/usr/bin/env bash
# list_loaded.sh：在指定目录各开一个非交互会话，让 Claude Code 和 Codex 报出它们实际看到的 skill。
# 用来验收分区和下架：文件放对了不等于被加载了，以 Agent 自己报的为准。
#
# 用法：list_loaded.sh <目录> [claude|codex|both]   结果打印到标准输出，每个 Agent 一段
# 会真实调用一次模型（各一轮对话），按你的账号计费。
set -uo pipefail
dir=${1:?用法：list_loaded.sh <目录> [claude|codex|both]}; which=${2:-both}
Q='List the names of ALL skills available to you right now (every one, including plugin and built-in ones), one per line, names only, nothing else.'
cd "$dir" || exit 1
if [ "$which" != codex ] && command -v claude >/dev/null; then
  echo "== Claude Code @ $dir"; claude -p "$Q" </dev/null 2>/dev/null | sed 's/^[-* `]*//; s/`$//' | grep -v '^$' | sort
fi
if [ "$which" != claude ] && command -v codex >/dev/null; then
  echo "== Codex @ $dir"; codex exec --skip-git-repo-check "$Q" </dev/null 2>/dev/null | sed 's/^[-* `]*//; s/`$//' | grep -v '^$' | sort
fi
