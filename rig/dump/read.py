"""read.py FILM.mov|PICTURES.bin ROM.nes [START SECONDS] : reads the hex digits from the screen and compares all 32 KB with ROM. Every screen's sum must be right; each byte is read many times.
PICTURES.bin: 240x256 colour numbers from the emulator."""
import os, subprocess, sys, numpy as np; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")); import common
from collections import Counter
rom = open(sys.argv[2], "rb").read(); PRG = rom[16:16 + 0x8000]; CHR = rom[16 + 0x8000:][:0x2000]; W, H = 512, 480
def glyph(t): b = CHR[0x1000 + t * 16:][:16]; g = np.array([[(b[y] | b[y + 8]) >> (7 - x) & 1 for x in range(8)] for y in range(8)], float); return np.repeat(np.repeat(g, 2, 0), 2, 1)
z = lambda a: (a - a.mean(-1, keepdims=True)) / (a.std(-1, keepdims=True) + 1e-3)
G = z(np.array([glyph(i) for i in range(16)]).reshape(16, -1)); BY = np.array([(4 + r, 4 + 2 * c + k) for r in range(24) for c in range(12) for k in (0, 1)]); HD = np.array([(3, 4 + k) for k in range(4)] + [(28, 4 + k) for k in range(4)]); ALL = np.concatenate([HD, BY])
iy, ix = np.mgrid[:16, :16]
def digits(p, dy, dx, cells): Y = cells[:, 0, None, None] * 16 + iy + dy; X = cells[:, 1, None, None] * 16 + ix + dx; c = z(p[Y.clip(0, H - 1), X.clip(0, W - 1)].reshape(len(cells), -1)) @ G.T / 256; return c.argmax(1), c.max(1)
def pictures():
    if sys.argv[1].endswith(".bin"):
        for e in np.fromfile(sys.argv[1], np.uint8).reshape(-1, 240, 256) & 63: yield np.repeat(np.repeat(common.PAL[e] @ [.3, .59, .11], 2, 0), 2, 1)
    else:
        p = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", sys.argv[3], "-t", sys.argv[4], "-i", sys.argv[1], "-vf", f"crop=1280:1200:0:88,fps=30,scale={W}:{H}:flags=area,format=gray", "-f", "rawvideo", "-"], stdout=subprocess.PIPE)
        while len(b := p.stdout.read(W * H)) == W * H: yield np.frombuffer(b, np.uint8).reshape(H, W).astype(float)
tries = 0
votes = [Counter() for _ in PRG]; good = bad = 0; off = None; weak = 1; pages = Counter()
for p in pictures():
    if p.std() < 10: continue
    if off is None:
        tries += 1
        if tries > 40: sys.exit('no screen of digits found')
        q = max((digits(p, a, b, ALL)[1].mean(), a, b) for a in range(-12, 13) for b in range(-12, 13)); off = q[1:] if q[0] > .8 else None
    if off is None: continue
    d, s = digits(p, *off, ALL); v = d[::2] * 16 + d[1::2]; at = v[0] * 256 + v[1]; su = v[2] * 256 + v[3]; b = v[4:]
    if b.sum() & 0xffff != su or (at - 0x8000) % 288 or at < 0x8000: bad += 1; continue
    good += 1; pages[at] += 1; weak = min(weak, s.min())
    for i, x in enumerate(b):
        if at - 0x8000 + i < 0x8000: votes[at - 0x8000 + i][int(x)] += 1
miss = sum(not v for v in votes); print(f"{good} pictures with the right sum, {bad} without; {len(pages)} of 114 screens; bytes not read: {miss}; disagreeing bytes: {sum(len(v) > 1 for v in votes)}; place {off}; weakest match {weak:.2f}")
diff = [(i + 0x8000, PRG[i], v.most_common(1)[0][0], sum(v.values())) for i, v in enumerate(votes) if v and v.most_common(1)[0][0] != PRG[i]]; print(len(diff), "bytes differ"); [print(f"${a:04X}: {o:02x} -> {n:02x}  ({k} readings)") for a, o, n, k in diff[:200]]
if not miss: open(os.path.join(os.path.dirname(sys.argv[1]), "prg_read.bin"), "wb").write(bytes(v.most_common(1)[0][0] for v in votes))
