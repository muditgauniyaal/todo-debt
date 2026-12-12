#!/usr/bin/env python3
"""todo-debt: your TODOs have aged.

Scans a repo for TODO / FIXME / HACK / XXX comments, uses git blame
to find who wrote each one and when, then charges interest. Old
TODOs are not comments any more. They are liabilities with families.

100% local. No server, no account, no network code. Nothing is
uploaded or stored anywhere. Zero dependencies.
"""
from __future__ import annotations

import argparse
import collections
import html
import json
import math
import os
import re
import subprocess
import sys
from datetime import date, datetime
from pathlib import Path

__version__ = "0.1.0"

MARKER = re.compile(r"\b(TODO|FIXME|HACK|XXX)\b[:\s-]*(.*)", re.I)
PRINCIPAL = {"TODO": 10, "FIXME": 30, "HACK": 20, "XXX": 25}  # fake dollars
MONTHLY_RATE = 0.02  # 2% a month. The bank of technical debt is not kind.
SKIP_DIRS = {".git", "node_modules", "vendor", "dist", "build",
             "__pycache__", ".venv", "venv", "target", ".next"}
SKIP_SUFFIXES = {".lock", ".min.js", ".min.css", ".map", ".png", ".jpg",
                 ".jpeg", ".gif", ".svg", ".ico", ".pdf", ".zip", ".woff",
                 ".woff2", ".ttf", ".mp3", ".mp4", ".pyc"}


def repo_files(root: Path) -> list[Path]:
    out = subprocess.run(["git", "-C", str(root), "ls-files"],
                         capture_output=True, text=True)
    if out.returncode == 0 and out.stdout.strip():
        return [root / line for line in out.stdout.splitlines()]
    files = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        files += [Path(dirpath) / f for f in filenames]
    return files


def blame(root: Path, rel: str) -> dict[int, tuple[str, date]]:
    """line number -> (author, date), via git blame --line-porcelain."""
    out = subprocess.run(
        ["git", "-C", str(root), "blame", "--line-porcelain", "--", rel],
        capture_output=True, text=True)
    if out.returncode != 0:
        return {}
    result, author, when, lineno = {}, "unknown", None, None
    for line in out.stdout.splitlines():
        if re.match(r"^[0-9a-f]{40} \d+ \d+", line):
            lineno = int(line.split()[2])
        elif line.startswith("author "):
            author = line[7:]
        elif line.startswith("author-time "):
            when = datetime.fromtimestamp(int(line[12:])).date()
        elif line.startswith("\t") and lineno is not None and when:
            result[lineno] = (author, when)
    return result


def scan(root: Path) -> list[dict]:
    entries = []
    for path in repo_files(root):
        if any(part in SKIP_DIRS for part in path.parts):
            continue
        if "".join(path.suffixes[-2:]).lower() in SKIP_SUFFIXES or \
                path.suffix.lower() in SKIP_SUFFIXES:
            continue
        try:
            if path.stat().st_size > 1_000_000:
                continue
            lines = path.read_text(encoding="utf-8", errors="strict").splitlines()
        except (OSError, UnicodeDecodeError):
            continue  # binary or unreadable, not our problem
        hits = [(i + 1, m) for i, line in enumerate(lines)
                if (m := MARKER.search(line))]
        if not hits:
            continue
        try:
            rel = str(path.relative_to(root))
        except ValueError:
            rel = str(path)
        blamed = blame(root, rel)
        for lineno, m in hits:
            author, when = blamed.get(lineno, ("unknown", date.today()))
            entries.append({
                "file": rel, "line": lineno,
                "marker": m.group(1).upper(),
                "text": m.group(2).strip()[:100] or "(no explanation given)",
                "author": author, "date": when,
            })
    return entries


def debt(entry: dict, today: date) -> float:
    months = max((today - entry["date"]).days, 0) / 30.44
    return PRINCIPAL[entry["marker"]] * (1 + MONTHLY_RATE) ** months


def bucket(age_days: int) -> str:
    if age_days < 30:
        return "fresh"
    if age_days < 180:
        return "stale"
    if age_days < 730:
        return "ancient"
    return "fossil"


def analyze(entries: list[dict], today: date | None = None) -> dict:
    today = today or date.today()
    for e in entries:
        e["age_days"] = max((today - e["date"]).days, 0)
        e["debt"] = round(debt(e, today), 2)
        e["bucket"] = bucket(e["age_days"])
        e["date"] = str(e["date"])
    entries.sort(key=lambda e: -e["debt"])
    by_author = collections.Counter()
    count_author = collections.Counter()
    by_file = collections.Counter()
    buckets = collections.Counter(e["bucket"] for e in entries)
    markers = collections.Counter(e["marker"] for e in entries)
    for e in entries:
        by_author[e["author"]] += e["debt"]
        count_author[e["author"]] += 1
        by_file[e["file"]] += e["debt"]
    total = round(sum(e["debt"] for e in entries), 2)
    if not entries:
        verdict = "Debt free. Suspicious, but debt free."
    elif buckets["fossil"]:
        verdict = "You have fossils. Archaeologists have been notified."
    elif total > 500:
        verdict = "This is no longer a backlog, it is a mortgage."
    elif total > 100:
        verdict = "Manageable debt, if you start paying it down now."
    else:
        verdict = "Small debt. Pay it off before it learns compound interest."
    return {
        "total_debt": total, "entries": entries, "count": len(entries),
        "verdict": verdict,
        "by_author": [{"author": a, "debt": round(d, 2),
                       "count": count_author[a]}
                      for a, d in by_author.most_common()],
        "hotspot_files": [{"file": f, "debt": round(d, 2)}
                          for f, d in by_file.most_common(5)],
        "buckets": dict(buckets), "markers": dict(markers),
        "oldest": max(entries, key=lambda e: e["age_days"]) if entries else None,
    }


