"""text.py ROM OUT.pk [TEXT...] : text typed on the computer, as packets for the streaming program. Without TEXT the text comes from standard input (for the clipboard: pbpaste | python text.py ...). One TEXT or one empty line = a new page.
Plain letters take one tile each (28 in a line, 8 lines). A page with other characters is drawn big, 8x8 tiles each (4 in a line, 2 lines), from tiles that look most like them (zh.py). Mario jumps at every key."""
import json, sys, os, textwrap; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import zh
from vivaldi import T, SP
SKY = 0x0F; W = 0x30; BG = [SKY, W, W, W, SKY, W, SKY, SKY, SKY, SKY, W, SKY, SKY, SKY, SKY, W]; OK = set("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789 -.!"); CODE = {" ": 0x24, "-": 0x28, ".": 0xAF, "!": 0x2B}
KEY, PAUSE = 5, 110                                     # pictures between two keys at least, and after a page
class Screen:                                           # what stands in the picture memory, so that only changes are sent
    def __init__(s): s.m = {a + t: 0x24 for t in (0x2000, 0x2400) for a in range(0x3C0)}; s.m.update({t + a: -1 for t in (0x23C0, 0x27C0) for a in range(64)})
    def put(s, new):                                    # {address: tile} -> jobs of five tiles side by side
        J = []; todo = sorted(a for a, v in new.items() if s.m[a] != v)
        while todo:
            a = todo[0]; end = (a | 31) if a % 0x400 < 0x3C0 else (a | 63); a = min(a, end - 4); t = [new.get(a + k, s.m[a + k]) for k in range(5)]; t = [0 if v < 0 else v for v in t]
            for k in range(5): s.m[a + k] = t[k]
            J.append((a, t)); todo = [x for x in todo if x > a + 4]
        return J
def cells(t, r, c, tiles): return {t + (r + y) * 32 + c + x: int(v) for y, l in enumerate(tiles) for x, v in enumerate(l)}
def colours(scr, t, r, c, P):                           # colour sets of 2x2-tile areas from row r, column c
    n = {}
    for y, l in enumerate(P):
        for x, v in enumerate(l): R, C = r // 2 + y, c // 2 + x; a = t + 0x3C0 + R // 2 * 8 + C // 2; sh = (R % 2 * 2 + C % 2) * 2; n[a] = n.get(a, max(0, scr.m[a])) & ~(3 << sh) | int(v) << sh
    return n
def make(rom, pages):
    S = zh.shapes(rom); scr = Screen(); out = []; hop = [99]; page = [0]; lag = []; marks = []
    def send(job=None):
        h = hop[0]; hop[0] += 1; up = round(18 * max(0, 1 - ((h - 7) / 7) ** 2)) if h < 14 else 0; fl = 0x80 | (4 if up else 0) << 1 | page[0]; a, t = job or (0, [0] * 5); out.append(bytes([fl, 192 - up, 0, a >> 8, a & 255, *t]))
    for t in (0x2000, 0x2400):
        for j in scr.put({t + 0x3C0 + k: 0 for k in range(64)}) + scr.put({t + r * 32 + c: 0xB4 + (c & 1) + 2 * (r & 1) for r in (28, 29) for c in range(32)}): send(j)
        for j in scr.put(colours(scr, t, 28, 0, [[3] * 16])): send(j)
    for j in scr.put(cells(0x2000, 2, 3, [T("TYPED ON A COMPUTER")])) + scr.put(cells(0x2000, 3, 3, [T("DRAWN")])) + scr.put(cells(0x2000, 3, 11, [T("*")])) + scr.put(cells(0x2000, 3, 13, [T("BY MARIO")])): send(j)
    for a, t in [(0x3F10 + k, SP[k:k + 5]) for k in (0, 5, 10)] + [(0x3F1B, SP[11:16]), (0x3F01, BG[1:6]), (0x3F06, BG[6:11]), (0x3F0B, BG[11:16]), (0x3F00, BG[:5])]: send((a, t))
    setup = len(out)
    for n, text in enumerate(pages):
        page[0] = n & 1; t = 0x2000 + 0x400 * page[0]; other = 0x2400 - 0x400 * page[0]; clean = []
        if n: clean = scr.put({other + r * 32 + c: 0x24 for r in range(4, 28) for c in range(32)}) + scr.put({other + 0x3C0 + k: 0 for k in range(8, 56)})
        big = not set(text.upper()) <= OK | {"\n"}; r = c = 0; w = 0
        if not big: text = "\n".join(x for l in text.upper().split("\n") for x in textwrap.wrap(l, 28) or [""])
        for ch in text:
            if ch == "\n": marks.append((len(out), n, ch)); r, c = r + 1, 0; continue
            n_ = (8 if ord(ch) > 127 else 6 if ch in "MWmw@%" else 4) if big else 1
            if c + n_ > (32 if big else 28): r, c = r + 1, 0
            if r >= (2 if big else 8): break
            if big: d = zh.draw(ch, 8); d = d[:, 32 - 4 * n_:32 + 4 * n_]; G, P = zh.fit(d, S); y, x = 6 + 8 * r, c; J = scr.put(colours(scr, t, y, x, P)) + scr.put(cells(t, y, x, G))
            else: J = scr.put(cells(t, 6 + 2 * r, 2 + c, [[CODE.get(ch, T(ch)[0])]]))
            marks.append((len(out), n, ch)); c += n_; hop[0] = 0 if hop[0] > 13 else hop[0]; lag.append(len(J))
            for j in J: send(j)
            for _ in range(KEY - len(J)): send(clean.pop(0) if clean else None)
        for _ in range(max(PAUSE, len(clean))): send(clean.pop(0) if clean else None)
    print(f"{len(out)} packets ({len(out) / 60.0988:.1f} s), {setup} before the picture; {len(lag)} characters, packets for one: {min(lag)}-{max(lag)}"); return b"".join(out), dict(setup=setup, lag=lag, marks=marks)
if __name__ == "__main__":
    pages = sys.argv[3:] or [p for p in sys.stdin.read().split("\n\n") if p.strip()]; b, info = make(sys.argv[1], [p.strip("\n") for p in pages]); open(sys.argv[2], "wb").write(b); json.dump(info, open(sys.argv[2] + ".json", "w"))
