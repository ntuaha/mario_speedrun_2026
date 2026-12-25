"""產生說明影片: 遊戲畫面 + 兩支手把 + 關鍵記憶體 + 字幕；關鍵瞬間停格。make_video.py 聲音.wav 輸出.mp4 [只存預覽圖的幀...]"""
import sys, subprocess, wave; from nes import *; from PIL import Image, ImageDraw, ImageFont
src = open(H + "scripts/cmp.py").read(); a = src.index("MES = np.array"); exec(src[a:src.index("\n", a)])
WAV, OUT, PREV = sys.argv[1], sys.argv[2], [int(x) for x in sys.argv[3:]]
W, Ht, GW, GH = 1920, 1080, 1170, 960; INK, BG, Y, MID, SOFT, SLAB = "#111111", "#ffffff", "#ffe600", "#5c5c58", "#efefeb", "#d6d6d0"
_c = {}
def F(s, b=False, m=False):
    k = (s, b, m)
    if k not in _c: _c[k] = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansMono" + ("-Bold" if b else "") + ".ttf", s) if m else ImageFont.truetype("/usr/share/fonts/opentype/noto/NotoSansCJK-" + ("Bold" if b else "Regular") + ".ttc", s, index=3)
    return _c[k]
assert "TC" in F(20).getname()[0], F(20).getname()
m = [tuple(int(x, 16) for x in l.split()) for l in open(H + "data/final.txt")]
# 字幕 (起始幀, 文字)；停格 (幀: 秒數, 字幕, CPU 步驟)
CAP = [(31, "從開機開始，只用按鍵重現 2-1 的任意程式碼執行（ACE），沒有修改記憶體"), (260, "1-1 和 1-2 與公開的 TAS 1715 逐格相同，還沒有異常"), (2110, "1-2：前往傳送區，準備走水管到 2-1"), (3773, "進入 2-1。目標是讓遊戲寫壞自己的記憶體"),
       (4150, "先吃蘑菇和火焰花，之後需要火球"), (4560, "把四個敵人引到一起，準備同時打倒"), (4761, "藤蔓數量已經壞了，但遊戲看起來還正常"), (4870, "打倒的敵人會留下得分座標，等一下會被當成地圖讀"), (5000, "撞金幣磚：金幣動畫的座標會留在記憶體裡"),
       (5192, "指令準備好了，接著要讓 CPU 走到那裡"), (5249, "遊戲本身的暫停，45 幀。沒有它，後面會卡死"), (5293, "火球在空中飛，瑪利歐走向藏有藤蔓的磚塊"), (5314, "世界變成 8-1。地圖指標也壞了，遊戲開始把記憶體當成地圖"), (5440, "再等一次：地圖讀到殘留的得分座標時，會再發生一次 JMP"),
       (5534, "模式變成「勝利」。遊戲看到世界是 8，就播放完整結局"), (6067, "THANK YOU MARIO!  結局文字開始出現"), (6700, "從可以操作算起 88.8 秒進入結局")]
JMP = "$0099: 6C 4A 1F  JMP ($1F4A)"
STOP = {
 4751: (4.5, "兩顆火球在同一幀打倒四個敵人，會同時產生四筆分數", []),
 4756: (5.5, "四筆分數加上計時器，把畫面緩衝區寫到 62 格，上限是 63", []),
 4758: (6.0, "這時頂碎磚塊，再寫一筆就滿出來，蓋掉後面的「緩衝區 2 起點」", []),
 4760: (7.0, "下一欄地圖寫錯位置，把藤蔓數量從 0 改成 36。這就是寫壞的瞬間", []),
 5191: (7.0, "金幣留下的座標剛好拼成一條 JMP：目的地是兩支手把按鍵組成的位址", [JMP, "$1F4A = 1P 和 2P 正在按的鍵"]),
 5312: (8.0, "撞出藤蔓。火球剛好在 X = E7；1P 按 A + Select，2P 按 A + 左", ["1P = A0，2P = 82", "合起來就是位址 $82A0"]),
 5313: (17., "第一次 JMP：CPU 離開遊戲程式，執行記憶體裡的資料（用的是上一幀的按鍵）", ["清除 37 條藤蔓，讀到火球 X = E7", "把 0 寫到 $0110 + E7 = $01F7", "返回位址 $B98F 變成 $008F", "$0090: 50 07     BVC $0099", JMP, "手把 A0、82 → JMP $82A0", "$830E: 世界 = 7，畫面顯示 8-1"]),
 5533: (19., "第二次 JMP：1P 按 A + B + Select + 右，2P 按 A + 左", ["地圖讀到 1D DD，編號超出表格", "CPU 移到 $04C9，那裡是火球碰撞框", "$04C9: 86 08     STX $08", "$04CB: 8E 44 91  STX $9144", "$04CE: 4C 99 00  JMP $0099", JMP, "手把 E1、82 → JMP $82E1", "$82F2: 模式 1 → 2，也就是勝利"])}
