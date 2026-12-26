"""1-2 換別的按鍵：只用手把，讓 CPU 先在零頁拼出目的地位址，再 JMP ($00xx) 過去。
alt12.py          -> 產生 data/alt12/*.txt (每個場景一份按鍵檔)
起點 = data/run3416.txt 的第 3450 幀 (第一條手把指令)。每幀一條指令；Start/Select 不能連兩幀，衝突時插入不做事的 0C 00。"""
import sys, os, itertools; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from nes import *
OPS = {0x0e: lambda v: v << 1 & 255, 0x4e: lambda v: v >> 1, 0xee: lambda v: v + 1 & 255, 0xce: lambda v: v - 1 & 255, 0x8d: lambda v: 6, 0x8e: lambda v: 255, 0x8c: lambda v: 14}
rng0 = np.random.default_rng(0)
def bfs(v):
    d = {v: ()}; q = [v]
    for a in q:
        if len(d[a]) >= 7: continue
        for o, f in OPS.items():
            b = f(a)
            if b not in d: d[b] = d[a] + (o,); q.append(b)
    return d
D = [bfs(v) for v in range(256)]
L = [tuple(int(x, 16) for x in l.split()) for l in open(H + "data/run3416.txt")]; F0 = 3450; PRE = L[:F0]
def base():
    n = Nes()
    for a, b in PRE[2:]: n.frame(a, b)
    return n
clash = lambda a, b: (a[0] & b[0] | a[1] & b[1]) & 0x30
def go(n, T, out, fix1d, land):
    """從狀態 n 用按鍵走到 JMP T。land(n) 驗證結果。成功就把按鍵接到 out。"""
    S = n.b.raw; z = n.ram[:256].copy(); c = []
    for p in range(256):
        if p in (0x1c, 0x1d) : continue
        a, b = D[z[p]].get(T & 255), D[z[p + 1 & 255]].get(T >> 8)
        if a is not None and b is not None and p < 255: c.append((len(a) + len(b), p, [(o, p) for o in a], [(o, p + 1) for o in b]))
    c.sort(key=lambda x: x[0]); last = out[-1] if out else (0, 0)
    cand = []
    for cost, p, A, B in c[:140]:
        best = None; ext = [(0x0e, 0x1d)] * fix1d; one = "a" * len(A) + "b" * len(B) + "x" * len(ext)
        orders = set(itertools.permutations(one)) if len(one) <= 7 else {tuple(rng0.permutation(list(one))) for _ in range(300)} | {tuple(one)}
        for order in orders:
            it = {"a": iter(A), "b": iter(B), "x": iter(ext)}; s = []; pr = last
            for k in tuple(order) + ("j",):
                m = (0x6c, p) if k == "j" else next(it[k])
                if clash(pr, m): s.append((0x0c, 0))
                s.append(m); pr = m
            if best is None or len(s) < len(best): best = s
        cand.append((len(best), p, best))
    for _, p, best in sorted(cand):
        C.memmove(n.b, S, len(S))
        for m in best: n.frame(*m)
        if land(n): out += best; return p, best
    C.memmove(n.b, S, len(S)); return None
idle = lambda n: n.ram[0x770] == 1 and n.ram[0x772] == 6
def ref(n, seqT, wait=6):          # 對照：直接把位址寫進記憶體，看應該變成什麼
    S = n.b.raw; n.frame(0x0e, 0x1d); n.frame(0x0c, 0); n.frame(0x0e, 0x1d); n.frame(0x0c, 0)
    n.ram[16] = seqT & 255; n.ram[17] = seqT >> 8; n.frame(0x6c, 0x10); r = (int(n.ram[0x770]), int(n.ram[0x772]), int(n.ram[0x75f]), int(n.ram[0x75c]))
    for i in range(wait): n.frame(0x0c, 0) if idle(n) else n.frame(0, 0)
    im = n.img(); C.memmove(n.b, S, len(S)); return r, im
# 名稱: [(目的地候選, 驗證), ...], 之後怎麼玩 (coins / right / wait), 幾幀
wd = lambda w: lambda n: idle(n) and n.ram[0x75f] == w and not dead(n)
def dead(n):
    S = n.b.raw; 
    for _ in range(20): n.frame(0x0c, 0) if idle(n) else n.frame(0, 0)
    k = [int(x) for x in n.ram[[0x09]]]; n.frame(0, 0) if not idle(n) else n.frame(0x0c, 0); r = int(n.ram[0x09]) == k[0]; C.memmove(n.b, S, len(S)); return r
st0 = lambda n: n.ram[0x770] == 1 and n.ram[0x772] < 4 and not dead(n)
def looks(T):          # 畫面與普查結果相同
    def f(n):
        if dead(n): return False
        S = n.b.raw
        for _ in range(6): n.frame(0x0c, 0) if idle(n) else n.frame(0, 0)
        a = n.img(); C.memmove(n.b, S, len(S)); return (a != REF[T]).mean() < .004
    return f
