#!/usr/bin/env python3
"""skill 体检：每个 skill 用了多少次、最近一次什么时候、装了多久、常驻上下文占多少，给出保留 / 分区 / 下架建议。

只读，不改任何文件。只用 Python 标准库。

数据来源（都在本机）：
  Claude Code 会话记录  ~/.claude/projects/*/*.jsonl   数 Skill 工具调用和 /<skill> 斜杠命令
  Codex 会话记录        ~/.codex/sessions/**/*.jsonl   数工具调用里读过 skills/<name>/SKILL.md 的会话
  （Codex 会话开头会列出所有 skill 的路径，只数工具调用，避免把「列出来」算成「用过」）

用法：
  python3 skill_checkup.py                        # 默认扫 ~/.claude/skills ~/.agents/skills ~/.codex/skills
  python3 skill_checkup.py --dirs ~/work/.claude/skills --cwd ~/work/some-repo
  python3 skill_checkup.py --json out.json        # 另存明细
  python3 skill_checkup.py --keep-new-days 14 --stale-days 30
"""
import argparse, collections, datetime as dt, glob, json, os, re, subprocess, sys

HOME = os.path.expanduser('~')
DEFAULT_DIRS = ['~/.claude/skills', '~/.agents/skills', '~/.codex/skills']
SKILL_PATH = re.compile(r'skills/([A-Za-z0-9_.-]+)/SKILL\.md')
CMD = re.compile(r'<command-name>/?([A-Za-z0-9_:.-]+)</command-name>')


def frontmatter(path):
    try:
        txt = open(path, encoding='utf-8', errors='ignore').read()
    except OSError:
        return '', 0
    m = re.match(r'---\n(.*?)\n---\n', txt, re.S)
    fm = m.group(1) if m else ''
    d = re.search(r'^description:\s*(.*?)(?=^\w[\w-]*:|\Z)', fm, re.S | re.M)
    return (d.group(1).strip() if d else ''), len(txt.encode())


def install_date(skill_dir, lock):
    """取能拿到的最早日期：skills CLI 锁文件 > SKILL.md 在 git 里首次加入 > 文件创建时间（复制会重置，偏晚）。"""
    name = os.path.basename(skill_dir)
    cands = []
    if name in lock:
        cands.append((lock[name][:10], 'lock'))
    real = os.path.realpath(skill_dir)
    try:
        out = subprocess.run(['git', '-C', real, 'log', '--diff-filter=A', '--format=%ad', '--date=short', '--', 'SKILL.md'],
                             capture_output=True, text=True, timeout=10).stdout.split()
        if out:
            cands.append((out[-1], 'git'))
    except Exception:
        pass
    try:
        st = os.stat(os.path.join(real, 'SKILL.md'))
        ts = getattr(st, 'st_birthtime', st.st_mtime)
        cands.append((dt.date.fromtimestamp(ts).isoformat(), 'file'))
    except OSError:
        pass
    return min(cands) if cands else ('', '')


def read_lock():
    p = os.path.join(HOME, '.agents/.skill-lock.json')
    try:
        return {k: v.get('installedAt', '') for k, v in json.load(open(p)).get('skills', {}).items()}
    except Exception:
        return {}


def scan_claude(names, cut):
    use = collections.Counter(); recent = collections.Counter(); last = {}; cwds = collections.defaultdict(collections.Counter)
    for f in glob.glob(os.path.join(HOME, '.claude/projects/*/*.jsonl')):
        cwd, seen, ts_last = None, set(), ''
        try:
            fh = open(f, encoding='utf-8', errors='ignore')
        except OSError:
            continue
        for line in fh:
            if cwd is None and '"cwd"' in line:
                try: cwd = json.loads(line).get('cwd')
                except Exception: pass
            if '"Skill"' not in line and 'command-name' not in line:
                continue
            try: d = json.loads(line)
            except Exception: continue
            ts = d.get('timestamp', '')[:10]
            content = (d.get('message') or {}).get('content')
            hits = []
            if isinstance(content, list):
                for b in content:
                    if isinstance(b, dict) and b.get('type') == 'tool_use' and b.get('name') == 'Skill':
                        hits.append(str((b.get('input') or {}).get('skill', '')).split(':')[-1])
            elif isinstance(content, str):
                hits += [m.split(':')[-1] for m in CMD.findall(content)]
            for s in hits:
                if s in names and s not in seen:
                    seen.add(s); use[s] += 1
                    if ts: last[s] = max(last.get(s, ''), ts)
                    if ts >= cut: recent[s] += 1
                    cwds[s][cwd or '?'] += 1
    return use, recent, last, cwds


