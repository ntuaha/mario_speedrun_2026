"""講解動畫: 在關鍵處暫停遊戲，用方框、箭頭、圖卡連起畫面物件、資料區與程式區。
make_explain_video.py zh|en 聲音.wav 輸出.mp4 [預覽幀...]
黑 = 畫面物件對應的位置；藍 = 讀寫資料；紅 = CPU 執行位置移動。"""
from cells_lib import *; import math
WAV, OUT, PREV = sys.argv[2], sys.argv[3], [int(x) for x in sys.argv[4:]]; FPS = 30; COL = {"k": BLK, "b": BLUE, "r": RED}
def crect(a): b = a & ~15; x = 856 + GX + (a & 15) * CW; y = ytop(ROWS.index(b)); return (x, y, x + CW, y + CH)
def rects(k):
    t = k[0]
    if t == "o": x, y, w, h = k[1:5]; return [(max(16, 16 + x * 2.5) - 4, 12 + y * 2.1875 - 4, min(656, 16 + (x + w) * 2.5) + 4, 12 + (y + h) * 2.1875 + 4)]
    if t == "c":
        a, b = k[1], k[2] if len(k) > 2 else k[1]; o = []
        while a <= b: e = min(b, a | 15); p, q = crect(a), crect(e); o.append((p[0], p[1], q[2], q[3])); a = e + 1
        return o
    if t == "s": return [(668, 10 + 107 * k[1], 838, 112 + 107 * k[1])]
    if t == "p": x = (14, 509)[k[1] - 1]; return [(x, 582, x + 329, 697)]
    if t == "g": return [(948, 46, 1914, 950)]
    if t == "rom": return [(16, 706, 420, 952)] if k[1] < 0 else [(24, 764 + 36 * k[1], 412, 797 + 36 * k[1])]
def ends(a, b):
    c = lambda r: ((r[0] + r[2]) / 2, (r[1] + r[3]) / 2); A, B_ = rects(a), rects(b); ra, rb = min(((x, y) for x in A for y in B_), key=lambda z: math.dist(c(z[0]), c(z[1]))); p, q = c(ra), c(rb)
    def edge(r, s, t): dx, dy = t[0] - s[0], t[1] - s[1]; k = min(((r[2] - r[0]) / 2 + 3) / abs(dx) if dx else 9, ((r[3] - r[1]) / 2 + 3) / abs(dy) if dy else 9); return (s[0] + dx * min(k, .48), s[1] + dy * min(k, .48))
    return edge(ra, p, q), edge(rb, q, p)
def arrow(d, a, b, col, t, bend, Q):
    (x0, y0), (x1, y1) = ends(a, b); mx, my = (x0 + x1) / 2 - (y1 - y0) * bend, (y0 + y1) / 2 + (x1 - x0) * bend; h = 17
    P = [((1 - u) ** 2 * x0 + 2 * u * (1 - u) * mx + u * u * x1, (1 - u) ** 2 * y0 + 2 * u * (1 - u) * my + u * u * y1) for u in (i / 40 * t for i in range(41))]; ax, ay = P[-1]
    k = next((p for p in reversed(P) if math.dist(p, P[-1]) >= h), P[0]); an = math.atan2(ay - k[1], ax - k[0]); base = (ax - h * math.cos(an), ay - h * math.sin(an)); body = [p for p in P if math.dist(p, P[-1]) >= h * .8] + [base]
    tri = lambda g: [(ax + g * math.cos(an), ay + g * math.sin(an))] + [(base[0] - g * .6 * math.cos(an) + s * (10 + g) * math.sin(an), base[1] - g * .6 * math.sin(an) - s * (10 + g) * math.cos(an)) for s in (1, -1)]; S = lambda p: [(x * Q, y * Q) for x, y in p]
    if len(body) > 1: d.line(S(body), fill=(255, 255, 255, 255), width=12 * Q, joint="curve")
    d.polygon(S(tri(5)), fill=(255, 255, 255, 255))
    if len(body) > 1: d.line(S(body), fill=col + (255,), width=6 * Q, joint="curve")
    d.polygon(S(tri(0)), fill=col + (255,))
