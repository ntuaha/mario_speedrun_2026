"""講解動畫: 在關鍵處暫停遊戲，用方框與箭頭連起畫面物件和記憶體。make_explain_video.py zh|en 聲音.wav 輸出.mp4 [預覽幀...]
黑箭頭 = 畫面物件對應的記憶體；紅箭頭 = 遊戲或 CPU 讀取、跳去的位置。"""
from cells_lib import *; import math
WAV, OUT, PREV = sys.argv[2], sys.argv[3], [int(x) for x in sys.argv[4:]]; FPS = 30; RED, BLK = (216, 24, 24), (17, 17, 17)
def crect(a):       # 記憶體格 → 畫面座標
    b = a & ~15; i = ROWS.index(b); y = GY + i * CH + (6 if i >= 4 else 0) + (6 if i >= 12 else 0); x = 856 + GX + (a & 15) * CW; return (x, y, x + CW, y + CH)
def grect(x, y, w, h): return (max(16, 16 + x * 2.5) - 4, 12 + y * 2.1875 - 4, min(656, 16 + (x + w) * 2.5) + 4, 12 + (y + h) * 2.1875 + 4)
def rects(k):       # 一個標的 → 方框們
    t = k[0]
    if t == "o": return [grect(*k[1:5])]
    if t == "c":
        a, b = k[1], k[2] if len(k) > 2 else k[1]; o = []
        while a <= b: e = min(b, a | 15); p, q = crect(a), crect(e); o.append((p[0], p[1], q[2], q[3])); a = e + 1
        return o
    if t == "s": return [(668, 10 + 107 * k[1], 838, 112 + 107 * k[1])]
    if t == "p": x = (14, 509)[k[1] - 1]; return [(x, 584, x + 329, 705)]
def ends(a, b):     # 箭頭起訖: 兩框中心連線與框邊的交點
    c = lambda r: ((r[0] + r[2]) / 2, (r[1] + r[3]) / 2); A, B = rects(a), rects(b); p, q = min(((c(x), c(y)) for x in A for y in B), key=lambda z: math.dist(*z)) if len(A) * len(B) > 1 else (c(A[0]), c(B[0]))
    ra = next(x for x in A if c(x) == p); rb = next(x for x in B if c(x) == q)
    def edge(r, s, t):
        dx, dy = t[0] - s[0], t[1] - s[1]; k = min(((r[2] - r[0]) / 2 + 3) / abs(dx) if dx else 9, ((r[3] - r[1]) / 2 + 3) / abs(dy) if dy else 9); return (s[0] + dx * min(k, .48), s[1] + dy * min(k, .48))
    return edge(ra, p, q), edge(rb, q, p)
def arrow(d, a, b, col, t, bend, Q):
    (x0, y0), (x1, y1) = ends(a, b); L = math.dist((x0, y0), (x1, y1)) or 1; mx, my = (x0 + x1) / 2 - (y1 - y0) * bend, (y0 + y1) / 2 + (x1 - x0) * bend
    P = [((1 - u) ** 2 * x0 + 2 * u * (1 - u) * mx + u * u * x1, (1 - u) ** 2 * y0 + 2 * u * (1 - u) * my + u * u * y1) for u in (i / 40 * t for i in range(41))]; h = 17
    ax, ay = P[-1]; k = next((p for p in reversed(P) if math.dist(p, P[-1]) >= h), P[0]); an = math.atan2(ay - k[1], ax - k[0]); base = (ax - h * math.cos(an), ay - h * math.sin(an)); body = [p for p in P if math.dist(p, P[-1]) >= h * .8] + [base]
    tri = lambda g: [(ax + g * math.cos(an), ay + g * math.sin(an))] + [(base[0] - g * .6 * math.cos(an) + s * (10 + g) * math.sin(an), base[1] - g * .6 * math.sin(an) - s * (10 + g) * math.cos(an)) for s in (1, -1)]
    S = lambda p: [(x * Q, y * Q) for x, y in p]
    if len(body) > 1: d.line(S(body), fill=(255, 255, 255, 255), width=12 * Q, joint="curve")
    d.polygon(S(tri(5)), fill=(255, 255, 255, 255))
    if len(body) > 1: d.line(S(body), fill=col + (255,), width=6 * Q, joint="curve")
    d.polygon(S(tri(0)), fill=col + (255,))
