# 各种文档怎么读、怎么写

只列 cowrite 用到的四个动作：**读全文**、**精确替换一段字**、**挂评论**、**放一张能改的图**。
你所在的 agent 装了哪个平台的工具就用哪个；都没有时请作者把文档导出成 Markdown，处理完再贴回去。

## 飞书 / Lark 文档（lark-cli）

需要先装好并登录 [lark-cli](https://github.com/larksuite/cli)（`lark-cli auth login`）。
用户有多个账号（profile）时，每条命令带 `--profile <名字>`；按文档所在的域名选。

| 动作 | 命令 |
| --- | --- |
| 读全文 | `lark-cli docs +fetch --doc <URL> --doc-format markdown` |
| 找批注 | `python3 scripts/scan.py --cmd "lark-cli docs +fetch --doc <URL> --doc-format markdown"` |
| 替换括号 | `lark-cli docs +update --doc <URL> --command str_replace --pattern '（需要数字）' --content '（胜率 62% → 71%）' --doc-format markdown` |
| 插图片 | `lark-cli docs +media-insert --doc <URL> --file 图.png`（插在文末，再告诉作者拖到哪） |
| 画板 | 先在文档里插一个画板（或让作者插），再 `lark-cli docs +whiteboard-update` 写 Mermaid |
| 挂评论 | `lark-cli drive +add-comment --doc <URL> ...`（参数看 `lark-cli drive +add-comment --help`） |

- `str_replace` 只认单段内的纯文字；括号跨了格式（加粗、链接）就先 `--detail with-ids` 取块 id，用 `block_replace` 换整块，换之前把整块原文给作者看。
- 写完马上重新 `+fetch` 核对：作者可能同时在改，块 id 会变。

## Markdown（本地文件、Git 仓库、Obsidian、Typora…）

| 动作 | 做法 |
| --- | --- |
| 读全文 / 找批注 | `python3 scripts/scan.py 文档.md` |
| 替换括号 | 编辑工具的精确替换（old → new），old 只写括号本身，保证唯一匹配 |
| 能改的图 | ```` ```mermaid ```` 代码块；复杂的出 `.drawio` 放在文档旁边 |
| 评论 | 写进 `文档名.review.md`：每条「> 原文引用」+「**谁**：意见」 |

## Notion

有 Notion 的 MCP / 连接器时：按页面 id 读块、改块里的文字、加评论；图用 Mermaid 代码块。
没有时请作者「导出为 Markdown」，处理后把替换清单给他手动贴。

## Google Docs

有 Google Docs 连接器时：读全文、按文字查找替换、加评论。Google Docs 没有原生 Mermaid，
图出 `.drawio` + 预览图，预览图插进文档，源文件放在同一个云盘目录。

## 其他（Word、Confluence、语雀…）

有对应工具就照上面四个动作做；没有就走「导出 Markdown → 处理 → 给作者一份替换清单」。
