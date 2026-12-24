"""64 格記憶體畫面的共用元件 (版面、圖塊、清單解讀)。第一個命令列參數 zh|en。"""
import sys, subprocess, wave; from nes import *; from PIL import Image, ImageDraw, ImageFont
LG = sys.argv[1]; Z = LG == "zh"; T = lambda z, e: z if Z else e
src = open(H + "scripts/cmp.py").read(); a = src.index("MES = np.array"); exec(src[a:src.index("\n", a)]); CHR = np.frombuffer(open(ROM, "rb").read()[16 + 0x8000:16 + 0xa000], np.uint8)
W, Ht, PH = 1920, 1080, 960; INK, Y, MID, SOFT, SLAB = "#111111", "#ffe600", "#5c5c58", "#efefeb", "#cfcfc8"; FC = {}
def F(s, b=False, m=False):
    k = (s, b, m)
    if k not in FC: FC[k] = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansMono" + ("-Bold" if b else "") + ".ttf", s) if m else ImageFont.truetype("/usr/share/fonts/opentype/noto/NotoSansCJK-" + ("Bold" if b else "Regular") + ".ttc", s, index=3)
    return FC[k]
def fit(d, t, w, s, b=False):
    while d.textlength(t, font=F(s, b)) > w: s -= 1
    return F(s, b)
m = [tuple(int(x, 16) for x in l.split()) for l in open(H + "data/final.txt")]
ROWS = [0x300 + 16 * i for i in range(12)] + [0x90, 0x110, 0x1f0, 0x4c0]
RN = {0x300: T("待畫清單 1", "draw list 1"), 0x340: T("清單 2", "draw list 2"), 0x390: T("藤蔓", "vines"), 0x3a0: T("座標", "positions"), 0x90: T("物件 X", "object X"), 0x110: T("得分", "scores"), 0x1f0: T("堆疊", "stack"), 0x4c0: T("碰撞框", "hitboxes")}
def role(a):
    r = lambda lo, hi, z, e: T(z, e) if lo <= a <= hi else None
    for q in ((0x300, 0x300, "用量", "used"), (0x301, 0x33f, "殘留", "old"), (0x340, 0x340, "用量 2", "used 2"), (0x341, 0x362, "清單 2", "list 2"), (0x363, 0x36a, "庫巴", "Bowser"), (0x388, 0x388, "火棒", "firebar"), (0x398, 0x398, "藤蔓數", "vines"), (0x399, 0x399, "藤蔓高", "height"), (0x39a, 0x39c, "藤蔓號", "vine id"), (0x39d, 0x39d, "藤蔓 Y", "vine Y"),
              (0x3a0, 0x3a1, "平台", "lift"), (0x3a2, 0x3a6, "槌子", "hammer"), (0x3ad, 0x3ad, "瑪利歐X", "Mario X"), (0x3ae, 0x3ae, "敵人 X", "enemy X"), (0x3af, 0x3af, "火球 X", "fire X"), (0x3b0, 0x3b0, "泡泡 X", "bubble X"), (0x3b1, 0x3b2, "磚塊 X", "block X"), (0x3b3, 0x3b7, "金幣 X", "coin X"),
              (0x3b8, 0x3b8, "瑪利歐Y", "Mario Y"), (0x3b9, 0x3b9, "敵人 Y", "enemy Y"), (0x3ba, 0x3ba, "火球 Y", "fire Y"), (0x3bb, 0x3bb, "泡泡 Y", "bubble Y"), (0x3bc, 0x3bd, "磚塊 Y", "block Y"), (0x3be, 0x3bf, "金幣 Y", "coin Y"), (0x90, 0x92, "磚塊 X", "block X"), (0x93, 0x9b, "金幣 X", "coin X"), (0x9c, 0x9e, "泡泡 X", "bubble X"),
              (0x110, 0x116, "得分", "score"), (0x117, 0x11d, "得分 X", "score X"), (0x11e, 0x11f, "得分 Y", "score Y"), (0x1f0, 0x1ff, "堆疊", "stack"), (0x4c0, 0x4c7, "敵人框", "enemy"), (0x4c8, 0x4cf, "火球框", "fireball")):
        v = r(*q)
        if v: return v
    return ""
NAMES = lambda ad: T("計時器", "timer") if ad == 0x207a else T("金幣數", "coins") if ad == 0x206d else T("分數", "score") if ad == 0x2062 else T("顏色", "colours") if ad >= 0x3f00 else T("配色", "attributes") if ad & 0x3ff >= 0x3c0 else T("磚塊", "block")
def parse(r, p, end, pp, D):     # 解讀清單: D[位址] = (種類, 資料)
    names = []
    while p < end and r[p]:
        ad = int(r[p]) << 8 | int(r[p + 1]); c = int(r[p + 2]); L_ = c & 63; D[p] = ("h", T("位置高", "addr hi")); D[p + 1] = ("h", T("位置低", "addr lo")); D[p + 2] = ("h", T("長度", "length")); names.append((NAMES(ad), ad)); q = p + 3; k = 1 if c & 64 else L_
        for i in range(k):
            x = ad + i * (32 if c & 128 else 1)
            if ad >= 0x3f00: D[q + i] = ("c", int(r[q + i]) & 63)
            elif x & 0x3ff >= 0x3c0: D[q + i] = ("h", T("配色", "attr"))
            else: at = int(pp[(x & 0x400) | 0x3c0 | (x >> 4 & 0x38) | (x >> 2 & 7)]) >> ((x >> 4 & 4) | (x & 2)) & 3; D[q + i] = ("t", int(r[q + i]), at)
        p = q + k
    if p < end: D[p] = ("h", T("結束", "end"))
    return names
