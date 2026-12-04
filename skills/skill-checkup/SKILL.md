---
name: skill-checkup
description: 给本机装的 Agent Skill 做体检并瘦身：统计每个 skill 在 Claude Code 和 Codex 会话里真正被用了多少次、最近一次什么时候、装了多久，量出 skill 简介和 AGENTS.md / CLAUDE.md 常驻上下文各占多少，按「新装的留、久不用的下架、只在某类目录用的分区」出一张体检表；用户确认后再执行下架和分区，并实测两个 Agent 实际加载到哪些 skill。skill 越装越多、模型好像变笨了、会话一开始就塞满说明、想知道哪些 skill 从来没用过、想让某类 skill 只在某个目录出现时用。触发词：skill 体检、清理 skill、skill 太多了、上下文太长、哪些 skill 没用过、skill 分区、按项目加载 skill、AGENTS.md 太长、skill checkup, prune skills, skill usage stats, context bloat。不用于：写新 skill、审单个 skill 的写法、项目代码体检。
---

# skill-checkup · skill 体检

一句话：**skill 的简介每次会话都常驻上下文，装得越多、模型越笨。** 体检就是用真实使用记录决定哪些该留、哪些该下架、哪些只该在某类目录出现。

本 skill 只写判断和流程；统计、分区、验收都由 `scripts/` 里的脚本完成（只用 Python 标准库和 bash）。两个 Agent 怎么发现 skill 的实测规则在 `references/loading-rules.md`，**做分区前必读**。

## 流程

### 1. 体检（只读，直接做）

```bash
python3 scripts/skill_checkup.py --json /tmp/skill-checkup.json \
  [--dirs <分区目录>/.claude/skills ...] [--cwd <平时开会话的目录>]
```

输出三块：
- **体检表**：每个 skill 的 Claude 会话数、Codex 会话数、近 30 天、最近使用、安装日期（及来源）、简介字节、正文字节、入口位置、初步建议。
- **常驻上下文**：skill 简介总量，加上会话开在 `--cwd` 时会一路加载的 AGENTS.md / CLAUDE.md / memory 索引各多大。
- **在哪里被用**：每个 skill 被调用时会话开在哪些目录，分区的依据。

读表时注意（脚本口径的局限，向用户转述时要说）：
- Claude Code 会按 `cleanupPeriodDays` 清理旧会话记录（默认 30 天），表头会写最早记录日期；更早的使用看不到。
- Codex 只数「工具调用里读过 `SKILL.md`」的会话；会话开头的 skill 清单不算使用。
- 安装日期取锁文件、git 首次提交、文件创建时间里最早的；从别处复制过来的 skill 文件日期会偏晚，结合 git 日期看。
- 被别的 skill 当底层库引用的（如某个页面 skill 共用的脚本库）直接调用次数天然很低，不按次数下架。

### 2. 出建议，**交给用户确认**

把体检表整理成三档，用一张表给用户，不要直接动手：

| 档 | 默认判据（可按用户口径改） | 动作 |
| --- | --- | --- |
| 全局 | 跨领域、每周都在用、在多类目录都出现 | 留在用户级入口 |
| 分区 | 只在某类目录被用（工作 / 内容创作 / 研究…） | 挪到分区，只在那类目录加载 |
| 下架 | 装了超过 `--keep-new-days`（默认 14 天）且超过 `--stale-days`（默认 30 天）没用，或从没用过 | 挪进停用目录，不删 |

- **新装的不下架**：两周内装上、还没来得及用的保留，这是用户最常纠正的一点。
- 下架 = 挪进一个 Agent 不扫描的停用目录（如 `~/.agents/skills-disabled/`），本体和它的 git 仓库都不删，想用挪回来。
- 已停用、被新流程取代的 skill 直接下架，即使最近还被调用过。
- 分区按「会话开在哪」定，不按「skill 属于哪个项目」定：同一类活如果总是从某个上层目录开会话，分区就挂在那一层。

### 3. 执行（用户确认后）

1. **先存快照**：把各入口目录（`~/.claude/skills`、`~/.agents/skills`、`~/.codex/skills` 和分区目录）里每一项是软链还是实体、指向哪里，写进一份清单，回退靠它。
2. **下架**：从所有入口移除软链；入口里的实体目录挪进停用目录。
3. **分区**：
   - 分区根目录建 `.claude/skills/`，放指向本体的软链；
   - 分区 skill 的本体不能留在 `~/.agents/skills/`（Codex 会原生扫描那里，等于全局），挪到一个不被扫描的库目录，例如 `~/.agents/skill-library/`；
   - 跑 `scripts/skill_zones.sh` 把分区成员镜像进分区下每个 git 仓库（原因见 `references/loading-rules.md`）。分区成员变了就重跑。
4. **修路径**：`grep` 出脚本、说明文档、其他 skill 里写死的旧路径（`~/.claude/skills/<name>/...`、`~/.agents/skills/<name>/...`），能执行的代码必须改；历史日志和报告不改。
5. **改规则文件**：项目的 AGENTS.md 里如果写了「新 skill 放哪」，同步改成分区规则。规则文件本身太长的，把只在特定场景用的长段落挪进 `docs/`，原处留一句触发条件（「做 X 之前先读 `docs/...`」）和硬约束；别处按节号引用的，保留节号。

### 4. 验收

文件放对了不等于被加载了，以 Agent 自己报的为准：

```bash
scripts/list_loaded.sh <目录> both     # 各开一轮 Claude Code / Codex，列出实际看到的 skill
```

至少在三类目录各测一次：无关目录（只该有全局）、某个分区根、分区下的一个子仓库。测完给用户一张前后对照：每类目录加载的 skill 数、常驻字节数。

## 交付

- 体检表和建议用表格直接给用户；执行后给前后对照、快照清单位置、改了哪些路径。
- 会影响用户习惯的（比如「做某类活要在某个目录开会话」）单独说一句。

## 不做

- 不改 skill 内容本身、不评价 skill 写得好不好。
- 不删任何 skill 本体或仓库；不碰插件市场装的 skill（它们由插件管理器管）。
- 没有用户确认，不执行第 3 步。
