"""正常玩 1-1: 走、跳、踩敵人、頂出蘑菇、變大。搜尋一組按鍵並存成 data/demo11.txt (每幀: p1 p2)，並列出關鍵幀。"""
from nes import *; import itertools
n = Nes(); log = [(0, 0), (0, 0)]; R, A = 1, 0x80; S = lambda: n.b.raw; L_ = lambda s: C.memmove(n.b, s, len(s)); X = lambda: int(n.ram[0x6d]) * 256 + int(n.ram[0x86])
def go(p, k=1):
    for _ in range(k): n.frame(p); log.append((p, 0))
go(0, 40); go(0x10, 4)
while n.ram[0xe] != 8 or n.ram[0x770] != 1 or n.ram[0x772] != 3: go(0)
print("可操作", len(log), "x", X()); go(0, 60); print("走", len(log)); go(R, 70); print("停", len(log), "x", X()); go(0, 50); print("跳", len(log)); go(A, 22); go(0, 50)
s0, l0 = S(), len(log)
def tryall(gen, ok):      # gen: 一串 [(按鍵, 幀數)...]
    for seq in gen:
        L_(s0); del log[l0:]
        for p, k in seq:
            go(p, k)
        if ok(): return seq
gen = ([(R, w), (R | A, h), (R, 45 - h)] for w in range(0, 260, 3) for h in (6, 12, 18))
st = lambda: any(n.ram[0x1e + i] == 4 and n.ram[0x16 + i] == 6 for i in range(5)) and n.ram[0xe] == 8
q = tryall(gen, st); assert q; f0 = l0; print("踩", q, l0 + q[0][1], "x", X()); go(0, 40); s0, l0 = S(), len(log); x0 = X(); print("x", x0)
left = x0 > 336; d = 2 if left else 1
def g2():
    for w in range(0, 200, 2):
        for h in (24, 30): yield [(d, w), (0, 30), (A, h), (0, 60 - h)]
q = tryall(g2(), lambda: n.ram[0x23 - 7 + 5 + 0] == 0x2e or any(n.ram[0x16 + i] == 0x2e for i in range(6))); assert q; j = l0 + q[0][1] + 30; print("頂磚 起跳", j, q, "x", X()); s0, l0 = S(), len(log)
def g3():
    for a in range(0, 160, 6):
        for w in range(20, 200, 6): yield [(0, a), (1, w)]
        for w in range(20, 120, 8): yield [(0, a), (2, w)]
def ok3(): return n.ram[0x756] == 1
q = tryall(g3(), ok3); assert q; print("吃到", len(log), q); go(0, 150); print("尾", len(log), "狀態", n.ram[0x756], "大小", n.ram[0x754], "子程式", n.ram[0xe])
open(H + "data/demo11.txt", "w").write("".join(f"{a:02x} {b:02x}\n" for a, b in log))