def card(o, d, z, Q, pp):          # 圖卡: 兩格成一組 / 指令拆解 / 放大圖 / 文字
    k, x, y = z[:3]; tx = lambda s, X, Y_, f, c=BLK: d.text((X * Q, Y_ * Q), s, font=f, fill=c + (255,)); tw = lambda s, f: d.textlength(s, font=f) / Q; f1, f2, f3 = F(20 * Q, True), F(17 * Q), F(34 * Q, True, True)
    def frame(w, h, col, title): d.rounded_rectangle([v * Q for v in (x - 4, y - 4, x + w + 4, y + h + 4)], 12 * Q, fill=(255, 255, 255, 255)); d.rounded_rectangle([v * Q for v in (x, y, x + w, y + h)], 10 * Q, fill=(255, 255, 255, 255), outline=col + (255,), width=3 * Q); d.rectangle([v * Q for v in (x + 2, y + 2, x + w - 2, y + 34)], fill=col + (255,)); tx(title, x + 14, y + 3, f1, (255, 255, 255))
    def byte(v, X, Y_, col, w=74): d.rectangle([q * Q for q in (X, Y_, X + w, Y_ + 50)], fill=(255, 255, 255, 255), outline=col + (255,), width=3 * Q); s = f"{v:02X}"; tx(s, X + w / 2 - tw(s, f3) / 2, Y_ + 4, f3, col)
    def arr(X0, X1, Y_, col): d.line([X0 * Q, Y_ * Q, (X1 - 10) * Q, Y_ * Q], fill=col + (255,), width=5 * Q); d.polygon([(X1 * Q, Y_ * Q), ((X1 - 14) * Q, (Y_ - 9) * Q), ((X1 - 14) * Q, (Y_ + 9) * Q)], fill=col + (255,))
    if k == "endian":              # (_, x, y, 低, 高, 結果說明)
        lo, hi, note = z[3:6]; frame(600, 156, BLUE, T("兩格組成一個位址：先讀右邊，再讀左邊", "Two cells make one address: read right, then left"))
        for v, X, a, b in ((lo, x + 24, T("低位", "low"), T("② 後讀", "2nd")), (hi, x + 118, T("高位", "high"), T("① 先讀", "1st"))): tx(a, X + 37 - tw(a, f2) / 2, y + 38, f2, (92, 92, 88)); byte(v, X, y + 62, BLUE); tx(b, X + 37 - tw(b, f2) / 2, y + 116, f2, BLUE)
        arr(x + 206, x + 262, y + 87, BLUE); tx(f"${hi:02X}{lo:02X}", x + 276, y + 58, F(42 * Q, True, True), BLUE); tx(note, x + 276, y + 114, F(19 * Q), BLK)
    if k == "op":                  # (_, x, y, 標題, [(bytes, 說明, 色)], 結論)
        title, bl, res = z[3:6]; w = 40 + sum(len(b) * 78 + max(0, tw(s, F(18 * Q)) - len(b) * 78) + 26 for b, s, c in bl); w = max(w, tw(res, f1) + 32, tw(title, f1) + 32); frame(w, 162, RED, title); X = x + 20
        for b, s, c in bl:
            for i, v in enumerate(b): byte(v, X + i * 78, y + 44, COL[c])
            tx(s, X, y + 98, F(18 * Q), COL[c]); X += max(len(b) * 78, tw(s, F(18 * Q))) + 26
        tx(res, x + 16, y + 127, f1)
    if k == "pic":                 # (_, x, y, [圖塊], 屬性, 標題, 文字)
        ts, at, title, s = z[3:7]; sq = len(ts) == 4; n_ = 1 if sq else len(ts); w = max(40 + n_ * 92 + tw(s, f1) + 10, tw(title, f1) + 32); frame(w, 138, BLK, title)
        if sq: [o.paste(tile(t, at, pp, 40 * Q).convert("RGBA"), (int((x + 20 + i % 2 * 40) * Q), int((y + 46 + i // 2 * 40) * Q))) for i, t in enumerate(ts)]; ts = [ts]
        for i, t in enumerate(ts): sq or o.paste(tile(t, at, pp, 80 * Q).convert("RGBA"), (int((x + 20 + i * 92) * Q), int((y + 46) * Q))); d.rectangle([q * Q for q in (x + 19 + i * 92, y + 45, x + 101 + i * 92, y + 127)], outline=BLK + (255,), width=2 * Q)
        tx(s, x + 28 + len(ts) * 92, y + 72, f1)
    if k == "note": title, L = z[3:5]; w = max([tw(s, F(22 * Q)) for s in L] + [tw(title, f1)]) + 36; frame(w, 48 + 34 * len(L), BLK, title); [tx(s, x + 18, y + 42 + 34 * i, F(22 * Q)) for i, s in enumerate(L)]
def overlay(im, anns, t, pp):
    Q = 2; o = Image.new("RGBA", (W * Q, Ht * Q), (0, 0, 0, 0)); d = ImageDraw.Draw(o); A = [(t if new else 1, z) for new, z in anns]
    for u, z in A:
        if z[0] == "box":
            g = (1 - u) * 14 + (3 if z[1][0] == "c" else 0)
            for r in rects(z[1]): d.rounded_rectangle([v * Q for v in (r[0] - g - 2, r[1] - g - 2, r[2] + g + 2, r[3] + g + 2)], 8 * Q, outline=(255, 255, 255, 255), width=9 * Q); d.rounded_rectangle([v * Q for v in (r[0] - g, r[1] - g, r[2] + g, r[3] + g)], 7 * Q, outline=COL[z[3]] + (255,), width=5 * Q)
    for u, z in A:
        if z[0] == "ar": arrow(d, z[1], z[2], COL[z[3]], max(.04, min(1, u * 1.1)), z[4], Q)
    for u, z in A:
        if z[0] != "box" or not z[2] or u < .5: continue
        f = F(21 * Q, True); w_ = d.textlength(z[2], font=f); R = rects(z[1]); r = R[0]; x = min(max((r[0] + r[2]) / 2 * Q - w_ / 2, 12 * Q), W * Q - w_ - 14 * Q); y = (r[1] - 40 if z[4] == "t" else R[-1][3] + 8) * Q
        d.rounded_rectangle((x - 9 * Q, y, x + w_ + 9 * Q, y + 33 * Q), 6 * Q, fill=COL[z[3]] + (255,), outline=(255, 255, 255, 255), width=2 * Q); d.text((x, y + Q), z[2], font=f, fill=(255, 255, 255, 255))
    for u, z in A:
        if z[0] in ("endian", "op", "pic", "note") and u >= .35: card(o, d, z, Q, pp)
    o = o.resize((W, Ht), Image.LANCZOS); im.paste(o, (0, 0), o); return im
def veil(im, focus):
    if not focus: return im
    v = Image.new("L", (W, Ht), 0); d = ImageDraw.Draw(v); d.rectangle((856 + GX, GY, 856 + GX + 16 * CW, 952), fill=150)
    for z in focus: [d.rectangle((r[0], r[1], r[2] - 1, r[3] - 1), fill=0) for r in rects(z)]
    im.paste(Image.new("RGB", (W, Ht), "#ffffff"), (0, 0), v); return im
O, Cc, St, P_, G_, R_ = (lambda *a: ("o",) + a), (lambda *a: ("c",) + a), (lambda k: ("s", k)), (lambda k: ("p", k)), ("g",), (lambda k=-1: ("rom", k))
B = lambda t, l=None, c="k", side="t": ("box", t, l, c, side)
AR = lambda a, b, c="k", bend=.1: ("ar", a, b, c, bend)
HERE = T("CPU 在這裡", "CPU is here"); JW = T("JMP：移到指標記的位址", "JMP via pointer"); PADS = lambda: [B(P_(1), T("低位", "low"), "b"), B(P_(2), T("高位", "high"), "b"), AR(Cc(0x9a), P_(2), "b", .08), AR(P_(2), P_(1), "b", 0)]
def jmp(v): return ("op", 1000, 330, T("把 $0099 當成指令執行", "Running $0099 as an instruction"), [((0x6c,), JW, "r"), ((0x4a, 0x1f), T("指標的位址", "where the pointer is"), "b")], v)
# 每一拍: (秒, 類型, 中文, 英文, 新標註, {clear 清掉舊的, set 改記憶體, calc 右下文字, rom 程式區執行列, fill 逐格填圖, gf 版面幀})
def beats(f, S, r):
    if f == 3937: return [
        (9, "info", "格子裡是十六進位，下面的小字是十進位。例如 48 不是四十八，是七十二", "Cells use hexadecimal, with decimal in small print. For example 48 is not forty-eight but seventy-two", [("note", 1090, 400, T("十六進位怎麼看", "Reading hexadecimal"), ["48  =  4 × 16 + 8  =  72", "E7  =  14 × 16 + 7  =  231", T("A=10 B=11 C=12 D=13 E=14 F=15", "A=10 B=11 C=12 D=13 E=14 F=15")])], {"calc": []}),
        (8, "info", "$ 開頭的是位址，像門牌號碼；格子裡的數字是住在裡面的內容", "Numbers starting with $ are addresses, like house numbers. The number in the cell is what lives there", [B(Cc(0x3ad), T("位址 $03AD", "address $03AD")), ("note", 1100, 330, T("位址與內容", "Address and content"), [T("位址：$03AD", "address: $03AD"), T("內容：28 = 40，瑪利歐的畫面 X", "content: 28 = 40, Mario's screen X")])], {"clear": 1}),
        (10, "read", "位址要用兩格才放得下。CPU 規定先放低位，再放高位，所以要先讀右邊、再讀左邊", "An address needs two cells. The CPU stores the low byte first, so read the right one, then the left one", [B(Cc(0xe7, 0xe8), None, "b"), ("endian", 1010, 400, int(r[0xe7]), int(r[0xe8]), T("原版地圖資料的位置", "where the level data is"))], {"clear": 1}),
        (9, "read", "存著位址的兩格叫「指標」。它只告訴遊戲去哪裡讀資料，不是指令，CPU 沒有移過去", "Two cells holding an address are a pointer. It only says where to read. It is not an instruction, and the CPU does not go there", [AR(Cc(0xe7), St(2), "b", .1), B(St(2), None, "b")], {"calc": [T("藍箭頭：只是去讀資料", "Blue: only reading data"), T("紅箭頭：CPU 換地方執行", "Red: the CPU moves")]})]
    if f == 3962: tm = O(207, 23, 26, 10); return [
        (4, "look", "正常的例子：畫面上的 TIME 要從 400 變成 399", "A normal example: TIME on screen goes from 400 to 399", [B(tm, "TIME", "k", "b")], {}),
        (8, "write", "遊戲先寫下要畫在螢幕哪裡。注意：這張清單例外，是先高位、再低位，20 7A 就是 $207A", "The game first writes where to draw. This list is an exception: high byte first, so 20 7A means $207A", [B(Cc(0x301, 0x302), T("螢幕位置", "screen position"), "k", "b"), AR(tm, Cc(0x301), "k", -.04)], {"calc": ["$0301 $0302 = 20 7A", T("→ 螢幕位置 $207A", "-> screen position $207A")]}),
        (6, "write", "接著是「3 張圖」，再放進三張圖：3、9、9", "Then \"3 tiles\", followed by the three pictures 3, 9, 9", [B(Cc(0x303, 0x306), T("3 張圖", "3 pictures"), "k", "b"), AR(tm, Cc(0x305), "k", -.07), ("pic", 1060, 330, [3, 9, 9], 2, T("這三格就是圖", "These cells are pictures"), T("數字也是一張一張的圖", "Digits are pictures too"))], {"clear": 1, "calc": [T("位置 2 格 + 張數 1 格 + 圖 3 格", "position 2 + count 1 + tiles 3"), T("= 6 格", "= 6 cells")]}),
        (5, "read", "讀到 00 就停，畫完清空。這次用 6 格，上限是 63 格", "It stops at 00 and is emptied after drawing. This used 6 cells; the limit is 63", [B(Cc(0x300), T("用了 6 格", "6 used"), "k", "b"), B(Cc(0x307), T("結束", "end"), "b", "b")], {"clear": 1})]
    if f == 4751: return [(6, "look", "兩顆火球在同一幀打倒四個敵人，要同時更新四次得分", "Two fireballs defeat four enemies on the same frame: four score updates at once", [B(O(x, 191, 15, 17), str(k + 1)) for k, x in ((2, 31), (0, 45), (1, 63), (3, 79))], {"calc": [T("每次得分要更新：", "Each award updates:"), T("金幣數 5 格 + 分數 9 格", "coins 5 + score 9 cells"), T("= 14 格", "= 14 cells")]})]
    if f == 4756:
        o = []
        for k, (x, a) in enumerate(((38, 0x301), (60, 0x30f), (27, 0x31d), (72, 0x32b))): e, c = O(x, 177, 15, 17), Cc(a, a + 13); o.append((3, "write", f"第 {k + 1} 個敵人的得分，占 14 格", f"Enemy {k + 1}'s award takes 14 cells", [B(e, str(k + 1)), B(c), AR(e, c, "k", -.1)], {"clear": 1, "calc": [T(f"14 × {k + 1} = {14 * (k + 1)} 格", f"14 x {k + 1} = {14 * (k + 1)} cells")]}))
        tm = O(207, 23, 26, 10); return o + [(4, "write", "剛好計時器也要更新，再占 6 格", "The timer updates too: 6 more cells", [B(tm, "TIME", "k", "b"), B(Cc(0x339, 0x33e)), AR(tm, Cc(0x339, 0x33e), "k", -.12)], {"clear": 1, "calc": [T("14 × 4 + 6 = 62 格", "14 x 4 + 6 = 62 cells")]}), (5, "info", "63 格用了 62 格，只剩最後一格 $033F", "62 of 63 cells are used. Only the last one, $033F, is left", [B(Cc(0x33f), T("只剩 1 格", "1 left"), "b", "b"), B(Cc(0x300))], {"clear": 1, "calc": [T("14 × 4 + 6 = 62 格", "14 x 4 + 6 = 62 cells"), "63 − 62 = 1"]})]
    if f == 4758: br = O(96, 144, 16, 16); return [
        (6, "look", "瑪利歐頂碎這塊磚。要用 4 張「天空」的圖蓋掉它，得再寫 10 格", "Mario breaks this brick. Covering it with 4 sky tiles needs 10 more cells", [B(br, T("磚塊", "brick")), ("pic", 1040, 690, [0x45, 0x45, 0x47, 0x47], 1, T("一塊磚 = 4 張圖", "One brick = 4 pictures"), T("→ 換成 4 張天空", "-> replaced by 4 sky tiles"))], {"calc": [T("(位置 2 + 張數 1 + 圖 2) × 2", "(position 2 + count 1 + tiles 2) x 2"), T("= 10 格", "= 10 cells")]}),
        (5, "write", "第 1 格是螢幕位置的高位 22，剛好寫進清單的最後一格 $033F", "The first is the high byte of the screen position, 22. It just fits in the last cell, $033F", [B(Cc(0x33f)), AR(br, Cc(0x33f), "k", -.12)], {"clear": 1}),
        (6, "write", "遊戲沒有檢查清單滿了沒。第 2 格是位置的低位 48，寫到清單外面的 $0340", "The game never checks if the list is full. The second, the low byte 48, lands outside the list on $0340", [AR(Cc(0x33f), Cc(0x340), "b", .05), B(Cc(0x340), T("超出清單", "outside the list"), "b", "b")], {}),
        (8, "read", "同一個 48，意思變了：$0340 記的是「清單 2 已用幾格」。遊戲會以為用了 72 格", "The same 48 now means something else: $0340 counts the cells used in list 2. The game will think 72 are used", [("note", 1090, 690, T("同一個數字，兩種意思", "One number, two meanings"), [T("寫的時候：螢幕位置的低位，72（48）", "written as: low byte of a position, 72 (48)"), T("讀的時候：已用格數，72 格", "read as: cells used, 72")])], {"calc": ["48 = 4 × 16 + 8 = 72"]})]
    if f == 4760: col = O(245, 40, 11, 168); return [
        (6, "write", "接著準備畫面右邊外的下一欄地圖：一直欄 26 張圖。正常從 $0341 開始寫", "Next is the level column just off the right edge: 26 pictures. Normally it starts at $0341", [B(col, T("下一欄地圖", "next column"), "k", "b"), B(Cc(0x341), T("正常的起點", "normal start"), "k", "b"), AR(col, Cc(0x341), "k", -.08)], {"rom": 0}),
        (8, "read", "遊戲先讀 $0340 的「已用格數」，得到 72，就往後數 72 格才開始寫。這叫「位移」", "The game first reads the counter at $0340, gets 72, and counts 72 cells ahead before writing. This is an offset", [B(Cc(0x340), T("72 格", "72 cells"), "b"), AR(Cc(0x341), Cc(0x389), "b", .12), B(Cc(0x389), T("往後數 72 格", "72 cells later"), "b")], {"clear": 1, "calc": [T("起點 $0341 + 位移 72 格", "start $0341 + offset 72"), "= $0389"]}),
        (7, "write", "26 張圖一張一張寫下去，蓋掉原本放在這裡的資料", "The 26 pictures are written one by one, over the data that belongs here", [], {"fill": (0x389, 0x3a6)}),
        (7, "look", "其中一張是「天空」。它是遊戲的第 36 號圖（十六進位 24），剛好落在 $0398", "One of them is blank sky: picture number 36 (hex 24). It lands exactly on $0398", [B(Cc(0x398), None, "b"), ("pic", 1080, 300, [0x24], 0, T("落在 $0398 的圖", "The picture on $0398"), T("天空 = 第 36 號圖（24）", "sky = picture 36 (hex 24)"))], {"clear": 1}),
        (9, "read", "但 $0398 原本放的是藤蔓數量。圖的編號 36 被讀成數量，就變成 36 條藤蔓", "But $0398 is the number of vines. Picture number 36 is now read as a count: 36 vines", [B(Cc(0x398), T("藤蔓數", "vine count"), "b"), AR(Cc(0x398), St(1), "b", .1), B(St(1), None, "b"), ("note", 1120, 300, T("同一個數字，兩種意思", "One number, two meanings"), [T("寫的時候：天空，第 36 號圖", "written as: sky, picture 36"), T("讀的時候：藤蔓數，36 條", "read as: vine count, 36")])], {"clear": 1, "gf": 4761, "calc": ["24 = 2 × 16 + 4 = 36"]})]
    if f == 4886: e = O(219, 170, 19, 11); return [(7, "write", "再打倒一個敵人。得分數字的畫面 X 座標是 221（DD），留在 $0118，之後會用到", "Another enemy falls. The score number's screen X, 221 (DD), stays at $0118 for later", [B(e, "X = 221"), B(Cc(0x118)), AR(e, Cc(0x118), "k", .12)], {})]
    if f == 4914: a, b = O(155, 80, 16, 16), O(155, 144, 16, 16); return [(8, "look", "剛才那欄圖寫錯地方，沒有畫到螢幕上，所以這兩塊磚只剩右半邊是對的", "That misplaced column never reached the screen, so only the right half of these two blocks is correct", [B(a), B(b), B(Cc(0x389, 0x397)), AR(a, Cc(0x390, 0x397), "k", -.1), AR(b, Cc(0x390, 0x397), "k", .02)], {"calc": [T("那欄圖還留在資料區，", "The pictures are still"), T("沒有送到螢幕", "sitting in the data area")]})]
    if f == 5000: e = O(27, 170, 18, 11); return [(6, "write", "再打倒一個，得分數字的 X 座標 29（1D）留在 $0117", "One more: this score number's X, 29 (1D), stays at $0117", [B(e, "X = 29"), B(Cc(0x117)), AR(e, Cc(0x117), "k", .1)], {})]
    if f == 5156: q = [(O(53, 92, 9, 16), 0x99), (O(31, 111, 16, 9), 0x9a), (O(0, 101, 14, 9), 0x9b)]; return [(8, "write", "撞三個金幣磚。金幣和得分數字的 X 座標記在 $0099 到 $009B，會隨畫面捲動改變", "Three coin blocks are hit. The X positions sit at $0099 to $009B and shift as the screen scrolls", [z for o, a in q for z in (B(o), AR(o, Cc(a), "k", .06))] + [B(Cc(0x99, 0x9b))], {})]
    if f == 5191: return [
        (6, "info", "座標停在 108、74、31，也就是 6C 4A 1F。現在它們只是三個座標，是資料", "They stop at 108, 74, 31, or 6C 4A 1F. For now they are just three positions: data", [B(Cc(0x99, 0x9b), T("三個座標", "three positions"))], {"calc": ["6C = 108", "4A = 74", "1F = 31"]}),
        (10, "exec", "但如果 CPU 走到這裡，會把它們當成指令：6C 4A 1F 就是 JMP ($1F4A)", "But if the CPU ever comes here, it treats them as an instruction: 6C 4A 1F is JMP ($1F4A)", [B(Cc(0x99, 0x9b), None, "r"), jmp(T("4A 1F 先右後左 → $1F4A", "4A 1F, right then left -> $1F4A"))], {"clear": 1, "calc": [T("CPU 還沒到這裡，", "The CPU is not here yet."), T("這只是預先擺好", "This is only prepared.")]}),
        (9, "read", "括號的意思是：先讀 $1F4A 和 $1F4B，把內容當成目的地。它們就是手把的 $074A 和 $074B", "The brackets mean: first read the two cells $1F4A and $1F4B, and use their content as the destination. They are the controller cells $074A and $074B", [B(Cc(0x99, 0x9b), None, "r")] + PADS(), {"clear": 1, "calc": [T("$1F4A = $074A：1P（低位）", "$1F4A = $074A: P1 (low)"), T("$1F4B = $074B：2P（高位）", "$1F4B = $074B: P2 (high)"), T("→ 玩家決定 JMP 的目的地", "-> players pick the JMP target")]})]
    if f == 5270: return [
        (9, "info", "畫面停住了，但這不是剪輯。這是按 Start 的遊戲暫停，長 45 幀，也就是 0.75 秒", "The picture stops, but this is not an edit. It is the game's own pause, from pressing Start: 45 frames, 0.75 seconds", [B(P_(1), "Start"), ("note", 1010, 330, T("這是遊戲的暫停", "This is the game's own pause"), [T("$0776：00 → 81，由程式 $81C2 寫入", "$0776: 00 -> 81, written by code at $81C2"), T("原影片這裡也剛好 45 格不動", "The original video also holds for 45 pictures"), T("前後都有遊戲的暫停音效", "with the pause sound before and after")])], {"calc": [T("45 ÷ 60.0988 = 0.75 秒", "45 / 60.0988 = 0.75 s")]}),
        (13, "look", "我們把暫停拿掉再跑一次：第一次 JMP 照樣成功，世界變成 8，但接著遊戲就卡死，進不了結局", "We removed the pause and ran it again: the first JMP still works and gives World 8, but then the game hangs and never reaches the ending", [("note", 1010, 330, T("拿掉暫停的結果", "Without the pause"), [T("第一次 JMP：成功，世界 8", "first JMP: works, World 8"), T("接著卡在 $8150，一直等畫面訊號", "then stuck at $8150, waiting for a screen signal"), T("沒有結局（BizHawk 也沒有）", "no ending (none in BizHawk either)")])], {"clear": 1}),
        (13, "info", "暫停會在 $0776 和 $0777 留下數字。只要有這兩個數字，遊戲就不會卡死。0.75 秒已經是遊戲允許的最短暫停", "The pause leaves numbers in $0776 and $0777. With them in place the game does not hang. 0.75 seconds is the shortest pause the game allows", [("note", 1010, 330, T("實驗怎麼確認", "How we checked"), [T("暫停 45–300 幀：256 種長度有 252 種成功", "pauses of 45-300 frames: 252 of 256 lengths work"), T("不暫停、只補上這兩格：也成功", "no pause, but these two cells set by hand: works"), T("作者是不是為此而按：推測，沒有證實", "whether the author meant it: a guess, not confirmed")])], {"clear": 1})]
    if f == 5312: v, fb = O(0, 80, 9, 16), O(226, 192, 12, 13); return [
        (6, "write", "瑪利歐撞到藤蔓磚，長出一條真的藤蔓。藤蔓數加 1：36 變成 37", "Mario hits the vine block and a real vine appears. The count goes from 36 to 37", [B(v, T("藤蔓磚", "vine block")), B(Cc(0x398)), AR(v, Cc(0x398), "k", -.1)], {"calc": ["36 + 1 = 37"]}),
        (6, "write", "同一瞬間，火球飛到畫面 X = 231（E7），記在 $03AF。這個數字是關鍵", "At the same moment the fireball is at screen X = 231 (E7), stored at $03AF. This number is the key", [B(fb, "X = 231"), B(Cc(0x3af)), AR(fb, Cc(0x3af), "k", -.06)], {"clear": 1, "calc": ["E7 = 14 × 16 + 7 = 231"]}),
        (9, "info", "這一幀 1P 按 A + Select，2P 按 A + 左。每個按鍵代表一個數字，加起來就是 A0 和 82", "On this frame P1 holds A + Select and P2 holds A + Left. Each button is a number; they add up to A0 and 82", [B(P_(1)), B(P_(2))], {"clear": 1, "calc": [T("A = 80，Select = 20", "A = 80, Select = 20"), "80 + 20 = A0", T("A = 80，左 = 02", "A = 80, Left = 02"), "80 + 02 = 82", T("讀手把的程式（$8E8E）寫入：", "The pad code ($8E8E) writes:"), "$074A = A0   $074B = 82"]})]
    if f == 5313:
        o = [(10, "info", "撞藤蔓磚這一幀，要做的事太多，CPU 來不及做完，工作拖到下一幀。中間沒有重讀手把，所以剛才的按鍵還留著", "There is too much to do on this frame. The CPU does not finish in time and carries on into the next one without reading the controllers again, so the buttons just pressed are still stored", [B(P_(1)), B(P_(2))], {"calc": [T("平常：約 5 成時間就做完", "Usually: done in half the time"), T("這一幀：100% 還不夠", "This frame: 100% is not enough")]}),
             (6, "exec", "CPU 在程式區執行「清除藤蔓」這段指令，要清掉 37 條", "The CPU is in the program area, running the \"erase vines\" code for 37 vines", [B(R_(1), None, "r")], {"clear": 1, "rom": 1, "calc": [T("CPU 位置：程式區 $B98A", "CPU: program area $B98A")]}),
             (9, "read", "它要去資料區讀藤蔓編號。編號表只有 3 格，卻從第 37 格往回讀。藍框是正在讀的格子，CPU 沒有離開程式區", "It reads vine numbers from the data area. The table has 3 cells, but it starts at the 37th. Blue marks the cell being read; the CPU itself stays put", [B(Cc(0x39a, 0x39c), T("真正的編號表", "the real table")), B(Cc(0x3be), T("從這裡往回讀", "reading starts here"), "b", "b"), AR(R_(1), Cc(0x3be), "b", -.05)], {"clear": 1, "calc": []})]; log = []
        for k in range(0x24, 0x15, -1):
            a = 0x39a + k; v = int(r[a]); log = log + [f"${a:04X} = {v} " + T("→ 寫 0 到 ", "-> 0 to ") + f"${0x110 + v:04X}"]
            if a == 0x3b8: mo = O(0, 90, 13, 30); o.append((5, "read", "這格其實是瑪利歐的 Y 座標 88，也被當成藤蔓編號。每讀到一個編號，就把 0 寫到對應的位置", "This cell is really Mario's Y position, 88, but it is taken as a vine number. For each number, zeros are written to a matching place", [B(Cc(a), None, "b"), B(mo), AR(mo, Cc(a), "k", -.08)], {"clear": 1, "calc": log}))
            elif a == 0x3b2: o.append((10, "write", "讀到 CA 時，有一個 0 寫進地圖指標的高位。指標從 $A7CF 變成 $00CF：之後遊戲會到資料區讀地圖", "At CA, one of the zeros lands on the high byte of the level pointer. $A7CF becomes $00CF: later, the level is read from the data area", [B(Cc(a), "CA", "b"), AR(Cc(a), Cc(0xe8), "b", .12), B(Cc(0xe7, 0xe8), T("寫入 0", "0 written"), "b"), ("endian", 1010, 330, 0xcf, 0, T("地圖指標被改掉了", "the level pointer changed"))], {"clear": 1, "set": {0xe8: 0}, "calc": ["CA = 202", T("$001E + 202 格 = $00E8", "$001E + 202 cells = $00E8")]}))
            else: o.append((.5, "read", "一格一格往回讀，每格都被當成藤蔓編號", "Reading back cell by cell, taking each value as a vine number", [B(Cc(a), None, "b")], {"clear": 1, "calc": log}))
        fb = O(226, 192, 12, 13); L82 = T("上一幀的按鍵：2P=82，1P=A0", "Pressed one frame ago: 82, A0"); return o + [
            (7, "read", "接著讀到 $03AF。這是火球的 X 座標 231，也被當成「第 231 號藤蔓」", "Next is $03AF: the fireball's X position, 231. It is taken as \"vine number 231\"", [B(Cc(0x3af), "231", "b"), B(fb, T("火球", "fireball")), AR(fb, Cc(0x3af), "k", -.06)], {"clear": 1, "calc": [T("火球 X = E7 = 231", "Fireball X = E7 = 231")]}),
            (7, "write", "從 $0110 往後數 231 格，就是 $01F7。0 要寫到那裡", "Counting 231 cells on from $0110 gives $01F7. That is where a 0 will be written", [B(Cc(0x3af), "231", "b"), AR(Cc(0x3af), Cc(0x1f7), "b", .12), B(Cc(0x1f7), T("寫入 0", "0 written"), "b", "b")], {"clear": 1, "calc": [T("起點 $0110 + 位移 231 格", "start $0110 + offset 231"), "= $01F7"]}),
            (10, "info", "這裡是「堆疊」，記著做完這段程式後要回到哪裡繼續。這也是一組位址：$B98F，在程式區", "This is the stack. It remembers where to continue after this code. It is an address too: $B98F, in the program area", [B(Cc(0x1f6, 0x1f7), T("返回位址", "return address"), "b"), ("endian", 1010, 330, 0x8f, 0xb9, T("做完要回去的地方", "where to go back to"))], {"clear": 1, "calc": [T("返回位址 = 書籤", "Return address = bookmark")]}),
            (8, "write", "高位 B9 被改成 00。返回位址從 $B98F 變成 $008F，指到資料區去了", "The high byte B9 becomes 00. The return address changes from $B98F to $008F, inside the data area", [("endian", 1010, 330, 0x8f, 0x00, T("書籤被改壞了", "the bookmark is ruined"))], {"set": {0x1f7: 0}, "calc": ["$B98F  →  $008F"]}),
            (10, "exec", "清除做完，CPU 照著書籤回去，下一條就是 $0090。這次是 CPU 本身跑進資料區：這就是 ACE", "The code finishes and the CPU follows the bookmark; the next address is $0090. This time the CPU itself enters the data area: this is ACE", [B(Cc(0x1f6, 0x1f7), None, "b"), AR(R_(1), Cc(0x90), "r", .1), B(Cc(0x90), HERE, "r")], {"clear": 1, "rom": None, "calc": [T("$008F 的下一格 = $0090", "next after $008F = $0090")]}),
            (9, "exec", "CPU 分不出資料和指令，看到什麼就執行什麼。磚塊的座標 50 07 被當成 BVC $0099：往前移 7 格", "The CPU cannot tell data from instructions; it runs whatever is there. The block positions 50 07 become BVC $0099: move ahead 7", [B(Cc(0x90, 0x91), HERE, "r"), AR(Cc(0x91), Cc(0x99), "r", -.16), B(Cc(0x99), None, "r"), ("op", 1000, 330, T("把 $0090 當成指令執行", "Running $0090 as an instruction"), [((0x50,), T("條件成立就往前移", "skip ahead if"), "r"), ((0x07,), T("7 格", "7 cells"), "b")], T("$0092 + 7 格 = $0099", "$0092 + 7 cells = $0099"))], {"clear": 1, "calc": [T("條件這時剛好成立", "The condition holds here")]}),
            (8, "exec", "到了 $0099，就是預先擺好的 JMP ($1F4A)。CPU 先去 $1F4A 讀目的地", "At $0099 is the prepared JMP ($1F4A). The CPU first reads the destination from $1F4A", [B(Cc(0x99, 0x9b), HERE, "r", "b"), jmp(T("去 $1F4A 讀目的地", "read the destination from $1F4A"))], {"clear": 1, "calc": []}),
            (10, "read", "讀到手把留下的 A0 和 82。先右後左，合成 $82A0。所以這條指令等於 JMP $82A0", "It finds A0 and 82, left there by the controllers. Right then left makes $82A0, so this now equals JMP $82A0", [B(Cc(0x99, 0x9b), HERE, "r", "b")] + PADS() + [("endian", 1010, 330, 0xa0, 0x82, T("手把決定的目的地", "chosen by the controllers"))], {"clear": 1, "calc": [T("1P = A0（低位）", "P1 = A0 (low)"), T("2P = 82（高位）", "P2 = 82 (high)"), L82]}),
            (9, "exec", "CPU 移到程式區的 $82A0，從那裡繼續執行。這是遊戲自己的「選擇世界」程式，它把世界改成 8", "The CPU moves to $82A0 in the program area and carries on from there. This is the game's own \"choose the world\" code, and it sets World 8", [B(Cc(0x99, 0x9b), None, "r"), AR(Cc(0x99), R_(3), "r", .1), B(St(3), None, "b"), AR(R_(3), St(3), "b", .1)], {"clear": 1, "rom": 3, "set": {0x75f: 7}, "calc": [T("它拿手邊的數字當世界編號：", "It uses the number at hand:"), T("還留著火球的 231（E7）", "still the fireball's 231 (E7)"), T("只看最後 3 個位元 → 7", "last 3 bits only -> 7"), T("從 0 算起，所以顯示 8", "counted from 0, so shown as 8")]})]
    if f == 5533: fb = O(69, 141, 13, 13); return [
        (8, "read", "CPU 在程式區讀取地圖。但地圖指標已經是 $00CF，往後數 72 格，讀到的是 $0117 的得分座標", "The CPU is reading the level. But the pointer is now $00CF; 72 cells further on is $0117, the score positions", [B(Cc(0xe7, 0xe8), "$00CF", "b"), AR(Cc(0xe8), Cc(0x117), "b", .1), B(Cc(0x117, 0x118), T("被當成地圖", "read as level data"), "b", "b")], {"rom": 2, "calc": [T("指標 $00CF + 位移 72 格", "pointer $00CF + offset 72"), "= $0117"]}),
        (10, "read", "1D DD 被解讀成第 63 號地圖物件，但沒有這種物件。遊戲查表查到表格外面，讀到 C9 04", "1D DD is decoded as level object number 63, which does not exist. The table lookup runs past the end and reads C9 04", [B(Cc(0x117, 0x118), T("第 63 號物件？", "object 63?"), "b", "b"), ("endian", 1010, 330, 0xc9, 0x04, T("查到錯誤的目的地", "a wrong destination"))], {"clear": 1, "calc": [T("物件編號 3F = 63", "Object number 3F = 63"), T("表格沒有這一項", "Not in the table")]}),
        (8, "exec", "CPU 照著移到 $04C9，又一次跑進資料區。這裡放的是火球的碰撞框", "The CPU follows it to $04C9: inside the data area again. The fireballs' hitboxes are stored here", [B(Cc(0x4c9), HERE, "r"), AR(R_(2), Cc(0x4c9), "r", -.08)], {"clear": 1, "rom": None, "calc": []}),
        (8, "look", "碰撞框就是火球的左、上、右、下四個座標：68、145、76、153", "A hitbox is the fireball's left, top, right and bottom: 68, 145, 76, 153", [B(fb, T("火球", "fireball")), B(Cc(0x4cc, 0x4cf)), AR(fb, Cc(0x4cc, 0x4cf), "k", .06)], {"clear": 1, "calc": [T("左 44 = 68，上 91 = 145", "left 44 = 68, top 91 = 145"), T("右 4C = 76，下 99 = 153", "right 4C = 76, bottom 99 = 153")]}),
        (9, "exec", "前兩條指令只是寫數字，沒有影響。接著 4C 99 00 就是 JMP $0099：直接移到 $0099", "The first two instructions just write numbers and do no harm. Then 4C 99 00 is JMP $0099: go straight to $0099", [B(Cc(0x4ce, 0x4cf), HERE, "r"), AR(Cc(0x4ce), Cc(0x99), "r", .12), B(Cc(0x99, 0x9b), None, "r"), ("op", 1000, 330, T("把碰撞框當成指令執行", "Running the hitbox as instructions"), [((0x4c,), T("JMP：移到", "JMP: go to"), "r"), ((0x99, 0x00), T("位址", "address"), "b")], T("99 00 先右後左 → $0099", "99 00, right then left -> $0099"))], {"clear": 1, "calc": [T("4C：JMP $0099，直接移過去", "4C: JMP $0099, go there"), T("6C：JMP ($1F4A)，先讀目的地", "6C: JMP ($1F4A), read target")]}),
        (10, "read", "又回到同一條 JMP ($1F4A)。這次 1P 按 A + B + Select + 右，2P 按 A + 左，組成 $82E1", "Back to the same JMP ($1F4A). Now P1 holds A + B + Select + Right and P2 holds A + Left, making $82E1", [B(Cc(0x99, 0x9b), HERE, "r", "b")] + PADS() + [("endian", 1010, 330, 0xe1, 0x82, T("手把決定的目的地", "chosen by the controllers"))], {"clear": 1, "calc": ["80 + 40 + 20 + 01 = E1", T("A   B   Select  右", "A   B   Select  Right"), T("2P = 82（高位）", "P2 = 82 (high)")]}),
        (10, "exec", "CPU 移到程式區的 $82E1，那段程式把遊戲模式加 1：遊戲中變成勝利。世界是 8，所以播放結局", "The CPU moves to $82E1 in the program area. That code adds 1 to the game mode: playing becomes victory. World is 8, so the ending plays", [B(Cc(0x99, 0x9b), None, "r"), AR(Cc(0x99), R_(4), "r", .1), AR(R_(4), St(4), "b", .1), B(St(4), None, "b")], {"clear": 1, "rom": 4, "set": {0x770: 2}, "calc": [T("模式 1（遊戲中）+ 1", "mode 1 (playing) + 1"), T("= 2（勝利）", "= 2 (victory)")]})]
PCS = {**{(3962, j): "$8F28" for j in range(4)}, **{(4756, j): "$8F28" for j in range(6)}, (4758, 0): "$8AE7", (4758, 1): "$8AF2", (4758, 2): "$8AE7", (4886, 0): "$DA21", (5000, 0): "$DA21", (5156, 0): "$BBB4", (5312, 0): "$B941", (5312, 1): "$F17C", (5312, 2): "$8E8E"}   # 寫入這些格子的指令位址 (emu/writers 量到的)
CAP = [(3938, "2-1 開始", "World 2-1 begins"), (3963, "接下來要拿火焰花", "Next: the fire flower"), (4560, "把四個敵人引到一起", "Luring four enemies together"), (4761, "藤蔓數已經壞了，但遊戲看起來還正常", "The vine count is corrupted, yet the game looks normal"), (5001, "接著撞金幣磚", "Next: the coin blocks"), (5192, "丟出火球，再走向藤蔓磚", "Throw a fireball, then head for the vine block"), (5314, "世界變成 8，再等第二次 JMP 的機會", "World is now 8. Waiting for the second JMP"), (5534, "模式是勝利、世界是 8，播放完整結局", "Victory mode in World 8: the full ending plays")]
SC = {3937, 3962, 4751, 4756, 4758, 4760, 4886, 4914, 5000, 5156, 5191, 5270, 5312, 5313, 5533}; SLOW = lambda f: 4 if 4744 <= f <= 4762 or 5305 <= f <= 5312 or 5526 <= f <= 5532 else 1
RANGE = lambda f: 3937 <= f <= 5640 or 6880 <= f <= 6985
def comp(L_, Gr, c): im = Image.new("RGB", (W, Ht), "#ffffff"); im.paste(L_, (0, 0)); im.paste(Gr, (856, 0)); im.paste(c, (0, PH)); return im
if __name__ == "__main__":
    q = Nes(); [q.frame(*m[i]) for i in range(2, 5192)]; load_icons(q); n = Nes(); FR = np.zeros(6, np.int32); BI = np.zeros(384, np.uint8); cur = ""; tl = []; keep = None; tick = 0; pr = None; C1, C2 = T("清單裡有什麼", "What is queued"), T("怎麼算", "The numbers"); marks = []; tot = 0
    if not PREV: ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{Ht}", "-r", str(FPS), "-i", "-", "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p", "-c:v", "libx264", "-profile:v", "high", "-level", "4.0", "-preset", "medium", "-crf", "24", "-g", "300", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv", OUT + ".v.mp4"], stdin=subprocess.PIPE)
    from narrate import Narrator; NV = Narrator("zh" if Z else "en", FPS); said = ""
    for f in range(2, 6986):
        S = {"k0": n.snap(*m[f], 0xc998, 0x05)} if f == 5313 else {"k0": n.snap(*m[f], 0x4c9)} if f == 5533 else {}
        FR[:] = 0; BI[:] = 0; rx = L.L_prof(n.b, *m[f], FR.ctypes.data_as(C.c_void_p), BI.ctypes.data_as(C.c_void_p))
        for s, z, e in CAP: cur = T(z, e) if s == f else cur
        r = n.ram.copy(); pp = n.ppu().copy()
        if f == 4760: keep = r.copy()
        if not RANGE(f) or (PREV and f not in PREV): pr = r; continue
        g = Image.fromarray(MES[n.img()]).resize((1280, 960), 0).resize((640, 525), Image.BOX); p = m[5312] if f == 5313 else m[f]
        if f in SC:
            rr = (S["k0"] if S else pr if f == 4760 else r).copy(); live = []; calc = []; rom = -1; pc = None; gf = f; upto = 0x389 if f == 4760 else 0x3a6
            for j, (sec, kind, z, e, new, op) in enumerate(beats(f, S, rr)):
                if op.get("clear"): live = []
                for a, v in op.get("set", {}).items(): rr[a] = v
                calc, rom, gf = op.get("calc", calc), op.get("rom", rom), op.get("gf", gf); pc = next((f"${y[1][1]:04X}" for y in new if y[0] == "box" and y[2] == HERE and y[1][0] == "c"), pc) if rom is None else ROML[rom][0] if rom >= 0 else PCS.get((f, j)); N = max(1, round(sec * FPS), NV.say(T(z, e), tot)); marks.append((f, j, tot, z)); tot += N
                def base(u):
                    x = rr.copy()
                    if f == 4760: x[0x389:u] = keep[0x389:u]; x[0x340] = 0x48
                    fo = [q for y in live + new if y[0] in ("box", "ar") for q in y[1:3] if isinstance(q, tuple) and q[0] in "cg"]; fo += [Cc(0x389, u - 1)] if f == 4760 and u > 0x389 and gf == 4760 else []
                    return veil(comp(left(g, x, p, f, C2, calc, rom, pc), grid(x, pp, gf, keep, u)[0], capbar(T(z, e), f, kind)), fo)
                if "fill" in op:
                    a, b = op["fill"]; k = 0; upto = b
                    for q in range(N):
                        c = min(b, a + 1 + int(q / (N * .7) * (b - a)))
                        if PREV: base(b).save(f"{OUT}_{f}_{j}.png"); break
                        if c != k: k = c; raw = overlay(base(c), [(0, B(Cc(c - 1), None, "b"))], 1, pp).tobytes()
                        ff.stdin.write(raw)
                    tl.append((f, N, True)); continue
                bs = base(upto); A = [(0, x) for x in live] + [(1, x) for x in new]; an = min(N, 14 if sec > 1 else 1)
                if PREV: overlay(bs, A, 1, pp).save(f"{OUT}_{f}_{j}.png"); live += new; continue
                for q in range(1, an + 1): u = q / an; raw = overlay(bs.copy(), A, 1 - (1 - u) ** 2, pp).tobytes(); ff.stdin.write(raw)
                for q in range(N - an): ff.stdin.write(raw)
                tl.append((f, N, True)); live += new
            pr = r; continue
        if cur != said: NV.say(cur, tot); said = cur
        pr = r; k2 = SLOW(f) if f < 6985 else 240 + 2 * NV.left(tot)
        if k2 == 1: tick += 1; k2 = tick & 1; sil = False
        else: k2 //= 2; sil = True
        tl.append((f, k2, sil)); tot += k2
        if not k2 and not PREV: continue
        Gr, names = grid(r, pp, f, keep); b = comp(left(g, r, p, f, C1, [x[0] for x in names] if names else [T("（空的）", "(empty)")], -1, None, (FR.tolist(), BI, rx)), Gr, capbar(cur, f))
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
    x = np.clip(np.concatenate(buf) * 2.2, -32000, 32000).astype(np.int16); x = NV.mix(x, sr); NV.save(OUT + ".json"); z = wave.open(OUT + ".wav", "wb"); z.setnchannels(A.shape[1]); z.setsampwidth(2); z.setframerate(sr); z.writeframes(x.tobytes()); z.close()
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", OUT + ".v.mp4", "-i", OUT + ".wav", "-c:v", "copy", "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", OUT], check=True)
    for f, j, t, z in marks:
        if j == 0 or "ACE" in z: print(f, j, round(t / FPS, 1), z[:24])
    print("秒", sum(x[1] for x in tl) / FPS)
