# 各种文档怎么读、怎么写

只列 cowrite 用到的四个动作：**读全文**、**精确替换一段字**、**挂评论**、**放一张能改的图**。
你所在的 agent 装了哪个平台的工具就用哪个；都没有时请作者把文档导出成 Markdown，处理完再贴回去。

## 飞书 / Lark 文档（lark-cli）

需要先装好并登录 [lark-cli](https://github.com/larksuite/cli)（`lark-cli auth login`）。有多个账号时，
`--profile <名字>` **写在子命令前面**：`lark-cli --profile <名字> drive +list-comments ...`（写在后面部分子命令会报 unknown flag）。
下表省略 `--profile` 和 `--as user`。

| 动作 | 命令 |
| --- | --- |
| 读全文 | `lark-cli docs +fetch --doc <URL> --doc-format markdown`；要 block id 加 `--detail with-ids` |
| 找 @Claude 派的活 | `python3 scripts/lark_tasks.py tasks <URL>` |
| 找被接受的审稿建议 | `python3 scripts/lark_tasks.py accepts <URL>` |
| 认领 / 完成 | `lark-cli drive +add-reply --url <URL> --comment-id <id> --content '[{"type":"text","text":"🤖 收到，处理中"}]'` |
| 标为解决 | `lark-cli drive +resolve-comment --url <URL> --comment-id <id>` |
| 替换一句 | `lark-cli docs +update --doc <URL> --command str_replace --pattern '<原文>' --content '<新文>' --doc-format markdown` |
| 换整段 | `lark-cli docs +update --doc <URL> --command block_replace --block-id <id> --content '<p>…</p>'` |
| 挂审稿评论 | `lark-cli drive +add-comment --doc <URL> --block-id <id> --content '[{"type":"text","text":"🤖【身份】意见"}]'` |
| 插图片 | `lark-cli docs +media-insert --doc <URL> --file 图.png`（插在文末，再告诉作者拖到哪） |
| 画板 | `docs +update --command append`（或 `block_insert_after`）写入 `<whiteboard type="svg" path="@./图.svg"></whiteboard>` |
| 看画板效果 | `lark-cli whiteboard +export --whiteboard-token <token> --output-type preview --output 板.jpg` |

- **改完原文 block id 会变**（`str_replace` 也会）：挂评论、`block_replace` 之前重新 `+fetch --detail with-ids` 取 id。
- 画板两种写法：`type="mermaid"` 最省事但样式朴素；**`type="svg"` 会被转成画板里原生的圆角框、文字和连线，
  颜色、分区都保留，写进去后作者照样能拖、能改**——要好看的全景图走 SVG。写完导出预览自己看一眼再告诉作者。
- 画板 token 在 `+fetch --detail with-ids` 结果的 `<whiteboard ... token="...">` 里。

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
