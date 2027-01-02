"""read_scan.py FILM.mov OUT.pickle ROM.nes START SECONDS : reads the screens of scan.py from a recording. ROM.nes: Super Mario Bros., for the shape of the digits.  FILM may be "-": 240x256 colour numbers from an emulator on standard input.
OUT.pickle: {(tag, setting, address): Counter of the 416 bytes}, only screens whose sums are all right. Long films are read in parts side by side."""
import os, pickle, subprocess, sys, numpy as np; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")); from collections import Counter
from concurrent.futures import ProcessPoolExecutor
W, H = 512, 480; iy, ix = np.mgrid[:16, :16]; z = lambda a: (a - a.mean(-1, keepdims=True)) / (a.std(-1, keepdims=True) + 1e-3)
CELL = np.array([(1, c) for c in range(20)] + [(2 + r, c) for r in range(26) for c in range(32)]); Y = CELL[:, 0, None, None] * 16 + iy; X = CELL[:, 1, None, None] * 16 + ix
def shapes(rom):
    C = open(rom, "rb").read()[16 + 0x8000:][:0x2000]; g = [np.array([[(C[0x1000 + t * 16 + y] | C[0x1008 + t * 16 + y]) >> (7 - x) & 1 for x in range(8)] for y in range(8)], float) for t in range(16)]
    return z(np.array([np.repeat(np.repeat(a, 2, 0), 2, 1) for a in g]).reshape(16, -1)).astype(np.float32).T
def screen(p, G):
    """(tag, setting, address, bytes) or None"""
    c = z(p[Y, X].reshape(len(CELL), -1)) @ G; d = c.argmax(1); v = (d[::2] * 16 + d[1::2]).astype(int); h, b = v[:10], v[10:]
    if h[:9].sum() & 255 != h[9] or not v.any(): return None
    a = np.cumsum(b) & 255
    if a[-1] != h[7] or a.sum() & 255 != h[8]: return None
    return (int(h[0]), int(h[2] * 256 + h[1]), int(h[4] * 256 + h[3])), b.astype(np.uint8).tobytes()
def pictures(film, a, n):
    if film == "-":
        import common; L = (common.PAL @ [.3, .59, .11]).astype(np.float32)
        while len(b := sys.stdin.buffer.read(61440)) == 61440: yield np.repeat(np.repeat(L[np.frombuffer(b, np.uint8).reshape(240, 256) & 63], 2, 0), 2, 1)
        return
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-threads", "2", "-ss", str(a), "-t", str(n), "-i", film, "-vf", f"crop=1280:1200:0:88,scale={W}:{H}:flags=area,format=gray", "-fps_mode", "passthrough", "-f", "rawvideo", "-"], stdout=subprocess.PIPE)
    while len(b := p.stdout.read(W * H)) == W * H: yield np.frombuffer(b, np.uint8).reshape(H, W).astype(np.float32)
def part(film, rom, a, n):
    G = shapes(rom); R = {}; good = bad = 0
    for p in pictures(film, a, n):
        if p.std() < 8: continue
        s = screen(p, G)
        if s: good += 1; R.setdefault(s[0], Counter())[s[1]] += 1
        else: bad += 1
    return R, good, bad
def read(film, rom, a=0, n=0, workers=6):
    if film == "-": J = [part(film, rom, a, n)]
    else:
        k = max(1, min(workers, int(n // 10))); q = n / k
        with ProcessPoolExecutor(k) as e: J = list(e.map(part, [film] * k, [rom] * k, [a + i * q for i in range(k)], [q + .2] * k))
    R = {}
    for r, _, _ in J:
        for k, v in r.items(): R.setdefault(k, Counter()).update(v)
    return R, sum(j[1] for j in J), sum(j[2] for j in J)
if __name__ == "__main__":
    f, o, rom = sys.argv[1:4]; R, g, b = read(f, rom, *map(float, sys.argv[4:6])); pickle.dump(R, open(o, "wb"))
    print(f"{g} good pictures, {b} bad; {len(R)} different screens, {sum(len(v) > 1 for v in R.values())} read in two ways; tags {dict(Counter(k[0] for k in R))}")
