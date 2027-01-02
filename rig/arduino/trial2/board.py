#!/usr/bin/env python3
"""Checks the breadboard trial of version 2, on top of ../pins.json, and draws it: python3 rig/arduino/trial2/board.py
Writes board.svg. Exit code 1 if the wiring does not give exactly the nets in WANT. --self-test breaks the wiring on purpose."""
import copy, json, math, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); load = lambda f: json.load(open(f"{HERE}/{f}")); OLD, NEW = load("../pins.json"), load("pins.json")
WANT = [  # every net: all ends that must be joined, nothing else. Written from the chip's pin list, not from pins.json. x#2.1 = first end of part 2
    {"1P.12", "1k#1.1", "pulldown.1"}, {"1k#1.2", "IC.3"}, {"IC.2", "Uno 2"},
    {"1P.9", "1k#2.1"}, {"1k#2.2", "IC.5", "10k#0.1"}, {"IC.4", "Uno 3"},
    {"2P.9", "1k#3.1"}, {"1k#3.2", "IC.7", "10k#1.1"}, {"IC.6", "Uno 8"},
    {"1P.8", "1k#4.1"}, {"1k#4.2", "Uno 6"}, {"2P.8", "1k#5.1"}, {"1k#5.2", "Uno 7"},
    {"Uno 1", "10k#2.1"}, {"10k#2.2", "20k#3.1", "ESP32 35"}, {"Uno 0", "10k#4.1", "1N4148#5.1"}, {"1N4148#5.2", "ESP32 17"},
    {"螢幕 SDA", "10k#7.1", "1N4148#8.1"}, {"1N4148#8.2", "ESP32 21", "10k#11.1"}, {"螢幕 SCL", "10k#9.1", "1N4148#10.1"}, {"1N4148#10.2", "ESP32 22", "10k#12.1"},
    {"IC.1", "10k#4.2", "10k#7.2", "10k#9.2", "100uF#6.1", "1N5819#13.2", "Uno 5V", "ESP32 5V", "螢幕 VCC"},
    {"1P.1", "pulldown.2", "IC.8", "IC.9", "IC.11", "IC.14", "10k#0.2", "10k#1.2", "20k#3.2", "10k#11.2", "10k#12.2", "100uF#6.2", "Uno GND", "ESP32 GND", "螢幕 GND", "Pico 38", "轉接器 GND"},
    {"1N5819#13.1", "Pico 40"}, {"Pico 1", "1k#14.1"}, {"1k#14.2", "ESP32 16"}, {"轉接器 TX", "1k#15.1"}, {"1k#15.2", "Pico 2"}, {"ESP32 4", "1k#16.1"}, {"1k#16.2", "轉接器 RX"},
    {"IC.10"}, {"IC.12"}, {"IC.13"}, {"IC.15"}, {"IC.16"}]
def chip_holes(c):
    r = int(c["pin1"][1:]); n = len(c["pins"]) // 2; return {str(k): f"e{r + k - 1}" if k <= n else f"f{r + 2 * n - k}" for k in range(1, 2 * n + 1)}
def check(old, new):
    bad = []; up = {}; used = {}; find = lambda x: x if up.setdefault(x, x) == x else find(up[x]); ends = []
    strip = lambda h: f"{'L' if h[0] in 'abcde' else 'R'}{h[1:]}"
    def hole(h, who):
        if h in ("L-", "R-", "R+"): return h
        if not re.fullmatch(r"[a-j]([1-9]|[1-5]\d|6[0-3])", h): bad.append(f"{who}: no hole {h}"); return "?"
        if h in used: bad.append(f"{h} used twice: {used[h]}, {who}")
        used[h] = who; return strip(h)
    def end(name, h): n = hole(h, name); ends.append(name); up[find(name)] = find(n)
    def wire(a, b): up[find(hole(a, "wire"))] = find(hole(b, "wire") if not b.startswith(("Uno ", "ESP32 ", "螢幕 ", "Pico ", "轉接器 ")) else (ends.append(b) or b))
    moved = {m["from"]: m for m in new["moved"]}
    for w in old["wires"]:
        end(f"{w['port']}.{w['pin']}", w["hole"])
        if "r" in w:
            k = {"2": 1, "3": 2, "8": 3, "6": 4, "7": 5}[w["uno"]]; end(f"1k#{k}.1", f"c{w['r'][0]}"); end(f"1k#{k}.2", f"c{w['r'][1]}"); m = moved.pop(w["jump"], None)
            if m and m["was"] != "D" + w["uno"]: bad.append(f"{w['jump']} went to D{w['uno']}, not {m['was']}")
            wire(w["jump"], m["to"] if m else "Uno " + w["uno"])
    if moved: bad.append(f"no such wire to move: {list(moved)}")
    p = old["pulldown"]; end("pulldown.1", p["from"]); end("pulldown.2", p["to"])
    for k, h in chip_holes(new["chip"]).items(): end(f"IC.{k}", h)
    for i, q in enumerate(new["parts"]): end(f"{q['name']}#{i}.1", q["a"]); end(f"{q['name']}#{i}.2", q["b"])
    for w in new["wires"]: wire(w["a"], w["b"])
    wire(p["gnd"], "R-")                                            # ../pins.json: this hole goes to GND of the Uno. Now by way of the rail
    nets = {}; [nets.setdefault(find(e), set()).add(e) for e in ends]; got = {frozenset(s) for s in nets.values()}; want = {frozenset(s) for s in WANT}
    bad += [f"should not be joined like this: {sorted(s)}" for s in got - want] + [f"missing: {sorted(s)}" for s in want - got]
    E = new["esp32"]; pins = {w["b"] for w in new["wires"]}
    if not {f"ESP32 {E[k]}" for k in E} <= pins: bad.append("ESP32 pins differ from the list")
    return bad
