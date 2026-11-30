---
name: cowrite
description: >
  人写、AI 当助理的写文档方式（cowrite）。作者全程不离开自己的文档：给大纲让 AI 起草初稿；一边自己改措辞，一边在评论里 @Claude 派活（补数字、做表格、画图表、精简一段、画画板），AI 在后台认领、做完填回原位，作者手上的活不用停；后台再派带具体身份的 AI 审稿人（资深负责人、合作的产品同学、新同事…），每人最多提 2 条建议挂成评论，作者回复「接受」AI 就去改。飞书 / Lark 文档走评论；Markdown、Notion、Google Docs 等用括号批注「（需要数字）」。用户说「帮我起草」「盯着这份文档」「处理一下文档里 @ 你的评论」「把括号补上」「画个能改的图」「找几个人帮我 review」「从老板/产品的角度挑挑刺」「cowrite」时用。不用于：不给大纲、让 AI 从零代写整篇。
  Human-led writing with an AI assistant, without leaving your doc: draft from your outline, pick up @Claude tasks from comments (numbers, tables, charts, tightening, whiteboards) and fill them in place, and run persona reviewers that leave at most two suggestions each and apply the ones you accept. Lark/Feishu via comments; Markdown, Notion, Google Docs via bracket notes.
---

# cowrite：你写，AI 当助理

**原则：想清楚的事留给人，干苦活的事交给 AI。** 结构、结论、取舍是作者的；找数据、做表、画图、
压措辞、挑刺是 AI 的。作者的正文 AI 不主动改，只改作者派给它的那一处。

整个过程作者不离开自己的文档：派活写在文档里，结果也回到文档里。

开始前确认两件事，拿不准就问：文档在哪（链接或路径）；数据从哪来（表格、后台导出、文件夹）。
各平台怎么读写见 [references/backends.md](references/backends.md)。

## 一、给大纲，起草

作者给一份大纲（几行就够：每节标题 + 想说的结论）。按大纲起草：

- 结论用作者的原话，只补支撑它的段落、数据位和图位；作者没给结论的地方写成问题留给他，不替他下结论。
- 需要数据、图的位置先留占位（飞书里挂一条 @Claude 评论给自己；其他平台写括号批注），后面按第二步补。
- 草稿写进文档后告诉作者「可以开始改了」，之后的改动以他为准。

## 二、边写边派活

作者一边改，一边随手派活：

| 平台 | 作者怎么派 | 你怎么看到 |
| --- | --- | --- |
| 飞书 / Lark | 选中一段文字发评论：「@Claude 补上本周总播放」「@Claude 做成表格」 | `python3 scripts/lark_tasks.py tasks <文档URL>` |
| Markdown / Notion / Google Docs | 正文里留括号：「（需要数字）」「（AI：做成表格）」 | `python3 scripts/scan.py <文档>` |

每个任务走同一个流程：

1. **认领**：飞书里回复这条评论「🤖 收到，处理中」，作者在评论区就能看到进度；其他平台在对话里报一声。
2. **做**：补数字（必须有出处，查不到就回复缺什么，不编）、做表格、画图表（出图片插到原位）、
   精简（只动被选中的那段）、画画板（见第三步）。挑案例、选方案这类判断做成候选让作者挑，不替他选。
3. **填回原位**：只改评论锚定的那一段 / 只替换那个括号，旁边作者的字不碰。
   飞书用 `docs +update --command str_replace` 或 `block_replace`（换整块前先看一眼原文）。
4. **收尾**：回复「🤖 已完成：<一句话说改了什么>」，再把评论标为已解决。重新读一遍文档核对位置。

**盯着文档**：作者说「帮我盯着」时，用你所在 agent 的定时 / 循环能力每 1～2 分钟跑一次第 2 步的命令，
只处理新出现的任务；作者在打字的那一段不去改，等他离开那段再填。

**图表**：数字先整理成一张表（CSV / JSON）再画，同一份文档里的图共用这张表，前后数字才对得上。
柱状、折线、漏斗、表格这几种够用；一张图只说一件事，标题写结论（「爆款那天涨粉占全周 6 成」），不写「数据图」。

## 三、画能改的图

流程图、关系图、全景图画成文档里能直接编辑的图，不出改一个字就得重画的死图片：

| 文档平台 | 画法 |
| --- | --- |
| 飞书 / Lark | **画板**：写一张 SVG，以 `<whiteboard type="svg">` 插进文档，会转成可编辑的框、文字、连线（简单图可用 Mermaid）；写法见 backends.md |
| Markdown（GitHub、Obsidian、Typora…） | ```` ```mermaid ```` 代码块 |
| Notion | Mermaid 代码块 |
| Google Docs / Word / 其他 | `.drawio` 文件 + 一张预览图 |

画板可以画得丰富：分区（泳道）+ 颜色分组 + 节点上的数字徽标 + 回环箭头 + 图例，控制在一屏能看清。
改已有的图时复用原来那张，不新建一张覆盖。

## 四、派 AI 审稿人

作者写到差不多时（或说「找人看看」），在后台派审稿人：

1. **选身份**：问作者这份文档给谁看，从 [references/personas/](references/personas/) 挑 2～3 张，或按作者描述的真人现写一张
   （格式见 `_模板.md`）。只说「帮我 review」得到的是客套话；身份越具体，意见越像真人。
2. **并行读**：每个身份一个 subagent，prompt 照 [references/review.md](references/review.md)。
   **每人最多 2 条建议**，挑他心里最要紧的；不支持 subagent 的环境就逐个身份各跑一遍。
3. **挂成评论**：每条建议锚定到它引用的原文，开头标身份：「🤖【运营负责人】……」。
   其他平台写进 `<文档名>.review.md`。
4. **作者决定**：作者回复「接受 / 好 / 改」或点 👍 → 你按建议改那一处，回复「🤖 已改：……」并标为已解决；
   回复「不用」或直接解决 → 不改。用 `python3 scripts/lark_tasks.py accepts <文档URL>` 找出被接受、还没改的建议。

## 不做的事

- 没有大纲就不起草整篇；不改作者没派活的正文。
- 不编数字、不编出处、不替作者做取舍。
- 不发消息、不改权限、不删文件；评论、回复、替换派活位置以外的写操作先问。
