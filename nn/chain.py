"""把一串網路接成一份按鍵: 開機 → 1-2 漏洞 → 常駐程式 → 每個場地收資料、放開手把遊玩。 Chain().play(網路) 一次接一個場地。"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from rt import *
def boot():
    P = [tuple(int(x, 16) for x in l.split()) for l in open(H + "/../data/run3416.txt")][:3450]; n = Nes()
    for a, b in P[2:]: n.frame(a, b)
    m = resident(); res = bytes(m.get(0x160 + i, 0xea) for i in range(max(m) - 0x160 + 1))
    s2f = lambda L: (lambda G: asm(L + 25, [h("a960 85") + s8(L + 19), ("L", "a"), h("20") + lo(G), ("L", "sa"), h("8d6001"), ("z", 0xe6, "sa", 1), ("z", 0xa6, "sa", 1), b"\xe0" + s8(0x60 + len(res)), ("b", 0xd0, "a"),
        h("a900 a22a"), ("L", "z"), h("9d4c07 ca"), ("b", 0x10, "z"), h("20") + lo(PRIM), h("20") + lo(START1), h("a939 8d7007 a2ff 9a 4c5780")])[0])(L + 8)
    L = 240 - 25 - len(s2f(0x90)); s1 = h("ee7607 a990 8d0020 a900 aa f0fd adfd06 4dfc06 85") + s8(L + 25) + h("e6") + s8(L + 20) + h("d0ef"); s2 = s2f(L); z = n.ram[:256].copy(); jobs = []
    for i, v in enumerate(s1): jobs.append([(o, L + i) for o in min(bfs(int(z[L + i]))[v], key=lambda k: sum(x & 0x20 > 0 for x in k))])
    A = schedule(jobs, P[-1]); j = (0x4c, L); A += [(0x0c, 0)] * bool((A[-1][0] & 0x4c | A[-1][1] & L) & 0x30) + [j]; B = encode(s2 + bytes(16) + res, j)
    for k, (a, b) in enumerate(A + B):
        n.frame(a, b)
    return n, P + A + B, bytes(res)
class Chain:
    def __init__(s): s.n, s.keys, s.res = boot(); s.log = []
    def step(s, a=0, b=0): s.n.frame(a, b); s.keys.append((a, b))
    def wait_load(s, maxf=2500):
        for k in range(maxf):
            if s.n.ram[0x776] & 1: return k
            s.step()
        return -1
    def load(s, g, frags, verbose=0):
        data, mem = block(g, frags, verbose); last = s.keys[-1]
        for a, b in encode(data, last): s.step(a, b)
        s.mem = mem; return all(s.n.ram[k] == v for k, v in mem.items())
