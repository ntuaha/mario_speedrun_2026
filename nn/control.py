"""對照組：同樣的載入器，改掉網路的一部分，看 1-1 走多遠。也測試不同的開始時機與別的關卡。"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from build import *
import contextlib, io
def run(g, wait=0, maxf=3600, poke=None):
    with contextlib.redirect_stdout(io.StringIO()): out, I = build(g)
    j = I['typed'] - 1; out = out[:j] + [(0x0c, 0)] * wait + out[j:]      # 在跳進載入器之前多等幾幀 (不能插在資料中間)
    n = Nes(); best = 0; jumps = 0; pa = 0
    for a, b in out[2:]: n.frame(a, b)
    if poke: poke(n)
    w0 = None
    for k in range(maxf):
        n.frame(0, 0); r = n.ram
        if r[0x772] == 3 and r[0xe] == 8 and r[0x770] == 0x39:
            best = max(best, int(r[0x6d]) * 256 + int(r[0x86])); q = int(r[0x6fc]) >> 7; jumps += q and not pa; pa = q
        if r[0xe] == 4: return f"過關 x={best} 跳{jumps}次 {k} 幀"
        if r[0xe] == 11 or r[0xb5] > 1 and r[0x772] == 3: return f"死亡 x={best} 跳{jumps}次"
    return f"卡住 x={best} 跳{jumps}次"
if __name__ == "__main__":
    g = json.load(open(sys.argv[1])); z = lambda **k: {**g, **k}
    print("原網路", run(g)); print("權重全 0", run(z(w=[0] * 4, we=0, wr=0, wa=0))); print("拿掉地圖輸入", run(z(w=[0] * 4))); print("拿掉敵人輸入", run(z(we=0))); print("拿掉上升", run(z(wr=0))); print("拿掉空中", run(z(wa=0)))
    for i in range(4): print("拿掉第", i + 1, "個地圖輸入", run(z(w=[0 if j == i else v for j, v in enumerate(g["w"])])))
    r = [run(g, w) for w in range(0, 40, 2)]; print("20 種開始時機過關", sum("過關" in x for x in r), sorted(set(r))[:4])
