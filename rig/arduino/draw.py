#!/usr/bin/env python3
"""Draws the wiring pictures from pins.json: python3 rig/arduino/draw.py
  rig/arduino/svg/NAME_LANG.svg        for the web site
  out/wiring/NAME_LANG.png             3840 x 2160, white
  out/wiring/NAME_LANG_clear.png       3840 x 2160, no background, outlined text: lies over video
NAME: uno, port, ports, breadboard, voltage, measure, meter, four, six, check, sfc, signal, shift, loop, gear, shield, plug, and breadboard_step0 … 6 (one wire more each time; PNG only). LANG: zh, en.
The PNGs need Google Chrome. --svg makes the SVGs only. Names after the command draw only those: draw.py port voltage"""
import json, os, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, "../../out/wiring"); P = json.load(open(f"{HERE}/pins.json"))
W, H = 1920, 1080; INK, MUTE, LINE = "#222", "#5c5c5c", "#bbb"
COL = {"GND": "#222", "Clock": "#145cd6", "Data": "#14803c", "Latch": "#c85a00", "+5V": "#d01818", "AUDIO": "#8a8a8a"}
col = lambda name: COL[name.split()[-1]]; NUM = "⓪①②③④⑤⑥"
UNO_TOP = ["SCL", "SDA", "AREF", "GND", "13", "12", "11", "10", "9", "8", "7", "6", "5", "4", "3", "2", "1", "0"]
UNO_BOT = ["", "IOREF", "RESET", "3.3V", "5V", "GND", "GND", "VIN", "A0", "A1", "A2", "A3", "A4", "A5"]

