"""為什麼是 2-1: 讀 emu/levels 的輸出，列出每一關的必要條件。why21.py levels.txt"""
import sys, os
rom = open(os.environ["SMB1_ROM"], "rb").read()[16:]; L = []
for l in open(sys.argv[1]):
    t = l.split()
    if t[0] == "L": L.append((int(t[1]), int(t[2]), int(t[4]), int(t[5], 16), int(t[6], 16), []))
    else: L[-1][5].append((int(t[1]), [int(x, 16) for x in t[2:]]))
def enemies(p):       # 敵人資料 → [(欄, 編號)]
    p -= 0x8000; pg = 0; o = []
    while rom[p] != 0xff:
        a, b = rom[p], rom[p + 1]; r = a & 15
        if r == 15: pg = b & 63; p += 2; continue
        if b & 128: pg += 1
        if r == 14: p += 3; continue
        i = b & 63; n = {0x37: 2, 0x38: 3, 0x39: 2, 0x3a: 3, 0x3b: 2, 0x3c: 3, 0x3d: 2, 0x3e: 3}.get(i, 1); x = pg * 16 + (a >> 4)
        if i < 0x15 or i >= 0x37: o += [(x + 1.5 * k, i) for k in range(n)]
        p += 2
    return o
NAMES = {1: "1-2 3 4 5"}
for w, a, n, ptr, ep, M in L:
    E = [] if n >= 600 else enemies(ep); T = [m for _, m in M]; f = lambda s, lo=0, hi=9999: [(x, r) for x in range(lo, min(hi, n)) for r in range(13) if T[x][r] in s]
    vine = f((0x56, 0x5b)); note = "過場" if n >= 600 else ""
    print(f"{w} 區域{a} 欄數{n} 地圖${ptr:04X} 敵人{len(E)} 藤蔓磚{vine} {note}")
    for vx, vr in vine[:1]:
        br = [(x, r) for x, r in f((0x51, 0x52), 0, vx) if r % 4 == 3 and x % 16 <= 11]; coin = f((0xc0, 0x58, 0x5d), 0, vx); near = [(x, r) for x, r in br if vx - x < 60]
        q = [sum(x - 14 <= ex <= x + 3 for ex, _ in E) for x, r in br]
        print(f"   可用磚 {len(br)} 塊；附近同畫面敵人最多 {max(q, default=0)}；金幣磚 {len(coin)}；藤蔓磚時地圖讀到第 {M[min(vx + 10, n - 1)][0]} byte；指標低位+位移 = ${(ptr & 255) + M[min(vx + 10, n - 1)][0]:03X}")
        print("     ", sorted(((c, b) for b, c in zip(br, q)), reverse=True)[:5], "金幣", coin[-6:])
