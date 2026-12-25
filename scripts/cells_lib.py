"""記憶體畫面的共用元件: 版面、圖塊、圖示、清單解讀。第一個命令列參數 zh|en。
每格 = 1 byte。會被畫出來的顯示圖塊；其他顯示用途、十六進位，數量與座標另附十進位。"""
import sys, subprocess, wave; from nes import *; from PIL import Image, ImageDraw, ImageFont
LG = sys.argv[1]; Z = LG == "zh"; T = lambda z, e: z if Z else e
src = open(H + "scripts/cmp.py").read(); a = src.index("MES = np.array"); exec(src[a:src.index("\n", a)]); CHR = np.frombuffer(open(ROM, "rb").read()[16 + 0x8000:16 + 0xa000], np.uint8)
W, Ht, PH = 1920, 1080, 960; INK, Y, MID, SOFT, SLAB = "#111111", "#ffe600", "#5c5c58", "#efefeb", "#cfcfc8"; RED, BLUE, BLK = (208, 24, 24), (20, 92, 214), (17, 17, 17); FC = {}
def F(s, b=False, m=False):
    k = (s, b, m)
    if k not in FC: FC[k] = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansMono" + ("-Bold" if b else "") + ".ttf", s) if m else ImageFont.truetype("/usr/share/fonts/opentype/noto/NotoSansCJK-" + ("Bold" if b else "Regular") + ".ttc", s, index=3)
    return FC[k]
def fit(d, t, w, s, b=False):
    while d.textlength(t, font=F(s, b)) > w: s -= 1
    return F(s, b)
m = [tuple(int(x, 16) for x in l.split()) for l in open(H + "data/final.txt")]
ROWS = [0x300 + 16 * i for i in range(12)] + [0x90, 0xe0, 0x110, 0x1f0, 0x4c0]; CW, CH, GX, GY = 60, 52, 94, 50
RN = {0x300: T("待畫清單 1", "draw list 1"), 0x340: T("清單 2", "draw list 2"), 0x390: T("藤蔓", "vines"), 0x3a0: T("畫面座標", "on screen"), 0x90: T("物件座標", "objects"), 0xe0: T("指標", "pointers"), 0x110: T("得分數字", "scores"), 0x1f0: T("堆疊", "stack"), 0x4c0: T("碰撞框", "hitboxes")}
ROLE = {}   # 位址 → (文字, 圖示, 是否顯示十進位)
def put(lo, hi, z, e, ic=None, dec=False):
    for a in range(lo, hi + 1): ROLE[a] = (T(z, e), ic, dec)
put(0x300, 0x300, "已用格數", "used", None, True); put(0x301, 0x33f, "殘留", "old"); put(0x340, 0x340, "已用格數", "used", None, True); put(0x341, 0x362, "清單 2", "list 2"); put(0x363, 0x36a, "庫巴", "Bowser"); put(0x388, 0x388, "火棒", "firebar")
put(0x398, 0x398, "藤蔓數", "vines", None, True); put(0x399, 0x399, "藤蔓高", "height", None, True); put(0x39a, 0x39c, "藤蔓編號", "vine no.", None, True); put(0x39d, 0x39d, "藤蔓 Y", "vine Y", None, True); put(0x3a0, 0x3a1, "平台", "lift"); put(0x3a2, 0x3a6, "槌子", "hammer")
for b, s in ((0x3ad, "X"), (0x3b8, "Y")):
    for o, n_, z, e, ic in ((0, 1, "瑪利歐", "Mario ", "mario"), (1, 1, "敵人", "enemy ", "enemy"), (2, 1, "火球", "fire ", "fire"), (3, 1, "泡泡", "bubble ", None), (4, 2, "磚塊", "block ", "brick"), (6, 5, "金幣", "coin ", "coin")): put(b + o, min(b + o + n_ - 1, 0x3bf), z + s, e + s, ic, True)