SLOW = lambda f: 6 if 4745 <= f <= 4762 or 5305 <= f <= 5316 or 5527 <= f <= 5537 else 1
END = 6985
def tw(d, s, f): return d.textlength(s, font=f)
def pad(d, x, y, v, name):
    d.text((x, y), name, font=F(26, True), fill=INK); y += 40; d.rounded_rectangle((x, y, x + 325, y + 130), 12, fill=INK); on = lambda b: Y if v & b else "#4a4a48"
    cx, cy = x + 62, y + 65
    d.rectangle((cx - 13, cy - 13, cx + 13, cy + 13), fill="#4a4a48")
    for b, r in ((8, (-13, -42, 13, -14)), (4, (-13, 14, 13, 42)), (2, (-42, -13, -14, 13)), (1, (14, -13, 42, 13))): d.rectangle((cx + r[0], cy + r[1], cx + r[2], cy + r[3]), fill=on(b))
    for b, px, t in ((32, 120, "SELECT"), (16, 173, "START")): d.rounded_rectangle((x + px, y + 66, x + px + 44, y + 84), 9, fill=on(b)); d.text((x + px + 22 - tw(d, t, F(11)) / 2, y + 44), t, font=F(11), fill="#ffffff")
    for b, px, t in ((64, 230, "B"), (128, 276, "A")): d.ellipse((x + px - 1, y + 46, x + px + 37 - 1, y + 83), fill=on(b)); d.text((x + px + 18 - tw(d, t, F(20, True)) / 2, y + 49), t, font=F(20, True), fill=INK if v & b else "#ffffff")
    d.text((x + 325 - tw(d, f"{v:02X}", F(26, True, True)), y - 38), f"{v:02X}", font=F(26, True, True), fill=INK)
def rows(r, f):
    ptr = int(r[0xe7]) | int(r[0xe8]) << 8; h = lambda *z: " ".join(f"{int(r[k]):02X}" for k in z); u, v = int(r[0x300]), int(r[0x398]); ing = f >= 3936
    return [("$0300", "畫面緩衝區 1 用量", f"{u} / 63" + (" 滿出" if u > 63 else ""), u >= 62 and f >= 4756), ("$0340", "緩衝區 2 起點", h(0x340), int(r[0x340]) >= 0x40 and f >= 4756), ("$0398", "藤蔓數量", f"{v:02X}（{v} 條）", v > 2 and f >= 4760), ("$03AF", "火球的畫面 X", h(0x3af), int(r[0x3af]) == 0xe7 and f == 5312),
            ("$0099", "金幣座標", h(0x99, 0x9a, 0x9b), ing and h(0x99, 0x9a, 0x9b) == "6C 4A 1F"), ("$0117", "殘留的得分座標", h(0x117, 0x118), h(0x117, 0x118) == "1D DD"), ("$00E7", "地圖資料指標", f"${ptr:04X}" + ("（記憶體）" if 0 < ptr < 0x8000 and f > 5300 else ""), 0 < ptr < 0x8000 and f > 5300),
            ("$075F", "世界", f"{int(r[0x75f])}（世界 {int(r[0x75f]) + 1}）", int(r[0x75f]) == 7), ("$0770", "遊戲模式", f"{int(r[0x770])}（" + ["標題", "遊戲中", "勝利", "結束"][int(r[0x770]) & 3] + "）", int(r[0x770]) == 2)]
def panel(R, p, f, steps, title):
    im = Image.new("RGB", (W - GW, GH), BG); d = ImageDraw.Draw(im); x = 32
    pad(d, x, 18, p[0], "1P 手把"); pad(d, x + 361, 18, p[1], "2P 手把")
    d.text((x, 208), "關鍵記憶體", font=F(26, True), fill=INK); d.text((x + 150, 214), "黃色 = 已經異常或到達關鍵值", font=F(19), fill=MID); y = 250
    for ad, nm, val, hot in R:
        if hot: d.rectangle((x - 8, y, W - GW - 24, y + 44), fill=Y)
        d.text((x, y + 9), ad, font=F(21, False, True), fill=INK if hot else MID); d.text((x + 88, y + 5), nm, font=F(23), fill=INK); d.text((W - GW - 34 - tw(d, val, F(25, True)), y + 3), val, font=F(25, True), fill=INK); y += 46; d.line((x, y - 1, W - GW - 32, y - 1), fill=SLAB)
    y += 14; d.text((x, y), title, font=F(26, True), fill=INK); y += 42; d.rectangle((x - 8, y, W - GW - 24, GH - 14), fill=SOFT); y += 7
    for k, s in enumerate(steps):
        code = s[0] == "$" and ":" in s; d.text((x + 6, y), f"{k + 1}", font=F(21, True), fill=MID)
        if code and " " in s[:8] and "模式" not in s and "世界" not in s: d.text((x + 36, y + 2), s, font=F(21, True, True), fill=INK)
        else: d.text((x + 36, y - 1), s, font=F(23), fill=INK)
        y += 27
    return im
