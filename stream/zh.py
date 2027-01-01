"""zh.py : Chinese characters from the cartridge's own background tiles. The console cannot get new tiles (they are in the cartridge), so every 8x8 piece of a character takes the tile that looks most like it.
Four colour sets, one for each 16x16 area, decide which of a tile's three colours are seen; so one tile can show up to seven shapes."""
import os, numpy as np
from PIL import Image, ImageDraw, ImageFont
FONT = ["/System/Library/Fonts/STHeiti Medium.ttc", "/System/Library/Fonts/Hiragino Sans GB.ttc"]
SETS = [(1, 1, 1), (1, 0, 0), (0, 1, 0), (0, 0, 1)]
def shapes(rom):
    d = open(rom, "rb").read(); p = 16 + d[4] * 16384 + (512 if d[6] & 4 else 0); c = np.frombuffer(d[p + 4096:p + 8192], np.uint8).reshape(256, 2, 8); b = np.unpackbits(c, axis=2).reshape(256, 2, 8, 8); v = b[:, 0] + 2 * b[:, 1]
    return np.array([np.isin(v, [i + 1 for i in range(3) if s[i]]) for s in SETS]).astype(np.float32)            # set, tile, 8, 8
def soft(x):                                            # a little blur: a near miss by one dot counts less than a hole
    for a in (-1, -2): y = np.pad(x, [(0, 0)] * (x.ndim - 2) + [(1, 1)] * 2, mode="edge"); x = y[..., 1:-1, 1:-1] * .5 + (np.roll(y, 1, a) + np.roll(y, -1, a))[..., 1:-1, 1:-1] * .25
    return x
def draw(ch, n, font=None):                             # one character, n tiles wide, as 0/1 dots
    f = ImageFont.truetype(font or next(p for p in FONT if os.path.exists(p)), n * 8); im = Image.new("L", (n * 8, n * 8)); D = ImageDraw.Draw(im); x0, y0, x1, y1 = D.textbbox((0, 0), ch, font=f); D.text(((n * 8 - x1 - x0) / 2, (n * 8 - y1 - y0) / 2), ch, 255, font=f); return (np.asarray(im) > 110).astype(np.float32)
def fit(dots, S):                                       # dots: (8 rows, 8 columns) -> tiles, colour set of each 2x2 tiles
    R, C = dots.shape[0] // 8, dots.shape[1] // 8; G = dots.reshape(R, 8, C, 8).swapaxes(1, 2); A = soft(G)[:, :, None, None]; B = soft(S)[None, None]; e = ((A - B) ** 2).sum((-1, -2)) + .35 * ((G[:, :, None, None] - S[None, None]) ** 2).sum((-1, -2))      # R, C, set, tile
    t = e.argmin(3); m = e.min(3); P = np.zeros((R // 2, C // 2), int); T = np.zeros((R, C), int)
    for r in range(R // 2):
        for c in range(C // 2): k = m[2 * r:2 * r + 2, 2 * c:2 * c + 2].sum((0, 1)).argmin(); P[r, c] = k; T[2 * r:2 * r + 2, 2 * c:2 * c + 2] = t[2 * r:2 * r + 2, 2 * c:2 * c + 2, k]
    return T, P
def show(T, P, S): return np.block([[S[P[r // 2, c // 2], T[r, c]] for c in range(T.shape[1])] for r in range(T.shape[0])])
if __name__ == "__main__":                              # zh.py ROM OUT.png : wanted | made, 4, 6 and 8 tiles wide
    import sys; S = shapes(sys.argv[1]); W = Image.new("L", (1560, 472), 90); y = 8
    for n in (4, 6, 8):
        d = np.hstack([draw(c, n) for c in "馬力歐你好今天下"[:32 // n]]); T, P = fit(d, S)
        for x, v in ((8, d), (786, show(T, P, S))): W.paste(Image.fromarray((v * 255).astype(np.uint8)).resize((d.shape[1] * 3, n * 24), 0), (x, y))
        y += n * 24 + 12
    W.save(sys.argv[2])
