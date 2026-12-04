#!/usr/bin/env bash
# skill_zones.sh：把「分区 skill」镜像进分区下的每个 git 仓库。
#
# 为什么要它：Claude Code 和 Codex 找项目级 skill 时，从会话目录往上只找到 git 仓库根就停。
# 把 skill 放在上层目录的 .claude/skills/（分区根）只对开在分区根的会话有效；开在下面某个仓库里的会话看不到。
# 本脚本把分区根的成员逐个软链进各仓库的 .claude/skills/，并写进该仓库的 .git/info/exclude，
# 不进提交、不影响协作者。分区成员只在分区根维护，改完重跑即可（幂等，会清掉已移出分区的软链）。
#
# 配置分区（二选一）：
#   环境变量  SKILL_ZONES=~/work:~/study
#   配置文件  ~/.config/skill-zones/zones（每行一个分区根目录，# 开头为注释；可用 SKILL_ZONES_CONF 换位置）
# 每个分区根目录下要有 .claude/skills/，里面是该分区的 skill（通常是指向本体的软链）。
#
# 用法：skill_zones.sh [sync]    同步
#       skill_zones.sh status    看各分区成员和已挂载仓库数
#       SKILL_ZONES_DEPTH=5      向下找仓库的最大深度（默认 5）
set -euo pipefail

CONF=${SKILL_ZONES_CONF:-$HOME/.config/skill-zones/zones}
ZONES=()
if [ -n "${SKILL_ZONES:-}" ]; then
  IFS=: read -r -a ZONES <<< "$SKILL_ZONES"
elif [ -f "$CONF" ]; then
  while IFS= read -r l; do
    case "$l" in ''|\#*) continue;; esac
    ZONES+=("${l/#\~/$HOME}")
  done < "$CONF"
else
  echo "没配分区：把分区根目录逐行写进 $CONF，或设 SKILL_ZONES=dir1:dir2" >&2; exit 1
fi
DEPTH=${SKILL_ZONES_DEPTH:-5}
MARK="# skill-zones (auto)"

repos_in(){ find "$1" -mindepth 2 -maxdepth "$DEPTH" -name .git \
  -not -path '*/node_modules/*' -not -path '*/vendor/*' -not -path '*/third_party/*' \
  -not -path '*/.claude/*' -not -path '*/.agents/*' 2>/dev/null \
  | while read -r g; do dirname "$g"; done; }

exclude_file(){ local d; d=$(git -C "$1" rev-parse --git-common-dir 2>/dev/null) || return 1
  [[ "$d" = /* ]] || d="$1/$d"; mkdir -p "$d/info"; echo "$d/info/exclude"; }

sync_repo(){ local repo=$1 zone=$2 ex sk n e tmp
  ex=$(exclude_file "$repo") || return 0
  sk="$repo/.claude/skills"; mkdir -p "$sk"
  # 清掉上次挂的、但已不在分区里的
  if grep -qF "$MARK" "$ex" 2>/dev/null; then
    while read -r line; do
      n=${line#/.claude/skills/}
      if [ -e "$zone/.claude/skills/$n" ]; then continue; fi
      if [ -L "$sk/$n" ]; then rm "$sk/$n"; fi
    done < <(awk -v m="$MARK" '$0==m{f=1;next} f&&/^\/\.claude\/skills\//{print;next} {f=0}' "$ex")
  fi
  # 挂上分区成员；仓库自己已有同名 skill（实体目录）的不覆盖
  for e in "$zone/.claude/skills"/*; do
    [ -e "$e" ] || continue
    n=$(basename "$e")
    if [ -L "$sk/$n" ] || [ ! -e "$sk/$n" ]; then ln -sfn "$e" "$sk/$n"; fi
  done
  # 重写 exclude 里本脚本那一块
  tmp=$(mktemp)
  awk -v m="$MARK" '$0==m{skip=1;next} skip&&/^\/\.claude\/skills\//{next} {skip=0;print}' "$ex" 2>/dev/null > "$tmp" || true
  { cat "$tmp"; echo "$MARK"
    for e in "$sk"/*; do n=$(basename "$e")
      if [ -L "$e" ] && [[ "$(readlink "$e")" == "$zone/.claude/skills/"* ]]; then echo "/.claude/skills/$n"; fi
    done; } > "$ex"
  rm -f "$tmp"
  rmdir "$sk" 2>/dev/null || true
}

cmd=${1:-sync}
for z in "${ZONES[@]}"; do
  if [ ! -d "$z/.claude/skills" ]; then echo "跳过 ${z}：没有 .claude/skills/" >&2; continue; fi
  if [ "$cmd" = status ]; then
    echo "== ${z}（$(ls "$z/.claude/skills" | wc -l | tr -d ' ') 个）：$(ls "$z/.claude/skills" | tr '\n' ' ')"
    c=0; t=0; first=$(ls "$z/.claude/skills" | head -1)
    while read -r r; do t=$((t+1)); if [ -L "$r/.claude/skills/$first" ]; then c=$((c+1)); fi; done < <(repos_in "$z")
    echo "   已挂载仓库：$c / $t"
    continue
  fi
  n=0; while read -r r; do sync_repo "$r" "$z"; n=$((n+1)); done < <(repos_in "$z")
  echo "${z}：已同步 $n 个仓库"
done