class Pic:
    def __init__(s, lang, clear): s.l = lang; s.clear = clear; s.o = []
    def T(s, zh, en): return zh if s.l == "zh" else en
    def add(s, x): s.o.append(x)
    def t(s, x, y, text, z=26, c=INK, a="start", b=0, on=False):          # on: the text lies on a filled shape, so it needs no outline
        halo = ' stroke="#fff" stroke-width="7" stroke-linejoin="round" paint-order="stroke"' if s.clear and not on else ""
        text = str(text).replace("&", "&amp;").replace("<", "&lt;")
        s.add(f'<text x="{x:g}" y="{y:g}" font-size="{z}" fill="{c}" text-anchor="{a}"{" font-weight=" + chr(34) + "700" + chr(34) if b else ""}{halo}>{text}</text>')
    def box(s, x, y, w, h, f="#fff", e=INK, r=14, sw=3, dash=""): s.add(f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" rx="{r}" fill="{f}" stroke="{e}" stroke-width="{sw}"' + (f' stroke-dasharray="{dash}"' if dash else "") + "/>")
    def path(s, d, c, w=8, dash="", ends=()):
        for cc, ww in (("#fff", w + 6), (c, w)): s.add(f'<path d="{d}" fill="none" stroke="{cc}" stroke-width="{ww}" stroke-linecap="round" stroke-linejoin="round"' + (f' stroke-dasharray="{dash}"' if dash else "") + "/>")
        for x, y in ends: s.add(f'<circle cx="{x:g}" cy="{y:g}" r="9" fill="{c}" stroke="#fff" stroke-width="2"/>')
    def arrow(s, x1, x2, y, c, w=8):
        k = 1 if x2 > x1 else -1; s.path(f"M{x1} {y} H{x2 - 18 * k}", c, w); s.add(f'<path d="M{x2} {y} l{-26 * k} -15 v30 z" fill="{c}" stroke="#fff" stroke-width="2"/>')
    def head(s, zh, en, szh="", sen=""): s.t(60, 72, s.T(zh, en), 46, b=1); s.t(60, 116, s.T(szh, sen), 26, MUTE)
    def svg(s):
        bg = "" if s.clear else f'<rect width="{W}" height="{H}" fill="#fff"/>'
        return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" font-family="\'Noto Sans TC\',\'PingFang TC\',\'Microsoft JhengHei\',sans-serif">{bg}{"".join(s.o)}</svg>'

def uno(s):
    s.head("Arduino Uno：用到哪幾支腳", "Arduino Uno: the pins in use", "從上面看，USB 孔朝左。腳位照韌體 pad.c。", "Seen from above, USB socket on the left. Pins as in the firmware, pad.c.")
    bx, by, bw, bh = 420, 400, 1080, 400; s.box(bx, by, bw, bh, "#e6f0fb", r=24); s.box(bx - 50, by + 50, 130, 120, "#ccc"); s.t(bx + 15, by + 120, "USB", 28, a="middle", b=1, on=1); s.box(bx - 30, by + 270, 120, 90, "#444"); s.t(bx + 30, by + 322, s.T("DC 孔", "DC in"), 22, "#fff", "middle", on=1)
    s.t(bx + 590, by + 212, "Arduino Uno", 44, "#4a6d94", "middle", 1, on=1)
    X = {}; x = bx + 120
    for i, k in enumerate(UNO_TOP): X[k] = x; x += 50 + (24 if k == "8" else 0)
    opt = {"4", "5", "9", "10", "11", "12"}; use = {"8": "Clock", "7": "Data", "6": "Data", "3": "Clock", "2": "Latch"}
    s.box(bx + 95, by + 12, 924, 44, "#333", r=6, sw=0)
    for k, x in X.items():
        c = COL[use[k]] if k in use else "#d6a800" if k == "13" else "#9a9a9a"; big = k in use or k == "13"
        s.add(f'<rect x="{x - 13}" y="{by + 21}" width="26" height="26" rx="4" fill="{c}" stroke="#fff" stroke-width="{3 if big else 1}"/>'); s.t(x, by + 86, k, 24 if big else 16, INK if big else "#777", "middle", big, on=1)
    lab = [("13", "LED", "按鍵用完時亮", "on if keys ran out", None), ("8", "2P Clock", "主機 → Uno", "console → Uno", "in"), ("7", "2P Data", "Uno → 主機", "Uno → console", "out"), ("6", "1P Data", "Uno → 主機", "Uno → console", "out"), ("3", "1P Clock", "主機 → Uno", "console → Uno", "in"), ("2", "Latch", "主機 → Uno", "console → Uno", "in")]
    for i, (k, n, zh, en, d) in enumerate(lab):
        cx = 240 + i * 288; c = "#8a6d00" if k == "13" else col(n); s.path(f"M{cx} 318 V340 L{X[k]} {by - 22} V{by + 20}", c, 5)
        s.box(cx - 120, 160, 240, 158, "#fff", c, sw=4); s.t(cx, 204, "D" + k, 38, c, "middle", 1, on=1); s.t(cx, 244, n, 27, INK, "middle", 1, on=1)
        s.t(cx, 280, s.T(zh, en), 23, MUTE, "middle", on=1); s.t(cx, 306, {None: "", "in": s.T("輸入，經 1kΩ", "input, via 1 kΩ"), "out": s.T("輸出，經 1kΩ", "output, via 1 kΩ")}[d], 20, MUTE, "middle", on=1)
    B = []; x = bx + 300
    for i, k in enumerate(UNO_BOT): B.append(x); x += 50 + (30 if i == 7 else 0)
    s.box(B[0] - 25, by + bh - 56, B[-1] - B[0] + 50, 44, "#333", r=6, sw=0)
    for i, k in enumerate(UNO_BOT):
        c = COL["+5V"] if k == "5V" else COL["GND"] if i == 6 else "#9a9a9a"; big = k == "5V" or i == 6
        s.add(f'<rect x="{B[i] - 13}" y="{by + bh - 47}" width="26" height="26" rx="4" fill="{c}" stroke="#fff" stroke-width="{3 if big else 1}"/>'); s.t(B[i], by + bh - 72, k.replace("RESET", "RST").replace("IOREF", "IOR"), 21 if big else 17, INK if big else "#777", "middle", big, on=1)
    for cx, ww, px, c, a, b2 in ((540, 360, B[4], COL["+5V"], ("5V：不接主機", "5V: not to the console"), ("兩邊的 +5V 永遠不相連", "the two +5V never meet")), (960, 360, B[6], COL["GND"], ("GND", "GND"), ("接麵包板 j1，兩邊共地", "to hole j1: common ground")), (1440, 480, (B[8] + B[13]) / 2, "#777", ("選配：手動開關", "Optional: hand switches"), ("D4 D5 D9–D12、A0–A5 接 GND＝按下", "D4 D5 D9–D12, A0–A5 to GND = pressed"))):
        s.path(f"M{cx} 880 V864 L{px} {by + bh + 20} V{by + bh - 20}", c, 5); s.box(cx - ww / 2, 880, ww, 100, "#fff", c, sw=4); s.t(cx, 922, s.T(*a), 27, c, "middle", 1, on=1); s.t(cx, 957, s.T(*b2), 23, MUTE, "middle", on=1)
    s.box(50, 480, 300, 190, "#fff", "#4a6d94", sw=4); s.path(f"M350 560 H{bx - 52}", "#4a6d94", 8)
    for i, (z, e, q) in enumerate((("USB 接 Mac", "USB to the Mac", 30), ("供電 5 V", "5 V power", 25), ("資料 115200 baud", "data, 115200 baud", 25), ("D0、D1 留給它", "D0, D1 kept for it", 23))): s.t(200, 524 + i * 40, s.T(z, e), q, INK if i == 0 else MUTE, "middle", i == 0, on=1)
    s.t(60, 1040, s.T("開機時兩支 Data 腳是輸入，不送電。主機停止讀手把約半秒，就自動變回輸入。", "At power-up both Data pins are inputs and drive nothing. They return to inputs about half a second after the console stops reading."), 25, MUTE)

def port(s):
    s.head("小天才 IQ-2000 手把孔：15 根針", "Micro Genius IQ-2000 controller port: 15 pins", "正面看主機，上排 8 根、下排 7 根，左上角是 1 號。", "Facing the console: 8 pins on top, 7 below, number 1 at the top left.")
    sig = {q["pin"]: q for q in P["console"]}; cx = 960; s.add(f'<path d="M330 165 H1590 Q1630 165 1620 205 L1572 425 Q1562 465 1522 465 H398 Q358 465 348 425 L300 205 Q290 165 330 165 Z" fill="#f1f1ed" stroke="{INK}" stroke-width="5"/>')
    for n in range(1, 16):
        x, y = (400 + (n - 1) * 160, 262) if n <= 8 else (480 + (n - 9) * 160, 392); q = sig.get(n); c = COL[q["sig"]] if q else "#aaa"; live = q and n != 2
        s.add(f'<circle cx="{x}" cy="{y}" r="36" fill="{c if live else "#fff"}" stroke="{c}" stroke-width="5"/>'); s.t(x, y + 11, n, 32, "#fff" if live else "#777", "middle", 1, on=1); s.t(x, y - 50, q["sig"] if q else "–", 29 if live else 23, c if live else "#777", "middle", live, on=1)
    cols = (60, 210, 430, 700, 970, 1240); hd = (("針", "Pin"), ("訊號", "Signal"), ("1P 孔接到", "From 1P port"), ("2P 孔接到", "From 2P port"), ("方向", "Direction"), ("這台量過了嗎", "Measured on this console?"))
    y = 545
    for x, h in zip(cols, hd): s.t(x, y, s.T(*h), 26, MUTE, b=1)
    dash = s.T("不用接", "not needed"); ask = s.T("還沒量，依常見排法", "not yet; usual clone layout")
    rows = [(1, s.T("Uno GND（i1、j1）", "Uno GND (i1, j1)"), dash, ("共地", "common"), s.T("是低電位側；沒嗶聲，要再確認", "low side; no beep yet, check again")), (12, "D2", dash, ("主機 → Uno", "console → Uno"), ask), (9, "D3", "D8", ("主機 → Uno", "console → Uno"), ask), (8, "D6", "D7", ("Uno → 主機", "Uno → console"), ask), (15, s.T("不接", "never"), s.T("不接", "never"), ("主機的電源", "console power"), s.T("實測 4.85 V（對 1 號針）", "4.85 V measured (to pin 1)")), (2, s.T("不接", "never"), s.T("不接", "never"), ("可能是聲音", "maybe audio"), ask)]
    for i, (n, a, b, d, m) in enumerate(rows):
        y = 606 + i * 66; c = COL[sig[n]["sig"]]; s.add(f'<path d="M60 {y - 42} H1860" stroke="{LINE}" stroke-width="2"/>'); s.add(f'<circle cx="84" cy="{y - 9}" r="25" fill="{c}"/>'); s.t(84, y, n, 25, "#fff", "middle", 1, on=1)
        s.t(cols[1], y, sig[n]["sig"], 29, c, b=1); s.t(cols[2], y, a, 29, b=a[0] in "DU"); s.t(cols[3], y, b, 29, b=b[0] == "D"); s.t(cols[4], y, s.T(*d), 27); s.t(cols[5], y, m, 27, "#14803c" if n == 15 else "#a04a00" if n == 1 else MUTE, b=n in (1, 15))
    s.t(60, 1010, s.T("其他針全部空著。買到的 15P 母座插上後，用接頭上印的小數字認針。", "Leave every other pin open. On a 15-pin socket plugged in here, go by the small numbers moulded on it."), 25, MUTE)
    s.t(60, 1048, s.T("機身側面印著 JOYSTICK-2 的是 2P 孔，另一個是 1P 孔。", "The port marked JOYSTICK-2 on the side of the console is 2P; the other one is 1P."), 25, MUTE)

def ports(s):
    s.head("1P、2P 插孔：每一條線插哪一根針", "1P and 2P ports: which pin each wire goes on", "你面對主機，正對著插孔看，8 根的那排在上面。杜邦線母頭直接套在針上，所以看到的左右就是圖上的左右。", "You face the console and look straight into the port, the row of 8 on top. Female jumpers go right onto the pins, so left is left.")
    R = COL["+5V"]; where = {1: ("上排最左", "top row, far left"), 8: ("上排最右", "top row, far right"), 9: ("下排最左", "bottom row, far left"), 12: ("下排左邊數來第 4 根", "bottom row, 4th")}; seat = {1: 0, 9: 1, 12: 2, 8: 3}
    for i, (port, zh, en) in enumerate((("1P", "1P 孔（沒印 JOYSTICK-2 的那個）", "1P port (the unmarked one)"), ("2P", "2P 孔（機身印 JOYSTICK-2）", "2P port (marked JOYSTICK-2)"))):
        x0 = 40 + i * 930; s.box(x0, 142, 910, 560, "#fff", INK, 18, 4); s.t(x0 + 28, 190, s.T(zh, en), 32, b=1, on=1); a = x0 + 122
        s.add(f'<path d="M{a - 48} 216 H{a + 714} Q{a + 744} 216 {a + 738} 246 L{a + 704} 400 Q{a + 698} 426 {a + 668} 426 H{a - 2} Q{a - 32} 426 {a - 38} 400 L{a - 72} 246 Q{a - 78} 216 {a - 48} 216 Z" fill="#f1f1ed" stroke="{INK}" stroke-width="4"/>')
        at = {n: (a + (n - 1) * 95, 276) if n <= 8 else (a + 48 + (n - 9) * 95, 366) for n in range(1, 16)}; mine = {w["pin"]: w for w in P["wires"] if w["port"] == port}
        for n, w in mine.items():
            x, y = at[n]; c = col(w["name"]); bx = x0 + 20 + (seat[n] if port == "1P" or n == 8 else 0) * 219; m = bx + 106; s.path(f"M{x} {y} V462 L{m} 506 V530", c, 8); s.box(bx, 530, 213, 158, "#fff", c, 12, 4)
            s.t(m, 568, f'{NUM[w["step"]]} {w["name"].split()[-1]}', 30, c, "middle", 1, on=1); s.t(m, 602, s.T(f"{n} 號針", f"pin {n}"), 26, INK, "middle", 1, on=1); s.t(m, 630, s.T(*where[n]), 20, MUTE, "middle", on=1); s.t(m, 669, f'→ {w["hole"]}' + ("" if w["uno"] == "GND" else f' → D{w["uno"]}'), 28, INK, "middle", 1, on=1)
        for n, (x, y) in at.items():
            c = col(mine[n]["name"]) if n in mine else R if n == 15 else "#aaa"; s.add(f'<circle cx="{x}" cy="{y}" r="27" fill="{c if n in mine else "#fff"}" stroke="{c}" stroke-width="4"/>'); s.t(x, y + 9, n, 25, "#fff" if n in mine else R if n == 15 else "#777", "middle", 1, on=1)
        x, y = at[15]; s.add(f'<path d="M{x - 24} {y - 24} l48 48 m0 -48 l-48 48" stroke="{R}" stroke-width="5" opacity=".55"/>'); s.t(x - 42, y + 46, s.T("15 號 +5V 不接", "15: +5V, never"), 20, R, "middle", 1, on=1)
        if port == "2P": s.t(x0 + 455, 596, s.T("這個孔只接兩條。", "Only two wires here."), 25, MUTE, "middle", on=1); s.t(x0 + 455, 630, s.T("GND、Latch 用 1P 孔的就夠。", "GND and Latch come from 1P."), 23, MUTE, "middle", on=1)
    def card(x, w, c, h, rows, f="#fff"):
        s.box(x, 720, w, 340, f, c, 16, 4); s.t(x + 24, 764, s.T(*h), 29, c, b=1, on=1)
        for j, (q, b) in enumerate(rows): s.t(x + 24, 806 + j * 37, s.T(*q), 23, INK if b else MUTE, b=b, on=1)
    card(40, 560, INK, ("怎麼找 1 號針", "Finding pin 1"), [(("插孔是梯形，長的那邊有 8 根，短的有 7 根。", "The long side has 8 pins, the short side 7."), 0), (("1. 看的時候讓 8 根的那排在上面。", "1. Look with the row of 8 on top."), 1), (("2. 上排最左就是 1 號，往右數到 8。", "2. Top left is pin 1; count right to 8."), 1), (("3. 下排最左是 9 號，往右數到 15。", "3. Bottom left is 9; count right to 15."), 1), (("如果 8 根的那排在下面，代表主機的孔是倒裝，", "If the row of 8 is at the bottom, the port is"), 0), (("頭要轉 180 度看：1 號變成在下排最右。", "upside down: pin 1 is then bottom right."), 0)])
    card(620, 690, "#14803c", ("用電表確認左右沒看反（兩個孔各量一次）", "Meter check: not mirrored (do both ports)"), [(("DCV 20。主機關著先套兩條杜邦線，再開機量。", "DCV 20. Fit two jumpers with the console off, then on."), 0), (("黑筆：1 號（上排最左）　紅筆：15 號（下排最右）", "Black: pin 1 (top left). Red: pin 15 (bottom right)."), 1), (("約 +4.85 V → 方向正確（GND 再照檢查圖第 2 關確認）", "about +4.85 V → right way round (then gate 2: GND)"), 1), (("約 0 V → 可能左右看反，先停，不要接", "about 0 V → maybe mirrored: stop, do not wire"), 1), (("−4.85 V → 紅黑筆對調了，換過來重量", "−4.85 V → red and black are swapped"), 1), (("這台量到 +4.85 V。", "This console gave +4.85 V."), 0), (("量的時候筆尖不要同時碰到兩根針。", "Never let a probe touch two pins at once."), 0)])
    card(1330, 550, R, ("最容易弄反的地方", "Where it goes wrong"), [(("用 15P 母接頭時，從插入面看，左右會相反。", "A 15-pin socket is mirrored from its front."), 1), (("從焊線那面看才和這張圖一樣；", "Seen from the solder side it matches this;"), 0), (("最準的是看接頭上印的小數字。", "best go by the numbers moulded on it."), 0), (("1P、2P 弄反：程式按 1P 右，瑪利歐不動。", "Ports swapped: 1P Right moves nothing."), 1), (("把 ③④ 對調、⑤⑥ 對調就好，不會燒壞。", "Swap ③④ and ⑤⑥; nothing burns."), 0), (("8、9、12 號的功能已在這台試過，正確。", "Pins 8, 9, 12 work as shown on this console."), 0), (("插拔線前：主機關掉，USB 拔掉。", "Console off, USB out, then move wires."), 1)], "#fdeeee")

def breadboard(s, upto=6, step=False):
    s.head("麵包板接法", "Breadboard layout", "從上面看，方向和實物一樣：麵包板 1 在上、a 在左，Uno 的 USB 朝下。圓圈數字是接線順序。", "From above, as the real parts lie: breadboard with 1 at the top and a on the left, Uno with USB at the bottom. Circled numbers give the order.")
    CX = dict(zip("abcdefghij", [400 + i * 30 for i in range(5)] + [590 + i * 30 for i in range(5)])); Y = lambda n: 216 + (n - 1) * 26.4; at = lambda h: (CX[h[0]], Y(int(h[1:])))
    order = P["wires"]; on = lambda w: w["step"] <= upto; d = P["pulldown"]; used = sorted({n for w in order[1:] for n in w["r"]})
    s.box(40, 132, 200, 878, "#f1f1ed"); s.t(140, 986, s.T("小天才主機", "Console"), 26, MUTE, "middle", 1, on=1)
    s.box(292, 132, 526, 878, "#fffdf2"); s.add(f'<rect x="543" y="134" width="24" height="874" fill="#e6e2cf"/>')
    for x, c, k in ((316, "#d01818", "+"), (344, "#145cd6", "–"), (766, "#d01818", "+"), (794, "#145cd6", "–")):
        s.add(f'<path d="M{x + (-12 if k == "+" else 12)} 196 V985" stroke="{c}" stroke-width="2" opacity=".5"/>'); s.t(x, 168, k, 24, c, "middle", on=1)
        for n in range(2, 30):
            if n % 6: s.add(f'<rect x="{x - 4}" y="{Y(n) - 4:g}" width="8" height="8" rx="2" fill="#ccc"/>')
    for n in range(1, 31):
        if n in used: s.box(CX["a"] - 14, Y(n) - 12, 148, 24, "#cfe6ca", r=8, sw=0)
        if n == 1: s.box(CX["f"] - 14, Y(n) - 12, 148, 24, "#d8d8d8", r=8, sw=0)
        for k in CX: s.add(f'<rect x="{CX[k] - 5}" y="{Y(n) - 5:g}" width="10" height="10" rx="2" fill="#aaa"/>')
    for k, x in CX.items(): s.t(x, 168, k, 23, INK, "middle", 1, on=1)
    s.t(555, 1000, s.T("↓ 到 63，不用", "↓ up to 63, unused"), 19, MUTE, "middle", on=1)
    s.box(985, 170, 350, 830, "#e6f0fb"); s.box(1040, 946, 130, 96, "#ccc"); s.t(1105, 1002, "USB", 24, a="middle", b=1, on=1); s.box(1215, 930, 84, 90, "#444"); s.t(1257, 982, s.T("DC 孔", "DC in"), 20, "#fff", "middle", on=1)
    s.add(f'<text x="1172" y="560" font-size="38" fill="#4a6d94" font-weight="700" text-anchor="middle" transform="rotate(90 1172 560)">{"Uno"}</text>')
    U = {}; y = 205; need = {w["uno"] for w in order[1:]}
    for k in UNO_TOP[::-1]: U[k] = y; y += 40 + (16 if k == "7" else 0)
    for k, y in U.items(): o = k in need; s.add(f'<rect x="994" y="{y - 11}" width="22" height="22" rx="3" fill="{INK if o else LINE}"/>'); s.t(1028, y + 8, ("D" if o else "") + k, 25 if o else 18, INK if o else "#888", b=o, on=1)
    gy = 0; y = 285
    for i, k in reversed(list(enumerate(UNO_BOT))):
        o = i == 6; gy = y if o else gy; s.add(f'<rect x="1304" y="{y - 11}" width="22" height="22" rx="3" fill="{INK if o else LINE}"/>'); s.t(1292, y + 8, k.replace("RESET", "RST").replace("IOREF", "IOR"), 25 if o else 18, INK if o else "#888", "end", o, on=1); y += 40 + (24 if k == "A0" else 0)
    def dots(*q):
        for x, y in q: s.add(f'<circle cx="{x}" cy="{y:g}" r="7" fill="#777"/>')
    (x1, y1), (x2, y2) = at(d["from"]), at(d["to"]); (jx, jy) = at(d["gnd"])
    for w in order:
        c = col(w["name"]) if on(w) else "#999"; x, y = at(w["hole"]); gnd = w["step"] == 1; cy = 186 if gnd else y; ty = 163 if gnd else y + 5 if w["step"] > 2 else y + 8
        s.t(54, ty, f'{NUM[w["step"]]} {w["name"]}', 24, c, b=1, on=1); s.t(54, ty + 23, s.T(f'{w["port"]} 孔 {w["pin"]} 號針', f'{w["port"]} port pin {w["pin"]}'), 19, MUTE if on(w) else "#aaa", on=1)
        if on(w):
            if gnd: s.path(f"M232 {cy} H{x - 24} Q{x} {cy} {x} {y:g}", c, 8, ends=((232, cy), (x, y)))
            else: ex, ey = at(w["jump"]); uy = U[w["uno"]]; s.path(f"M232 {y:g} H{x}", c, 8, ends=((232, y), (x, y))); s.path(f"M{ex} {ey:g} C{ex + 230} {ey:g} 790 {uy} 1003 {uy}", c, 8, ends=((ex, ey), (1003, uy)))
        if not gnd:
            a, b = (Y(n) for n in w["r"]); m = (a + b) / 2; x = CX["c"]; s.add(f'<path d="M{x} {a:g} V{b:g}" stroke="#777" stroke-width="5"/>'); s.box(x - 17, m - 34, 34, 68, "#f4dfb6", col(w["name"]), 9, 3); dots((x, a), (x, b))
            s.add(f'<text x="{x}" y="{m + 7:g}" font-size="21" font-weight="700" fill="{INK}" text-anchor="middle" transform="rotate(-90 {x} {m:g})">1kΩ</text>')
    s.add(f'<path d="M{x1} {y1} H{x2}" stroke="#777" stroke-width="5"/>'); s.box(513, y1 - 15, 84, 30, "#f4dfb6", INK, 9, 3); s.t(555, y1 + 8, "10kΩ", 21, INK, "middle", 1, on=1); dots((x1, y1), (x2, y2))
    s.path(f"M{jx} {jy} C{jx + 110} {jy} {jx + 60} 148 {jx + 190} 148 H1358 Q1385 148 1385 175 V{gy - 26} Q1385 {gy} 1358 {gy} H1316", INK, 8, ends=((jx, jy), (1315, gy)))
    px = 1432; pw = 458; s.t(px, 166, s.T("接線順序", "Wiring order"), 30, b=1); s.t(px, 200, s.T("主機的針 → 孔 → 電阻 → 孔 → Uno", "console pin → hole → resistor → hole → Uno"), 21, MUTE)
    s.box(px, 222, pw, 82, "#fff", INK, 12); s.t(px + 16, 256, s.T("⓪ 先插電阻和下拉", "⓪ Resistors first"), 27, b=1, on=1); s.t(px + 16, 289, s.T(f'10kΩ {d["from"]}–{d["to"]}；{d["gnd"]} → Uno GND', f'10kΩ {d["from"]}–{d["to"]}; {d["gnd"]} → Uno GND'), 22, MUTE, on=1)
    for i, w in enumerate(order):
        y = 222 + (i + 1) * 92; c = col(w["name"]) if on(w) else "#aaa"; s.box(px, y, pw, 82, "#fff", c, 12, 5 if step and w["step"] == upto else 3); s.t(px + 16, y + 34, f'{NUM[w["step"]]} {w["name"]}', 27, c, b=1, on=1); s.t(px + pw - 16, y + 34, s.T(f'{w["port"]} 孔 {w["pin"]} 號針', f'{w["port"]} port, pin {w["pin"]}'), 23, INK if on(w) else "#aaa", "end", on=1)
        way = f'{w["hole"]} → 1kΩ c{w["r"][0]}–c{w["r"][1]} → {w["jump"]} → D{w["uno"]}' if "r" in w else s.T(f'{w["hole"]}（和 {d["gnd"]} 同一排，通到 Uno GND）', f'{w["hole"]} (same row as {d["gnd"]}, so Uno GND)'); s.t(px + 16, y + 67, way, 22, MUTE if on(w) else "#aaa", on=1)
    y = 222 + 7 * 92 + 4; s.box(px, y, pw, 200, "#fdeeee", COL["+5V"], 12, 4); s.t(px + 16, y + 40, s.T("15 號針 +5V 不接", "Pin 15, +5V: never connect"), 27, COL["+5V"], b=1, on=1)
    for i, (a, b) in enumerate((("插拔線時，主機關掉、USB 拔掉。", "Console off and USB out to change wires."), ("紅藍兩側的 + – 長排都不用。", "Leave the long + and – rails empty."), ("底色同一排的 5 個孔是相通的。", "The 5 holes on a shaded strip are joined."), ("主機針腳功能：接之前先量。", "Measure the console pins first."))): s.t(px + 16, y + 77 + i * 34, s.T(a, b), 21, INK, on=1)

def voltage(s):
    s.head("電壓圖：哪裡是幾伏特", "Voltage map: how many volts, and where", "兩邊各用各的電源，只有 GND 和訊號線相連。實線框＝量過或規格，虛線框＝還沒量。", "Each side has its own supply; only GND and the signals meet. Solid frame: measured or specified. Dashed: not measured yet.")
    R, G = COL["+5V"], INK
    def node(x, y, w, h, a, v, n, c=INK, dash="", f="#fff"): s.box(x, y, w, h, f, c, 14, 4, dash); s.t(x + w / 2, y + 36, a, 25, MUTE, "middle", on=1); s.t(x + w / 2, y + 84, v, 42, c, "middle", 1, on=1); s.t(x + w / 2, y + 120, n, 21, MUTE, "middle", on=1)
    node(60, 150, 190, 138, s.T("牆壁插座", "Wall socket"), "110 V", s.T("交流，不要量", "AC, do not probe"), R); s.arrow(252, 308, 219, R)
    node(310, 150, 330, 138, s.T("主機的變壓器", "Console adapter"), "9 V DC", s.T("內負外正，中心是負極", "centre negative"), R)
    node(1000, 150, 270, 138, s.T("Mac 的 USB", "USB of the Mac"), "5 V", s.T("只供電給 Uno", "powers only the Uno"), R)
    for x in (475, 1135): s.path(f"M{x} 290 V322", R); s.add(f'<path d="M{x} 346 l-15 -26 h30 z" fill="{R}"/>')
    s.box(60, 350, 580, 560, "#f1f1ed"); s.t(90, 400, s.T("小天才 IQ-2000", "Micro Genius IQ-2000"), 32, b=1, on=1); s.t(90, 434, s.T("機內把 9 V 降成 5 V", "makes 5 V from the 9 V inside"), 22, MUTE, on=1)
    s.box(900, 350, 370, 560, "#e6f0fb"); s.t(930, 400, "Arduino Uno", 32, b=1, on=1); s.t(930, 434, s.T("要 R3：5 V、ATmega328P", "must be an R3: 5 V, ATmega328P"), 22, MUTE, on=1)
    yy = 500; s.box(380, yy - 32, 240, 64, "#fff", R, 10, 4); s.t(500, yy + 11, s.T("15 號 +5V", "pin 15 +5V"), 29, R, "middle", 1, on=1); s.t(365, yy - 2, "4.85 V", 36, R, "end", 1, on=1); s.t(365, yy + 27, s.T("實測（對 1 號針）", "measured (to pin 1)"), 20, MUTE, "end", on=1)
    s.box(920, yy - 32, 130, 64, "#fff", R, 10, 4); s.t(985, yy + 11, "5V", 29, R, "middle", 1, on=1); s.path(f"M622 {yy} H715", R, 7, "4 16"); s.path(f"M825 {yy} H918", R, 7, "4 16")
    s.add(f'<path d="M742 {yy - 28} l56 56 m0 -56 l-56 56" stroke="{R}" stroke-width="13" stroke-linecap="round"/>'); s.t(770, yy - 46, s.T("永遠不接", "never join"), 27, R, "middle", 1)
    for y, n, pin, d, k in ((588, "Latch", "12", "D2", 1), (662, "Clock", "9", "D3 · D8", 1), (736, "Data", "8", "D6 · D7", 0)):
        c = COL[n]; s.box(380, y - 28, 240, 56, "#fff", c, 10, 4, "10 7"); s.t(500, y + 10, s.T(f"{pin} 號 {n}", f"pin {pin} {n}"), 28, c, "middle", 1, on=1); s.box(920, y - 28, 190, 56, "#fff", c, 10, 4); s.t(1015, y + 10, d, 28, c, "middle", 1, on=1)
        s.arrow(*((624, 916) if k else (916, 624)), y, c); s.box(724, y - 19, 92, 38, "#f4dfb6", c, 9, 3); s.t(770, y + 9, "1kΩ", 24, INK, "middle", 1, on=1); s.t(365, y + 8, s.T("0 或 5 V", "0 or 5 V"), 25, INK, "end", on=1)
    yy = 850; s.box(380, yy - 32, 240, 64, "#fff", G, 10, 4, "10 7"); s.t(500, yy + 11, s.T("1 號 GND", "pin 1 GND"), 29, G, "middle", 1, on=1); s.box(920, yy - 32, 130, 64, "#fff", G, 10, 4); s.t(985, yy + 11, "GND", 29, G, "middle", 1, on=1); s.path(f"M624 {yy} H916", G, 10); s.t(770, yy - 18, "0 V", 32, G, "middle", 1); s.t(365, yy + 10, s.T("0 V 基準", "0 V reference"), 25, INK, "end", on=1)
    sx, top, k = 1560, 250, 118; yv = lambda v: top + (5.5 - v) * k; s.t(1340, 176, s.T("Uno 怎麼看這個電壓", "How the Uno reads a voltage"), 30, b=1); s.t(1340, 212, s.T("在 D2、D3、D8 上", "on D2, D3 and D8"), 22, MUTE)
    for a, b, f, l1, l2 in ((3.0, 5.5, "#d9efdd", "1", s.T("高：3.0 V 以上", "high: 3.0 V or more")), (1.5, 3.0, "#f3f3f3", "?", s.T("不保證", "not guaranteed")), (0, 1.5, "#dbe7fa", "0", s.T("低：1.5 V 以下", "low: 1.5 V or less"))):
        s.add(f'<rect x="{sx}" y="{yv(b)}" width="110" height="{(b - a) * k}" fill="{f}" stroke="{INK}" stroke-width="2"/>'); m = yv((a + b) / 2) + (34 if a == 3.0 else 0); s.t(sx + 55, m + 14, l1, 42, INK, "middle", 1, on=1); s.t(sx + 128, m + 8, l2, 23)
    for v, l, c in ((5.0, s.T("5.0 V　Uno 輸出", "5.0 V  Uno output"), INK), (4.85, s.T("4.85 V　主機實測", "4.85 V  console"), R), (0, "0 V　GND" if s.l == "zh" else "0 V  GND", INK)):
        s.add(f'<path d="M{sx - 16} {yv(v)} H{sx + 110}" stroke="{c}" stroke-width="5"/>'); s.t(sx - 26, yv(v) + (-4 if v == 5 else 26 if v == 4.85 else 8), l, 23, c, "end", 1)
    s.t(1340, 952, s.T("萬一兩邊同時輸出、電壓相反：", "If both sides ever drive against each other:"), 23, MUTE); s.t(1340, 990, "5 V ÷ 1 kΩ = 5 mA", 32, b=1); s.t(1340, 1024, s.T("Uno 每支腳的上限是 40 mA", "the limit of one Uno pin is 40 mA"), 23, MUTE)
    s.t(60, 966, s.T("變壓器：沒確認極性之前不要換新的。接反可能燒壞主機。", "Adapter: do not replace it before the polarity is known. Reversed, it may destroy the console."), 25, R, b=1)
    s.t(60, 1004, s.T("電阻只限制電流，擋不住接錯電源。", "The resistors limit current. They do not protect against a wrong power wire."), 24, MUTE); s.t(60, 1040, s.T("訊號電壓是依 5 V 系統推定，接線前要量。", "Signal levels are expected for a 5 V system; measure before wiring."), 24, MUTE)

def check(s):
    s.head("接線檢查：四關，過一關才往下", "Wiring check: four gates, pass one before the next", "前兩關用電表 VX-770，後兩關由程式 check_wiring.py 判斷。", "The first two use the meter; check_wiring.py judges the last two.")
    G, B, O = "#14803c", "#145cd6", "#c85a00"
    cards = [
        (("1　斷電，量麵包板", "1  Power off: the breadboard"), INK, ("電阻和 Uno 接好，還沒接主機，USB 拔掉。", "Resistors and Uno in place. Console not wired, USB out."), [
            (("紅黑筆互碰（200Ω 檔）", "Probes together (range 200 Ω)"), ("約 0–2", "about 0–2")), (("a1–e5，其他四組同樣量（2000 檔）", "a1–e5, then the other four (range 2000)"), ("約 1000", "about 1000")),
            (("a1 到 Uno GND（20K 檔）", "a1 to Uno GND (range 20K)"), ("約 10", "about 10")), (("相鄰兩組之間，例如 a1 和 a7（200Ω 檔）", "Between neighbours, as a1 and a7 (200 Ω)"), ("1，不通", "1, open"))]),
        (("2　主機開機，量電壓", "2  Console on: volts"), O, ("DCV 20，還不接 Uno。關機時先套好杜邦線，再開機量。", "Range DCV 20, no Uno yet. Fit the jumpers while off, then switch on."), [
            (("黑筆 AV 線金屬外圈，紅筆 15 號針", "Black on the AV plug shell, red on pin 15"), ("約 4.85", "about 4.85")), (("黑筆改碰 1 號針，紅筆不動", "Move black to pin 1, red stays"), ("一樣 → 1 號是 GND", "same → pin 1 is GND")),
            (("黑筆 1 號，紅筆 9 號 Clock", "Black pin 1, red pin 9, Clock"), ("預期接近 5", "expected near 5")), (("黑筆 1 號，紅筆 12 號 Latch", "Black pin 1, red pin 12, Latch"), ("預期接近 0", "expected near 0")), (("有負號，或超過 5.3", "A minus sign, or above 5.3"), ("停，不要接", "stop, do not wire"))]),
        (("3　接 ①–④，只聽", "3  Wires ①–④: listen only"), B, ("韌體先燒好。Data 還不接，所以 Uno 不送任何東西。", "Firmware flashed first. Data not wired, so the Uno sends nothing."), [
            (("主機關著", "Console off"), ("Latch 每秒 0 次", "0 latches a second")), (("主機開著，停在瑪利歐標題畫面", "Console on, Mario title screen"), ("Latch 每秒約 60 次", "about 60 latches a second")), (("1P Clock、2P Clock", "1P Clock and 2P Clock"), ("每次 Latch 各 8 下", "8 each per latch")), (("Latch 每秒好幾百次", "Hundreds of latches a second"), ("Latch、Clock 接反了", "Latch and Clock are swapped"))]),
        (("4　接 ⑤⑥，按一下", "4  Wires ⑤⑥: one press"), G, ("程式按鍵，看擷取卡的畫面。", "The program presses; watch the captured picture."), [
            (("標題畫面，1P 按 Select", "Title screen, 1P Select"), ("香菇游標換一行", "the mushroom changes line")), (("標題畫面，2P 按 Select", "Title screen, 2P Select"), ("香菇游標也換一行", "it changes line too")), (("一人遊戲開始後，1P 按右", "One-player game, 1P Right"), ("瑪利歐往右走", "Mario walks right")), (("收工", "When done"), ("先關主機，再拔 USB", "console off first, then USB"))])]
    for i, (h, c, sub, rows) in enumerate(cards):
        x, y = 60 + i % 2 * 910, 146 + i // 2 * 462; s.box(x, y, 890, 444, "#fff", c, 18, 4); s.add(f'<path d="M{x} {y + 64} V{y + 18} Q{x} {y} {x + 18} {y} H{x + 872} Q{x + 890} {y} {x + 890} {y + 18} V{y + 64} Z" fill="{c}"/>'); s.t(x + 26, y + 45, s.T(*h), 32, "#fff", b=1, on=1); s.t(x + 26, y + 104, s.T(*sub), 24, MUTE, on=1)
        for j, (a, b) in enumerate(rows): q = 308 / len(rows); yy = y + 128 + q * (j + .5) + 9; s.add(f'<path d="M{x + 26} {yy - 9 - q / 2:g} H{x + 864}" stroke="{LINE}" stroke-width="2"/>'); s.t(x + 26, yy, s.T(*a), 26, on=1); s.t(x + 864, yy, s.T(*b), 26, c, "end", 1, on=1)

def measure(s):
    s.head("量主機：1 號針是不是 GND", "Measuring the console: is pin 1 GND?", "電表 DCV 20。正對插孔看，8 根那排在上。主機關著套線，套好才開機。", "Meter on DCV 20. Look into the port, row of 8 on top. Fit the jumpers with the console off, then switch on.")
    R, B, G = COL["+5V"], "#8a5a2b", "#14803c"
    for i, (zh, en) in enumerate((("A　黑筆碰棕線（1 號）", "A  Black probe on the brown jumper (pin 1)"), ("B　黑筆改碰 AV 插頭金屬外圈", "B  Black probe on the metal ring of the AV plug"))):
        x0 = 40 + i * 930; s.box(x0, 138, 910, 690, "#fff", INK, 18, 4); s.t(x0 + 26, 184, s.T(zh, en), 31, b=1, on=1); a = x0 + 150; y1, y2 = 258, 340; pin = lambda n: (a + (n - 1) * 88, y1) if n <= 8 else (a + 44 + (n - 9) * 88, y2)
        s.add(f'<path d="M{a - 44} 206 H{a + 660} Q{a + 688} 206 {a + 682} 234 L{a + 652} 366 Q{a + 646} 388 {a + 620} 388 H{a - 4} Q{a - 30} 388 {a - 36} 366 L{a - 66} 234 Q{a - 72} 206 {a - 44} 206 Z" fill="#f1f1ed" stroke="{INK}" stroke-width="4"/>')
        (px, _), (qx, _) = pin(1), pin(15); by = qy = 480
        if i == 0: s.path(f"M{px} {y1} V{by}", B, 11)
        else: s.path(f"M{px} {y1} V418 H{px + 120}", B, 11)
        s.path(f"M{qx} {y2} V{qy}", R, 11)
        for n in range(1, 16):
            x, y = pin(n); c = B if n == 1 else R if n == 15 else "#aaa"; on = n in (1, 15); s.add(f'<circle cx="{x}" cy="{y}" r="25" fill="{c if on else "#fff"}" stroke="{c}" stroke-width="4"/>'); s.t(x, y + 9, n, 24, "#fff" if on else "#777", "middle", 1, on=1)
        s.t(qx - 24, 472, s.T("紅線，開機後有 5V", "red: 5 V when on"), 22, R, "end", 1, on=1)
        if i == 0: s.t(px + 24, 440, s.T("棕線", "brown"), 24, B, b=1, on=1)
        else: s.t(px + 140, 426, s.T("棕線這次不用，空著別碰到紅線", "brown not used now; keep it clear"), 21, B, on=1)
        mx, my = x0 + 260, 548; s.box(mx, my, 390, 196, "#ffe9a8", INK, 18, 4); s.box(mx + 24, my + 20, 200, 84, "#dfe8d8", INK, 8, 3); s.t(mx + 124, my + 80, "4.85", 56, INK, "middle", 1, on=1)
        s.t(mx + 306, my + 56, "DCV", 27, INK, "middle", 1, on=1); s.t(mx + 306, my + 92, "20", 31, INK, "middle", 1, on=1); jr, jb = mx + 70, mx + 320; jy = my + 164
        s.t(jr + 32, jy + 9, "VΩmA", 22, R, b=1, on=1); s.t(jb - 30, jy + 9, "COM", 22, INK, "end", 1, on=1)
        bx = px if i == 0 else x0 + 152; ty = by if i == 0 else 520
        s.path(f"M{jr} {jy} V772 H{x0 + 860} V{qy + 62} H{qx} V{qy + 30}", R, 8); s.path(f"M{jb} {jy} V802 H{x0 + 60} V{ty + 62} H{bx} V{ty + 30}", INK, 8)
        for x, c in ((jr, R), (jb, INK)): s.add(f'<circle cx="{x}" cy="{jy}" r="15" fill="{c}" stroke="#fff" stroke-width="3"/>')
        if i: s.box(x0 + 176, ty - 34, 78, 46, "#f2c200", INK, 10, 3); s.box(x0 + 126, ty - 30, 52, 38, "#d0d0d0", INK, 4, 3); s.box(x0 + 22, ty - 54, 104, 84, "#eee", INK, 10, 3); s.t(x0 + 74, ty - 4, s.T("轉接盒", "AV box"), 20, a="middle", on=1); s.t(x0 + 266, ty + 2, s.T("黃色 AV 插頭", "yellow AV plug"), 21, INK, on=1)
        for x, y, c in ((bx, ty + (10 if i else 0), INK), (qx, qy, R)): s.add(f'<path d="M{x} {y} l-9 34 h18 z" fill="{c}" stroke="#fff" stroke-width="2"/>')
    def card(x, w, c, h, rows, f="#fff"):
        s.box(x, 842, w, 222, f, c, 16, 4); s.t(x + 22, 882, s.T(*h), 27, c, b=1, on=1)
        for j, (q, b) in enumerate(rows): s.t(x + 22, 920 + j * 33, s.T(*q), 22, INK if b else MUTE, b=b, on=1)
    card(40, 640, INK, ("順序", "Order"), [(("1. 主機關機，在 1P 孔套好棕、紅兩條線。", "1. Console off. Brown and red onto the 1P port."), 0), (("2. 開機，量 A，再量 B，然後關機。", "2. On. Measure A, then B. Off."), 1), (("3. 兩條線移到 JOYSTICK-2 孔，位置相同。", "3. Move both to JOYSTICK-2, same places."), 0), (("4. 開機，只量 A，然後關機。", "4. On. Measure A only. Off."), 1)])
    card(700, 560, G, ("怎麼看結果", "Reading it"), [(("A、B 都約 4.85 → 1 號就是 GND", "A and B about 4.85 → pin 1 is GND"), 1), (("A 正常、B 差很多 → 先不要接", "A fine, B far off → do not wire"), 0), (("負號、接近 0、超過 5.3 → 關機，不要接", "Minus, near 0, above 5.3 → off, do not wire"), 0), (("筆尖一次只碰一個地方。", "Each probe touches one thing only."), 0)])
    card(1280, 600, R, ("Uno 和麵包板", "Uno and breadboard"), [(("量的時候放旁邊，不接主機。", "Aside while measuring, not on the console."), 1), (("USB 拔掉；麵包板上的線不用拆。", "USB out. Leave the breadboard as it is."), 0), (("主機有電、Uno 沒電時不要相連：", "Never join a live console to a dead Uno:"), 1), (("電會從訊號腳倒灌進 Uno。", "current would flow in through its signal pins."), 0)], "#fdeeee")

def meter(s):
    from math import cos, radians, sin
    s.head("電表怎麼調：旋鈕轉到哪、筆插哪裡", "Setting the meter: where the dial goes, where the leads go", "常見的 DT-830 樣式。你的電表檔位順序可能不同，認數字和單位就好。", "A common DT-830 style meter. Yours may be laid out differently: go by the numbers and units.")
    G, B, V, R = "#14803c", "#145cd6", "#6a4ce2", "#d01818"; cx, cy = 480, 560
    s.box(70, 150, 820, 890, "#ffe9a8", INK, 30, 4); s.box(270, 176, 420, 108, "#dfe8d8", INK, 10, 3); s.t(480, 256, "4.85", 78, INK, "middle", 1, on=1)
    def sector(a, b, c):                                                 # from position a to position b, 18 degrees each, clockwise from OFF
        a, b = radians(a * 18 - 9), radians(b * 18 + 9); q = [(cx + r * sin(w), cy - r * cos(w)) for w, r in ((a, 126), (a, 246), (b, 246), (b, 126))]; big = int(b - a > 3.1416)
        s.add(f'<path d="M{q[0][0]:.1f} {q[0][1]:.1f} L{q[1][0]:.1f} {q[1][1]:.1f} A246 246 0 {big} 1 {q[2][0]:.1f} {q[2][1]:.1f} L{q[3][0]:.1f} {q[3][1]:.1f} A126 126 0 {big} 0 {q[0][0]:.1f} {q[0][1]:.1f} Z" fill="{c}"/>')
    sector(3, 7, "#f8d0d0"); sector(10, 14, "#d5e3fa"); sector(15, 19, "#d3ecd9")
    use = {17: G, 11: B, 12: B, 10: V, 9: V}
    for i, n in enumerate(["OFF", "750", "200", "200µ", "2000µ", "20m", "200m", "10A", "hFE", "))))", "200", "2000", "20k", "200k", "2000k", "200m", "2000m", "20", "200", "1000"]):
        a = radians(i * 18); x, y = cx + 202 * sin(a), cy - 202 * cos(a); c = use.get(i)
        if c: s.add(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="30" fill="{c}" stroke="#fff" stroke-width="3"/>')
        s.t(round(x, 1), round(y + 8, 1), n, 21 if c else 19, "#fff" if c else "#555", "middle", bool(c), on=1)
    for x, y, a, c, t in ((232, 400, "end", G, "DCV  V⎓"), (700, 400, "start", MUTE, "ACV  V~"), (735, 640, "start", R, "DCA  A⎓"), (232, 740, "end", B, "Ω")): s.t(x, y, t, 30, c, a, 1, on=1)
    s.add(f'<circle cx="{cx}" cy="{cy}" r="104" fill="#333" stroke="#fff" stroke-width="4"/>'); s.add(f'<path transform="translate({cx} {cy}) rotate({17 * 18})" d="M0 -98 L26 -52 H9 V70 H-9 V-52 H-26 Z" fill="#fff"/>')
    for x, c, n, zh, en in ((210, "#999", "10A", "不要插", "never"), (480, R, "VΩmA", "紅筆插這裡", "red lead"), (750, INK, "COM", "黑筆插這裡", "black lead")):
        s.add(f'<circle cx="{x}" cy="910" r="34" fill="{c}" stroke="#fff" stroke-width="4"/><circle cx="{x}" cy="910" r="13" fill="#fff"/>'); s.t(x, 862, n, 27, INK, "middle", 1, on=1); s.t(x, 986, s.T(zh, en), 28, R if n == "10A" else c, "middle", 1, on=1)
    s.add(f'<path d="M180 880 L240 940 M240 880 L180 940" stroke="{R}" stroke-width="9" stroke-linecap="round"/>')
    def card(y, h, c, t, rows, f="#fff"):
        s.box(930, y, 940, h, f, c, 16, 4); s.t(956, y + 46, s.T(*t), 32, c, b=1, on=1)
        for j, (q, b) in enumerate(rows): s.t(956, y + 88 + j * 38, s.T(*q), 25, INK if b else MUTE, b=b, on=1)
    card(150, 212, G, ("電壓 → DCV 20", "Voltage → DCV 20"), [(("主機的 5V、Clock、Latch、9V 變壓器，都用這一檔。", "For the console's 5 V, Clock, Latch and the 9 V adapter."), 1), (("螢幕的數字就是幾伏特。有負號＝兩支筆對調了。", "The screen shows volts. A minus sign: the leads are swapped."), 0), (("自動換檔的電表：選 V⎓，不要選 V~（那是交流電）。", "Auto-ranging meter: choose V⎓, not V~ (that is AC)."), 0)])
    card(378, 212, B, ("電阻 → Ω 2000 或 20k", "Resistors → Ω 2000 or 20k"), [(("1 kΩ 用 2000：看到 950–1050。", "1 kΩ on 2000: reads 950–1050."), 1), (("10 kΩ 用 20k：看到 9.5–10.5。", "10 kΩ on 20k: reads 9.5–10.5."), 1), (("電阻要拔下來量，不能通電。筆不分紅黑。", "Take the resistor out first; no power. Either lead on either end."), 0)])
    card(606, 212, V, ("線通不通 → 蜂鳴 或 Ω 200", "Is it connected? → buzzer or Ω 200"), [(("嗶一聲，或接近 0＝通。", "A beep, or near 0: connected."), 1), (("最左邊只有一個 1，或 OL＝不通。", "A lone 1 at the left, or OL: not connected."), 1), (("主機關掉、USB 拔掉才能量。", "Console off and USB out first."), 0)])
    card(834, 206, R, ("不要用：A、mA 檔和 10A 孔", "Do not use: the A and mA ranges, the 10A socket"), [(("電流檔就像一條電線。拿去碰 5V 和 GND，等於短路。", "On these ranges the meter is like a piece of wire:"), 1), (("會燒斷電表的保險絲，也可能傷到主機。", "across 5 V and GND it is a short circuit. It blows the meter's fuse"), 0), (("換檔之前，兩支筆先離開。", "and may harm the console. Lift both probes before turning the dial."), 0)], "#fdeeee")

def hood(s, x, y, w, h):                                                 # a 15-hole plug
    s.add(f'<path d="M{x} {y} H{x + w} L{x + w - 16} {y + h} H{x + 16} Z" fill="#3a3a3a" stroke="{INK}" stroke-width="4" stroke-linejoin="round"/>')
    for n, m, yy in ((8, 26, 30), (7, 40, 62)):
        for i in range(n): s.add(f'<circle cx="{x + m + i * (w - 2 * m) / (n - 1):.1f}" cy="{y + yy}" r="8" fill="#bbb"/>')

def shield(s):
    s.head("擴展板預想圖：疊在 Uno 上，不用麵包板", "The idea for a shield: it sits on the Uno, no breadboard", "示意圖，還不是設計完成的板子。實際位置和大小會照設計檔調整。", "A sketch, not a finished board. Places and sizes will follow the real design.")
    G, B, V, R, K = "#14803c", "#145cd6", "#6a4ce2", COL["+5V"], COL; bl = "#4a6d94"
    s.box(60, 420, 210, 150); s.t(165, 488, s.T("電腦", "Computer"), 32, a="middle", b=1, on=1); s.t(165, 526, s.T("USB-A 或 C", "USB-A or C"), 24, MUTE, "middle", on=1); s.path("M272 495 H430", bl, 14); s.t(330, 410, s.T("USB 線", "USB cable"), 24, bl, "middle", 1)
    s.box(410, 250, 780, 560, "#dbe8f6", bl, 22, 4); s.box(392, 430, 120, 130, "#ccc"); s.t(452, 505, "USB", 26, a="middle", b=1, on=1); s.t(430, 790, s.T("下層：Uno（韌體不用改）", "Below: the Uno (same firmware)"), 26, bl, b=1, on=1); s.box(530, 210, 650, 540, "#12633a", "#0b3f24", 18, 4)
    for y, n in ((236, 15), (700, 13)):
        s.box(560, y - 6, n * 36 + 14, 34, "#222", "#222", 4, 0)
        for i in range(n): s.add(f'<rect x="{570 + i * 36}" y="{y + 2}" width="18" height="18" rx="3" fill="#d9b44a"/>')
    for i, (v, n) in enumerate((("1k", "Latch"), ("1k", "1P Clock"), ("1k", "2P Clock"), ("1k", "1P Data"), ("1k", "2P Data"), ("10k", "Latch–GND"))):
        y = 330 + i * 60; s.add(f'<path d="M600 {y} H790" stroke="#d9d9d9" stroke-width="5"/><rect x="635" y="{y - 17}" width="120" height="34" rx="15" fill="#e8d3a2" stroke="#8a6a2f" stroke-width="2"/>')
        for j, c in enumerate(("#7a3d12", "#111", R if v == "1k" else "#e07a10", "#c8992a")): s.add(f'<rect x="{653 + j * 22 + (8 if j == 3 else 0)}" y="{y - 17}" width="9" height="34" fill="{c}"/>')
        s.t(806, y + 9, v, 24, "#fff", b=1, on=1); s.t(866, y + 9, n, 23, "#fff", on=1)
    for k, (y, py, w) in enumerate(((345, 270, ("GND", "Latch", "Clock", "Data")), (525, 640, ("GND", "Clock", "Data")))):
        s.box(1084, y, 96, 150, "#f7f7f2", INK, 6, 3); s.t(1066, y + 84, f"{k + 1}P", 40, "#fff", "end", 1, on=1); hood(s, 1560, py, 250, 92); s.t(1685, py - 16, s.T(("插主機 1P", "插主機 2P（JOYSTICK-2）")[k], ("console port 1P", "console port 2P (JOYSTICK-2)")[k]), 27, a="middle", b=1)
        for i in range(5): s.add(f'<rect x="1104" y="{y + 13 + i * 27}" width="24" height="16" fill="#c9a640"/>')
        for i, n in enumerate(w): a = y + 21 + i * 27; e = py + 24 + i * 17; s.add(f'<path d="M1182 {a} H1250 C1400 {a} 1400 {e} 1556 {e}" fill="none" stroke="{K[n]}" stroke-width="8"/>')
        s.t(1400, py + 150, s.T("、", ", ").join(w), 25, b=1); s.t(1400, py + 182, s.T("＋5V 剪斷包好，不接", "+5V: cut, insulated, not connected"), 25, R, b=1)
    for x, w, c, h, r in ((60, 590, G, ("好處", "Why"), (("電阻焊死，不外露、不鬆脫。", "Resistors are soldered: nothing bare or loose."), ("接頭有方向，插不反，可以整條拔。", "Keyed plugs: they fit one way only."))), (670, 590, B, ("大小", "Size"), (("和 Uno 差不多，約 7 × 5.5 公分。", "About the size of the Uno, 7 × 5.5 cm."), ("可以再列印一個外殼裝起來。", "A printed case can go around it."))), (1280, 580, V, ("換成超任", "Super Famicom"), (("板子不換，只換兩條線。", "Same board, two other cables."), ("15 針線換成 7 針線（還沒實測）。", "7-pin instead of 15-pin (not tested yet).")))):
        s.box(x, 880, w, 150, "#fff", c, 16, 4); s.t(x + 24, 924, s.T(*h), 29, c, b=1, on=1); [s.t(x + 24, 964 + i * 36, s.T(*q), 25, on=1) for i, q in enumerate(r)]

def plug(s):
    s.head("接到主機的插頭：三種做法", "A plug for the console: three ways", "主機端是 15 根針，插座很深，所以要用「長的 15 孔母頭」。一般電腦用的 D-Sub 15 孔可能插不到底。", "The console has 15 pins in a deep socket, so the plug must be a long 15-hole one. An ordinary computer D-sub may not reach.")
    G, B, V, R = "#14803c", "#145cd6", "#6a4ce2", COL["+5V"]; y = 285; wire = ("#222", COL["Latch"], COL["Clock"], COL["Data"], R)
    for i, (c, t, sub, ls) in enumerate(((G, ("A　剪手把的線", "A  Cut a pad's cable"), ("最不容易插不合", "the best chance of a good fit"), (("找一支 15 孔的副廠手把", "Take a clone pad with a 15-hole plug"), ("剪斷線，留插頭那一段", "Cut the cable, keep the plug end"), ("裡面通常只有 5 條線，用其中 4 條", "Usually only 5 wires inside; you use 4"), ("剪之前先插插看", "Try it in the console before you cut"))), (B, ("B　用現成的半截線", "B  A ready-made half cable"), ("一頭插頭，一頭是裸線", "a plug at one end, bare wires at the other"), (("要標明適用 Neo Geo、Famicom", "Must say it fits Neo Geo or Famicom"), ("延長線也行，留「孔」的那端剪開", "Or cut an extension: keep the end with holes"), ("線比較多，要自己挑出 4 條", "It has more wires: find the 4 you need"), ("沒用到的線，每條都要包好", "Insulate every wire you do not use"))), (V, ("C　3D 列印插頭", "C  A 3D-printed plug"), ("最像商品，適合做很多個", "most like a product, good for many"), (("列印外殼，插進圓孔端子再焊線", "Print a shell, fit round female pins, solder"), ("有公開的 Famicom 版可以參考", "An open Famicom design exists"), ("小天才的孔形要先量再改", "Measure your own socket and adapt it"), ("第一次要多試幾次尺寸", "Expect a few tries to get the size right"))))):
        x = 40 + i * 620; s.box(x, 145, 600, 520, "#fff", c, 18, 4); s.t(x + 26, 195, s.T(*t), 34, c, b=1, on=1); s.t(x + 26, 234, s.T(*sub), 25, MUTE, on=1); cap = lambda cx, a, col=c: s.t(cx, y + 124, s.T(*a), 24, col, "middle", col == c, on=1)
        if i < 2: hood(s, x + 40, y + 10, 190, 76)
        if i == 0: s.add(f'<path d="M{x + 232} {y + 46} H{x + 330} M{x + 372} {y + 46} H{x + 430}" stroke="#444" stroke-width="16"/><path d="M{x + 338} {y + 18} L{x + 364} {y + 74} M{x + 364} {y + 18} L{x + 338} {y + 74}" stroke="{R}" stroke-width="7" stroke-linecap="round"/>'); s.box(x + 430, y + 4, 140, 86, "#ddd", INK, 12, 3); s.add(f'<circle cx="{x + 462}" cy="{y + 47}" r="17" fill="#555"/><circle cx="{x + 518}" cy="{y + 47}" r="11" fill="{R}"/><circle cx="{x + 546}" cy="{y + 47}" r="11" fill="{R}"/>'); cap(x + 135, ("留這段", "keep")); cap(x + 351, ("剪這裡", "cut"), R); cap(x + 500, ("不用", "not used"), MUTE)
        elif i == 1:
            s.add(f'<path d="M{x + 232} {y + 46} H{x + 430}" stroke="#444" stroke-width="16"/>')
            for j, q in enumerate(wire): s.add(f'<path d="M{x + 430} {y + 46} C{x + 470} {y + 46} {x + 470} {y + 6 + j * 20} {x + 540} {y + 6 + j * 20}" fill="none" stroke="{q}" stroke-width="6"/><path d="M{x + 540} {y + 6 + j * 20} H{x + 560}" stroke="#c9a640" stroke-width="6"/>')
            cap(x + 135, ("長母頭", "long plug")); cap(x + 500, ("裸線", "bare wires"))
        else:
            s.add(f'<path d="M{x + 50} {y} H{x + 290} L{x + 274} {y + 92} H{x + 66} Z" fill="#efeaff" stroke="{c}" stroke-width="5"/>')
            for n, m, yy, on in ((8, 76, 30, (0, 7)), (7, 89, 64, (3, 6))):       # holes as seen from the front of the plug: pin 1 on the right
                for j in range(n): s.add(f'<circle cx="{x + m + j * 27}" cy="{y + yy}" r="9" fill="{c if j in on else "#fff"}" stroke="{c}" stroke-width="3"/>')
            for j in range(4): s.add(f'<rect x="{x + 360}" y="{y + 6 + j * 23}" width="90" height="13" rx="4" fill="#d9b44a" stroke="#8a6a2f" stroke-width="2"/><path d="M{x + 450} {y + 12 + j * 23} H{x + 560}" stroke="#555" stroke-width="5"/>')
            cap(x + 170, ("列印的外殼", "printed shell")); cap(x + 455, ("圓孔端子，只放 4 個", "round pins, only 4"))
        for j, l in enumerate(ls): s.add(f'<circle cx="{x + 36}" cy="{470 + j * 46}" r="6" fill="{c}"/>'); s.t(x + 54, 479 + j * 46, s.T(*l), s.T(26, 25), on=1)
    s.box(40, 690, 1120, 340, r=18, sw=4); s.t(66, 738, s.T("線要怎麼認：不要看顏色，用電表蜂鳴檔一條一條找", "Which wire is which: not by colour, but with the meter's buzzer"), 30, b=1, on=1); both, one = ("1P、2P 都接", "1P and 2P"), ("只接 1P", "1P only")
    for j, (n, a, w) in enumerate(((1, "GND", both), (12, "Latch", one), (9, "Clock", both), (8, "Data", both), (15, "+5V", ("剪短，用熱縮套管包好，不要接", "cut short, cover with heat shrink, connect nowhere")))):
        yy = 790 + j * 48; s.add(f'<path d="M66 {yy - 9} H140" stroke="{wire[j]}" stroke-width="12" stroke-linecap="round"/>'); s.t(170, yy, s.T(f"{n} 號", f"pin {n}"), 28, wire[j], b=1, on=1); s.t(290, yy, a, 28, b=1, on=1); s.t(420, yy, s.T(*w), 27, R if j == 4 else INK, on=1)
    s.box(1180, 690, 700, 340, "#fdeeee", R, 18, 4); s.t(1206, 738, s.T("一定要注意", "Take care"), 30, R, b=1, on=1)
    for j, (l, b) in enumerate(((("插頭上的孔，左右和主機的針相反，", "The plug's holes are the mirror image of the pins:"), 0), (("要用電表從孔量到線頭，不要用看的。", "measure from hole to wire end, do not guess."), 1), (("剪線前先確認插頭插得進主機。", "Check that the plug fits before you cut."), 0), (("量線和接線時，主機關、USB 拔。", "Console off and USB out while you work."), 0), (("第一次通電前，量 GND 和 +5V 沒有相通。", "Before power: GND and +5V must not be joined."), 0))): s.t(1206, 790 + j * 48, s.T(*l), s.T(27, 26), b=b, on=1)

def four(s):
    s.head("第一次接主機：只接 4 條線", "First time on the console: four wires only", "照實際接好的麵包板顏色。主機關、USB 拔掉才接。正對插孔看，8 根那排在上。", "Colours of the board as built. Console off and USB out while wiring. Look into the port, row of 8 on top.")
    C = {"r": "#d01818", "n": "#8a5a2b", "b": "#1f4fc4", "g": "#14803c", "o": "#f08020", "y": "#f2c200"}; G = "#14803c"; a = 900
    def port(y0, h, title, used):
        s.box(640, y0, 1240, h, "#fff", INK, 18, 4); s.t(668, y0 + 46, s.T(*title), 31, b=1, on=1); y1, y2, t = y0 + 120, y0 + 207, y0 + 68
        s.add(f'<path d="M{a - 44} {t} H{a + 744} Q{a + 772} {t} {a + 766} {t + 28} L{a + 738} {t + 164} Q{a + 732} {t + 188} {a + 706} {t + 188} H{a - 4} Q{a - 30} {t + 188} {a - 36} {t + 164} L{a - 66} {t + 28} Q{a - 72} {t} {a - 44} {t} Z" fill="#f1f1ed" stroke="{INK}" stroke-width="4"/>')
        for n, (c, wy) in used.items():
            x, y = (a + (n - 1) * 100, y1) if n <= 8 else (a + 50 + (n - 9) * 100, y2); s.path(f"M420 {y} H{x}" if wy is None else f"M420 {wy} H{x} V{y}", C[c], 11)
        for n in range(1, 16):
            x, y = (a + (n - 1) * 100, y1) if n <= 8 else (a + 50 + (n - 9) * 100, y2); c = C[used[n][0]] if n in used else None
            s.add(f'<circle cx="{x}" cy="{y}" r="27" fill="{c or "#fff"}" stroke="{c or "#aaa"}" stroke-width="4"/>'); s.t(x, y + 9, n, 25, "#fff" if c else "#777", "middle", 1, on=1)
            if n == 15: s.add(f'<path d="M{x - 22} {y - 22} L{x + 22} {y + 22} M{x + 22} {y - 22} L{x - 22} {y + 22}" stroke="{INK}" stroke-width="6" fill="none"/>')
        s.t(1704, y2 - 6, s.T("15 號有 5V", "15 has 5 V"), 25, INK, b=1, on=1); s.t(1704, y2 + 28, s.T("不要接", "do not use"), 25, INK, b=1, on=1)
    port(138, 352, ("1P 孔（沒印 JOYSTICK-2）", "1P port (not marked JOYSTICK-2)"), {1: ("r", None), 9: ("n", None), 12: ("b", 450)}); port(505, 295, ("JOYSTICK-2 孔", "JOYSTICK-2 port"), {9: ("g", None)})
    s.t(40, 184, s.T("麵包板上的線", "Wires on the breadboard"), 29, b=1, on=1)
    for c, y, zh, en in (("r", 258, "① GND　紅・第 2 排 i 欄", "① GND: red, row 2 i"), ("n", 345, "③ 1P Clock　棕・第 8 排", "③ 1P Clock: brown, row 8"), ("b", 450, "② Latch　藍・第 2 排 a 欄", "② Latch: blue, row 2 a"), ("g", 712, "④ 2P Clock　綠・第 31 排", "④ 2P Clock: green, row 31"), ("o", 537, "⑤ 橘・第 16 排", "⑤ orange, row 16"), ("y", 620, "⑥ 黃・第 24 排", "⑥ yellow, row 24")):
        s.box(40, y - 34, 380, 68, C[c], INK, 12, 3); s.t(230, y + 9, s.T(zh, en), 25, INK if c in "oy" else "#fff", "middle", 1, on=1)
        if c in "oy": s.path(f"M420 {y} H474", C[c], 11); s.t(490, y + 9, s.T("先不接主機", "not yet"), 25, INK, b=1, on=1)
    def card(x, w, c, h, rows, f="#fff"):
        s.box(x, 822, w, 242, f, c, 16, 4); s.t(x + 22, 864, s.T(*h), 27, c, b=1, on=1)
        for j, (q, b) in enumerate(rows): s.t(x + 22, 906 + j * 36, s.T(*q), 23, INK if b else MUTE, b=b, on=1)
    card(40, 900, C["r"], ("最容易接錯的地方", "Easiest mistakes"), [(("這條紅線是 GND，接 1 號。不是量電壓時的紅線。", "This red wire is GND: pin 1. Not the red test jumper."), 1), (("量電壓用的棕、紅兩條線，先從主機拔掉收走。", "Take the brown and red test jumpers off first."), 1), (("橘、黃的空接頭分開放，不要碰到金屬。", "Keep the loose orange and yellow ends apart, off metal."), 0), (("左右看反時，1 號會變成 8 號。先確認 8 根那排在上。", "Mirrored, pin 1 becomes 8. Check the row of 8 is on top."), 0)], "#fdeeee")
    card(960, 920, G, ("順序", "Order"), [(("1. 主機關、USB 拔掉。", "1. Console off, USB out."), 1), (("2. 照 ① ② ③ ④ 接，GND 最先。", "2. Connect ① ② ③ ④, GND first."), 0), (("3. 拍兩個插孔的照片確認。", "3. Photograph both ports and check them."), 0), (("4. 先插 Uno 的 USB，檢查通過後才開主機。", "4. Uno USB first. Console on only after the check passes."), 1)])

def six(s):
    s.head("接主機：6 條線全部接完", "On the console: all six wires", "照實際接好的麵包板顏色。主機關、USB 拔掉才接。正對插孔看，8 根那排在上。", "Colours of the board as built. Console off and USB out while wiring. Look into the port, row of 8 on top.")
    C = {"r": "#d01818", "n": "#8a5a2b", "b": "#1f4fc4", "g": "#14803c", "o": "#f08020", "y": "#f2c200"}; G = "#14803c"; a = 900
    def port(y0, h, title, used):
        s.box(640, y0, 1240, h, "#fff", INK, 18, 4); s.t(668, y0 + 46, s.T(*title), 31, b=1, on=1); y1, y2, t = y0 + 120, y0 + 207, y0 + 68
        s.add(f'<path d="M{a - 44} {t} H{a + 744} Q{a + 772} {t} {a + 766} {t + 28} L{a + 738} {t + 164} Q{a + 732} {t + 188} {a + 706} {t + 188} H{a - 4} Q{a - 30} {t + 188} {a - 36} {t + 164} L{a - 66} {t + 28} Q{a - 72} {t} {a - 44} {t} Z" fill="#f1f1ed" stroke="{INK}" stroke-width="4"/>')
        for n, (c, wy) in used.items():
            x, y = (a + (n - 1) * 100, y1) if n <= 8 else (a + 50 + (n - 9) * 100, y2); s.path(wy if isinstance(wy, str) else f"M420 {y} H{x}" if wy is None else f"M420 {wy} H{x} V{y}", C[c], 11)
        for n in range(1, 16):
            x, y = (a + (n - 1) * 100, y1) if n <= 8 else (a + 50 + (n - 9) * 100, y2); c = C[used[n][0]] if n in used else None
            s.add(f'<circle cx="{x}" cy="{y}" r="27" fill="{c or "#fff"}" stroke="{c or "#aaa"}" stroke-width="4"/>'); s.t(x, y + 9, n, 25, INK if c == C["y"] else "#fff" if c else "#777", "middle", 1, on=1)
            if n == 15: s.add(f'<path d="M{x - 22} {y - 22} L{x + 22} {y + 22} M{x + 22} {y - 22} L{x - 22} {y + 22}" stroke="{INK}" stroke-width="6" fill="none"/>')
        s.t(1704, y2 - 6, s.T("15 號有 5V", "15 has 5 V"), 25, INK, b=1, on=1); s.t(1704, y2 + 28, s.T("不要接", "do not use"), 25, INK, b=1, on=1)
    port(138, 352, ("1P 孔（沒印 JOYSTICK-2）", "1P port (not marked JOYSTICK-2)"), {1: ("r", None), 9: ("n", None), 12: ("b", 430), 8: ("o", "M420 520 H590 V470 H1686 V258 H1600")}); port(505, 295, ("JOYSTICK-2 孔", "JOYSTICK-2 port"), {9: ("g", None), 8: ("y", "M420 784 H1686 V625 H1600")})
    s.t(40, 184, s.T("麵包板上的線", "Wires on the breadboard"), 29, b=1, on=1)
    for c, y, zh, en in (("r", 258, "① GND　紅・第 2 排 i 欄", "① GND: red, row 2 i"), ("n", 345, "③ 1P Clock　棕・第 8 排", "③ 1P Clock: brown, row 8"), ("b", 430, "② Latch　藍・第 2 排 a 欄", "② Latch: blue, row 2 a"), ("g", 712, "④ 2P Clock　綠・第 31 排", "④ 2P Clock: green, row 31"), ("o", 520, "⑤ 1P Data　橘・第 16 排", "⑤ 1P Data: orange, row 16"), ("y", 784, "⑥ 2P Data　黃・第 24 排", "⑥ 2P Data: yellow, row 24")):
        s.box(40, y - 34, 380, 68, C[c], INK, 12, 3); s.t(230, y + 9, s.T(zh, en), 25, INK if c in "oy" else "#fff", "middle", 1, on=1)
    def card(x, w, c, h, rows, f="#fff"):
        s.box(x, 836, w, 228, f, c, 16, 4); s.t(x + 22, 876, s.T(*h), 27, c, b=1, on=1)
        for j, (q, b) in enumerate(rows): s.t(x + 22, 916 + j * 36, s.T(*q), 23, INK if b else MUTE, b=b, on=1)
    card(40, 900, C["r"], ("最容易接錯的地方", "Easiest mistakes"), [(("這條紅線是 GND，接 1 號。15 號完全不接。", "This red wire is GND: pin 1. Nothing on pin 15."), 1), (("兩個孔都是 8 根那排在上。上下看反，紅線會碰到 5V。", "Row of 8 on top in both ports. Upside down puts red on 5 V."), 1), (("量電壓用的棕、紅兩條線要先拿走。", "Take the brown and red test jumpers off first."), 0), (("線要動之前，主機關、USB 拔掉。", "Console off and USB out before moving any wire."), 0)], "#fdeeee")
    card(960, 920, G, ("順序", "Order"), [(("1. 主機關、USB 拔掉，照 ① 到 ⑥ 接。", "1. Console off, USB out. Connect ① to ⑥."), 1), (("2. Uno 的 USB 直接插 Mac，等檢查通過。", "2. Uno USB straight into the Mac. Wait for the check."), 1), (("3. 開主機。1 秒內沒畫面就立刻關掉。", "3. Console on. No picture within 1 s: off at once."), 1), (("4. 結束時先關主機，再拔 USB。", "4. At the end: console off, then USB out."), 0)])

def sfc(s):
    R, G = "#d01818", "#14803c"; C = {1: R, 2: COL["Clock"], 3: COL["Latch"], 4: COL["Data"], 7: INK}
    s.head("超級任天堂（SFC）：同一塊麵包板，只換主機端", "Super Famicom (SNES): same breadboard, other console end", "還沒在真機試過。電阻、麵包板和 Uno 的線都不動，只把 6 條線改插到 7 針插座。", "Not tried on a real console yet. Resistors, breadboard and Uno stay as they are; only the six console wires move.")
    for i, (zh, en, mine) in enumerate((("1P 插座：接 4 條", "Port 1: four wires", {7: ("① GND", "i1"), 3: ("② Latch", "a1 → D2"), 2: ("③ Clock", "a7 → D3"), 4: ("⑤ Data", "a13 → D6")}), ("2P 插座：接 2 條", "Port 2: two wires", {2: ("④ Clock", "a25 → D8"), 4: ("⑥ Data", "a19 → D7")}))):
        a = 40 + i * 940; s.box(a, 150, 900, 440, "#fff", INK, 16, 4); s.t(a + 28, 200, s.T(zh, en), 32, b=1, on=1)
        s.add(f'<path d="M{a + 46} 230 H{a + 800} A70 70 0 0 1 {a + 800} 370 H{a + 46} Z" fill="#f1f1ee" stroke="{INK}" stroke-width="5"/><path d="M{a + 510} 236 V364" stroke="{INK}" stroke-width="5"/>')
        for n in range(1, 8):
            x = a + 110 + (n - 1) * 112 + (20 if n > 4 else 0); u = n in mine; s.add(f'<circle cx="{x}" cy="300" r="34" fill="{C[n] if u else "#fff"}" stroke="{C[n] if u or n == 1 else "#aaa"}" stroke-width="4"/>'); s.t(x, 311, n, 31, "#fff" if u else R if n == 1 else "#777", "middle", 1, on=1)
            if n == 1: s.t(x, 420, "+5V", 25, R, "middle", 1, on=1); s.t(x, 452, s.T("不接", "leave"), 25, R, "middle", 1, on=1)
            if u: s.path(f"M{x} 334 V408", C[n], 8); s.t(x, 446, mine[n][0], 25, C[n], "middle", 1, on=1); s.t(x, 482, mine[n][1], 21, INK, "middle", on=1)
        s.t(a + 28, 560, s.T("直角那端是 1 號，圓角那端是 7 號。左右以電表量到的為準。", "Pin 1: square end. Pin 7: round end. Confirm with the meter."), 24, MUTE, on=1)
    def card(x, w, c, h, rows, f="#fff"):
        s.box(x, 620, w, 430, f, c, 16, 4); s.t(x + 24, 668, s.T(*h), 29, c, b=1, on=1)
        for j, (q, b) in enumerate(rows): s.t(x + 24, 722 + j * 46, s.T(*q), 24, INK if b else MUTE, b=b, on=1)
    card(40, 590, INK, ("跟紅白機哪裡不同", "What differs from the Famicom"), [(("按鍵：12 個（多 A X L R）", "Buttons: 12 (A, X, L, R added)"), 1), (("每次讀取：16 下 Clock，不是 8 下", "Each reading: 16 clocks, not 8"), 1), (("韌體 pad.c 已支援，不用重燒", "pad.c already supports it: no reflash"), 1), (("清單檔要標 console: sfc", "The list must say console: sfc"), 0), (("原廠手把線色：白 +5V、黃 Clock、", "Usual pad cable: white +5V, yellow Clock,"), 0), (("橘 Latch、紅 Data、棕 GND", "orange Latch, red Data, brown GND"), 0), (("（副廠線色常不同，以電表為準）", "(copies differ: trust the meter)"), 0)])
    card(655, 590, G, ("接之前先量（DCV 20）", "Measure first (DCV 20)"), [(("1. 主機關著，套上兩條線再開機", "1. Console off, fit two jumpers, then on"), 0), (("2. 黑筆 7 號、紅筆 1 號", "2. Black on pin 7, red on pin 1"), 1), (("約 +5 V → 方向正確", "about +5 V → right way round"), 1), (("負的、0 或超過 5.3 → 關機，不要接", "minus, 0 or above 5.3 → off, do not wire"), 1), (("3. 黑筆改碰 AV 插頭的金屬外圈", "3. Move black to the AV plug's metal ring"), 1), (("還是約 +5 V → 7 號就是 GND", "still about +5 V → pin 7 is GND"), 1), (("兩個插座都要量一次。", "Do this at both ports."), 0)])
    card(1270, 610, R, ("不要做的事", "Do not"), [(("1 號 +5V 永遠不接 Uno", "Never connect pin 1 (+5V) to the Uno"), 1), (("5、6 號不用接", "Pins 5 and 6 stay empty"), 0), (("紅白機和超任不要同時接", "Never wire both consoles at once"), 1), (("通電時不要插拔線", "Do not move wires while powered"), 1), (("還沒實機驗證：先只接 ①②③④，", "Not proven yet: connect only ①②③④ first"), 1), (("check_wiring.py watch 看到 16 下再接 ⑤⑥", "⑤⑥ after check_wiring.py watch shows 16"), 1)], "#fdeeee")

KEYS = [("A", "A"), ("B", "B"), ("Select", "Select"), ("Start", "Start"), ("上", "Up"), ("下", "Down"), ("左", "Left"), ("右", "Right")]
def wave(s, x, y, h, c, ups, x1):                    # a square wave: starts high (or low), changes at each place
    up, d = ups[0], f"M{x} {y if ups[0] else y + h}"
    for u in ups[1:]: up = not up; d += f"H{u:g}V{y if up else y + h}"
    s.path(d + f"H{x1}", c, 7)
def signal(s):
    s.head("一次讀手把：主機怎麼知道你按了 Select", "One reading: how the console knows you hold Select", "主機每秒讀約 60 次，每次約 0.1 毫秒。高低代表電壓：高約 5 V，低約 0 V。", "About 60 readings a second, each about 0.1 ms. High is about 5 V, low about 0 V.")
    X, Q = 330, 182; r = [X + Q * (i + 1) for i in range(8)]; x1 = 1870
    for i, k in enumerate(KEYS):
        x = X + Q * i; hit = i == 2; s.box(x + 5, 168, Q - 10, 62, "#14803c" if hit else "#f3f3f3", "#14803c" if hit else LINE, 10, 3); s.t(x + Q / 2, 209, f"{i + 1} {s.T(*k)}", 30, "#fff" if hit else INK, "middle", 1, on=1)
        s.add(f'<path d="M{r[i]} 236 V800" stroke="{LINE}" stroke-width="2" stroke-dasharray="6 8"/>')
    for n, sub, y, c in (("Latch", ("主機 → 手把", "console → pad"), 290, COL["Latch"]), ("Clock", ("主機 → 手把", "console → pad"), 470, COL["Clock"]), ("Data", ("手把 → 主機", "pad → console"), 650, COL["Data"])): s.t(40, y + 40, n, 38, c, b=1); s.t(40, y + 76, s.T(*sub), 24, MUTE)
    wave(s, 220, 290, 90, COL["Latch"], [False, 256, 316], x1); wave(s, 220, 470, 90, COL["Clock"], [True] + [v for q in r for v in (q - 50, q)], x1); wave(s, 220, 650, 90, COL["Data"], [True, r[1], r[2]], x1)
    for i, q in enumerate(r): s.t(q - 62, 452, str(i + 1), 26, COL["Clock"], "end", 1); s.t(q - 25, 790, s.T("讀", "read"), 24, "#14803c" if i == 2 else MUTE, "middle", i == 2)
    for i, (c, a) in enumerate(((COL["Latch"], ("① Latch 變高再變低：「把現在的按鍵記下來。」這時 Data 先放好第 1 個鍵 A。", "① Latch goes high, then low: “remember the buttons now.” Data already shows button 1, A.")), (COL["Clock"], ("② 主機讀一下 Data，同時送一下 Clock。Clock 回到高的時候，手把換成下一個鍵。", "② The console reads Data and sends one Clock. When Clock goes high again, the pad moves on to the next button.")), (COL["Data"], ("③ Data 低＝有按，高＝沒按。讀到第 3 個是低，所以主機知道是 Select。", "③ Data low means pressed, high means not. The third reading is low, so it is Select.")))): s.add(f'<rect x="60" y="{836 + i * 72}" width="12" height="46" rx="5" fill="{c}"/>'); s.t(92, 870 + i * 72, s.T(*a), 31, on=1)

def shift(s):
    s.head("為什麼選單按錯鍵：少算了第一下 Clock", "Why the menu got the wrong button: the first Clock was missed", "例子：電腦送 B。線都接對了，錯在 Uno 的韌體。", "Example: the computer sends B. The wires were right; the fault was in the Uno's firmware.")
    X, Q = 330, 182; G, D = "#14803c", "#d01818"
    for y, h, c, seq, hit, out in ((170, ("正常", "Right"), G, range(8), 1, ("主機認成 B", "the console sees B")), (560, ("少算第一下", "First one missed"), D, [0, 0, 1, 2, 3, 4, 5, 6], 2, ("主機認成 Select，所以選單換頁", "the console sees Select, so the menu turns the page"))):
        s.box(40, y, 1840, 350, "#fff", c, 18, 4); s.t(70, y + 52, s.T(*h), 36, c, b=1, on=1); s.t(1850, y + 52, s.T(*out), 32, c, "end", 1, on=1)
        for z, n in ((118, ("第幾下 Clock", "Clock number")), (190, ("Uno 放在線上的鍵", "Button on the wire")), (286, ("主機以為是", "Console takes it as"))): s.t(70, y + z + 10, s.T(*n), 25, MUTE, on=1)
        for i in range(8):
            x = X + Q * i; on = i == hit; miss = c == D and i == 0; s.t(x + Q / 2, y + 128, str(i + 1) + (s.T("（漏掉）", " (missed)") if miss else ""), 28, D if miss else INK, "middle", 1, on=1)
            for yy, k, f in ((156, KEYS[seq[i]], c if on else "#f3f3f3"), (252, KEYS[i], c if on else "#fff")): s.box(x + 6, y + yy, Q - 12, 60, f, c if on else LINE, 10, 3); s.t(x + Q / 2, y + yy + 41, s.T(*k), 30, "#fff" if on else INK, "middle", 1, on=1)
    s.t(60, 966, s.T("主機送出 Latch 後約 5 微秒就來第一下 Clock。舊韌體到約 7 微秒才清掉「有 Clock」的記號，把剛到的第一下也清掉了。", "The first Clock comes about 5 µs after Latch. The old firmware cleared its “Clock seen” mark at about 7 µs and wiped it out."), 29)
    s.t(60, 1014, s.T("所以 A 送了兩次，後面每個鍵都晚一格：B 變 Select，Select 變 Start。修法：一收到 Latch 就先清記號。", "So A was sent twice and every button came one place late: B became Select, Select became Start. Now the mark is cleared at once."), 29)

def loop(s):
    s.head("按一個鍵，多久會在電腦上看到？約 0.33 秒", "From a key press to the picture on the computer: about 0.33 s", "一格＝1/60 秒＝16.7 毫秒。「實測」是在這套設備量到的，「推算」是由主機的規律算出來的。", "One frame is 1/60 s = 16.7 ms. “Measured” is from this set-up; “worked out” follows from how the console runs.")
    B, O, G, R, P_ = "#145cd6", "#c85a00", "#14803c", "#d01818", "#6a4ce2"; M, C = ("實測", "measured"), ("推算", "worked out")
    def node(x, y, w, h, c, a, b): s.box(x, y, w, h, "#fff", c, 18, 5); s.t(x + w / 2, y + h / 2 - 2, s.T(*a), 36, c, "middle", 1, on=1); s.t(x + w / 2, y + h / 2 + 36, s.T(*b), 24, MUTE, "middle", on=1)
    def lab(x, y, c, a, ms, kind, anc="middle"): s.t(x, y, s.T(*a), 26, INK, anc); s.t(x, y + 42, s.T(*ms) if isinstance(ms, tuple) else ms, 34, c, anc, 1); s.t(x, y + 74, s.T(*kind), 23, MUTE, anc)
    node(60, 200, 330, 150, B, ("電腦", "Computer"), ("鍵盤或按鍵清單", "keyboard or button list")); node(780, 200, 330, 150, O, ("Uno", "Uno"), ("代替手把", "in place of the pad")); node(1530, 200, 330, 150, G, ("主機", "Console"), ("每格讀一次手把", "reads once a frame"))
    node(1530, 560, 330, 150, G, ("遊戲畫面", "Picture"), ("下一格才看得到", "shows in the next frame")); node(60, 560, 330, 150, B, ("電腦畫面", "On the computer"), ("擷取卡送回來", "from the capture card"))
    s.arrow(400, 770, 275, B); s.arrow(1120, 1520, 275, O); s.path("M1695 360 V530", G); s.add(f'<path d="M1695 552 l-15 -26 h30 z" fill="{G}"/>'); s.arrow(1520, 400, 635, R)
    lab(585, 306, B, ("① USB 送一包", "① one packet by USB"), ("4–11 毫秒", "4–11 ms"), ("實測，含回覆", "measured, with the reply")); lab(1320, 306, O, ("② 等主機來讀", "② wait to be read"), ("0–17 毫秒", "0–17 ms"), ("推算，平均 8", "worked out, 8 on average")); lab(1665, 420, G, ("③ 遊戲算完，畫下一格", "③ the game draws it"), ("約 17 毫秒", "about 17 ms"), C, "end"); lab(960, 672, R, ("④ 訊號轉換＋擷取卡＋USB", "④ converter, capture card, USB"), ("約 300 毫秒", "about 300 ms"), M)
    X, T = 60, 1800 / 340; x = X; y = 850; s.t(X, y - 22, s.T("照比例畫（平均）", "To scale, on average"), 27, b=1)
    for v, c, n in ((7, B, "①"), (8, O, "②"), (17, G, "③"), (300, R, "④")): s.add(f'<rect x="{x:g}" y="{y}" width="{v * T - 3:g}" height="60" rx="5" fill="{c}"/>'); s.t(x + v * T / 2, y + 41, n + (s.T(" 約 300 毫秒", " about 300 ms") if v == 300 else ""), 28, "#fff", "middle", 1, on=1); x += v * T
    s.t(60, 966, s.T("九成的時間花在 ④。看接在主機上的電視，就沒有這一段，①–③ 合計約 0.03 秒。", "Nine tenths of it is ④. A television wired to the console skips that part: ① to ③ take about 0.03 s."), 29); s.t(60, 1014, s.T("照清單播放不用看畫面，所以這個延遲不影響速通。④ 裡各部分各占多少，還沒分開量。", "A button list needs no picture, so the delay does not matter for speedruns. The parts of ④ were not measured separately."), 29)

def gear(s):
    s.head("整組怎麼接：影像、控制、供電", "The whole set-up: picture, control, power", "藍色＝影像，橘色＝按鍵，紅色＝電源。", "Blue: picture. Orange: buttons. Red: power.")
    B, O, G, R = "#145cd6", "#c85a00", "#14803c", "#d01818"
    def node(x, y, w, h, c, a, b, f="#fff"): s.box(x, y, w, h, f, c, 18, 5); s.t(x + w / 2, y + h / 2 - 4, s.T(*a), 31, c, "middle", 1, on=1); s.t(x + w / 2, y + h / 2 + 34, s.T(*b), 23, MUTE, "middle", on=1)
    def lab(x, y, t, c): s.t(x, y, s.T(*t), 24, c, "middle", 1)
    def down(x, y1, y2, c): k = 1 if y2 > y1 else -1; s.path(f"M{x} {y1} V{y2 - 18 * k}", c, 8); s.add(f'<path d="M{x} {y2} l-15 {-26 * k} h30 z" fill="{c}" stroke="#fff" stroke-width="2"/>')
    tip = lambda x, y, c: s.add(f'<path d="M{x} {y} l-26 -15 v30 z" fill="{c}" stroke="#fff" stroke-width="2"/>')
    node(60, 230, 330, 160, G, ("小天才 IQ-2000", "IQ-2000 console"), ("主機和卡帶", "with the cartridge")); node(540, 230, 300, 160, B, ("AV 轉 HDMI", "AV to HDMI"), ("要接 USB 供電", "needs USB power")); node(990, 230, 300, 160, B, ("HDMI 一分二", "HDMI splitter"), ("1 進 2 出，要供電", "1 in, 2 out, needs power")); node(1560, 170, 300, 130, B, ("電視", "Television"), ("玩的時候看這台", "watch this to play")); node(1560, 360, 300, 130, B, ("擷取卡", "Capture card"), ("1080p 60，Type-C", "1080p 60, Type-C"))
    s.arrow(400, 532, 310, B); lab(466, 290, ("AV 線", "AV"), B); s.arrow(850, 982, 310, B); lab(916, 290, ("HDMI", "HDMI"), B); s.path("M1300 290 H1400 V235 H1534", B); tip(1552, 235, B); s.path("M1300 330 H1400 V425 H1534", B); tip(1552, 425, B); lab(1476, 215, ("HDMI", "HDMI"), B); lab(1476, 465, ("HDMI", "HDMI"), B)
    node(1560, 690, 300, 160, INK, ("電腦", "Computer"), ("看畫面、送按鍵", "picture in, buttons out")); down(1710, 500, 682, B); s.t(1690, 600, s.T("USB Type-C", "USB Type-C"), 24, B, "end", 1)
    node(990, 690, 300, 160, O, ("Arduino Uno R3", "Arduino Uno R3"), ("代替手把", "in place of the pad")); node(540, 690, 300, 160, O, ("麵包板", "Breadboard"), ("1 kΩ ×5、10 kΩ ×1", "1 kΩ ×5, 10 kΩ ×1")); s.arrow(1550, 1300, 770, O); lab(1425, 750, ("USB，也供電", "USB, power too"), O); s.arrow(980, 850, 770, O); lab(915, 750, ("杜邦線", "jumpers"), O); s.path("M530 770 H290 V416", O); s.add(f'<path d="M290 398 l-15 26 h30 z" fill="{O}" stroke="#fff" stroke-width="2"/>'); s.t(310, 590, s.T("杜邦線，6 條", "6 jumper wires"), 24, O, "start", 1); s.t(310, 622, s.T("插進 1P、2P 手把孔", "into ports 1 and 2"), 23, MUTE)
    node(60, 870, 330, 140, R, ("9 V 變壓器", "9 V adapter"), ("內負外正", "centre negative")); down(150, 862, 398, R)
    s.t(540, 936, s.T("9 V 變壓器只給主機。不要插 Uno 的 DC 孔：Uno 要的是內正外負，剛好相反。", "The 9 V adapter is for the console only. Never plug it into the Uno: the Uno wants centre positive."), 28, R, b=1); s.t(540, 984, s.T("訊號不分給電視也能用：AV 轉 HDMI 直接接擷取卡，就不用一分二。", "No television? Then the converter goes straight to the capture card, without the splitter."), 26, MUTE)

def main():
    os.makedirs(OUT, exist_ok=True); os.makedirs(f"{HERE}/svg", exist_ok=True); jobs = []; tmp = tempfile.mkdtemp()
    want = [a for a in sys.argv[1:] if a[0] != "-"]
    for l in ("zh", "en"):
        for n, f, k in [(f.__name__, f, {}) for f in (uno, port, ports, breadboard, voltage, measure, meter, four, six, check, sfc, signal, shift, loop, gear, shield, plug)] + [(f"breadboard_step{i}", breadboard, {"upto": i, "step": True}) for i in range(7)]:
            if want and n not in want: continue
            for clear in (False, True):
                s = Pic(l, clear); f(s, **k); name = f"{n}_{l}" + "_clear" * clear
                if not clear and not k: open(f"{HERE}/svg/{name}.svg", "w").write(s.svg())
                open(f"{tmp}/{name}.html", "w").write(f'<!doctype html><meta charset="utf-8"><style>body{{margin:0}}svg{{display:block;width:{W}px;height:{H}px}}</style>{s.svg()}'); jobs.append(name)
    if "--svg" in sys.argv: return
    chrome = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
    def shot(n):
        try: subprocess.run([chrome, "--headless=new", "--disable-gpu", f"--user-data-dir={tmp}/u_{n}", "--no-first-run", "--hide-scrollbars", "--default-background-color=00000000", "--force-device-scale-factor=2", f"--window-size={W},{H}", f"--screenshot={OUT}/{n}.png", f"file://{tmp}/{n}.html"], capture_output=True, timeout=40)
        except subprocess.TimeoutExpired: pass                      # Chrome sometimes stays open after writing the picture
        return n if not os.path.exists(f"{OUT}/{n}.png") else None
    with ThreadPoolExecutor(4) as e: bad = [x for x in e.map(shot, jobs) if x]
    print(f"{len(jobs) - len(bad)} PNG in {os.path.normpath(OUT)}", *(["missing:"] + bad if bad else []))
if __name__ == "__main__": main()