put(0x90, 0x92, "磚塊X", "block X", "brick", True); put(0x93, 0x9b, "金幣X", "coin X", "coin", True); put(0x9c, 0x9e, "泡泡X", "bubble X", None, True); put(0xe7, 0xe7, "地圖 低位", "level lo"); put(0xe8, 0xe8, "地圖 高位", "level hi"); put(0xe9, 0xe9, "敵人 低位", "enemy lo"); put(0xea, 0xea, "敵人 高位", "enemy hi")
put(0x110, 0x116, "得分種類", "score", "score"); put(0x117, 0x11d, "得分X", "score X", "score", True); put(0x11e, 0x11f, "得分Y", "score Y", "score", True); put(0x1f0, 0x1ff, "堆疊", "stack"); put(0x4c0, 0x4c7, "敵人框", "enemy", "enemy", True)
for i, (z, e) in enumerate((("左", "left"), ("上", "top"), ("右", "right"), ("下", "bottom")) * 2): put(0x4c8 + i, 0x4c8 + i, "框" + z, e, "fire", True)
NAMES = lambda ad: T("計時器", "timer") if ad == 0x207a else T("金幣數", "coins") if ad == 0x206d else T("分數", "score") if ad == 0x2062 else T("顏色", "colours") if ad >= 0x3f00 else T("配色", "attributes") if ad & 0x3ff >= 0x3c0 else T("磚塊或地圖", "blocks")
def parse(r, p, end, pp, D):     # 解讀清單: D[位址] = (種類, 資料)
    names = []
    while p < end and r[p]:
        ad = int(r[p]) << 8 | int(r[p + 1]); c = int(r[p + 2]); D[p] = ("h", T("位置 高位", "pos. hi")); D[p + 1] = ("h", T("位置 低位", "pos. lo")); D[p + 2] = ("h", T(f"{c & 63} 張圖", f"{c & 63} tiles")); names.append((NAMES(ad), ad)); q = p + 3; k = 1 if c & 64 else c & 63
        for i in range(k):
            x = ad + i * (32 if c & 128 else 1)
            if ad >= 0x3f00: D[q + i] = ("c", int(r[q + i]) & 63)
            elif x & 0x3ff >= 0x3c0: D[q + i] = ("h", T("配色", "attr"))
            else: at = int(pp[(x & 0x400) | 0x3c0 | (x >> 4 & 0x38) | (x >> 2 & 7)]) >> ((x >> 4 & 4) | (x & 2)) & 3; D[q + i] = ("t", int(r[q + i]), at)
        p = q + k
    if p < end: D[p] = ("h", T("結束", "end"))
    return names
bits = lambda o: np.array([[(CHR[o + y] >> 7 - x & 1) | (CHR[o + y + 8] >> 7 - x & 1) << 1 for x in range(8)] for y in range(8)])
def tile(t, at, pp, s, dim=False):
    pal = [int(pp[0x800])] + [int(pp[0x800 + at * 4 + k]) for k in (1, 2, 3)]; g = np.stack([MES[pal[k] & 63] for k in range(4)])[bits(0x1000 + t * 16)].astype(float)
    if dim: g = g * .45 + 239 * .55
    return Image.fromarray(g.astype(np.uint8)).resize((s, s), 0)
def sprite(rows, pal, flip=False):          # 物件圖示 (透明底)
    v = np.concatenate([np.concatenate([bits((t & 255) * 16)[:, ::-1] if t & 256 else bits(t * 16) for t in r], 1) for r in rows]); c = np.array([[0, 0, 0, 0]] + [list(MES[p]) + [255] for p in pal], np.uint8); return Image.fromarray(c[v], "RGBA")