def capbar(t, f):
    im = Image.new("RGB", (W, Ht - GH), INK); d = ImageDraw.Draw(im); s = 40
    while tw(d, t, F(s, True)) > W - 430: s -= 1
    d.text((36, 60 - s * .72), t, font=F(s, True), fill="#ffffff"); sec = max(0, min(f, 5533) - 195) / 60.0988; q = f"{sec:.1f} 秒"
    d.text((W - 36 - tw(d, q, F(38, True)), 14), q, font=F(38, True), fill=Y); q = f"第 {f} 幀，從可操作起算"; d.text((W - 36 - tw(d, q, F(20)), 74), q, font=F(20), fill="#cfcfca"); return im
n = Nes(); cur = CAP[0][1]; tl = []; ch = {}
def frame(g, R, p, f, steps, title, cap):
    k = (tuple(R), p, tuple(steps), title)
    if ch.get("pk") != k: ch["pk"], ch["p"] = k, panel(R, p, f, steps, title)
    q = (cap, f)
    if ch.get("ck") != q: ch["ck"], ch["c"] = q, capbar(cap, f)
    im = Image.new("RGB", (W, Ht)); im.paste(g, (0, 0)); im.paste(ch["p"], (GW, 0)); im.paste(ch["c"], (0, GH)); return im
if not PREV: ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{Ht}", "-r", "60", "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p", OUT + ".v.mp4"], stdin=subprocess.PIPE)
ROMT = ["CPU 正在執行遊戲卡帶裡的程式"]
for f in range(2, END + 1):
    n.frame(*m[f]); 
    for s, t in CAP: cur = t if s == f else cur
    if f < 33 or (PREV and f not in PREV): continue
    r = n.ram; g = Image.fromarray(MES[n.img()]).resize((1280, 960), 0).resize((GW, GH), Image.BOX); R = rows(r, f); p = m[f]
    if f in STOP:
        sec, cap, steps = STOP[f]; N = int(sec * 60); title = "CPU 執行了什麼" if f in (5313, 5533) else "說明" if steps else "CPU"
        shown = -1
        for z in range(N):
            c = min(len(steps), 1 + int(z / (N * .8) * len(steps))) if steps else 0
            if c != shown: b = frame(g, R, p, f, steps[:c] or ROMT, title, cap); raw = b.tobytes(); shown = c
            if PREV: break
            ff.stdin.write(raw)
        if PREV: frame(g, R, p, f, steps or ROMT, title, cap).save(f"{OUT}_{f}.png")
        tl.append((f, N, True)); continue
    b = frame(g, R, p, f, ROMT, "CPU", cur); k = 240 if f == 33 else 300 if f == END else SLOW(f)
    if PREV: b.save(f"{OUT}_{f}.png"); continue
    raw = b.tobytes()
    for z in range(k): ff.stdin.write(raw)
    tl.append((f, k, k > 1))
if PREV: sys.exit()
ff.stdin.close(); ff.wait()
# 聲音: 正常速度的連續段落照原速 (重取樣到 60 fps)，停格與慢動作靜音
w = wave.open(WAV); sr = w.getframerate(); A = np.frombuffer(w.readframes(w.getnframes()), np.int16).reshape(-1, w.getnchannels()).astype(np.float32); spf, o = sr / 60.0988139, sr // 60; buf = []; i = 0
while i < len(tl):
    if tl[i][2]: buf.append(np.zeros((tl[i][1] * o, A.shape[1]), np.float32)); i += 1; continue
    j = i
    while j < len(tl) and not tl[j][2]: j += 1
    t = np.arange((j - i) * o) / o * spf + (tl[i][0] - 1) * spf; t = np.clip(t, 0, len(A) - 2); b = t.astype(int); q = (t - b)[:, None]; seg = A[b] * (1 - q) + A[b + 1] * q; e = min(400, len(seg) // 2); ramp = np.linspace(0, 1, e)[:, None]; seg[:e] *= ramp; seg[-e:] *= ramp[::-1]; buf.append(seg); i = j
x = np.clip(np.concatenate(buf) * 2.2, -32000, 32000).astype(np.int16); z = wave.open(OUT + ".wav", "wb"); z.setnchannels(A.shape[1]); z.setsampwidth(2); z.setframerate(sr); z.writeframes(x.tobytes()); z.close()
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", OUT + ".v.mp4", "-i", OUT + ".wav", "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", OUT], check=True); print("總影格", sum(t[1] for t in tl), "秒", sum(t[1] for t in tl) / 60)
