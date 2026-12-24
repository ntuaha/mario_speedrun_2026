"""verify.py 輸入檔: 從開機重播，和 60 fps 影片逐格比對。每格允許 ±1 幀 (影片有重複/漏幀)。"""
import sys; from nes import *; src = open(H + "scripts/cmp.py").read(); a = src.index("MES = np.array"); exec(src[a:src.index("\n", a)])
v = np.load(H + "data/v60.npy", mmap_mode="r"); m = [tuple(int(x, 16) for x in l.split()) for l in open(sys.argv[1])]; n = Nes(); im = {}; bad = []; tot = 0; exact = 0; p = None
def d(g, k): return int((np.abs(g - v[k]).sum(2) > 150)[:232].sum())
for i in range(2, len(m)):
    n.frame(*m[i]); im[i] = MES[n.img()].astype(int); im.pop(i - 6, None); r = n.ram; q = (int(r[0x770]), int(r[0x772]), int(r[0x75f]), int(r[0x75c]))
    if q != p: print("  幀", i, "模式/工作/世界/關", (q[0], q[1], q[2] + 1, q[3] + 1)); p = q
    j = i - 1; k = round((j - 33) / 1.0016472)
    if j < 33 or k >= len(v) or int(33.5 + 1.0016472 * k) != j: continue
    tot += 1; b = min(d(im[x], k) for x in (j - 1, j, j + 1) if x in im); exact += b == 0
    if b > 60: bad.append((k, j, b))
print("比對", tot, "格；完全相同", exact, "；差異 >60 像素", len(bad)); print(bad[:60])
