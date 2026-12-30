#!/usr/bin/env python3
# Requirements: R-QUA-1
"""Draws main.svg, main-narrow.svg and share.png from the real output of demo/demo.py.

Usage: python3 docs/img/make_main.py [--check]     share.png needs rsvg-convert. Its source share.svg is checked, the PNG is not.
"""
import re, subprocess, sys
from html import escape
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
STYLE = re.search(r"<!-- figure-style:start.*?figure-style:end -->", (HERE / "flow.svg").read_text(), re.S)[0]
LOOK = {"critic-reviewed": "ok", "provisional": "human", "withdrawn": "plan"}


def steps():
    out = subprocess.run([sys.executable, str(ROOT / "demo/demo.py")], capture_output=True, text=True, check=True).stdout
    return {int(m[1]): m[2] for m in re.finditer(r"^(\d)  (.*?)(?=^\d  |^Done)", out, re.M | re.S)}


def table(text):
    rows = []
    for l in text.splitlines():
        if m := re.match(r"\s+(R-\d+)  (\S+)\s+(.*)", l):
            rows.append([m[1], m[2], m[3], ""])
        elif "because: " in l:
            rows[-1][3] = re.sub(r" D-[\d-]+| \(E\d+\)", "", l.split("because: ")[1])
    return rows


def wrap(s, n):
    lines = [""]
    for w in s.split():
        lines[-1:] = [f"{lines[-1]} {w}".strip()] if len(lines[-1]) + len(w) < n else [lines[-1], w]
    return lines


def card(x, y, w, h, row):
    t = [f'<rect class="{LOOK[row[1]]}" x="{x}" y="{y}" width="{w}" height="{h}" rx="12"/>', f'<text class="b" x="{x+16}" y="{y+25}">{row[1]}</text>',
         f'<text class="m" x="{x+w-16}" y="{y+25}" text-anchor="end">{row[0]}</text>']
    t += [f'<text class="t" x="{x+16}" y="{y+45+i*17}">{escape(l)}</text>' for i, l in enumerate(wrap(row[2], int(w / 7.4)))]
    if row[3]:
        t.append(f'<text class="s" x="{x+16}" y="{y+h-13}">{escape(row[3])}</text>')
    return t


def event(x, y, w, h, kind, title, lines):
    return [f'<rect class="{kind}" x="{x}" y="{y}" width="{w}" height="{h}" rx="12"/>', f'<text class="b" x="{x+16}" y="{y+25}">{title}</text>'] + [
        f'<text class="t" x="{x+16}" y="{y+45+i*17}">{escape(l)}</text>' for i, l in enumerate(lines)]


def svg(w, h, body):
    return "\n".join([f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-labelledby="title desc">', STYLE,
                      '<title id="title">A decision and a changed file reach the results</title>',
                      '<desc id="desc">Three reviewed results. After a decision of the scientist and a changed data file, one is withdrawn and two are provisional.</desc>',
                      f'<rect class="bg" x="0" y="0" width="{w}" height="{h}" rx="12"/>', *body, "</svg>", ""])


def main():
    s = steps()
    before, after = table(s[3]), table(s[6])
    quote = re.search(r'"(.*?)"', s[4])[1]
    changed = re.search(r"changed: .*/(\S+)", s[5])[1]
    say = lambda x, y, w, h: event(x, y, w, h, "human", "The scientist says", wrap(f'"{quote}"', int(w / 7.4)))
    file = lambda x, y, w, h: event(x, y, w, h, "box", "The check finds", wrap(f"{changed} is no longer the registered file", int(w / 7.4)))
    head = lambda x, y, t: f'<text class="h1" x="{x}" y="{y}">{t}</text>'
    wide = [head(20, 36, "In March"), head(345, 36, "Weeks later"), head(650, 36, "What still holds")]
    for i in range(3):
        wide += card(20, 54 + i * 106, 265, 92, before[i]) + card(650, 54 + i * 106, 310, 92, after[i])
    wide += say(345, 77, 245, 92) + file(345, 266, 245, 92)
    for x1, x2, y in ((285, 343, 123), (590, 648, 123), (285, 343, 312), (590, 648, 312)):
        wide.append(f'<line class="a" x1="{x1}" y1="{y}" x2="{x2}" y2="{y}" marker-end="url(#ah)"/>')
    slim = [head(16, 32, "In March")]
    for i in range(3):
        slim += card(16, 46 + i * 88, 328, 76, before[i])
    slim += [head(16, 338, "Weeks later")] + say(16, 352, 328, 76) + file(16, 440, 328, 76) + [head(16, 552, "What still holds")]
    for i in range(3):
        slim += card(16, 566 + i * 104, 328, 92, after[i])
    share = ['<text x="60" y="80" style="font-size:44px;font-weight:700">Kandra</text>', '<text x="60" y="126" style="font-size:27px">A research assistant for Claude Code that remembers which results still hold</text>',
             '<g transform="translate(60,160) scale(1.102)">', *wide, "</g>", '<text class="s" x="60" y="606" style="font-size:15px">The study is invented. Drawn from the output of the demo.</text>']
    bad = False
    for name, text in (("main.svg", svg(980, 376, wide)), ("main-narrow.svg", svg(360, 880, slim)), ("share.svg", svg(1200, 630, share))):
        if "--check" in sys.argv:
            if (HERE / name).read_text() != text:
                print(f"{name} is not what the demo shows now. Run python3 docs/img/make_main.py"); bad = True
        else:
            (HERE / name).write_text(text)
    if "--check" not in sys.argv:
        subprocess.run(["rsvg-convert", str(HERE / "share.svg"), "-o", str(HERE / "share.png")], check=True)
    sys.exit(bad)


main()
