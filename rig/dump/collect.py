#!/usr/bin/env python3
"""collect.py OUT.nes PICKLE... : puts the screens that read_scan.py found together to one file of the whole multicart (iNES mapper 225, 2 MB program + 1 MB pictures).
Tags: 0x10-0x3f are screens of bytes, 0x40-0x43 are sums that the console itself has made of every bank (scan.sign). It prints what is missing, as orders for run.py, and compares the sums.
  orders for everything:  for h in (0x8000, 0xC000): show(0x10, h, 0x80, 32, 0x8000, 79) and show(0x12, h, 1, 64, 0, 20, 1);  sums: sign(0x40, 0x9000, 0x40, 1), sign(0x41, 0xD000, 0x40, 1), sign(0x42, 0x8000, 1, 1, 1), sign(0x43, 0xC000, 1, 1, 1)"""
import os, pickle, sys, numpy as np; from collections import Counter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import scan
PICTURES = (0x12, 0x13, 0x31)                                              # tags of picture memory; the other ones are program
def sums(x):                                                              # the same as `half` in scan.py: 4 bytes of every 256
    v = np.cumsum(np.frombuffer(bytes(x[k + o] for k in range(0, len(x), 256) for o in (0xf0, 0xa3, 0x5b, 7)), np.uint8).astype(int)) & 255; return bytes([int(v[-1]), int(v.sum() & 255)])
def main():
    V = {}
    for f in sys.argv[2:]:
        for k, v in pickle.load(open(f, "rb")).items(): V.setdefault(k, Counter()).update(v)
    P, C = np.zeros(2 << 20, np.uint8), np.zeros(1 << 20, np.uint8); hp, hc = np.zeros(2 << 20, bool), np.zeros(1 << 20, bool); two = wrong = seen = 0
    for (t, s, a), v in V.items():
        if not 0x10 <= t < 0x40: continue
        b = np.frombuffer(v.most_common(1)[0][0], np.uint8); two += len(v) > 1; seen += sum(v.values()); h = s >> 14 & 1
        if t in PICTURES: o, n, X, H = (s & 63 | h << 6) * 0x2000 + a, min(416, 0x2000 - a), C, hc
        else: assert not s >> 12 & 1; o, n, X, H = (s >> 7 & 31 | h << 5) * 0x8000 + a - 0x8000, min(416, 0x10000 - a), P, hp
        wrong += bool((X[o:o + n][H[o:o + n]] != b[:n][H[o:o + n]]).any()); X[o:o + n] = b[:n]; H[o:o + n] = True
    print(f"program {hp.mean():.2%}, pictures {hc.mean():.2%}; {seen} good pictures of the film; {two} screens read in two ways, {wrong} places where two screens do not agree")
    for H, kind, size in ((hp, 0, 0x8000), (hc, 1, 0x2000)):
        i = np.flatnonzero(~H)
        for r in np.split(i, np.flatnonzero((np.diff(i) > 1) | (i[1:] // size != i[:-1] // size)) + 1) if len(i) else []:
            b, a = divmod(int(r[0]), size); s = 0x8000 | ((b >> 5) << 14 | (b & 31) << 7 if not kind else (b >> 6) << 14 | b & 63); print("missing: send 0000" + scan.show(0x31 if kind else 0x30, s, 1, 1, a + (0 if kind else 0x8000), -(-len(r) // 416), kind, 12) + "0000")
    P, C = P.tobytes(), C.tobytes(); ok = Counter()
    for (t, s, a), v in V.items():
        if not 0x40 <= t < 0x44: continue
        b = v.most_common(1)[0][0]
        for i in range(104):
            q = (s + i * (0x40 if t < 0x42 else 1)) & 0xffff | 0x8000; h = q >> 14 & 1
            if t < 0x42:
                if not q >> 12 & 1: continue
                k = "program", q >> 6 & 63 | h << 6; w = sums(P[k[1] * 0x4000:][:0x4000]) * 2
            else: k = "pictures", q & 63 | h << 6; w = sums(C[k[1] * 0x2000:][:0x1000]) + sums(C[k[1] * 0x2000 + 0x1000:][:0x1000])
            ok[k] += w == b[4 * i:4 * i + 4]
    for z in ("program", "pictures"): print(f"banks of the {z} whose sums, made by the console, agree: {sum(v > 0 for (a, _), v in ok.items() if a == z)} of {sum(a == z for a, _ in ok)}")
    open(sys.argv[1], "wb").write(b"NES\x1a" + bytes([128, 128, 0x10, 0xe0]) + bytes(8) + P + C)
if __name__ == "__main__": main()