def overlay(im, anns, t):          # t: 最新一批標註的動畫進度 0..1
    Q = 2; o = Image.new("RGBA", (W * Q, Ht * Q), (0, 0, 0, 0)); d = ImageDraw.Draw(o)
    for new, z in anns:
        u = t if new else 1
        if z[0] == "box":
            col = RED if len(z) > 3 and z[3] else BLK; g = (1 - u) * 14
            for r in rects(z[1]): d.rounded_rectangle([v * Q for v in (r[0] - g - 2, r[1] - g - 2, r[2] + g + 2, r[3] + g + 2)], 8 * Q, outline=(255, 255, 255, 255), width=9 * Q); d.rounded_rectangle([v * Q for v in (r[0] - g, r[1] - g, r[2] + g, r[3] + g)], 7 * Q, outline=col + (255,), width=5 * Q)
    for new, z in anns:
        if z[0] in ("map", "read"): arrow(d, z[1], z[2], BLK if z[0] == "map" else RED, max(.04, min(1, (t if new else 1) * 1.1)), z[3] if len(z) > 3 else .12, Q)
    for new, z in anns:
        lab = z[2] if z[0] == "box" and len(z) > 2 else z[3] if z[0] == "chip" else None
        if not lab or (new and t < .5): continue
        f = F(21 * Q, True); w_ = d.textlength(lab, font=f); col = RED if z[0] == "chip" or (len(z) > 3 and z[3] is True) else BLK
        if z[0] == "box": r = rects(z[1])[0]; side = z[4] if len(z) > 4 else "t"; x = min(max((r[0] + r[2]) / 2 * Q - w_ / 2, 8 * Q), W * Q - w_ - 12 * Q); y = (r[1] - 40) * Q if side == "t" else (rects(z[1])[-1][3] + 8) * Q
        else: x, y = z[1] * Q - w_ / 2, z[2] * Q
        d.rounded_rectangle((x - 9 * Q, y, x + w_ + 9 * Q, y + 33 * Q), 6 * Q, fill=col + (255,), outline=(255, 255, 255, 255), width=2 * Q); d.text((x, y + 1 * Q), lab, font=f, fill=(255, 255, 255, 255))
    o = o.resize((W, Ht), Image.LANCZOS); im.paste(o, (0, 0), o); return im
def veil(im, focus):               # 沒講到的格子變淡
    v = Image.new("L", (W, Ht), 0); d = ImageDraw.Draw(v); d.rectangle((856 + GX, GY, 856 + GX + 16 * CW, 958), fill=150)
    for z in focus:
        for r in rects(z): d.rectangle((r[0], r[1], r[2] - 1, r[3] - 1), fill=0)
    if focus: im.paste(Image.new("RGB", (W, Ht), "#ffffff"), (0, 0), v)
    d = ImageDraw.Draw(im); d.rectangle((856, 6, 1915, 44), fill="#ffffff"); d.text((856, 8), T("記憶體（粗框 = 64 格清單）", "Memory (thick box = 64-cell list)"), font=F(24, True), fill=INK); t = T("黑箭頭 = 對應的記憶體　紅箭頭 = 讀取或跳躍", "black arrow = where it is stored   red arrow = read / jump"); f = F(18, True); d.text((GX + 16 * CW + 856 - d.textlength(t, font=f), 14), t, font=f, fill=INK); return im