ICON = {"enemy": sprite([[0x70, 0x71], [0x72, 0x73]], (0x0f, 0x36, 0x17)), "fire": sprite([[0x64]], (0x16, 0x30, 0x27)), "coin": sprite([[0x60], [0x61]], (0x16, 0x30, 0x27)), "score": sprite([[0xf6, 0xfb]], (0x0f, 0x0f, 0x0f))}
def icon(k, h): i = ICON[k]; return i.resize((max(1, round(i.width * h / i.height)), h), 0)
cc = {}
def cell(a, v, info, st, pp):     # st: 0 普通 1 使用中 2 殘留 3 異常或關鍵
    pk = bytes(pp[0x800:0x810]) if info and info[0] == "t" else b""; k = (a if not info else 0, v, info, st, pk)
    if k in cc: return cc[k]
    im = Image.new("RGB", (CW, CH), {0: "#ffffff", 1: "#ffffff", 2: SOFT, 3: Y}[st]); d = ImageDraw.Draw(im); dim = st == 2; ink = "#9a9a94" if dim else INK; h = f"{v:02X}"; mid = lambda t, y, f, c: d.text((CW / 2 - d.textlength(t, font=f) / 2, y), t, font=f, fill=c)
    if info and info[0] in "tc":
        mid(h, 0, F(13, True, True), ink)
        if info[0] == "t": im.paste(tile(v, info[2], pp, 32, dim), (14, 17)); v == 0x24 and mid(T("天空", "sky"), 23, F(13), "#ffffff" if not dim else ink)
        else: d.rectangle((14, 17, 45, 48), fill=tuple(int(x) for x in MES[info[1]]))
        d.rectangle((13, 16, 46, 49), outline=ink if not dim else SLAB)
    else:
        t, ic, dec = (info[1], None, False) if info else ROLE.get(a, ("", None, False)); c = MID if not dim and st < 3 else ink
        if ic and ic in ICON and not dim:
            i = icon(ic, 14 if ic != "score" else 9); t2 = t[-1] if t[-1] in "XY" else t.replace(T("敵人", "enemy"), "") if ic == "enemy" else t if ic == "fire" else ""; tw = d.textlength(t2, font=F(13)); x = int(CW / 2 - (i.width + 3 + tw) / 2); im.paste(i, (x, 2 + (14 - i.height) // 2), i); d.text((x + i.width + 3, 0), t2, font=F(13), fill=c)
        else: mid(t, 1, fit(d, t, CW - 4, 13), c)
        two = dec and v > 9; mid(h, 15 if two else 20, F(18 if two else 20, True, True), ink)
        if two: mid(f"= {v}", 34, F(13), c)
    d.rectangle((0, 0, CW - 1, CH - 1), outline=INK if st == 1 else SLAB); cc[k] = im; return im
def ytop(i): return GY + i * CH + (6 if i >= 4 else 0) + (6 if i >= 12 else 0)
def grid(r, pp, f, keep=None, upto=0x3a6):     # keep: 溢位那欄圖留下的內容 (數值沒變就繼續顯示圖)
    D, st = {}, {}; u = int(r[0x300]); names = parse(r, 0x301, min(0x301 + u + 1, 0x360), pp, D) if u else []
    for a in D: st[a] = 3 if a >= 0x340 else 1
    st[0x300] = 3 if u > 63 else 1 if u else 0
    if int(r[0x773]) == 6 and 0 < r[0x340] < 0x40: E = {}; parse(r, 0x341, 0x341 + int(r[0x340]), pp, E); D.update(E); st.update({a: 1 for a in E}); st[0x340] = 1
    for a in range(0x301, 0x340):
        if a not in D: st[a] = 2
    if u > 63: D[0x340] = None
    if keep is not None:
        E = {}; parse(keep, 0x389, 0x3a7, pp, E)
        for a in range(0x389, upto):
            if r[a] == keep[a] and not (0x398 <= a <= 0x39d and upto > 0x3a5 and f >= 4761): D[a] = E.get(a); st[a] = 3
    if f >= 4761: st[0x398] = 3
    if f >= 5191: st.update({0x99: 3, 0x9a: 3, 0x9b: 3})
    if f >= 5000: st.update({0x117: 3, 0x118: 3})
    if r[0xe8] < 0x80 and f > 5000: st[0xe8] = 3
    im = Image.new("RGB", (GX + 16 * CW + 6, PH), "#ffffff"); d = ImageDraw.Draw(im); d.text((0, 7), T("資料區（記憶體 RAM）：一格 = 1 byte", "Data area (RAM): one cell = one byte"), font=F(24, True), fill=INK); t = T("黑 = 對應位置　藍 = 讀寫資料　紅 = CPU 執行", "black = where it is   blue = read / write   red = CPU runs"); x = GX + 16 * CW - d.textlength(t, font=F(18, True))
    for s, c in zip(t.split("　" if Z else "   "), (BLK, BLUE, RED)): d.text((x, 13), s, font=F(18, True), fill=c); x += d.textlength(s + ("　" if Z else "   "), font=F(18, True))
    for i, b in enumerate(ROWS):
        y = ytop(i); d.text((0, y + 5), f"${b:04X}", font=F(17, True, True), fill=INK); d.text((0, y + 26), RN.get(b, ""), font=fit(d, RN.get(b, ""), 90, 15), fill=MID)
        for c in range(16): a = b + c; im.paste(cell(a, int(r[a]), D.get(a), st.get(a, 0), pp), (GX + c * CW, y))
    d.rectangle((GX - 3, GY - 3, GX + 16 * CW + 2, GY + 4 * CH + 2), outline=INK, width=3); return im, names
def pad(d, x, y, v, name):
    d.text((x, y), name, font=F(24, True), fill=INK); d.text((x + 325 - d.textlength(f"{v:02X}", font=F(24, True, True)), y + 3), f"{v:02X}", font=F(24, True, True), fill=INK); y += 38; d.rounded_rectangle((x, y, x + 325, y + 110), 12, fill=INK); on = lambda b: Y if v & b else "#4a4a48"; cx, cy = x + 62, y + 55
    d.rectangle((cx - 13, cy - 13, cx + 13, cy + 13), fill="#4a4a48")
    for b, r in ((8, (-13, -42, 13, -14)), (4, (-13, 14, 13, 42)), (2, (-42, -13, -14, 13)), (1, (14, -13, 42, 13))): d.rectangle((cx + r[0], cy + r[1], cx + r[2], cy + r[3]), fill=on(b))
    for b, px, t in ((32, 120, "SELECT"), (16, 173, "START")): d.rounded_rectangle((x + px, y + 57, x + px + 44, y + 75), 9, fill=on(b)); d.text((x + px + 22 - d.textlength(t, font=F(11)) / 2, y + 35), t, font=F(11), fill="#ffffff")
    for b, px, t in ((64, 230, "B"), (128, 276, "A")): d.ellipse((x + px, y + 37, x + px + 37, y + 74), fill=on(b)); d.text((x + px + 18 - d.textlength(t, font=F(20, True)) / 2, y + 40), t, font=F(20, True), fill=INK if v & b else "#ffffff")
ROML = [("$88FD", T("把地圖的圖寫進清單", "queue level pictures")), ("$B98A", T("清除藤蔓", "erase vines")), ("$9508", T("讀取地圖", "read the level")), ("$82A0", T("選擇世界", "choose the world")), ("$82E1", T("遊戲模式 + 1", "game mode + 1"))]
def left(g, r, p, f, title, lines, rom=-1, pc=None, cpu=None):     # rom: 程式區目前執行的列；-1 一般；None = CPU 不在程式區
    im = Image.new("RGB", (850, PH), "#ffffff"); d = ImageDraw.Draw(im); im.paste(g, (16, 12)); ptr = int(r[0xe7]) | int(r[0xe8]) << 8; u = int(r[0x300]); y = 12
    for nm, val, hot in ((T("清單 1 用量", "list 1 used"), f"{u} / 63", u > 63), (T("藤蔓數", "vines"), str(int(r[0x398])), f >= 4760 and r[0x398] > 3), (T("地圖指標", "level pointer"), f"${ptr:04X}", ptr < 0x8000), (T("世界", "world"), str(int(r[0x75f]) + 1), r[0x75f] == 7), (T("模式", "mode"), (T("遊戲中", "playing"), T("勝利", "victory"))[int(r[0x770]) - 1] if r[0x770] else "", r[0x770] == 2)):
        d.rectangle((670, y, 836, y + 98), fill=Y if hot else SOFT); d.text((680, y + 8), nm, font=F(19), fill=INK if hot else MID); d.text((680, y + 38), val, font=F(34 if len(val) < 8 else 30, True), fill=INK); y += 107
    pad(d, 16, 546, p[0], T("1P 手把", "Player 1")); pad(d, 511, 546, p[1], T("2P 手把", "Player 2"))
    cpubox(d, rom, pc, cpu)
    d.rectangle((432, 706, 836, 952), fill=SOFT); d.text((444, 710), title, font=F(22, True), fill=INK); y = 742
    for s in lines[-7:]: d.text((444, y), s, font=fit(d, s, 384, 21), fill=INK); y += 29
    return im
STG = [T("把清單送到畫面", "send the draw list"), T("聲音", "sound"), T("讀兩支手把", "read controllers"), T("計時、捲軸", "timers, scrolling"), T("遊戲邏輯", "game logic"), T("沒事，等下一幀", "idle until next frame")]
def cpubox(d, rom, pc, cpu):        # 左下: CPU 現在在哪裡。暫停時列出位址；遊戲進行時列出這一幀實際走過哪些程式 (量到的)
    out = rom is None or bool(cpu and cpu[2]); d.rectangle((16, 706, 420, 952), fill=SOFT if out else "#fbe9e7", outline=SLAB if out else RED, width=3); d.text((28, 710), T("CPU 在哪裡", "Where the CPU is"), font=F(22, True), fill=INK)
    if cpu:
        fr, bins, ram = cpu; tot = max(1, sum(fr)); d.text((28, 737), T("這一幀的時間花在哪", "time spent in this frame"), font=F(16), fill=MID)
        for k, t in enumerate(STG): y = 760 + k * 23; w = 150 * fr[k] / tot; d.text((28, y), t, font=fit(d, t, 170, 17), fill=INK); d.rectangle((204, y + 5, 204 + max(1, w), y + 19), fill=RED if k == 4 else "#b9b9b2" if k == 5 else (120, 60, 60)); d.text((362, y), f"{100 * fr[k] / tot:.0f}%", font=F(16, True, True), fill=INK)
        d.text((28, 900), T("程式區裡走過的位址", "addresses visited in the program area"), font=F(15), fill=MID); d.rectangle((26, 921, 411, 944), fill="#ffffff", outline=SLAB)
        for k in range(384):
            if bins[k]: d.line((27 + k, 922, 27 + k, 943), fill=RED)
        t = T("離開過程式區！", "left the program area!") if ram else T("都在程式區", "program area only")
    else:
        d.text((28, 738), T("程式區（卡帶 ROM）的幾段程式：", "some code in the program area (ROM):"), font=fit(d, T("程式區（卡帶 ROM）的幾段程式：", "some code in the program area (ROM):"), 380, 16), fill=MID)
        for k, (ad, t) in enumerate(ROML):
            y = 764 + k * 36
            if k == rom: d.rectangle((24, y, 412, y + 33), fill=RED)
            d.text((32, y + 5), ad, font=F(18, True, True), fill="#ffffff" if k == rom else INK); d.text((110, y + 2), t, font=fit(d, t, 230, 19), fill="#ffffff" if k == rom else INK)
        t = (pc or "$8057") + " " + (T("資料區！", "DATA AREA!") if rom is None else T("等下一幀", "waiting") if (pc or "$8057") == "$8057" else T("程式區", "program"))
    w = d.textlength(t, font=F(18, True)); d.rounded_rectangle((402 - w, 710, 414, 736), 5, fill=RED); d.text((408 - w, 709), t, font=F(18, True), fill="#ffffff")
PLAN = [(4461, "變大、拿火焰花", "get the fire flower"), (4756, "同時打倒四個敵人", "four enemies at once"), (4758, "清單滿出來", "overflow the list"), (4760, "藤蔓變成 36 條", "36 vines"), (5000, "留下 1D DD", "leave 1D DD"), (5191, "擺好 6C 4A 1F", "place 6C 4A 1F"), (5313, "第一次 JMP：世界 8", "JMP 1: World 8"), (5533, "第二次 JMP：結局", "JMP 2: the ending")]
def plan(d, f, y=964):              # 計劃進度條
    cur = next((k for k, x in enumerate(PLAN) if f <= x[0]), 8); x = 28; w = (W - 56 - 7 * 6) / 8
    for k, (a, z, e) in enumerate(PLAN):
        c = Y if k < cur else "#ffffff" if k == cur else "#3a3a38"; ink = INK if k <= cur else "#b4b4ae"; d.rounded_rectangle((x, y, x + w, y + 28), 5, fill=c, outline=(224, 40, 40) if k == cur else c, width=3); t = f"{k + 1} " + T(z, e) + (" ✓" if k < cur else ""); ft = fit(d, t, w - 14, 18, True); d.text((x + w / 2 - d.textlength(t, font=ft) / 2, y + 14 - ft.size * .72), t, font=ft, fill=ink); x += w + 6
KIND = {"info": (T("說明", "Note"), BLK), "look": (T("對照畫面", "On screen"), BLK), "read": (T("讀資料", "Read data"), BLUE), "write": (T("寫資料", "Write data"), BLUE), "exec": (T("執行指令", "Run code"), RED), "play": (T("遊戲進行中", "Playing"), (90, 90, 86))}
def capbar(t, f, kind="play"):
    im = Image.new("RGB", (W, Ht - PH), INK); d = ImageDraw.Draw(im); plan(d, f, 4); nm, col = KIND[kind]; w = d.textlength(nm, font=F(25, True)) + 26; d.rounded_rectangle((28, 54, 28 + w, 98), 8, fill=col, outline="#ffffff", width=2); d.text((41, 57), nm, font=F(25, True), fill="#ffffff"); x = 28 + w + 20; room = W - x - 330
    L = [t]
    if d.textlength(t, font=F(33, True)) > room:     # 太長就分兩行
        k = min((i for i, c in enumerate(t) if c in ("，。：；、" if Z else " ")), key=lambda i: abs(d.textlength(t[:i + 1], font=F(30, True)) - d.textlength(t, font=F(30, True)) / 2), default=len(t) // 2); L = [t[:k + 1].strip(), t[k + 1:].strip()]
    if len(L) == 1: ft = fit(d, t, room, 38, True); d.text((x, 76 - ft.size * .72), t, font=ft, fill="#ffffff")
    else:
        s = min(fit(d, q, room, 31, True).size for q in L)
        for i, q in enumerate(L): d.text((x, 34 + i * 41), q, font=F(s, True), fill="#ffffff")
    q = f"{max(0, min(f, 5533) - 195) / 60.0988:.1f} " + T("秒", "s"); d.text((W - 36 - d.textlength(q, font=F(34, True)), 36), q, font=F(34, True), fill=Y); q = T(f"第 {f} 幀，從可操作起算", f"frame {f}, from first control"); d.text((W - 36 - d.textlength(q, font=F(18)), 84), q, font=F(18), fill="#cfcfca"); return im
def load_icons(n):                 # 從畫面上的瑪利歐與磚塊取圖示 (n: 已跑到第 5191 幀)
    o = n.b; g = MES[n.img()]; sky = MES[int(n.ppu()[0x800])]
    c = g[175:191, 90:107]; k = (np.abs(c.astype(int) - sky).sum(2) > 30).astype(np.uint8) * 255; ICON["mario"] = Image.fromarray(np.dstack([c, k]), "RGBA")
    pp = n.ppu(); ICON["brick"] = Image.fromarray(np.dstack([np.concatenate([np.concatenate([np.asarray(tile(t, 1, pp, 8)) for t in r], 1) for r in ((0x45, 0x45), (0x47, 0x47))]), np.full((16, 16), 255, np.uint8)]), "RGBA")
