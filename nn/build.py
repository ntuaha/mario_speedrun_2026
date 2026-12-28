"""把神經網路用手把打進初代瑪利歐。 build.py 網路.json 輸出.txt
前 3,450 幀是 Mikola Lysenko (ratnes, MIT) 的按鍵；之後由這個程式產生：
  A 每幀一條指令，在零頁 拼出 25 bytes 的載入器  B 載入器每幀收 1 byte，寫入第二段  C 第二段收下網路與權重，重開 1-1，把模式設成 $39
模式 $39 超出跳轉表，遊戲每幀會 JMP $01C0：先算網路、寫 $06FC (手把)，再照常執行遊戲。之後手把全放開。"""
import os, sys, json, itertools; H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H + "/../scripts")
from nes import *; H = os.path.dirname(os.path.abspath(__file__))
ROMB = open(ROM, "rb").read()[16:]; START1 = 0x8000 + ROMB.find(bytes.fromhex("20039cee5d07")); JOY, BUF, GAME, PRIM = 0x8e5c, 0x9be1, 0xaedc, 0x9061
# ---- 迷你組譯器: 每項是 bytes、("L",名) 標籤、("b",op,名) 相對分支、("a",op,名) 絕對位址
def asm(org, items):
    lab = {}; pc = org
    for it in items:
        if isinstance(it, bytes): pc += len(it)
        elif it[0] == "L": lab[it[1]] = pc
        elif it[0] == "org": assert pc <= it[1], (hex(pc), hex(it[1])); pc = it[1]
        else: pc += 2 if it[0] in "bz" else 3
    out = b""; pc = org
    for it in items:
        if isinstance(it, bytes): q = it
        elif it[0] == "L": continue
        elif it[0] == "org": q = b"\xea" * (it[1] - pc)
        elif it[0] == "b": d = lab[it[2]] - pc - 2; assert -128 <= d < 128; q = bytes([it[1], d & 255])
        elif it[0] == "z": q = bytes([it[1], lab[it[2]] + it[3]])          # 零頁位址 = 標籤 + 偏移 (改自己的指令用)
        else: q = bytes([it[1], lab[it[2]] & 255, lab[it[2]] >> 8])
        out += q; pc += len(q)
    return out, lab
h = lambda s: bytes.fromhex(s); lo = lambda a: bytes([a & 255, a >> 8]); s8 = lambda v: bytes([v & 255])
def network(g):
    N = len(g["dx"]); T = 0x07cb; add = lambda w: [b"\xa9" + s8(w), ("a", 0x20, "add")]
    c, lab = asm(0x160, [b"\xa9" + s8(g["b"]), h("8500 a2") + s8(N - 1), ("L", "p"), h("a586 18 7d") + lo(T), h("a8 a56d 6900 4a 98 6a 4a4a4a 20") + lo(BUF), b"\xbc" + lo(T + N), h("b106"), ("b", 0xf0, "s"), b"\xbd" + lo(T + 2 * N), ("a", 0x20, "add"), ("L", "s"), h("ca"), ("b", 0x10, "p"),
        h("a204"), ("L", "e"), h("b50f"), ("b", 0xf0, "n"), h("b587 38 e586 a8 b56e e56d"), ("b", 0xd0, "n"), b"\xc0" + s8(g["T"]), ("b", 0xb0, "n"), *add(g["we"]), ("L", "n"), h("ca"), ("b", 0x10, "e"),
        h("a59f"), ("b", 0x10, "r"), *add(g["wr"]), ("L", "r"), h("a51d"), ("b", 0xf0, "o"), *add(g["wa"]), ("L", "o"), ("a", 0x4c, "out"),
        ("org", 0x1c0), h("4c6001"), ("L", "out"), h("a500 2980 0941 8dfc06 a901 8d7007 20") + lo(GAME), h("a939 8d7007 60"), ("L", "add"), h("18 6500 8500 60")])
    assert len(c) <= 128, len(c); c += b"\xea" * (128 - len(c)); return c, bytes(g["dx"]) + bytes(r * 16 for r in g["row"]) + b"".join(s8(w) for w in g["w"]), lab
def stages():
    """載入器: INC $0776 (暫停) / 開 NMI / G: A=0, 等到 A 被中斷改掉 / 讀 1P^2P / 寫入下一格。
    遊戲的中斷程式不保存 A，所以 A 變了 = 剛過一幀。不輪詢 $2002，因為剛好撞到旗標設定的瞬間會漏一幀。"""
    s2 = lambda L: (lambda G: asm(L + 25, [h("a960 85") + s8(L + 19), ("L", "a"), h("20") + lo(G), ("L", "sa"), h("8d6001"), ("z", 0xe6, "sa", 1), ("z", 0xa6, "sa", 1), h("e0e0"), ("b", 0xd0, "a"),
        ("L", "t"), h("20") + lo(G), ("L", "st"), h("8dcb07"), ("z", 0xe6, "st", 1), ("z", 0xa6, "st", 1), h("e0d7"), ("b", 0xd0, "t"),
        h("a900 a22a"), ("L", "z"), h("9d4c07 ca"), ("b", 0x10, "z"), h("20") + lo(PRIM), h("20") + lo(START1), h("a939 8d7007 a2ff 9a 4c5780")])[0])(L + 8)
    L = 240 - 25 - len(s2(0x90)); return L, h("ee7607 a990 8d0020 a900 aa f0fd adfd06 4dfc06 85") + s8(L + 25) + h("e6") + s8(L + 20) + h("d0ef"), s2(L)