def _age(days: int) -> str:
    if days < 30:
        return f"{days}d old"
    if days < 365:
        return f"{days // 30}mo old"
    return f"{days / 365:.1f} years old"


def render_text(r: dict, top: int = 10) -> str:
    lines = [f"\n  💸 TODO-DEBT  -  {r['count']} markers, "
             f"${r['total_debt']:,.2f} owed\n",
             f"  Verdict: {r['verdict']}\n"]
    if r["entries"]:
        lines.append("  Biggest debts:")
        for e in r["entries"][:top]:
            lines.append(f"    ${e['debt']:>8,.2f}  {e['marker']:<5} "
                         f"{e['file']}:{e['line']}  ({_age(e['age_days'])}, "
                         f"{e['author']})")
            lines.append(f"               {e['text']}")
        if r["oldest"]:
            o = r["oldest"]
            lines.append(f"\n  Oldest: {o['file']}:{o['line']}, "
                         f"{_age(o['age_days'])}. It has a family now.")
        lines.append("\n  Leaderboard of shame:")
        for a in r["by_author"]:
            lines.append(f"    {a['author']:<24} ${a['debt']:>8,.2f}  "
                         f"({a['count']} markers)")
        lines.append("\n  Age buckets: " + ", ".join(
            f"{k} {v}" for k, v in sorted(r["buckets"].items())))
        lines.append("  Markers: " + ", ".join(
            f"{k} {v}" for k, v in sorted(r["markers"].items())))
    lines.append("\n  Fake money, real shame. Nothing was uploaded or stored.\n")
    return "\n".join(lines)


def render_markdown(r: dict, top: int = 10) -> str:
    out = [f"# 💸 Todo Debt\n\n**${r['total_debt']:,.2f} owed** across "
           f"{r['count']} markers. {r['verdict']}\n",
           "| Debt | Marker | Where | Age | Author | Note |",
           "|---:|---|---|---|---|---|"]
    for e in r["entries"][:top]:
        out.append(f"| ${e['debt']:,.2f} | {e['marker']} | "
                   f"`{e['file']}:{e['line']}` | {_age(e['age_days'])} | "
                   f"{e['author']} | {e['text']} |")
    out.append("\nGenerated locally by [todo-debt]"
               "(https://github.com/muditgauniyaal/todo-debt). "
               "Fake money, real shame, nothing uploaded.")
    return "\n".join(out)


def render_card(r: dict) -> str:
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="640" height="330" viewBox="0 0 640 330">
<style>.title{{font:700 30px system-ui,sans-serif;fill:#fff}}
.label{{font:15px system-ui,sans-serif;fill:#aaa}}
.score{{font:700 64px system-ui,sans-serif;fill:#fff}}
.foot{{font:13px system-ui,sans-serif;fill:#888}}</style>
<rect width="640" height="330" rx="16" fill="#141414"/>
<text x="32" y="56" class="title">💸 Todo Debt</text>
<text x="32" y="92" class="label">{r["count"]} TODO/FIXME/HACK markers, with interest</text>
<text x="32" y="196" class="score">${r["total_debt"]:,.0f}</text>
<text x="32" y="232" class="label">owed to your future self</text>
<text x="32" y="306" class="foot">{html.escape(r["verdict"])}</text>
</svg>
'''


DEMO = [
    {"file": "src/checkout.py", "line": 142, "marker": "FIXME",
     "text": "race condition when two people pay at once",
     "author": "Alex", "date": date(2023, 3, 14)},
    {"file": "src/auth.py", "line": 58, "marker": "TODO",
     "text": "add rate limiting before launch (launch was in 2024)",
     "author": "Sam", "date": date(2024, 1, 9)},
    {"file": "src/api.py", "line": 301, "marker": "HACK",
     "text": "sleep(2) and pray", "author": "Alex", "date": date(2024, 8, 22)},
    {"file": "src/ui.js", "line": 77, "marker": "TODO",
     "text": "make this button not ugly", "author": "Priya",
     "date": date(2026, 11, 30)},
    {"file": "src/db.py", "line": 19, "marker": "XXX",
     "text": "nobody knows why this works, do not touch",
     "author": "Sam", "date": date(2022, 6, 1)},
]


def main(argv=None) -> None:
    p = argparse.ArgumentParser(
        prog="todo-debt",
        description="Your TODOs have aged. Charge them interest.")
    p.add_argument("repo", nargs="?", default=".",
                   help="path to a repo or folder (default: current directory)")
    p.add_argument("--top", type=int, default=10, help="biggest debts to show")
    p.add_argument("--demo", action="store_true",
                   help="fictional demo data, no repo needed")
    p.add_argument("--markdown", action="store_true")
    p.add_argument("--json", action="store_true")
    p.add_argument("--card", metavar="PATH", help="write a shareable SVG card")
    p.add_argument("--version", action="version", version=f"todo-debt {__version__}")
    a = p.parse_args(argv)
    root = Path(a.repo).resolve()
    if not a.demo and not root.is_dir():
        sys.exit(f"not a directory: {a.repo}")
    entries = [dict(e) for e in DEMO] if a.demo else scan(root)
    result = analyze(entries)
    if a.card:
        Path(a.card).write_text(render_card(result), encoding="utf-8")
        print(f"card written: {a.card}", file=sys.stderr)
    if a.json:
        print(json.dumps(result, indent=2))
    elif a.markdown:
        print(render_markdown(result, top=a.top))
    else:
        print(render_text(result, top=a.top))


if __name__ == "__main__":
    main()