def self_test():
    n = miss = 0
    for part, key in (("wires", "a"), ("wires", "b"), ("parts", "a"), ("parts", "b"), ("moved", "to")):
        for i in range(len(NEW[part])):
            for other in ("a60", "R+", "L-", "a36"):                # one end in a wrong place
                x = copy.deepcopy(NEW); rails = {"L-", "R-"}
                if x[part][i][key] == other or {x[part][i][key], other} <= rails: continue
                x[part][i][key] = other; n += 1
                if not check(OLD, x): miss += 1; print("not noticed:", part, i, key, other)
        for i in range(len(NEW[part])):
            x = copy.deepcopy(NEW); x[part].pop(i); n += 1
            if not check(OLD, x): miss += 1; print("not noticed: missing", part, i)
    for i, a in enumerate(NEW["parts"]):                            # parts the wrong way round or swapped
        if a["name"] in ("1N4148", "1N5819", "100uF"): x = copy.deepcopy(NEW); x["parts"][i].update(a=a["b"], b=a["a"]); n += 1; miss += not check(OLD, x)
    x = copy.deepcopy(NEW); x["chip"]["pin1"] = "e35"; n += 1; miss += not check(OLD, x); print(f"self-test: {n - miss} of {n} faults found"); return miss
OLDC, MOVE, ADD = "#8b8b86", "#e07b00", "#12873f"                   # as it was, one end moved, new
def draw(f):
    """The whole board: row 1 on top, a on the left. A box is the far end of a wire."""
    Y = lambda r: 250 + (r - 1) * 42; XS = {**{k: 470 + i * 42 for i, k in enumerate("abcde")}, **{k: 722 + i * 42 for i, k in enumerate("fghij")}, "L-": 408, "R+": 952, "R-": 994}; o = []; mid = 680
    t = lambda x, y, s, z=20, c="#222", a="middle", b=0: o.append(f'<text x="{x}" y="{y}" font-size="{z}" fill="{c}" text-anchor="{a}"{" font-weight=\"700\"" if b else ""}>{s}</text>')
    def line(d, c, w=6): o.append(f'<path d="{d}" fill="none" stroke="#fff" stroke-width="{w + 4}" stroke-linejoin="round"/><path d="{d}" fill="none" stroke="{c}" stroke-width="{w}" stroke-linejoin="round" stroke-linecap="round"/>')
    P = lambda h: (XS[h[0]], Y(int(h[1:]))); dot = lambda x, y, c: o.append(f'<circle cx="{x}" cy="{y}" r="7" fill="{c}"/>')
    def tag(x, y, s, c, left):
        w = 22 + sum(21 if ord(k) > 255 else 12 for k in s); x0 = x - w if left else x
        o.append(f'<rect x="{x0}" y="{y - 17}" width="{w}" height="34" rx="8" fill="#fff" stroke="{c}" stroke-width="3"/>'); t(x0 + w / 2, y + 7, s, 20, "#222" if c == OLDC else c, b=1)
    def out(h, s, c, y=None): x, y = P(h) if y is None else (XS[h], Y(y)); left = x < mid; e = 290 if left else 1070; line(f"M{x} {y} H{e}", c); dot(x, y, c); tag(e, y, s, c, left)
    t(40, 56, "整塊麵包板：哪些不動、哪些要改", 38, a="start", b=1); bottom = Y(60)
    nw, np = len(NEW["wires"]), len(NEW["parts"]) + 1
    for x, c, s in ((40, OLDC, "灰色：照舊，不動"), (350, MOVE, f"橘色：改插 {len(NEW['moved']) + 1} 條線"), (690, ADD, f"綠色：新加 {np} 個零件、{nw} 條線")): o.append(f'<rect x="{x}" y="86" width="30" height="30" rx="6" fill="{c}"/>'); t(x + 40, 109, s, 23, c if c != OLDC else "#555", "start", 1)
    t(40, 158, "方框＝線的另一頭接哪裡。第 1 排在上面，a 在左邊。", 21, "#555", "start")
    o.append(f'<rect x="384" y="206" width="634" height="{bottom - 190}" rx="14" fill="#f4f2ec" stroke="#bbb" stroke-width="2"/><rect x="662" y="206" width="36" height="{bottom - 190}" fill="#e3e0d6"/>')
    for k, c in (("L-", "#1c1c1a"), ("R+", "#d01818"), ("R-", "#1c1c1a")):
        o.append(f'<path d="M{XS[k]} {Y(1)} V{Y(30)} M{XS[k]} {Y(32)} V{Y(60)}" stroke="{c}" stroke-width="2"/>')
        for y in (Y(1) - 14, Y(32) - 10): t(XS[k], y, "+" if k == "R+" else "–", 26, c, b=1)
    for k in "abcdefghij": t(XS[k] - 16 * (k == "i"), 234, k, 18, "#555", b=1)
    for r in range(1, 61):
        for k in "abcdefghij": o.append(f'<circle cx="{XS[k]}" cy="{Y(r)}" r="4" fill="#a9a69b"/>')
        t(mid, Y(r) + 6, r, 16, "#444")
    # chip
    c = NEW["chip"]; H = chip_holes(c); r0 = int(c["pin1"][1:]); y0, y1 = Y(r0) - 17, Y(r0 + len(H) // 2 - 1) + 17; o.append(f'<rect x="622" y="{y0}" width="116" height="{y1 - y0}" rx="6" fill="#222" stroke="{ADD}" stroke-width="4"/><path d="M668 {y0} a12 12 0 0 0 24 0" fill="#e3e0d6"/>')
    o.append(f'<text transform="translate(673 {(y0 + y1) / 2}) rotate(90)" font-size="20" font-weight="700" fill="#fff" text-anchor="middle">{c["name"]}</text>')
    for k, h in H.items(): x, y = P(h); o.append(f'<rect x="{x - 8}" y="{y - 6}" width="16" height="12" fill="#c9c9c9"/>'); t(x + (20 if x < mid else -20), y + 6, k, 15, "#fff")
    late = []
    def part(a, b, n, c, d=.9):
        xa, ya = P(a); xb, yb = (XS[b], ya + 42 * d) if b in XS else P(b); line(f"M{xa} {ya} L{xb} {yb}", c, 4); s = .56 if b in XS else .5; x, y = xa + (xb - xa) * s, ya + (yb - ya) * s
        if n == "1N5819": late.append(f'<g transform="translate({x} {y}) rotate({math.degrees(math.atan2(yb - ya, xb - xa))})"><rect x="-26" y="-11" width="52" height="22" rx="4" fill="#3a3a3a" stroke="{c}" stroke-width="3"/><rect x="-19" y="-11" width="8" height="22" fill="#e8e8e8"/></g>'); return      # the ring is at the first end
        if n == "1N4148": late.append(f'<rect x="{x - 11}" y="{y - 36}" width="22" height="72" rx="5" fill="#d9803a" stroke="{c}" stroke-width="3"/><rect x="{x - 11}" y="{y + 17}" width="22" height="9" fill="#111"/>'); return
        late.append(f'<rect x="{x - 23}" y="{y - 11}" width="46" height="22" rx="7" fill="{"#cfe3f5" if n == "20k" else "#f4dfb6"}" stroke="{c}" stroke-width="3"/><text x="{x}" y="{y + 6}" font-size="16" font-weight="700" fill="#222" text-anchor="middle">{n}</text>')
    # as it was, and the wires that move
    moved = {m["from"]: m["to"] for m in NEW["moved"]}; lane = 372; p = OLD["pulldown"]
    for w in OLD["wires"]:
        s = f"{w['port']} 主機 {w['pin']}"
        if "r" not in w: x, y = P(w["hole"]); line(f"M{x} {y} V{y - 62} H1070", OLDC); dot(x, y, OLDC); tag(1070, y - 62, s + " GND", OLDC, 0); continue
        out(w["hole"], f"{s} {w['name'].split()[-1]}", OLDC); part(f"c{w['r'][0]}", f"c{w['r'][1]}", "1k", OLDC)
        if w["jump"] not in moved: out(w["jump"], "Uno " + w["uno"], OLDC); continue
        (x, y), (x2, y2) = P(w["jump"]), P(moved[w["jump"]]); line(f"M{x} {y} H{lane} V{y2} H{x2}", MOVE); dot(x, y, MOVE); dot(x2, y2, MOVE); lane -= 22
    part(p["from"], p["to"], p["ohm"], OLDC); x, y = P(p["gnd"]); line(f"M{x} {y} H1038 V{Y(33)} H{XS['R-']}", MOVE); dot(x, y, MOVE); dot(XS["R-"], Y(33), MOVE)
    # new
    at = {"Uno 5V": 34, "Uno GND": 35, "螢幕 VCC": 37, "螢幕 GND": 38, "ESP32 5V": 54, "ESP32 GND": 55, "Pico 38": 44, "轉接器 GND": 45}
    for w in NEW["wires"]:
        a, b = w["a"], w["b"]
        if a == "L-": line(f"M{XS[a]} {Y(59)} H{XS[b]}", ADD); dot(XS[a], Y(59), ADD); dot(XS[b], Y(59), ADD)
        elif a in XS: out(a, b, ADD, at[b])
        elif b in XS: (x, y) = P(a); y2 = y if (b == "L-") == (x < mid) else y - 42; line(f"M{x} {y} V{y2} H{XS[b]}", ADD); dot(x, y, ADD); dot(XS[b], y2, ADD)
        else: out(a, b, ADD)
    for q in NEW["parts"]:
        if q["name"] == "100uF": x, y = (XS["R+"] + XS["R-"]) / 2, Y(57.5); line(f"M{XS['R+']} {y} H{XS['R-']}", ADD, 4); late.append(f'<circle cx="{x}" cy="{y}" r="19" fill="#26418f" stroke="{ADD}" stroke-width="3"/><text x="{x}" y="{y + 5}" font-size="13" font-weight="700" fill="#fff" text-anchor="middle">100µ</text>'); tag(1070, y, "電容長腳插 +", ADD, 0)
        else: part(q["a"], q["b"], q["name"], ADD, {"R-": -.9, "L-": .75}.get(q["b"], .9))
    o.extend(late)
    for k in (33, 59): o.append(f'<rect x="668" y="{Y(k) - 11}" width="24" height="22" fill="#e3e0d6"/>'); t(mid, Y(k) + 6, k, 16, "#444")      # a wire runs over these numbers
    # the same as a list, in the order of the guide
    y = bottom + 90; name = {"L-": "左 –", "R-": "右 –", "R+": "右 +"}; n = lambda h: name.get(h, h); col = [[("改插 4 條", MOVE)] + [(f"{m['from']} 那條：Uno {m['was'][1:]} → {m['to']}", "#222") for m in NEW["moved"]] + [(f"{p['gnd']} 那條：Uno GND → 右 –", "#222")]]
    for k, s in ((1, "新加 ① 晶片"), (2, "新加 ② ESP32"), (3, "新加 ③ 螢幕"), (4, "新加 ④ 插線手把"), (5, "新加 ⑤ 電腦")):
        l = [(s, ADD)] + ([(f"{c['name']}：第 1 腳插 {c['pin1']}", "#222")] if k == 1 else []) + [(f"{q['name'].replace('uF', ' µF')}：{n(q['a'])} 到 {n(q['b'])}" + (f"（黑環 {q['b']}）" if q["name"] == "1N4148" else f"（環朝 {q['a']}）" if q["name"] == "1N5819" else ""), "#222") for q in NEW["parts"] if q["step"] == k] + [(f"線：{n(w['a'])} 到 {n(w['b'])}", "#222") for w in NEW["wires"] if w["step"] == k]
        if k == 1: col[0] += [("", "#222")] + l[:4]; col.append([(s + "（續）", ADD)] + l[4:])
        elif k < 4: col.append(l)
        else: col[k - 2] += [("", "#222")] + l
    for i, l in enumerate(col):
        for j, (s, k) in enumerate(l): t(40 + i * 345, y + j * 36, s, 24 if k != "#222" else 20, k, "start", k != "#222")
    save(f, 1420, y + 36 * max(map(len, col)) + 10, o)
def save(f, w, h, o): open(f"{HERE}/{f}", "w").write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" font-family="PingFang TC, Noto Sans TC, Helvetica, Arial, sans-serif"><rect width="{w}" height="{h}" fill="#fff"/>{"".join(o)}</svg>\n')
if __name__ == "__main__":
    bad = check(OLD, NEW); print("\n".join(bad) if bad else f"PASS: {len(WANT)} nets as wanted"); fail = bool(bad)
    if "--self-test" in sys.argv: fail |= bool(self_test())
    else: draw("board.svg")
    sys.exit(fail)