OPS = {0x0e: lambda v: v << 1 & 255, 0x4e: lambda v: v >> 1, 0xee: lambda v: v + 1 & 255, 0xce: lambda v: v - 1 & 255, 0x8d: lambda v: 6, 0x8e: lambda v: 255, 0x8c: lambda v: 14}
def bfs(v):
    d = {v: [()]}; q = [v]                                      # 每個值留幾條最短路
    for a in q:
        for o, f in OPS.items():
            b = f(a); k = d[a][0] + (o,)
            if b not in d: d[b] = [k]; q.append(b)
            elif len(d[b][0]) == len(k): d[b] += [p + (o,) for p in d[a][:6]][:max(0, 12 - len(d[b]))]
    return d
def schedule(jobs, last=(0, 0)):                                # Select/Start 不能連兩幀按著：排順序，避不開才插空指令
    jobs = [list(j) for j in jobs]; out = []; cl = lambda a, b: (a[0] & b[0] | a[1] & b[1]) & 0x30
    while any(jobs):
        c = [j for j in jobs if j and not cl(last, j[0])]
        if not c: m = next(m for m in ((0x0c, 0), (0x04, 0)) if not cl(last, m))
        else: j = max(c, key=lambda j: (len(j), bin((j[0][0] | j[0][1]) & 0x30).count("1"))); m = j.pop(0)
        out.append(m); last = m
    return out
def encode(data, last):                                         # 1P ^ 2P = 資料；Start/Select 兩位元輪流由兩支手把送
    out = []; a, b = last[0] & 0x30, last[1] & 0x30
    for d in data:
        x = y = 0
        if d & 0x30:
            for s in range(4):
                p = (d & 0x30) & (0x30 if s & 1 else 0) | (d & 0x20 if s == 2 else 0); q = (d & 0x30) ^ p
                if not (p & a or q & b): x, y = p, q; break
            else: raise SystemExit(f"編碼衝突 {d:02x}")
        out.append((x, y | d & 0xcf)); a, b = x, y
    return out
def build(g):
    P = [tuple(int(x, 16) for x in l.split()) for l in open(H + "/../data/run3416.txt")][:3450]; n = Nes()
    for a, b in P[2:]: n.frame(a, b)
    L, s1, s2 = stages(); net, tab, lab = network(g); z = n.ram[:256].copy(); jobs = []
    for i, v in enumerate(s1): jobs.append([(o, L + i) for o in min(bfs(int(z[L + i]))[v], key=lambda k: sum(x & 0x20 > 0 for x in k))])
    A = schedule(jobs, P[-1]); j = (0x4c, L); A += [(0x0c, 0)] * bool((A[-1][0] & 0x4c | A[-1][1] & L) & 0x30) + [j]
    # $F0–$FF 是音效程式在用，填 0 帶過
    data = s2 + bytes(16) + net + tab; B = encode(data, j); out = P + A + B
    print(f"載入器 ${L:02X}，拼字 {len(A)} 幀，收資料 {len(data)} 幀 (第二段 {len(s2)}、網路 {len(net)}、表 {len(tab)})；全部按鍵到第 {len(out) - 1} 幀")
    return out, dict(L=L, s1=s1, s2=s2, net=net, tab=tab, typed=len(P) + len(A), n=n)
if __name__ == "__main__":
    g = json.load(open(sys.argv[1])); out, I = build(g); n = Nes(); T = I["typed"]
    for k, (a, b) in enumerate(out[2:], 2):
        n.frame(a, b)
        if k == T - 2: print("載入器正確" if n.ram[I["L"]:I["L"] + 25].tobytes() == I["s1"] else "載入器錯: " + n.ram[I["L"]:I["L"] + 25].tobytes().hex(" ") + " 應為 " + I["s1"].hex(" "))
    print("網路正確" if n.ram[0x160:0x1e0].tobytes() == I["net"] else "網路錯 " + n.ram[0x160:0x1e0].tobytes().hex(" "), "表正確" if n.ram[0x7cb:0x7d7].tobytes() == I["tab"] else "表錯 " + n.ram[0x7cb:0x7d7].tobytes().hex(" "), "模式", hex(n.ram[0x770]), n.ram[0x772], "PC", n.b.raw[:2][::-1].hex())
    last = None; best = 0
    for k in range(3600):
        n.frame(0, 0); r = n.ram; s = (int(r[0x770]), int(r[0x772]), int(r[0x75f]), int(r[0x75c]), int(r[0xe])); x = int(r[0x6d]) * 256 + int(r[0x86])
        if s != last: print(f"幀{len(out) + k} 模式{s[0]:02x}/{s[1]} 世界{s[2] + 1}-{s[3] + 1} 動作{s[4]} x={x} 時間{r[0x7f8]}{r[0x7f9]}{r[0x7fa]}"); last = s
    open(sys.argv[2], "w").writelines(f"{a:02x} {b:02x}\n" for a, b in out + [(0, 0)] * 3600)
