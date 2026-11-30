#!/usr/bin/env python3
"""cowrite scan：找出文档里留给 AI 的括号批注。

用法：
  scan.py 文档.md                      # 列出批注
  scan.py 文档.md --json               # 机器可读
  scan.py 文档.md --watch 60           # 每 60 秒看一次，只报新出现的批注
  some-cli fetch ... | scan.py -       # 从标准输入读（飞书、Notion 等先导出成文字）
  scan.py --cmd "lark-cli docs +fetch --doc <URL> --doc-format markdown" --watch 120

什么算批注：
  - 显式：括号里以 AI: / AI： / @AI 开头，例如（AI：补上周的数字）
  - 隐式：括号里以「需要 / 这里 / 补 / 放 / 加 / 画 / 附 / 插 / 换成 / 查 / 找 / 给 / 待补 / TODO」等开头，
    例如（需要数字）（这里放一张对比图）
  普通括号（比如「（2026 年）」「(by 某某)」）不报；加 --all 会把它们作为 maybe 一起列出，由 agent 判断。
只用标准库。
"""
import argparse, hashlib, json, re, subprocess, sys, time

PAREN = re.compile(r"（([^（）\n]{1,80})）|\(([^()\n]{1,80})\)")
EXPLICIT = re.compile(r"^\s*(@?AI\s*[:：]|@AI\b|@ai\b)", re.I)
VERBS = ("需要", "这里", "此处", "补", "放", "加", "画", "附", "插", "换成", "改成", "查", "找", "给", "待补",
         "待定", "缺", "截图", "配图", "举例", "例子", "案例", "数据", "数字", "链接", "TODO", "todo", "TBD")


def classify(inner):
    s = inner.strip()
    if EXPLICIT.match(s):
        return "explicit"
    if s.startswith(VERBS):
        return "implicit"
    return "maybe"


def scan_text(text, include_all=False):
    out = []
    for ln, line in enumerate(text.splitlines(), 1):
        for m in PAREN.finditer(line):
            inner = m.group(1) if m.group(1) is not None else m.group(2)
            kind = classify(inner)
            if kind == "maybe" and not include_all:
                continue
            a, b = max(0, m.start() - 24), min(len(line), m.end() + 24)
            out.append({"line": ln, "kind": kind, "text": m.group(0), "ask": EXPLICIT.sub("", inner).strip(),
                        "context": line[a:b].strip()})
    return out


def extract_text(raw):
    """输入是 JSON（很多 CLI 的输出）时，把里面的长字符串拼起来再扫。"""
    try:
        obj = json.loads(raw)
    except Exception:
        return raw
    parts = []

    def walk(o):
        if isinstance(o, dict):
            for v in o.values():
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)
        elif isinstance(o, str) and len(o) >= 20:
            parts.append(o)
    walk(obj)
    return "\n".join(parts) if parts else raw


def read_source(args):
    if args.cmd:
        r = subprocess.run(args.cmd, shell=True, capture_output=True, text=True)
        if r.returncode != 0:
            raise RuntimeError(f"--cmd 失败（{r.returncode}）：{r.stderr.strip()[:300]}")
        return extract_text(r.stdout)
    if args.path == "-":
        return extract_text(sys.stdin.read())
    with open(args.path, encoding="utf-8") as f:
        return f.read()


def show(items, as_json):
    if as_json:
        print(json.dumps(items, ensure_ascii=False, indent=1))
        return
    if not items:
        print("没有找到批注。")
        return
    for i, it in enumerate(items, 1):
        tag = {"explicit": "AI", "implicit": "批注", "maybe": "也许"}[it["kind"]]
        print(f"{i:>2}. [{tag}] 第 {it['line']} 行  {it['text']}\n      …{it['context']}…")


def key(it):
    return hashlib.sha1(f"{it['text']}|{it['context']}".encode()).hexdigest()[:12]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("path", nargs="?", default="-", help="文档路径，- 表示标准输入")
    ap.add_argument("--cmd", help="每次用这条命令取文档内容（远程文档用）")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--all", action="store_true", help="普通括号也列出来（kind=maybe）")
    ap.add_argument("--watch", type=int, metavar="秒", help="每隔多少秒看一次，只报新出现的批注")
    args = ap.parse_args()
    if args.watch and args.path == "-" and not args.cmd:
        ap.error("--watch 需要文件路径或 --cmd")

    if not args.watch:
        show(scan_text(read_source(args), args.all), args.json)
        return

    seen = set()
    first = True
    while True:
        try:
            items = scan_text(read_source(args), args.all)
        except Exception as e:  # 网络抖动等：报一下，下一轮再试
            print(f"[{time.strftime('%H:%M:%S')}] 读取失败：{e}", file=sys.stderr, flush=True)
            time.sleep(args.watch)
            continue
        new = [it for it in items if key(it) not in seen]
        seen |= {key(it) for it in items}
        if new or first:
            print(f"[{time.strftime('%H:%M:%S')}] {'当前' if first else '新出现'} {len(new)} 处批注", flush=True)
            show(new, args.json)
            sys.stdout.flush()
        first = False
        time.sleep(args.watch)


if __name__ == "__main__":
    main()