def scan_codex(names, cut):
    use = collections.Counter(); recent = collections.Counter(); last = {}
    for f in glob.glob(os.path.join(HOME, '.codex/sessions/**/*.jsonl'), recursive=True):
        seen = set()
        try:
            fh = open(f, encoding='utf-8', errors='ignore')
        except OSError:
            continue
        for line in fh:
            if 'SKILL.md' not in line:
                continue
            try: d = json.loads(line)
            except Exception: continue
            p = d.get('payload') or {}
            if p.get('type') not in ('function_call', 'custom_tool_call', 'local_shell_call'):
                continue
            args = json.dumps(p.get('arguments') or p.get('input') or p.get('action') or '')
            ts = d.get('timestamp', '')[:10]
            for s in set(SKILL_PATH.findall(args)):
                if s in names and s not in seen:
                    seen.add(s); use[s] += 1
                    if ts: last[s] = max(last.get(s, ''), ts)
                    if ts >= cut: recent[s] += 1
    return use, recent, last


def instruction_chain(cwd):
    """会话开在 cwd 时，两个 Agent 会常驻加载的指令文件（向上找到 git 仓库根；Claude Code 再加用户级）。"""
    files = []
    d = os.path.realpath(cwd)
    root = subprocess.run(['git', '-C', d, 'rev-parse', '--show-toplevel'], capture_output=True, text=True).stdout.strip()
    while True:
        for n in ('AGENTS.md', 'CLAUDE.md'):
            p = os.path.join(d, n)
            if os.path.isfile(p): files.append(p)
        if d in (HOME, '/'):
            break
        d = os.path.dirname(d)
    for p in ('~/.claude/CLAUDE.md', '~/.codex/AGENTS.md'):
        p = os.path.expanduser(p)
        if os.path.isfile(p): files.append(p)
    mem = glob.glob(os.path.join(HOME, '.claude/projects', re.sub(r'[^A-Za-z0-9]', '-', os.path.realpath(cwd)), 'memory/MEMORY.md'))
    files += mem
    return [(p, os.path.getsize(p)) for p in dict.fromkeys(files)], root


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--dirs', nargs='*', default=[], help='额外要体检的 skills 目录（分区目录、项目 .claude/skills 等）')
    ap.add_argument('--no-default-dirs', action='store_true', help='不扫默认的三个用户级目录')
    ap.add_argument('--cwd', default=os.getcwd(), help='量常驻指令文件时假定会话开在哪个目录')
    ap.add_argument('--keep-new-days', type=int, default=14, help='装了不到这么多天的不建议下架')
    ap.add_argument('--stale-days', type=int, default=30, help='超过这么多天没用过的建议下架')
    ap.add_argument('--json', help='明细另存为 JSON')
    a = ap.parse_args()

    today = dt.date.today()
    cut = (today - dt.timedelta(days=30)).isoformat()
    dirs = ([] if a.no_default_dirs else DEFAULT_DIRS) + a.dirs
    skills = {}  # name -> {'paths': [entry dirs], 'skill_dir': first resolvable}
    for d in dirs:
        d = os.path.expanduser(d)
        if not os.path.isdir(d): continue
        for n in sorted(os.listdir(d)):
            p = os.path.join(d, n)
            if n.startswith('.') or not os.path.isfile(os.path.join(p, 'SKILL.md')):
                continue
            s = skills.setdefault(n, {'entries': [], 'dir': p})
            s['entries'].append(d.replace(HOME, '~'))
    if not skills:
        sys.exit('没找到任何 skill（检查 --dirs）')
    names = set(skills)
    lock = read_lock()
    cu, cr, cl, cwds = scan_claude(names, cut)
    xu, xr, xl = scan_codex(names, cut)

    rows = []
    for n, s in skills.items():
        desc, body = frontmatter(os.path.join(s['dir'], 'SKILL.md'))
        inst, src = install_date(s['dir'], lock)
        last = max(cl.get(n, ''), xl.get(n, ''))
        age = (today - dt.date.fromisoformat(inst)).days if inst else None
        idle = (today - dt.date.fromisoformat(last)).days if last else None
        total = cu[n] + xu[n]
        if age is not None and age < a.keep_new_days:
            sug = '保留（新装）'
        elif total == 0 or (idle is not None and idle > a.stale_days):
            sug = '建议下架'
        else:
            sug = '保留'
        top = ', '.join(f"{c.replace(HOME, '~')}×{k}" for c, k in cwds[n].most_common(3))
        rows.append(dict(name=n, claude=cu[n], codex=xu[n], recent30=cr[n] + xr[n], last=last or '-', installed=inst or '?',
                         installed_from=src, idle_days=idle, desc_bytes=len(desc.encode()), body_bytes=body,
                         entries=s['entries'], top_cwds=top, suggestion=sug))
    rows.sort(key=lambda r: (-(r['claude'] + r['codex']), r['name']))

    print(f"# skill 体检（{today}）\n")
    print(f"扫描入口：{', '.join(os.path.expanduser(d).replace(HOME, '~') for d in dirs)}；Claude Code 记录 {len(glob.glob(os.path.join(HOME, '.claude/projects/*/*.jsonl')))} 个会话，"
          f"Codex 记录 {len(glob.glob(os.path.join(HOME, '.codex/sessions/**/*.jsonl'), recursive=True))} 个会话。")
    cc_files = glob.glob(os.path.join(HOME, '.claude/projects/*/*.jsonl'))
    oldest = min((dt.date.fromtimestamp(os.path.getmtime(f)) for f in cc_files), default=today)
    print(f"Claude Code 记录最早到 {oldest}（它按 settings 的 cleanupPeriodDays 清理旧记录，默认 30 天），更早的使用不在统计里。\n")
    print('| skill | Claude | Codex | 近30天 | 最近使用 | 安装 | 简介字节 | 正文字节 | 入口 | 建议 |')
    print('|---|---|---|---|---|---|---|---|---|---|')
    for r in rows:
        print(f"| {r['name']} | {r['claude']} | {r['codex']} | {r['recent30']} | {r['last']} | {r['installed']}（{r['installed_from']}） | "
              f"{r['desc_bytes']} | {r['body_bytes']} | {'; '.join(r['entries'])} | {r['suggestion']} |")

    desc_total = sum(r['desc_bytes'] for r in rows)
    chain, root = instruction_chain(a.cwd)
    print(f"\n## 常驻上下文（会话开在 {a.cwd.replace(HOME, '~')}）\n")
    print(f"- 上面所有入口的 skill 简介合计 {desc_total} 字节，共 {len(rows)} 个（分区目录只在对应目录下的会话里加载）")
    for p, sz in chain:
        print(f"- {p.replace(HOME, '~')}：{sz} 字节")
    print("- 以上是 Claude Code 视角（CLAUDE.md 沿父目录一路加载，含其 @ 导入的 AGENTS.md）；Codex 的 AGENTS.md 只从仓库根读到会话目录")
    print(f"- git 仓库根：{(root or '（不在仓库里）').replace(HOME, '~')}；两个 Agent 找项目 skill 都只向上找到这里")
    print("\n## 每个 skill 主要在哪里被用（决定分区）\n")
    for r in rows:
        if r['top_cwds']:
            print(f"- {r['name']}：{r['top_cwds']}")
    if a.json:
        json.dump(rows, open(a.json, 'w'), ensure_ascii=False, indent=1)
        print(f"\n明细：{a.json}")


if __name__ == '__main__':
    main()
