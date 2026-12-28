"""破關版的遊戲內程式。
常駐 (載入不會清掉的區域): $01C0 掛鉤、$0195 收資料。每次進入場地 (步驟 2→3)，暫停遊戲，從手把收 KLOAD 幀：
先收 91 bytes 到 $013A 當「零碎區載入器」，它把程式放進當時閒置的零碎記憶體，再收 91 bytes 到 $013A 當網路的本體。遊玩時手把放開。"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from build import *
NP, NE, NX, NO, NI = 10, 3, 8, 5, 25; KLOAD = 560; NET, LOAD = 0x013a, 0x0195; BLK = LOAD - NET
def genome(hexs):
    b = bytes.fromhex(hexs); i8 = lambda v: v - 256 if v > 127 else v
    g = dict(dx=b[:10], row=b[10:20], ex=b[20:23], ew=b[23:26], ey=b[26:29], eh=b[29:32], xa=b[32:40], xw=b[40:48], yt=b[48]); g["w"] = [[i8(v) for v in b[49 + o * NI:49 + o * NI + NI]] for o in range(NO)]; return g
def size(it): return len(it) if isinstance(it, bytes) else 0 if it[0] == "L" else 2 if it[0] == "b" else 5 if it[0] == "B" else 3
def unc(it): return it[-1:] == b"\x60" and len(it) != 2 if isinstance(it, bytes) else it[0] == "a" and it[1] == 0x4c or it[0] == "jmp"
def place(items, frags):
    """把程式依序放進零碎空間，放不下就 JMP 到下一塊；太遠的分支改成反向分支 + JMP。回傳 {位址: bytes}, 標籤"""
    items = list(items)
    for _ in range(40):
        lab = {}; seq = []; fi = 0; pc, end = frags[0]
        for i, it in enumerate(items):
            z = size(it)
            last = unc(it) or i + 1 == len(items)
            while z and pc + z > end - (0 if last else 3):
                fi += 1
                if fi >= len(frags): return None, None
                k = i - 1
                while k >= 0 and not isinstance(items[k], bytes) and items[k][0] == "L": k -= 1
                if k >= 0 and unc(items[k]) and pc != frags[fi - 1][0] or k >= 0 and unc(items[k]) and not any(p == pc and x[0] == "jmp" for p, x, _ in seq if not isinstance(x, bytes)):
                    for q in items[k + 1:i]: lab[q[1]] = frags[fi][0]      # 前面不會走下來，標籤跟著搬
                else: seq.append((pc, ("jmp", frags[fi][0]), -1))
                pc, end = frags[fi]
            if not isinstance(it, bytes) and it[0] == "L": lab[it[1]] = pc
            seq.append((pc, it, i)); pc += z
        ad = lambda n: lab[n.partition("+")[0]] + int(n.partition("+")[2] or 0) if isinstance(n, str) else n
        bad = [i for i, it in enumerate(items) if not isinstance(it, bytes) and it[0] == "b" and not -128 <= ad(it[2]) - next(p for p, x, j in seq if j == i) - 2 < 128]
        if not bad: break
        for i in bad: items[i] = ("B",) + items[i][1:]
    mem = {}
    for p, it, _ in seq:
        if isinstance(it, bytes): q = it
        elif it[0] == "L": continue
        elif it[0] == "jmp": q = b"\x4c" + lo(it[1])
        elif it[0] == "b": q = bytes([it[1], ad(it[2]) - p - 2 & 255])
        elif it[0] == "B": q = bytes([it[1] ^ 0x20, 3, 0x4c]) + lo(ad(it[2]))
        else: q = bytes([it[1]]) + lo(ad(it[2]))
        for k, v in enumerate(q): assert p + k not in mem; mem[p + k] = v
    return mem, lab
def resident():
    m, _ = place([h("ad7207 48 c903"), ("b", 0xd0, "ng"), h("20") + lo(NET), ("L", "ng"), h("a901 8d7007 20") + lo(GAME), h("ae7007 ca"), ("b", 0xd0, "v"), h("a939 8d7007"), ("L", "v"), h("68 c902"), ("a", 0xf0, LOAD) if 0 else ("b", 0xf0, "ld"), h("60"), ("L", "ld")], [(0x1c0, 0x200)])
    m[max(m) - 1] = LOAD - (max(m) + 0) & 255                     # BEQ → LOAD
    l, _ = place([h("ee7607 a990 8d0020 a9") + s8(NET), ("a", 0x8d, "p+1"), ("L", "l"), h("a900"), ("L", "w"), h("aa"), ("b", 0xf0, "w"), h("adfd06 4dfc06"), ("L", "p"), h("8d") + lo(NET), ("a", 0xee, "p+1"), ("a", 0xad, "p+1"), h("c9") + s8(LOAD), ("b", 0xd0, "l"), h("ce7607 4c") + lo(NET)], [(LOAD, 0x1c3)]); assert not set(l) & set(m), max(l); m.update(l); return m
def smart():
    m, _ = place([h("ee7607"), ("L", "L0"), ("a", 0x20, "G"), ("a", 0x8d, "p+2"), ("b", 0x30, "dn"), ("a", 0x20, "G"), ("a", 0x8d, "p+1"), ("a", 0x20, "G"), ("a", 0x8d, "e+1"), ("L", "L1"), ("a", 0x20, "G"), ("L", "p"), h("8d0001"), ("a", 0xee, "p+1"), ("a", 0xad, "p+1"), ("L", "e"), h("c900"), ("b", 0xd0, "L1"), ("b", 0xf0, "L0"), ("L", "dn"), h("ce7607 4c") + lo(LOAD), ("L", "G"), h("a900"), ("L", "w"), h("aa"), ("b", 0xf0, "w"), h("adfd06 4dfc06 60")], [(NET, NET + BLK + 3)])
    return bytes(m[NET + i] for i in range(len(m))).ljust(BLK, b"\0")
def T(k): return "map" if k < NP else "en" if k < NP + NE else "win" if k < NP + NE + NX else ["low", "up", "air"][k - NP - NE - NX]
def used(g): return [k for k in range(NI - 1) if any(g["w"][o][k] for o in range(NO))]
IDX = [4, 0, 2, 1, 3]                                    # 訓練時的輸出編號 → 遊戲裡的格子
def netcode(g, jmp=0):
    """一筆一筆讀資料。S[輸出] 在 $00–$04，負的 = 啟動。每筆: 種類與權重數、參數、權重 (高 5 位元 = 值+16，低 3 位元 = 輸出)。"""
    u = used(g); types = {T(k) for k in u}; outs = [o for o in range(NO) if any(g["w"][o])]; tag = dict(win=0x08, en=0x18, low=0x28, up=0x38, air=0x48); ey = any(g["eh"][k - NP] != 255 for k in u if T(k) == "en"); assert not ey or all(g["eh"][k - NP] != 255 for k in u if T(k) == "en") or 1; flg = any(g["xw"][k - NP - NE] >> 6 for k in u if T(k) == "win")
    one = outs == [0]; D = [bytes(s8(-g["w"][o][NI - 1])[0] for o in sorted(range(NO), key=lambda o: IDX[o])) if not one else s8(-g["w"][0][NI - 1])]
    for k in sorted(u, key=lambda k: ["map", "win", "en", "low", "up", "air"].index(T(k))):
        ws = [s8(-g["w"][0][k])[0]] if one else [(-g["w"][o][k] + 16) << 3 | IDX[o] for o in range(NO) if g["w"][o][k]]; assert all(0 <= v < 256 for v in ws), ws; t = T(k); n = len(ws)
        if t == "map": q = bytes([g["row"][k] << 4 | n, g["dx"][k]])
        else: i = k - NP - NE; q = bytes([tag[t] | n]) + (bytes([g["xa"][i], g["xw"][i] & 63] + [g["xw"][i] >> 6] * flg) if t == "win" else bytes([(g["ex"][k - NP] - 32) & 255, g["ew"][k - NP]] + [(g["ey"][k - NP] - 128) & 255, g["eh"][k - NP]] * ey) if t == "en" else bytes([g["yt"]]) if t == "low" else b"")
        D.append(q + bytes(ws))
    if jmp: types = types | {"jmp"}; tag["jmp"] = 0x58
    X = lambda op, o=0: ("a", op, f"D+{o}"); J = lambda n: ("a", 0x4c, n); c = []
    c += [h("a200"), X(0xbd), h("8500 e8")] if one else [h("a200"), ("L", "in"), X(0xbd), h("9500 e8 e005"), ("b", 0xd0, "in")]
    c += [("L", "rec"), X(0xbd), h("e8 c9ff"), ("b", 0xf0, "out"), h("8505")]
    if types - {"map"}: c += [h("290f") if 0 else h("29f8")]
    if "map" in types and types - {"map"}: c = c[:-1] + [h("2908"), ("b", 0xf0, "t_map"), h("a505 29f8")]
    oth = [t for t in ("win", "en", "low", "up", "air", "jmp") if t in types]
    for t in oth[:-1]: c += [b"\xc9" + bytes([tag[t]]), ("b", 0xf0, "t_" + t)]
    def b_win(): return [h("a56d 0a0a0a0a 8507 a586 4a4a4a4a 0507 38"), X(0xfd), X(0xdd, 1), ("b", 0xb0, "wno")] + ([X(0xbc, 2), ("b", 0xf0, "wye"), h("a5ce c960"), ("b", 0xb0, "wl0"), h("c002"), ("b", 0xf0, "wye"), ("b", 0xd0, "wno"), ("L", "wl0"), h("c001"), ("b", 0xf0, "wye"), ("L", "wno"), h("18"), ("b", 0x90, "wen"), ("L", "wye"), h("38"), ("L", "wen"), h("e8e8e8"), J("wt")] if flg else [h("38"), ("b", 0xb0, "wen"), ("L", "wno"), h("18"), ("L", "wen"), h("e8e8"), J("wt")])
    def b_en(): return [h("a005"), ("L", "el"), h("b90f00"), ("b", 0xf0, "ex"), h("38 b98700 e586 38"), X(0xfd), X(0xdd, 1)] + ([("b", 0xb0, "ex"), h("38 b9cf00 e5ce 38"), X(0xfd, 2), X(0xdd, 3)] if ey else []) + [("b", 0x90, "ehit"), ("L", "ex"), h("88"), ("b", 0x10, "el"), h("18"), ("b", 0x90, "een"), ("L", "ehit"), h("38"), ("L", "een"), h("e8e8") + h("e8e8") * ey, J("wt")]
    B = dict(jmp=lambda: [X(0xbd), h("aa"), J("rec")], win=b_win, en=b_en, low=lambda: [h("a5ce"), X(0xdd), h("e8"), J("wt")], up=lambda: [h("a59f 0a"), J("wt")], air=lambda: [h("a51d c901"), J("wt")])
    for t in oth[::-1]: c += [("L", "t_" + t)] + B[t]()
    if "map" in types: c += [("L", "t_map"), h("a586 18"), X(0x7d), h("e8 a8 a56d 6900 4a 98 6a 4a4a4a 20") + lo(BUF), h("a505 29f0 a8 b106 c9c2 18"), ("b", 0xf0, "wt"), h("c901")]
    c += [("L", "wt"), X(0xbd), h("e8"), ("b", 0x90, "rec"), h("18 6500 8500"), J("rec")] if one else [("L", "wt"), h("6606 a505 2907 8505"), ("L", "wl"), X(0xbd), h("e8 2406"), ("b", 0x10, "sk"), h("48 2907 a8 68 4a4a4a 38 e910 18 790000 990000"), ("L", "sk"), h("c605"), ("b", 0xd0, "wl"), J("rec")]
    if one: c += [("L", "out"), h("a941 a600"), ("b", 0x10, "o5"), h("0980"), ("L", "o5"), h("8dfc06 60")]
    else: c += [("L", "out"), h("a204"), ("L", "ol"), h("b500 0a 2605 ca"), ("b", 0x10, "ol"), h("a505 290f 4901 a404"), ("b", 0x10, "o5"), h("0980"), ("L", "o5"), h("0940 8dfc06 60")]     # S: 0 右(反相) 1 左 2 下 3 上 4 跳
    return c, D
def oplen(o): return {0: 3 if o == 0x20 else 2 if o >= 0xa0 else 1, 8: 1}.get(o & 0x1f, 2 if o & 0x1f in (0, 1, 2, 4, 5, 6, 0x10, 0x11, 0x14, 0x15, 0x16, 9) else 1 if o & 0x1f in (0xa, 0x18, 0x1a) else 3)
def split(code):
    """拆成單一指令；遇到無條件 JMP/RTS 就分段，各段可以自由搬動"""
    out = [[]]
    for it in code:
        if isinstance(it, bytes):
            p = 0
            while p < len(it): z = 1 if it[p] == 0x60 else oplen(it[p]); q = it[p:p + z]; assert len(q) == z, it.hex(); out[-1].append(q); p += z; 
            if it and out[-1][-1] == b"\x60": out.append([])
        else:
            out[-1].append(it)
            if it[0] == "a" and it[1] == 0x4c: out.append([])
    return [x for x in out if x]
def block(g, frags, verbose=0):
    """一個場地的完整資料流 (KLOAD bytes)。frags: 這個場地遊玩時閒置的區塊 [起, 訖)，不含 $013A 本體。隨機試排列。"""
    import random; rng = random.Random(1)
    V = [netcode(g, q) for q in (0, 1)]; nd = sum(map(len, V[0][1])) + 1; tot = [sum(size(i) for i in c) for c, _ in V]; SEC = [split(c) for c, _ in V]; frags = [f for f in frags if f[1] - f[0] >= 7]; best = None
    for t in range(30000):
        D = V[0][1]; fl = [(NET, LOAD)] + sorted(frags); d = {}; sp = rng.random() < .7
        if not sp:                                        # 資料連成一塊
            flat = b"".join(D) + b"\xff"; f = rng.choice([q for q in fl if q[1] - q[0] >= nd] or [None])
            if not f: continue
            da = f[1] - nd; d = {da + i: v for i, v in enumerate(flat)}; fl.remove(f); fl.append((f[0], da))
        else:                                             # 分成幾塊，用「換位置」記錄串起來，全部要在 256 bytes 內
            s0 = rng.randrange(1, len(fl)); da = fl[s0][0]; rest = list(D); chunks = []; use = [fl[s0]] + [q for q in fl[s0 + 1:] if q[1] - da < 256 and rng.random() < .8]; use = [use[0]] + rng.sample(use[1:], len(use) - 1)
            for f in use:
                room = f[1] - f[0] - 2; b = b""
                if not chunks:
                    if room < len(rest[0]): break
                    b = rest.pop(0)
                while rest:                               # 挑剛好塞得滿的記錄
                    ok = [q for q in rest if len(b) + len(q) <= room]
                    if not ok: break
                    q = max(ok, key=lambda q: len(q) + rng.random()); b += q; rest.remove(q)
                chunks.append((f, b))
                if not rest: break
            if rest or not chunks: continue
            for i, (f, b) in enumerate(chunks):
                b += b"\xff" if i == len(chunks) - 1 else bytes([0x58, chunks[i + 1][0][0] - da])
                for k, v in enumerate(b): d[f[0] + k] = v
                fl.remove(f); fl.append((f[0] + len(b), f[1]))
        sec = SEC[sp and len(chunks) > 1]; first = next((f for f in fl if f[0] == NET), None)
        if not first or first[1] - first[0] < 12: continue
        fr = [f for f in fl if f is not first and f[1] - f[0] > 6]; fr.sort(key=lambda f: (f[0] - f[1]) * rng.uniform(.6, 1.4)); rs = sec[1:]; rng.shuffle(rs)
        c2 = [(i[0], i[1], da + int(i[2][2:])) if not isinstance(i, bytes) and i[0] == "a" and str(i[2]).startswith("D+") else i for x in [sec[0]] + rs for i in x]
        mem, lab = place(c2, [first] + fr)
        if mem is None: continue
        assert not set(mem) & set(d); mem.update(d)
        # 切成片段
        s = bytearray(smart()); runs = []; ks = sorted(k for k in mem if not NET <= k < LOAD)
        for k in ks:
            if runs and k == runs[-1][0] + len(runs[-1][1]) and k & 255: runs[-1][1].append(mem[k])
            else: runs.append([k, bytearray([mem[k]])])
        enc = lambda a, b: bytes([a >> 8, a & 255, a + len(b) & 255]) + bytes(b); tail = b"".join(enc(a, b) for a, b in runs) + b"\x80" + bytes(mem.get(NET + i, 0) for i in range(BLK)); pad = KLOAD - len(s) - len(tail)
        if pad < 0 or 0 < pad < 4: continue
        P = b""; free = [f for f in frags]                # 墊滿固定幀數: 對空地寫 0
        while pad: n = pad if pad <= 14 else min(11, pad - 4); assert n >= 4, pad; P += enc(free[0][0], bytes(n - 3)); pad -= n
        if verbose: print(f"  程式 {tot}、資料 {nd}、實際佔 {len(mem)} bytes，{len(runs)} 個零碎區")
        return bytes(s) + P + tail, mem
    raise SystemExit(f"放不下: 程式 {tot} 資料 {nd}")
if __name__ == "__main__":
    r = resident(); print("常駐", hex(min(r)), hex(max(r)), len(r), "零碎區載入器", len(smart().rstrip(b"\0")))