O, Cc, St, P_ = (lambda *a: ("o",) + a), (lambda *a: ("c",) + a), (lambda k: ("s", k)), (lambda k: ("p", k))
B = lambda t, l=None, red=False, side="t": ("box", t, l, red, side)
# 每一拍: (秒, 中文, 英文, 標註們, 其他 {set: 改記憶體, clear: 清掉舊標註, calc: 左下算式, fill: 逐格填入})
def beats(f, S):
    if f == 3962: tm = O(207, 23, 26, 10); return [(3.5, "先看正常的情況：畫面上的 TIME 要從 400 變成 399", "First, a normal update: TIME on screen goes from 400 to 399", [B(tm, "TIME", side="b")], {}),
        (4, "遊戲在清單寫下「畫在哪裡、畫幾格」", "The game writes where to draw and how many cells", [B(Cc(0x301, 0x303), T("位置、長度", "where, length"), side="b"), ("map", tm, Cc(0x301), -.04)], {}), (4, "再放進要畫的三張圖：3、9、9", "Then the three pictures to draw: 3, 9, 9", [B(Cc(0x304, 0x306), T("要畫的圖", "pictures"), side="b"), ("map", tm, Cc(0x305), -.07)], {}), (4, "讀到 00 就結束，畫完後清空。這次只用 6 格，上限是 63 格", "00 ends the list, and it is emptied after drawing. Only 6 of 63 cells were used", [B(Cc(0x300)), B(Cc(0x307), T("結束", "end"), True, "b")], {})]
    if f == 4751: return [(5, "兩顆火球在同一幀打倒四個敵人，要同時更新四次分數", "Two fireballs defeat four enemies on one frame: four score updates at once", [B(O(x, 191, 15, 17), str(k + 1)) for k, x in ((2, 31), (0, 45), (1, 63), (3, 79))], {"calc": [T("每次得分 = 金幣數 5 格 + 分數 9 格 = 14 格", "Each award = coins 5 + score 9 = 14 cells")]})]
    if f == 4756:
        o = []; zs = ((38, 0x301), (60, 0x30f), (27, 0x31d), (72, 0x32b))
        for k, (x, a) in enumerate(zs): e, c = O(x, 177, 15, 17), Cc(a, a + 13); o.append((3, f"第 {k + 1} 個敵人的得分，占 14 格", f"Enemy {k + 1}'s award takes 14 cells", [B(e, str(k + 1)), B(c), ("map", e, c, -.1)], {"clear": 1, "calc": [T(f"已用 {14 * (k + 1)} 格", f"{14 * (k + 1)} cells used")]}))
        tm = O(207, 23, 26, 10); return o + [(3.5, "剛好計時器也要更新，再占 6 格", "The timer updates too: 6 more cells", [B(tm, "TIME", side="b"), B(Cc(0x339, 0x33e)), ("map", tm, Cc(0x339, 0x33e), -.12)], {"clear": 1, "calc": ["4 × 14 + 6 = 62"]}), (4, "清單 63 格用了 62 格，只剩最後一格 $033F", "62 of 63 cells are used. Only the last one, $033F, is left", [B(Cc(0x33f), T("只剩這格", "one left"), True, "b"), B(Cc(0x300))], {"clear": 1, "calc": ["4 × 14 + 6 = 62", "63 − 62 = 1"]})]
    if f == 4758: br = O(96, 144, 16, 16); return [(4, "瑪利歐頂碎這塊磚。要把它從畫面擦掉，得再寫 10 格", "Mario breaks this brick. Erasing it from the screen needs 10 more cells", [B(br, T("磚塊", "brick"))], {}), (4, "第 1 格寫進清單的最後一格 $033F", "The first one goes into the last cell of the list, $033F", [B(Cc(0x33f)), ("map", br, Cc(0x33f), -.12)], {}),
        (5, "遊戲沒有檢查清單滿了沒，第 2 格繼續寫到外面的 $0340", "The game never checks if the list is full, so the second lands outside, on $0340", [("read", Cc(0x33f), Cc(0x340), .05), B(Cc(0x340), T("超出清單", "outside the list"), True, "b")], {}), (6, "$0340 記的是「清單 2 已用幾格」，現在被寫成 48，也就是 72 格", "$0340 is the counter of list 2. It now says 48 in hex, meaning 72 cells used", [], {"calc": [T("$0340 原本 = 0", "$0340 was 0"), T("$0340 現在 = 48（十六進位）= 72 格", "$0340 is now 48 (hex) = 72 cells")]})]
    if f == 4760: col = O(245, 40, 11, 168); return [(5, "接著要準備右邊畫面外的下一欄地圖。正常會從 $0341 開始寫", "Next is the level column just off the right edge. It should start at $0341", [B(col, T("下一欄地圖", "next column"), side="b"), B(Cc(0x341)), ("map", col, Cc(0x341), -.08)], {}), (6, "但遊戲先讀 $0340，以為已經用了 72 格，就從 $0389 開始寫", "But it reads $0340 first, thinks 72 cells are used, and starts at $0389", [B(Cc(0x340), None, True), ("read", Cc(0x340), Cc(0x389), .12), B(Cc(0x389), T("從這裡開始寫", "starts here"), True)], {"clear": 1, "calc": ["$0341 + 48 = $0389"]}),
        (6, "整欄 26 張圖，一張一張蓋在別的資料上", "All 26 pictures of the column cover other data, one by one", [], {"fill": (0x389, 0x3a6)}), (7, "其中一張「空白天空」蓋到 $0398，那是藤蔓的數量。編號 24 = 36 條", "One of them, blank sky, lands on $0398: the number of vines. Hex 24 = 36 vines", [B(Cc(0x398), T("藤蔓數", "vine count"), True), ("read", Cc(0x398), St(1), .1), B(St(1), None, True)], {"clear": 1, "vine": 1, "calc": [T("空白天空的編號 = 24（十六進位）= 36", "Blank sky is picture 24 (hex) = 36")]})]
    if f == 4886: e = O(219, 170, 19, 11); return [(6, "打倒這個敵人時，得分數字的 X 座標 DD 留在 $0118，之後會用到", "This score number's X position, DD, stays at $0118. It is needed later", [B(e, "X = DD"), B(Cc(0x118)), ("map", e, Cc(0x118), .12)], {})]
    if f == 4914: a, b = O(155, 80, 16, 16), O(155, 144, 16, 16); return [(6, "剛才那欄圖沒有畫到螢幕上，所以這兩塊磚只剩一半", "That misplaced column never reached the screen, so these two blocks are half-drawn", [B(a), B(b), B(Cc(0x389, 0x3a5)), ("map", a, Cc(0x390, 0x39f), -.1), ("map", b, Cc(0x390, 0x39f), .02)], {})]
    if f == 5000: e = O(27, 170, 18, 11); return [(6, "再打倒一個，得分數字的 X 座標 1D 留在 $0117", "Another one: this score number's X position, 1D, stays at $0117", [B(e, "X = 1D"), B(Cc(0x117)), ("map", e, Cc(0x117), .1)], {})]
    if f == 5156: q = [(O(53, 92, 9, 16), 0x99), (O(31, 111, 16, 9), 0x9a), (O(0, 101, 14, 9), 0x9b)]; return [(8, "撞三個金幣磚。金幣和得分數字的 X 座標存在 $0099 到 $009B，會隨畫面捲動改變", "Three coin blocks: the coins' X positions sit at $0099-$009B and shift as the screen scrolls", [z for o, a in q for z in (B(o), ("map", o, Cc(a), .06))] + [B(Cc(0x99, 0x9b))], {})]
    if f == 5191: return [(6, "座標停在 6C 4A 1F。如果 CPU 執行到這裡，它剛好是一條「跳躍」指令", "They stop at 6C 4A 1F. If the CPU ever runs this, it is a jump instruction", [B(Cc(0x99, 0x9b), "JMP ($1F4A)", True)], {"calc": ["6C 4A 1F = JMP ($1F4A)"]}), (6, "跳去哪裡？看 $1F4A 記的位址，也就是兩支手把正在按的鍵", "Where to? The address at $1F4A, which is the buttons held on both controllers", [("read", Cc(0x99), P_(2), .08), ("read", P_(2), P_(1), 0), B(P_(1), None, True), B(P_(2), None, True)], {"calc": ["6C 4A 1F = JMP ($1F4A)", T("$1F4A = 1P 的按鍵，$1F4B = 2P 的按鍵", "$1F4A = controller 1, $1F4B = controller 2")]})]
    if f == 5312: v, fb = O(0, 80, 9, 16), O(226, 192, 12, 13); return [(5, "瑪利歐撞到藤蔓磚，長出一條真的藤蔓：36 + 1 = 37", "Mario hits the vine block and a real vine appears: 36 + 1 = 37", [B(v, T("藤蔓磚", "vine block")), B(Cc(0x398)), ("map", v, Cc(0x398), -.1)], {}), (5, "同一瞬間，火球飛到畫面 X = E7，記在 $03AF", "At the same moment the fireball is at screen X = E7, stored at $03AF", [B(fb, "X = E7"), B(Cc(0x3af)), ("map", fb, Cc(0x3af), -.06)], {"clear": 1}), (5, "1P 按 A + Select，2P 按 A + 左。這兩組按鍵等一下會變成位址", "P1 holds A + Select, P2 holds A + Left. These will become an address", [B(P_(1)), B(P_(2))], {"clear": 1, "calc": ["2P = 82, 1P = A0  →  $82A0"]})]
    if f == 5313:
        r = S["k0"]; o = [(5, "遊戲要清除 37 條藤蔓。編號表只有 3 格，卻從第 37 格往回讀", "The game erases 37 vines. The table has 3 entries, but it reads back from entry 37", [B(Cc(0x39a, 0x39c), T("真正的表格", "the real table")), B(Cc(0x3be), T("從這裡讀", "starts here"), True)], {})]; log = []
        why = {0x3b8: (O(0, 90, 13, 30), "瑪利歐的 Y 座標", "Mario's Y"), 0x3b2: (None, "舊磚塊的 X 座標", "an old block's X")}
        for k in range(0x24, 0x15, -1):
            a = 0x39a + k; v = int(r[a]); w_ = why.get(a); log = log + [f"${a:04X} = {v:02X}  →  " + T("0 寫到 ", "0 written to ") + f"${0x110 + v:04X}"]
            if a == 0x3b2: o.append((7, "讀到 CA 時，0 剛好寫到地圖資料的指標：之後遊戲會把記憶體當地圖讀", "Entry CA happens to zero part of the level pointer: later, RAM is read as level data", [B(Cc(a), "CA", True), ("read", Cc(a), St(2), .1), B(St(2), None, True)], {"clear": 1, "set": {0xe8: 0}, "calc": log + ["$001E + CA = $00E8"]}))
            else: o.append((3 if w_ else .45, w_ and f"它把{w_[1]}也當成藤蔓編號" or "每讀一格，就把那個值當成藤蔓編號，再把 0 寫到對應的位置", w_ and f"{w_[2]} is taken as a vine number too" or "Each value is taken as a vine number, and zeros are written to matching places", [B(Cc(a), None, True)] + ([B(w_[0]), ("map", w_[0], Cc(a), -.08)] if w_ else []), {"clear": 1, "calc": log}))
        fb = O(226, 192, 12, 13); J = "JMP ($1F4A)"
        return o + [(6, "讀到 $03AF：這是火球的 X 座標 E7", "It reaches $03AF: the fireball's X position, E7", [B(Cc(0x3af), "E7", True), B(fb, T("火球", "fireball")), ("map", fb, Cc(0x3af), -.06)], {"clear": 1, "calc": ["$03AF = E7"]}), (7, "0 要寫到 $0110 + E7 = $01F7。那裡是堆疊，記著「做完要回到哪裡」", "The zero goes to $0110 + E7 = $01F7: the stack, which holds where to return to", [("read", Cc(0x3af), Cc(0x1f7), .12), B(Cc(0x1f6, 0x1f7), T("返回位址 $B98F", "return to $B98F"), True)], {"clear": 1, "keep": Cc(0x3af), "calc": ["$0110 + E7 = $01F7", T("返回位址 = $B98F", "Return address = $B98F")]}),
            (6, "B9 變成 00，返回位址變成 $008F", "B9 becomes 00, so the return address becomes $008F", [B(Cc(0x1f6, 0x1f7), T("變成 $008F", "now $008F"), True)], {"clear": 1, "set": {0x1f7: 0}, "calc": ["$0110 + E7 = $01F7", "$B98F  →  $008F"]}), (7, "CPU 做完要返回，卻跳到 $0090。這裡是物件座標，不是程式：ACE 發生了", "The CPU returns to $0090 instead. These are object positions, not code: this is the ACE", [("read", Cc(0x1f7), Cc(0x90), -.12), B(Cc(0x90, 0x91), T("CPU 在這裡", "CPU is here"), True)], {"calc": ["$008F + 1 = $0090"]}),
            (5, "它把 50 07 當成指令：往前跳 7 格，到 $0099", "It runs 50 07 as an instruction: skip ahead 7, to $0099", [B(Cc(0x90, 0x91), None, True), ("read", Cc(0x91), Cc(0x99), -.16), B(Cc(0x99, 0x9b), J, True)], {"clear": 1, "calc": ["50 07 = BVC +7  →  $0099"]}), (6, "執行到事先擺好的指令：跳到兩支手把組成的位址 $82A0", "It runs the prepared instruction: jump to the address made by the controllers, $82A0", [B(Cc(0x99, 0x9b), J, True), ("read", Cc(0x99), P_(2), .08), ("read", P_(2), P_(1), 0), B(P_(1), None, True), B(P_(2), None, True)], {"clear": 1, "calc": ["2P = 82, 1P = A0  →  $82A0"]}),
            (7, "$82A0 是遊戲自己的選關程式，它把世界改成 8", "$82A0 is the game's own world-select code. It sets the world to 8", [B(P_(1), None, True), B(P_(2), None, True), ("read", P_(2), St(3), .1), B(St(3), None, True)], {"clear": 1, "set": {0x75f: 7}, "calc": [T("$82A0：選關程式，世界 = 8", "$82A0: world select, world = 8")]})]
    if f == 5533: fb = O(69, 141, 13, 13); J = "JMP ($1F4A)"; return [(6, "地圖指標壞了，遊戲把 $0117 的得分座標 1D DD 當成地圖物件", "The level pointer is broken, so the score positions 1D DD at $0117 are read as a level object", [B(St(2), None, True), ("read", St(2), Cc(0x117, 0x118), .08), B(Cc(0x117, 0x118), "1D DD", True)], {}), (6, "1D DD 算出不存在的物件編號 3F，CPU 跳到 $04C9", "1D DD gives object number 3F, which does not exist, and the CPU jumps to $04C9", [B(Cc(0x117, 0x118), "3F", True), ("read", Cc(0x118), Cc(0x4c9), -.16), B(Cc(0x4c9), T("CPU 在這裡", "CPU is here"), True, "b")], {"clear": 1, "calc": ["1D DD  →  3F  →  $04C9"]}),
        (7, "這一段存的是火球的碰撞框：左 44、上 91、右 4C、下 99", "This part holds the fireball's hitbox: left 44, top 91, right 4C, bottom 99", [B(fb, T("火球", "fireball")), B(Cc(0x4cc, 0x4cf)), ("map", fb, Cc(0x4cc, 0x4cf), .06)], {"clear": 1, "calc": [T("碰撞框 = 44 91 4C 99", "Hitbox = 44 91 4C 99")]}), (6, "CPU 一路執行到 4C 99 00，剛好是「跳到 $0099」", "The CPU runs on to 4C 99 00, which happens to mean jump to $0099", [B(Cc(0x4ce, 0x4cf), "JMP $0099", True), ("read", Cc(0x4ce), Cc(0x99), .12), B(Cc(0x99, 0x9b), J, True)], {"clear": 1, "calc": ["4C 99 00 = JMP $0099"]}),
        (6, "又是同一條手把指令。這次 1P 按 A + B + Select + 右，2P 按 A + 左", "The same controller instruction. Now P1 holds A + B + Select + Right, P2 A + Left", [B(Cc(0x99, 0x9b), J, True), ("read", Cc(0x99), P_(2), .08), ("read", P_(2), P_(1), 0), B(P_(1), None, True), B(P_(2), None, True)], {"clear": 1, "calc": ["2P = 82, 1P = E1  →  $82E1"]}), (8, "$82E1 會把遊戲模式加 1：從遊戲中變成勝利。世界是 8，所以播放結局", "$82E1 adds 1 to the game mode: playing becomes victory. World is 8, so the ending plays", [B(P_(1), None, True), B(P_(2), None, True), ("read", P_(2), St(4), .08), B(St(4), None, True)], {"clear": 1, "set": {0x770: 2}, "calc": [T("模式 1 + 1 = 2（勝利）", "Mode 1 + 1 = 2 (victory)")]})]
