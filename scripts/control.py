from nes import *
m = [tuple(int(x, 16) for x in l.split()) for l in open(H + "data/final.txt")]
def run(name, edit):
    k = [list(x) for x in m[:5600]]; edit(k); n = Nes(); o = []; 
    for i in range(2, 5600):
        n.frame(*k[i]); r = n.ram
        if i == 4760: o.append(f"藤蔓數=${r[0x398]:02X}")
        if i == 5312: o.append(f"5312 藤蔓數=${r[0x398]:02X} 火球X=${r[0x3af]:02X}")
        if i in (5313, 5533): o.append(f"{i} 模式{r[0x770]} 世界{r[0x75f]+1}")
    o.append(f"5599 模式{n.ram[0x770]} 世界{n.ram[0x75f]+1}"); print(name, "→", "；".join(o))
def s(f, a=None, b=None):
    def e(k):
        for i in f:
            if a is not None: k[i][0] = a
            if b is not None: k[i][1] = b
    return e
run("原始", lambda k: None)
run("第一次不按 2P", s([5312], b=0)); run("第一次 1P 不按", s([5312], a=0))
run("5312 按 B 多丟一顆火球 (1P=E0)", s([5312], a=0xe0))
run("頂磚晚一幀 (起跳延後)", lambda k: k.insert(4753, [0, 0]))
run("第二次不按 2P", s(range(5530, 5534), b=0)); run("第二次 1P 維持原方向 (41)", s(range(5530, 5534), a=0x41))
print("第二次按鍵的幀:", [(i, "%02x %02x" % tuple(m[i])) for i in range(5528, 5536)])
print("有用到 2P 的幀:", [i for i, x in enumerate(m) if x[1]])