def tile(t, at, pp, s, dim):
    b = CHR[0x1000 + t * 16:0x1010 + t * 16]; v = np.array([[(b[y] >> 7 - x & 1) | (b[y + 8] >> 7 - x & 1) << 1 for x in range(8)] for y in range(8)]); pal = [int(pp[0x800])] + [int(pp[0x800 + at * 4 + k]) for k in (1, 2, 3)]
    g = np.stack([MES[pal[k] & 63] for k in range(4)])[v].astype(float)
    if dim: g = g * .3 + 239 * .7
    return Image.fromarray(g.astype(np.uint8)).resize((s, s), 0)
CW, CH, GX, GY = 60, 56, 94, 50; cc = {}
def cell(a, v, info, st, pp):     # st: 0 普通 1 使用中 2 殘留 3 異常 4 強調
    pk = bytes(pp[0x800:0x810]) if info and info[0] == "t" else b""; k = (a if not info else 0, v, info, st, pk)
    if k in cc: return cc[k]
    bg = {0: "#ffffff", 1: "#ffffff", 2: SOFT, 3: Y, 4: Y}[st]; im = Image.new("RGB", (CW, CH), bg); d = ImageDraw.Draw(im); dim = st == 2; ink = "#9a9a94" if dim else INK; h = f"{v:02X}"
    if info and info[0] == "t":
        blank = v == 0x24; d.text((CW / 2 - d.textlength(h, font=F(13, True, True)) / 2, 1), h, font=F(13, True, True), fill=ink); im.paste(tile(v, info[2], pp, 32, dim), (14, 18)); d.rectangle((13, 17, 46, 50), outline=ink if not dim else SLAB)
        if blank: t = T("空白", "blank"); d.text((CW / 2 - d.textlength(t, font=F(13)) / 2, 25), t, font=F(13), fill="#ffffff" if not dim else ink)
    elif info and info[0] == "c": d.text((CW / 2 - d.textlength(h, font=F(13, True, True)) / 2, 1), h, font=F(13, True, True), fill=ink); d.rectangle((14, 18, 46, 50), fill=tuple(int(x) for x in MES[info[1]]), outline=ink)
    else: t = info[1] if info else role(a); f = fit(d, t, CW - 6, 14); d.text((CW / 2 - d.textlength(t, font=f) / 2, 4), t, font=f, fill=MID if not dim and st < 3 else ink); d.text((CW / 2 - d.textlength(h, font=F(21, True, True)) / 2, 25), h, font=F(21, True, True), fill=ink)
    d.rectangle((0, 0, CW - 1, CH - 1), outline=INK if st in (1, 4) else SLAB, width=3 if st == 4 else 1); cc[k] = im; return im
def grid(r, pp, f, hot=(), over=None):
    D, st = {}, {}; u = int(r[0x300]); names = parse(r, 0x301, min(0x301 + u + 1, 0x360), pp, D) if u else []
    for a in D: st[a] = 3 if a >= 0x340 else 1
    if u: D.pop(0x300, None); st[0x300] = 3 if u > 63 else 1
    if int(r[0x773]) == 6 and f != 4760 and 0 < r[0x340] < 0x40: E = {}; parse(r, 0x341, 0x341 + int(r[0x340]), pp, E); D.update(E); st.update({a: 1 for a in E}); st[0x340] = 1
    for a in range(0x301, 0x340):
        if a not in D: st[a] = 2; D[a] = ("t", int(r[a]), 3) if r[a] and u == 0 and False else None
    if f == 4758: D[0x340] = None
    if over == "map": E = {}; parse(r, 0x389, 0x3a7, pp, E); D.update(E); st.update({a: 3 for a in E}); D[0x3a6] = ("h", T("結束", "end")); st[0x340] = 3
    elif f >= 4760 and f < 5600: st[0x398] = 3
    if f >= 5191: st.update({0x99: 3, 0x9a: 3, 0x9b: 3}); D.update({0x99: ("h", "JMP"), 0x9a: ("h", T("位址低", "to lo")), 0x9b: ("h", T("位址高", "to hi"))}); D[0x90] = ("h", "BVC"); D[0x91] = ("h", "+7")
    if f >= 4997: st.update({0x117: 3, 0x118: 3})
    for a in hot: st[a] = 4
    im = Image.new("RGB", (GX + 16 * CW + 6, PH), "#ffffff"); d = ImageDraw.Draw(im); d.text((0, 8), T("記憶體：粗框 = 64 格清單（1 格計數 + 63 格內容）", "Memory: thick box = the 64-cell list (1 count + 63)"), font=F(24, True), fill=INK); t = T("黑框 = 使用中　灰 = 殘留　黃 = 異常或關鍵", "outlined = in use  grey = old  yellow = corrupted / key"); d.text((GX + 16 * CW - d.textlength(t, font=F(17)), 14), t, font=F(17), fill=MID)
    for i, b in enumerate(ROWS):
        y = GY + i * CH + (6 if i >= 4 else 0) + (6 if i >= 12 else 0); d.text((0, y + 8), f"${b:04X}", font=F(17, True, True), fill=INK); d.text((0, y + 29), RN.get(b, ""), font=fit(d, RN.get(b, ""), 90, 15), fill=MID)
        for c in range(16): a = b + c; im.paste(cell(a, int(r[a]), D.get(a), st.get(a, 0), pp), (GX + c * CW, y))
    d.rectangle((GX - 3, GY - 3, GX + 16 * CW + 2, GY + 4 * CH + 2), outline=INK, width=3); return im, names
