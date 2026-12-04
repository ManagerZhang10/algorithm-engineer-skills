# 两个 Agent 怎么发现 skill（实测）

> 实测于 2026-12，Claude Code 2.1.335、Codex CLI 0.173.0，macOS。做法：在不同目录放只含 frontmatter 的探针 skill，
> 再用 `claude -p` / `codex exec` 在各目录问「你有哪些 skill」。版本升级后规则可能变，分区前用 `scripts/list_loaded.sh` 复测。

## Claude Code

| 位置 | 是否加载 |
| --- | --- |
| `~/.claude/skills/<name>/` | 任何目录都加载（用户级，全局） |
| 会话目录及其上级目录的 `.claude/skills/` | 加载，**向上找到 git 仓库根为止**；不在仓库里时一直找到家目录 |
| 会话目录的下级目录里的 `.claude/skills/` | 会话开始时不加载；会话中读写下级目录的文件也没有触发加载 |
| `~/.agents/skills/` | **不加载** |
| 插件里的 skill | 按插件启用状态加载，名字带 `插件名:` 前缀 |

## Codex

| 位置 | 是否加载 |
| --- | --- |
| `~/.agents/skills/<name>/` | **任何目录都加载**（Codex 原生的用户级目录） |
| `~/.codex/skills/<name>/` | 任何目录都加载 |
| 会话目录到 git 仓库根之间各级的 `.agents/skills/` | 加载 |
| 不在 git 仓库里 | 只看会话目录本身的 `.agents/skills/`，不往上找 |

## 由此得出的做法

1. **两边都只往上找到仓库根。** 一个上层目录下有很多独立仓库时，分区根的 `.claude/skills/` 只对开在分区根的会话有效；
   开在子仓库里的会话要靠 `skill_zones.sh` 把成员镜像进每个仓库（写进 `.git/info/exclude`，不进提交）。
2. **Codex 会扫 `~/.agents/skills/`。** 想让某个 skill 只在某类目录出现，它的本体就不能放在这里；放进一个不被扫描的库目录，
   各入口用软链指过去。
3. **Codex 的项目级 skill 受仓库边界限制更严**（不在仓库里时连上级都不看）。分区对 Codex 不好做时，可以只对 Claude Code 分区、
   Codex 侧保持全局，取舍写进项目规则文件。
4. **会话开在哪决定加载什么。** 分区前先用体检表的「在哪里被用」看会话通常开在哪一层，分区挂在那一层，避免用户改习惯。