REF = {}
def later(n):          # 標題 / GAME OVER：過 60 幀再看畫面是否與普查相同
    S = n.b.raw
    for _ in range(60): n.frame(0x0c, 0) if idle(n) else n.frame(0, 0)
    a = n.img(); C.memmove(n.b, S, len(S)); return (a != REF[T0[0]]).mean() < .01
T0 = [0]
RS = 0x91dc
SC = {"world0": ([(0xdf12, 0xdf14, 0xdf15), (RS,)], wd(255), "right", 900), "worldF": ([(0xdf24, 0xdf26), (RS,)], wd(14), "right", 900),
      "world41": ([(0xdf18, 0xdf1a, 0xdf1b, 0xdf1d, 0xdf1e, 0xdf1f, 0xdf20, 0xdf22), (RS,)], wd(40), "coins", 900),
      "bonus": ([(0xb1c8,)], None, "coins", 700), "treetop": ([(0xb095,)], None, "right", 800), "title": ([(0x8000,)], None, "wait", 300), "gameover": ([(0x91de,)], None, "wait", 420)}
REEL = [0x85e0, 0x8435, 0x864a]      # 0x8701、0x8e23 兩個模擬器畫面不同，不採用
def play(n, how, N, seed=1):     # 簡單的亂數搜尋：分段試按鍵，留下走最遠 / 吃最多金幣又活著的
    rng = np.random.default_rng(seed); out = []; t = 0
    while n.ram[0x772] != 3 or n.ram[0x774] or n.ram[0x0e] != 8:      # 等關卡開始
        n.frame(0, 0); out.append((0, 0)); t += 1
        if t > 500: break
    def sc(): r = n.ram; alive = r[0x0e] in (8, 2, 3, 7) and r[0xb5] <= 1 and r[0x770] == 1; return (0 if alive else -1e6) + (int(r[0x75e]) * 60 if how == "coins" else 0) + (int(r[0x6d]) * 256 + int(r[0x86])) * (.2 if how == "coins" else 1)
    beam = [(0, n.b.raw, [])]
    while len(beam[0][2]) < N:
        new = []
        for _, S, h in beam:
            for _ in range(24):
                C.memmove(n.b, S, len(S)); s = []; d = int(rng.choice([1, 1, 1, 1, 0] if how == "right" else [1, 1, 2, 0])); j = int(rng.integers(0, 30)); w = int(rng.integers(3, 30)); per = int(rng.choice([60, 60, 16, 22]))
                for i in range(40): b = d | (0x40 if d else 0) | (0x80 if j <= i and (i - j) % per < min(w, per - 3) else 0); s.append((b, 0)); n.frame(b, 0)
                s0 = sc(); T2 = n.b.raw
                for _ in range(80): n.frame(0, 0)      # 看 80 幀後還活著嗎
                if sc() < -1e5: s0 -= 5e5
                new.append((s0 + rng.random(), T2, h + s))
        new.sort(key=lambda x: -x[0]); beam = new[:16]
    C.memmove(n.b, beam[0][1], len(beam[0][1])); print("   score", round(beam[0][0]), "coins", n.ram[0x75e]); return out + beam[0][2]
if __name__ == "__main__":
    os.makedirs(H + "data/alt12", exist_ok=True); only = sys.argv[1:]
    n = base(); B = n.b.raw
    for nm, (chain, chk, how, N) in SC.items():
        if only and nm not in only: continue
        C.memmove(n.b, B, len(B)); out = []; info = []
        for k, Ts in enumerate(chain):
            for T in Ts:
                if chk and k == 0: ok = chk
                elif nm in ("title", "gameover"): REF[T] = ref(n, T, 60)[1]; T0[0] = T; ok = later
                else: ok = st0
                r = go(n, T, out, 2 if k == 0 else 0, ok)
                if r: info.append((hex(T), r)); break
                if T == Ts[-1]: print('  z', [hex(int(x)) for x in n.ram[[0x770, 0x772, 0x75f, 0x1d, 0x09]]], len(out))
            else: print(nm, "找不到", [hex(t) for t in Ts]); break
        else:
            ni = len(out); out += play(n, how, N) if how != "wait" else [(0, 0)] * N
            open(H + f"data/alt12/{nm}.txt", "w").writelines(f"{a:02x} {b:02x}\n" for a, b in PRE + out)
            print(nm, ni, "指令", " ".join(f"{a:02X}{b:02X}" for a, b in out[:ni]), [i[0] for i in info], "世界", n.ram[0x75f], len(PRE + out), flush=True)
    if not only or "reel" in only:
        C.memmove(n.b, B, len(B)); out = [(0x0c, 0)] * 30
        for m in out: n.frame(*m)
        for k, T in enumerate(REEL):
            REF[T] = ref(n, T)[1]; m0 = len(out); r = go(n, T, out, 2 if k == 0 else 0, looks(T)); print("reel", hex(T), r, F0 + m0, F0 + len(out), flush=True)
            for _ in range(110): n.frame(0x0c, 0); out.append((0x0c, 0))
        open(H + "data/alt12/reel.txt", "w").writelines(f"{a:02x} {b:02x}\n" for a, b in PRE + out)