def pad(d, x, y, v, name):
    d.text((x, y), name, font=F(24, True), fill=INK); d.text((x + 325 - d.textlength(f"{v:02X}", font=F(24, True, True)), y + 3), f"{v:02X}", font=F(24, True, True), fill=INK); y += 38; d.rounded_rectangle((x, y, x + 325, y + 116), 12, fill=INK); on = lambda b: Y if v & b else "#4a4a48"; cx, cy = x + 62, y + 58
    d.rectangle((cx - 13, cy - 13, cx + 13, cy + 13), fill="#4a4a48")
    for b, r in ((8, (-13, -42, 13, -14)), (4, (-13, 14, 13, 42)), (2, (-42, -13, -14, 13)), (1, (14, -13, 42, 13))): d.rectangle((cx + r[0], cy + r[1], cx + r[2], cy + r[3]), fill=on(b))
    for b, px, t in ((32, 120, "SELECT"), (16, 173, "START")): d.rounded_rectangle((x + px, y + 60, x + px + 44, y + 78), 9, fill=on(b)); d.text((x + px + 22 - d.textlength(t, font=F(11)) / 2, y + 38), t, font=F(11), fill="#ffffff")
    for b, px, t in ((64, 230, "B"), (128, 276, "A")): d.ellipse((x + px, y + 40, x + px + 37, y + 77), fill=on(b)); d.text((x + px + 18 - d.textlength(t, font=F(20, True)) / 2, y + 43), t, font=F(20, True), fill=INK if v & b else "#ffffff")
def left(g, r, p, f, title, steps):
    im = Image.new("RGB", (850, PH), "#ffffff"); d = ImageDraw.Draw(im); im.paste(g, (16, 12)); ptr = int(r[0xe7]) | int(r[0xe8]) << 8; u = int(r[0x300]); y = 12
    for nm, val, hot in ((T("清單 1 用量", "list 1 used"), f"{u} / 63", u > 63), (T("藤蔓數", "vines"), str(int(r[0x398])), f >= 4760 and r[0x398] > 3), (T("地圖資料", "level data"), f"${ptr:04X}", ptr < 0x8000), (T("世界", "world"), str(int(r[0x75f]) + 1), r[0x75f] == 7), (T("模式", "mode"), (T("遊戲中", "playing"), T("勝利", "victory"))[int(r[0x770]) - 1] if r[0x770] else "", r[0x770] == 2)):
        d.rectangle((670, y, 836, y + 98), fill=Y if hot else SOFT); d.text((680, y + 8), nm, font=F(19), fill=INK if hot else MID); d.text((680, y + 38), val, font=F(34 if len(val) < 8 else 30, True), fill=INK); y += 107
    pad(d, 16, 548, p[0], T("1P 手把", "Controller 1")); pad(d, 511, 548, p[1], T("2P 手把", "Controller 2")); d.text((16, 712), title, font=F(24, True), fill=INK); d.rectangle((16, 748, 836, 950), fill=SOFT); y = 756
    for k, s in enumerate(steps[-7:]): d.text((28, y), s, font=fit(d, s, 795, 23), fill=INK); y += 27
    return im
def capbar(t, f):
    im = Image.new("RGB", (W, Ht - PH), INK); d = ImageDraw.Draw(im); ft = fit(d, t, W - 420, 40, True); d.text((36, 60 - ft.size * .72), t, font=ft, fill="#ffffff"); q = f"{max(0, min(f, 5533) - 195) / 60.0988:.1f} " + T("秒", "s"); d.text((W - 36 - d.textlength(q, font=F(38, True)), 14), q, font=F(38, True), fill=Y); q = T(f"第 {f} 幀，從可操作起算", f"frame {f}, from first control"); d.text((W - 36 - d.textlength(q, font=F(20)), 74), q, font=F(20), fill="#cfcfca"); return im
