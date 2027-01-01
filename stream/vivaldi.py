"""vivaldi.py SCORE_DIR OUT.pk : "Summer", third movement, as packets for the streaming program: music and picture, one packet for every frame.
One sixteenth lasts 6 frames (150 beats a minute). Pulse 1 = the solo violin. Pulse 2 = the next violin that plays something else. Triangle = cello. Noise = thunder on the beats of the full orchestra.
Each sixteenth is one column: its block stands as high as the solo note, and the ground follows the cello. Mario runs on the melody."""
import json, sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import program as P, score
Q = 6; N = 130 * 12; LEAD = 16; MCOL = 13; TAIL = 40
def grid(v):                                             # for each sixteenth: (pitch or None, does it start here, length)
    g = [(None, False, 0)] * N
    for a, l, p in v:
        for i in range(a, a + l): g[i] = (p[-1], i == a, l)
    return g
STEPS = {0: 3, 1: 3, 2: 4, 3: 5, 4: 5, 5: 6, 6: 6, 7: 0, 8: 0, 9: 1, 10: 2, 11: 2}     # G minor: G A Bb C D Eb F
def step(n): o = (n - 7) // 12; return o * 7 + STEPS[n % 12]
S0 = step(55)
def row(n): return 23 - round((step(n) - S0) * 15 / (step(93) - S0))
class Show:
    def __init__(s, d):
        p = score.parts(d); s.solo = [grid(v) for v in p["solo"] if v]; s.o = {k: grid(p[k][0]) for k in ("vn1", "vn2", "va", "vc")}; s.solo += [[(None, False, 0)] * N]
        s.p1 = [a if a[0] else b for a, b in zip(s.solo[0], s.solo[1])]; s.p1 = [x if x[0] else (None, False, 0) for x in s.p1]
        for i in range(74 * 12 - 12, 78 * 12): pass
        s.p2 = []; s.tri = []; s.full = []
        for b in range(130):
            r = range(b * 12, b * 12 + 12); me = [s.p1[i][0] for i in r]; c = [s.solo[1], s.o["vn1"], s.o["vn2"], s.o["va"]]
            good = [g for g in c if any(g[i][0] and g[i][0] != m for i, m in zip(r, me))]; same = [g for g in c if any(g[i][0] for i in r)]
            g = good[0] if good else same[0] if same else None
            for i in r:
                x = g[i] if g else (None, False, 0)
                if x[0] and not good and x[0] - 12 >= P.LOW: x = (x[0] - 12, *x[1:])
                s.p2.append(x)
            v = s.o["vc"] if any(s.o["vc"][i][0] for i in r) else s.o["va"] if g is not s.o["va"] and any(s.o["va"][i][0] for i in r) else None
            s.tri += [v[i] if v else (None, False, 0) for i in r]; s.full += [any(s.o["vn1"][i][0] for i in r)] * 12
    # ---- sound: what to send in which frame (counted from the first note)
    def sound(s):
        E = {}
        for i in range(N + 1):
            a = s.p1[i] if i < N else (None, False, 0); b = s.p2[i] if i < N else a; t = s.tri[i] if i < N else a; was = [g[i - 1][0] if i else None for g in (s.p1, s.p2, s.tri)]; beat = i % 4 == 0; e = [0] * 7
            if a[1]: e[0] = P.note(a[0]); e[4] = 0xB0 | (15 if a[2] >= 4 else 14 if beat else 11)
            elif was[0] and not a[0]: e[0] = 1; e[4] = 0xB0
            if b[1]: e[1] = P.note(b[0]); e[5] = 0x70 | (11 if b[2] >= 4 else 10 if beat else 7)
            elif was[1] and not b[0]: e[1] = 1; e[5] = 0x70
            if t[1]: e[2] = P.note(t[0] + 12)
            elif was[2] and not t[0]: e[2] = 255
            if i < N and s.full[i] and (a[0] or b[0]) and beat: e[3], e[6] = (14, 9) if i % 12 == 0 else (11, 5)
            if i < N and i % 12 == 0 and s.full[i] and (i == 0 or not s.full[i - 1]): e[3], e[6] = 15, 15
            if any(e): E[i * Q] = e
            if t[0] and i + 1 < N and s.tri[i + 1][1] and s.tri[i + 1][0] == t[0] and t[2] > 1: E.setdefault(i * Q + Q - 1, [0, 0, 255, 0, 0, 0, 0])      # let go before the same bass note again
        return E
    # ---- picture: 26 rows (4-29) of each column
    def column(s, c):
        i = c - LEAD - MCOL; o = [0x24] * 26; put = lambda r, t: o.__setitem__(r - 4, t) if 4 <= r < 30 else None
        k = c % 27                                       # clouds
        for x0, r in ((3, 6), (16, 5)):                  # row 4 stays empty: the scroll changes there
            j = k - x0
            if 0 <= j < 4: put(r, (0x24, 0x36, 0x37, 0x24)[j] if 0 < j < 3 else 0x24); put(r + 1, (0x35, 0x25, 0x25, 0x38)[j]); put(r + 2, (0x39, 0x3A, 0x3B, 0x3C)[j])
        h = 28
        if 0 <= i < N and s.tri[i][0]: h = 28 - round((step(s.tri[i][0]) - step(39)) * 4 / (step(63) - step(39)))
        for r in range(h, 30): put(r, 0xB4 + (c & 1) + 2 * (r & 1))
        if 0 <= i < N:
            a, b = s.p1[i], s.p2[i]
            if b[0] and b[0] != a[0]: put(row(max(55, b[0])), 0x26)
            if a[0]: put(row(a[0]), 0x27)
        return o