CAP = [(3937, "2-1 開始", "World 2-1 begins"), (3963, "繼續遊戲：接下來要拿火焰花", "Playing on: next, the fire flower"), (4560, "把四個敵人引到一起", "Luring four enemies together"), (4761, "藤蔓數已經壞了，但遊戲看起來還正常", "The vine count is corrupted, yet the game looks normal"), (5001, "接著撞金幣磚", "Next, the coin blocks"), (5192, "丟出火球，再走向藤蔓磚", "Throw a fireball, then head for the vine block"), (5314, "世界變成 8，再等一次跳躍的機會", "World is now 8. Waiting for the second jump"), (5534, "模式是勝利、世界是 8，播放完整結局", "Victory mode in World 8: the full ending plays")]
SC = {3962, 4751, 4756, 4758, 4760, 4886, 4914, 5000, 5156, 5191, 5312, 5313, 5533}; SLOW = lambda f: 4 if 4744 <= f <= 4762 or 5305 <= f <= 5312 or 5526 <= f <= 5532 else 1
RANGE = lambda f: 3937 <= f <= 5640 or 6880 <= f <= 6985
def comp(L_, G_, c): im = Image.new("RGB", (W, Ht), "#ffffff"); im.paste(L_, (0, 0)); im.paste(G_, (856, 0)); im.paste(c, (0, PH)); return im
n = Nes(); cur = ""; tl = []; gk = None; keep4760 = np.zeros(0x800, np.uint8); tick = 0; pr = None; C1, C2 = T("清單裡有什麼", "What is queued"), T("計算", "The numbers")
if not PREV: ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{Ht}", "-r", str(FPS), "-i", "-", "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p", "-c:v", "libx264", "-profile:v", "high", "-level", "4.0", "-preset", "medium", "-crf", "23", "-g", "60", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv", OUT + ".v.mp4"], stdin=subprocess.PIPE)
for f in range(2, 6986):
    S = {"k0": n.snap(*m[f], 0xc998, 0x05)} if f == 5313 else {"k0": n.snap(*m[f], 0x4c9)} if f == 5533 else {}
    n.frame(*m[f])
    for s, z, e in CAP: cur = T(z, e) if s == f else cur
    r = n.ram.copy(); pp = n.ppu().copy()
    if not RANGE(f) or (PREV and f not in PREV): pr = r; continue
    g = Image.fromarray(MES[n.img()]).resize((1280, 960), 0).resize((640, 525), Image.BOX); p = m[5312] if f == 5313 else m[f]
    if f == 4760: keep4760 = r.copy()
    if f in SC:
        rr = (S["k0"] if S else pr if f == 4760 else r).copy(); live = []; calc = []; full = r; mode = None; count = 0
        for j, (sec, z, e, new, op) in enumerate(beats(f, S)):
            live = [x for x in live if "keep" in op and x[1] == op["keep"]] if op.get("clear") else live
            for a, v in op.get("set", {}).items(): rr[a] = v
            calc = op.get("calc", calc); N = max(1, round(sec * FPS)); foc = [q for x in live + new for q in x[1:3] if isinstance(q, tuple) and q[0] == "c"]; gf = 4759 if f == 4760 else f
            if op.get("vine"): rr = full.copy(); gf = f
            def base(k=None):
                q = rr; ov = None
                if k is not None: q = rr.copy(); q[0x389:k] = full[0x389:k]; q[0x340] = 0x48
                G = grid(q, pp, gf)[0]
                if k is not None or (f == 4914):
                    E = {}; parse(full if k is not None else q, 0x389, 0x3a7, pp, E); d0 = GX
                    for a in range(0x389, k if k is not None else 0x3a6):
                        if k is None and q[a] != keep4760[a]: continue
                        x = crect(a); G.paste(cell(a, int(q[a]), E.get(a), 3, pp), (x[0] - 856, x[1]))
                im = comp(left(g, q, p, f, C2, calc), G, capbar(T(z, e), f)); fo = foc + ([Cc(0x389, max(0x389, k - 1))] if k else []) + ([Cc(0x389, 0x3a5)] if f == 4914 else []); return veil(im, fo)
            if "fill" in op:
                a, b = op["fill"]; k = a
                for q in range(N):
                    c = min(b, a + 1 + int(q / (N * .7) * (b - a)))
                    if c != k: k = c; raw = overlay(base(c), [(0, B(Cc(c - 1), None, True))], 1).tobytes()
                    if PREV: raw = None; base(b).save(f"{OUT}_{f}_{j}.png"); break
                    ff.stdin.write(raw)
                tl.append((f, N, True)); continue
            bs = base(); A = [(0, x) for x in live] + [(1, x) for x in new]; an = min(N, 14 if sec > 1 else 1)
            if PREV: overlay(bs, A, 1).save(f"{OUT}_{f}_{j}.png"); live += new; continue
            for q in range(1, an + 1): u = q / an; raw = overlay(bs.copy(), A, 1 - (1 - u) ** 2).tobytes(); ff.stdin.write(raw)
            for q in range(N - an): ff.stdin.write(raw)
            tl.append((f, N, True)); live += new
        gk = None; pr = r; continue
    pr = r; k2 = SLOW(f) if f < 6985 else 8 * 15
    if k2 == 1: tick += 1; k2 = tick & 1; sil = False
    else: k2 //= 2; sil = True
    tl.append((f, k2, sil))
    if not k2 and not PREV: continue
    G, names = grid(r, pp, f); b = comp(left(g, r, p, f, C1, [" · ".join(x[0] for x in names)] if names else [T("（空的）", "(empty)")]), G, capbar(cur, f))
    if PREV: b.save(f"{OUT}_{f}.png"); continue
    raw = b.tobytes()
    for z in range(k2): ff.stdin.write(raw)
