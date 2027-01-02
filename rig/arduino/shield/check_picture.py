#!/usr/bin/env python3
"""Draws KiCad's check results as a picture: check_picture.py FOLDER TITLE   (run by build.sh). Reads report/erc.rpt and report/drc.rpt, writes check.svg."""
import re, sys
d, title = sys.argv[1:3]; e, p = open(f"{d}/report/erc.rpt").read(), open(f"{d}/report/drc.rpt").read(); num = lambda r, t: int(re.search(r, t)[1])
rows = [("電路圖規則 ERC", num(r"ERC messages: (\d+)", e)), ("板子規則 DRC：線寬、間距、孔、文字", num(r"Found (\d+) DRC violations", p)), ("還沒接上的線", num(r"Found (\d+) unconnected pads", p)), ("板子和電路圖不一致", num(r"Found (\d+) Footprint errors", p))]
when = re.search(r"Created on (\d{4}-\d\d-\d\d)", p); o = []
for i, (t, n) in enumerate(rows): y = 92 + 44 * i; c = "#1a7f37" if n == 0 else "#cf222e"; o.append(f'<circle cx="38" cy="{y - 6}" r="11" fill="{c}"/><text x="38" y="{y - 1}" text-anchor="middle" fill="#fff" font-size="14">{"✓" if n == 0 else "✕"}</text><text x="62" y="{y}">{t}</text><text x="616" y="{y}" text-anchor="end" fill="{c}" font-weight="bold">{n} 個問題</text>')
open(f"{d}/check.svg", "w").write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 262" width="640" height="262" font-family="-apple-system,PingFang TC,Noto Sans TC,sans-serif" font-size="17" fill="#1f2328"><rect x=".5" y=".5" width="639" height="261" rx="8" fill="#fff" stroke="#d0d7de"/><text x="26" y="42" font-size="19" font-weight="bold">{title}</text><text x="616" y="42" text-anchor="end" fill="#59636e" font-size="14">KiCad，{when[1] if when else ""}</text>{"".join(o)}</svg>\n')
