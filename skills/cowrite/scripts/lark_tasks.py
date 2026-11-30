#!/usr/bin/env python3
"""cowrite × 飞书 / Lark：从文档评论里找出要处理的事。

  lark_tasks.py tasks   <文档URL> [--name Claude] [--profile P]   # 作者 @Claude 派的活（未解决、未完成）
  lark_tasks.py accepts <文档URL> [--profile P]                   # AI 审稿建议里，作者回复了「接受」、还没改的

依赖已登录的 lark-cli（https://github.com/larksuite/cli）。只读，不改文档；改文档、回复、解决评论用 lark-cli：
  lark-cli [--profile P] drive +add-reply      --url <文档URL> --comment-id <id> --content '[{"type":"text","text":"🤖 收到，处理中"}]'
  lark-cli [--profile P] drive +resolve-comment --url <文档URL> --comment-id <id>
约定：AI 写的回复和审稿建议都以「🤖」开头，审稿建议写成「🤖【身份】意见」。只用标准库。
"""
import argparse, json, re, subprocess, sys

ACCEPT = re.compile(r"^\s*(接受|采纳|同意|好的?|改吧?|可以|行|ok|OK|yes|👍)\s*[。！!.]?\s*$")
DONE = ("🤖 已完成", "🤖 已改")


def lark(profile, *args):
    cmd = ["lark-cli"] + (["--profile", profile] if profile else []) + list(args)
    r = subprocess.run(cmd, capture_output=True, text=True)
    try:
        d = json.loads(r.stdout)
    except Exception:
        sys.exit(f"lark-cli 输出不是 JSON：{(r.stdout or r.stderr)[:400]}")
    if not d.get("ok"):
        sys.exit("lark-cli 失败：" + json.dumps(d.get("error", d), ensure_ascii=False)[:600])
    return d["data"]


def comments(url, profile):
    items, token = [], None
    while True:
        args = ["drive", "+list-comments", "--as", "user", "--url", url, "--solved-status", "false", "--page-size", "100"]
        if token:
            args += ["--page-token", token]
        d = lark(profile, *args)
        items += d.get("items") or []
        if not d.get("has_more"):
            return items
        token = d.get("page_token")


def text_of(reply):
    out = []
    for e in (reply.get("content") or {}).get("elements") or []:
        if e.get("text_run"):
            out.append(e["text_run"].get("text", ""))
        elif e.get("person"):
            out.append("@" + (e["person"].get("name") or e["person"].get("user_id") or "某人"))
    return "".join(out).strip()


def row(c, texts, **extra):
    return {"comment_id": c["comment_id"], "anchor_block_id": (c.get("extra") or {}).get("content_anchor_id"),
            "quote": c.get("quote"), "first": texts[0] if texts else "", **extra}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("what", choices=["tasks", "accepts"])
    ap.add_argument("url")
    ap.add_argument("--name", default="Claude", help="作者 @ 的名字，默认 Claude")
    ap.add_argument("--profile", help="lark-cli 的 profile（多账号时按文档域名选）")
    a = ap.parse_args()

    out = []
    for c in comments(a.url, a.profile):
        texts = [text_of(r) for r in (c.get("reply_list") or {}).get("replies") or []]
        if not texts or any(t.startswith(DONE) for t in texts):
            continue
        if a.what == "tasks":
            if re.search(rf"@\s*{re.escape(a.name)}\b", texts[0], re.I) or any(re.search(rf"@\s*{re.escape(a.name)}\b", t, re.I) for t in texts[1:] if not t.startswith("🤖")):
                ask = next(t for t in reversed(texts) if not t.startswith("🤖"))
                out.append(row(c, texts, ask=ask, claimed=any(t.startswith("🤖 收到") for t in texts)))
        else:
            if texts[0].startswith("🤖【") and any(ACCEPT.match(t) for t in texts[1:] if not t.startswith("🤖")):
                m = re.match(r"🤖【([^】]+)】(.*)", texts[0], re.S)
                out.append(row(c, texts, reviewer=m.group(1) if m else "", suggestion=(m.group(2) if m else texts[0]).strip()))
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