if PREV: sys.exit()
ff.stdin.close(); ff.wait(); w = wave.open(WAV); sr = w.getframerate(); A = np.frombuffer(w.readframes(w.getnframes()), np.int16).reshape(-1, w.getnchannels()).astype(np.float32); spf, o = sr / 60.0988139, sr // FPS; buf = []; i = 0
while i < len(tl):
    if tl[i][2]: buf.append(np.zeros((tl[i][1] * o, A.shape[1]), np.float32)); i += 1; continue
    j = i + 1
    while j < len(tl) and not tl[j][2] and tl[j][0] == tl[j - 1][0] + 1: j += 1
    N = sum(x[1] for x in tl[i:j]) * o
    if N: t = np.clip(np.linspace(0, (j - i) * spf, N) + (tl[i][0] - 1) * spf, 0, len(A) - 2); b = t.astype(int); q = (t - b)[:, None]; seg = A[b] * (1 - q) + A[b + 1] * q; e = min(400, len(seg) // 2); ramp = np.linspace(0, 1, e)[:, None]; seg[:e] *= ramp; seg[-e:] *= ramp[::-1]; buf.append(seg)
    i = j
x = np.clip(np.concatenate(buf) * 2.2, -32000, 32000).astype(np.int16); z = wave.open(OUT + ".wav", "wb"); z.setnchannels(A.shape[1]); z.setsampwidth(2); z.setframerate(sr); z.writeframes(x.tobytes()); z.close()
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", OUT + ".v.mp4", "-i", OUT + ".wav", "-c:v", "copy", "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", OUT], check=True); tt = 0
for f, k, s in tl:
    if f in SC and (not hasattr(sys, "_l") or sys._l != f): print(f, round(tt / FPS, 1)); sys._l = f
    tt += k
print("秒", tt / FPS)