T = lambda s: [ord(c) - 48 if c.isdigit() else ord(c) - 55 if c.isalpha() else {"-": 0x28, "*": 0x2e}.get(c, 0x24) for c in s]
SKY, BOLT = 0x0F, 0x01
BG = [SKY, 0x30, 0x10, 0x00,  SKY, 0x30, 0x27, 0x17,  SKY, 0x10, 0x1C, 0x28,  SKY, 0x37, 0x08, 0x18]      # letters | coin | clouds and notes | ground
SP = [SKY, 0x16, 0x27, 0x18,  SKY, 0x11, 0x11, 0x11,  SKY, 0x30, 0x30, 0x30,  SKY, 0x30, 0x27, 0x17]
def run(a, t, down=False): return [(a + 5 * k * (32 if down else 1), t[5 * k:5 * k + 5], down) for k in range((len(t) + 4) // 5)]
def words(r, c, s): t = T(s); t += [0x24] * (-len(t) % 5); return run(0x2000 + r * 32 + c, t)
def make(d):
    s = Show(d); E = s.sound(); out = []; cells = {}; jobs = []                 # cells: what stands in the 64 columns now
    at = [0] * 8 + [0xAA] * 40 + [0xFF] * 16; at[2] = 0x40 | 0                   # colours by rows: letters, then clouds and notes, then ground; the coin has its own
    setup = run(0x23C0, at + [0xFF]) + run(0x27C0, at + [0xFF]); setup = [(a if a % 0x400 < 0x3FC else a // 0x400 * 0x400 + 0x3FB, t, w) for a, t, w in setup]
    setup += words(2, 3, "ANTONIO VIVALDI") + words(2, 23, "BAR") + words(3, 3, "SUMMER") + words(3, 11, "*") + words(3, 13, "PRESTO") + words(3, 22, "000-130")
    def col(c):
        new = s.column(c); old = cells.get(c % 64, [0x24] * 26); cells[c % 64] = new; r = 0; J = []
        while r < 26:
            if new[r] == old[r]: r += 1; continue
            q = min(r, 21); J.append((0x2000 + (c % 64 // 32) * 0x400 + (q + 4) * 32 + c % 32, new[q:q + 5], True)); r = q + 5
        return J
    first = 34
    for c in range(first): setup += col(c)
    # colours last: the picture appears at once. The address is set again so that nothing odd is shown
    setup += [(0x3F10 + k, SP[k:k + 5], False) for k in (0, 5, 10)] + [(0x3F1B, SP[11:16], False)] + [(0x3F00 + k, BG[k:k + 5], False) for k in (1, 6)] + [(0x3F0B, BG[11:16], False), (0x3F00, BG[:5], False)]
    # Mario's feet: the highest block near him, made smooth
    top = [row(x[0]) * 8 if x[0] else None for x in s.p1]; L = []; last = 23 * 8
    for i in range(-LEAD, N + TAIL):
        w = [top[j] for j in range(max(0, i - 2), min(N, i + 4)) if j >= 0 and top[j] is not None]; last = min(w) if w else 28 * 8; L.append(last)
    y = []; F = (N + TAIL) * Q + LEAD * Q
    for f in range(F): w = [L[min(len(L) - 1, max(0, (f + k) // Q))] for k in range(-5, 6)]; y.append(sum(w) / 11)
    def pk(f, extra=None, note=None):                    # f: picture number in the show; extra: picture write; note: sound
        fl = 0x80; sx = 0; my = 0; pose = 0
        if f >= 0:
            x = (f * 8) // Q; sx = x & 255; fl |= x >> 8 & 1; my = round(y[f]) - 32; i = f // Q - LEAD; air = i < 0 or i >= N or top[i] is None or abs(top[i] - y[f]) > 9
            pose = 4 if air and not (i < 0 or my >= 184) else (f // 4) % 3
        else: my = round(y[0]) - 32
        fl |= pose << 1
        if note: return bytes([fl | 0x40, my, sx, *note])
        if extra: a, t, w = extra; return bytes([fl | (0x20 if w else 0), my, sx, a >> 8, a & 255, *(list(t) + [0x24] * 5)[:5]])
        return bytes([fl, my, sx] + [0] * 7)
    for j in setup: out.append(pk(-1, j))
    q = []; nxt = first; lateby = 0; longest = 0; bolt = []
    for f in range(F):
        t = f - LEAD * Q; i = t // Q; scr = (f * 8 // Q) // 8
        while nxt <= scr + 62 and nxt < LEAD + MCOL + N + TAIL + 40: q += [(nxt, j) for j in col(nxt)]; nxt += 1
        if t >= 0 and t % (12 * Q) == 1 and i < N: q.insert(0, (0, words(3, 22, f"{i // 12 + 1:03d}-130")[0]))
        if t >= 0 and t % Q == 0 and i < N and E.get(t, [0] * 7)[6] == 15: bolt = [(f + 1, BOLT), (f + 4, 0x11), (f + 8, BOLT), (f + 14, SKY)]
        if t in E: out.append(pk(f, None, E[t])); continue
        if bolt and bolt[0][0] <= f: out.append(pk(f, (0x3F00, [bolt.pop(0)[1]] + BG[1:4] + [SKY], False))); continue
        if q:
            c, j = q.pop(0); longest = max(longest, len(q))
            if c and c < scr + 33: lateby = max(lateby, scr + 33 - c)
            out.append(pk(f, j))
        else: out.append(pk(f))
    print(f"{len(out)} packets ({len(out) / 60.0988:.1f} s), {len(setup)} before the picture; {len(E)} with sound; waiting list at most {longest}; columns finished late: {lateby}; pulse 2 silent in {sum(x[0] is None for x in s.p2)} sixteenths, triangle in {sum(x[0] is None for x in s.tri)}")
    return b"".join(out), dict(setup=len(setup), lead=LEAD * Q, q=Q, n=N)
if __name__ == "__main__": b, info = make(sys.argv[1]); open(sys.argv[2], "wb").write(b); json.dump(info, open(sys.argv[2] + ".json", "w"))
