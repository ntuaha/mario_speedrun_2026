"""破關版影片 (LG=en 為英文)。 video_full.py 聲音.wav 輸出.mp4 | video_full.py --shot 幀 ...
畫面由自己的模擬器重畫，聲音是 BizHawk NesHawk 播同一份按鍵錄的。1080p30、H.264 Level 4.0。
右邊的輸入與加總是用遊戲記憶體另外算的，每幀都和遊戲裡那段程式按下的鍵核對。"""
import sys, os, json, re, subprocess, wave; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from rt import *; from PIL import Image, ImageDraw, ImageFont
EN = os.environ.get("LG") == "en"; Z = lambda z, e: e if EN else z; HZ = 60.0988139; P0 = 3450; END = 36960; KEYS = H + "/nets/full_run.txt"
m = [tuple(int(x, 16) for x in l.split()) for l in open(KEYS)]; J = json.load(open(H + "/nets/chain.json")); GS = [genome(d["net"]) for d in J]
src = open(H + "/../scripts/cmp.py").read(); a = src.index("MES = np.array"); exec(src[a:src.index("\n", a)])
INK, SOFT, MID, RED, BLUE, GRN, LINE = "#16181d", "#f3f3ef", "#5c5f66", "#c81e1e", "#145cd6", "#0b7a3b", "#c9cac4"; FC = {}
def F(s, b=False, m=False):
    if (s, b, m) not in FC: FC[s, b, m] = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansMono" + ("-Bold" if b else "") + ".ttf", s) if m else ImageFont.truetype("/usr/share/fonts/opentype/noto/NotoSansCJK-" + ("Bold" if b else "Regular") + ".ttc", s, index=3)
    return FC[s, b, m]
S = 4; GX, GY, X0, X1 = 30, 60, 1084, 1890
def wrap(d, x, y, t, s, w, fill=INK, b=False, lh=1.45):
    for para in t.split("\n"):
        cur = ""
        for ch in (re.findall(r"\S+\s*", para) if EN else re.findall(r"[A-Za-z0-9./$,-]+|.", para)):
            if d.textlength(cur + ch, font=F(s, b)) > w and ch not in "，。、：）」" and cur: d.text((x, y), cur, fill, F(s, b)); y += int(s * lh); cur = ""
            cur += ch
        d.text((x, y), cur, fill, F(s, b)); y += int(s * lh)
    return y
# ---- 先跑一遍，找出每次收資料的起點
def prescan():
    n = Nes(); r = n.ram; L = []; p = 0; end = 0
    for f in range(2, END):
        n.frame(*m[f]); q = int(r[0x776]) & 1
        if f > P0 + 300 and q and not p and r[0x772] == 3 and (not L or f > L[-1] + KLOAD): L.append(f)
        if r[0x770] == 2 and not end: end = f
        p = q
    return L, end
LD, AXE = prescan(); assert len(LD) == len(J), (len(LD), len(J)); FIRST = LD[0]
NET_NO = {}; k = 0
for i, d in enumerate(J):
    if d["lv"] != 99: k += 1; NET_NO[i] = k
NN = k; TOTW = sum(1 for i in NET_NO for o in GS[i]["w"] for v in o if v)
NAME = [Z(d["name"], d["name"].replace("開頭", "intro").replace("藤蔓", "vine").replace("傳送區", "warp zone").replace("房間", "room")) for d in J]
NM = [(0x80, "A"), (0x40, "B"), (0x20, Z("選擇", "Sel")), (0x10, Z("開始", "Start")), (8, Z("上", "U")), (4, Z("下", "D")), (2, Z("左", "L")), (1, Z("右", "R"))]
def pads(d, y, f):
    for i, v in enumerate(m[f]):
        d.text((X0, y + 5), Z(f"{i + 1}P 手把", f"Pad {i + 1}"), INK, F(26, True))
        for k, (bit, n_) in enumerate(NM):
            x = X0 + 130 + k * 72; on = v & bit; d.rounded_rectangle((x, y, x + 66, y + 44), 8, fill=INK if on else SOFT, outline=LINE); d.text((x + 33, y + 22), n_, "#fff" if on else MID, F(22, bool(on)), anchor="mm")
        d.text((X0 + 725, y + 22), f"${v:02X}", INK, F(26, True, True), anchor="lm"); y += 56
    return y
def chips(d, i, y):                                   # 13 個網路走到哪一個
    w = (X1 - X0) / NN; no = NET_NO.get(i)
    for k in range(1, NN + 1): x = X0 + (k - 1) * w; done = no and k < no or not no and any(v == k and j < i for j, v in NET_NO.items()); d.rounded_rectangle((x, y, x + w - 6, y + 36), 6, fill=GRN if k == no else "#cfe6d7" if done else SOFT, outline=LINE); d.text((x + w / 2 - 3, y + 18), str(k), "#fff" if k == no else INK, F(21, k == no), anchor="mm")
    return y + 50
def feats(r, g):                                      # 和 final.c 的 feat() 相同
    x0 = int(r[0x86]); pg = int(r[0x6d]); my = int(r[0xce]); px = pg * 256 + x0; f = []
    for i in range(NP): x = x0 + g["dx"][i]; c = (((pg + (x >> 8)) & 1) << 4) | ((x & 255) >> 4); t = int(r[0x500 + (c >> 4) * 0xd0 + g["row"][i] * 16 + (c & 15)]); f.append(int(t != 0 and t != 0xc2))
    for e in range(NE): f.append(int(any(r[0xf + k] and ((int(r[0x87 + k]) - x0 - g["ex"][e] + 32) & 255) < g["ew"][e] and (g["eh"][e] == 255 or ((int(r[0xcf + k]) - my - g["ey"][e] + 128) & 255) < g["eh"][e]) for k in range(6))))
    for i in range(NX): q = g["xw"][i] >> 6; f.append(int(((px >> 4) - g["xa"][i] & 255) < (g["xw"][i] & 63) and (not q or q == (1 if my >= 96 else 2))))
    return px, f + [int(my >= g["yt"]), int(r[0x9f] >= 128), int(r[0x1d] != 0), 1]
def think(r, g):
    px, f = feats(r, g); s = []
    for o in range(NO): v = -sum(w * q for w, q in zip(g["w"][o], f)) & 255; s.append(-(v - 256 if v > 127 else v))
    p = [v > 0 for v in s]; return px, f, s, 0x40 | 0x80 * p[0] | (not p[1]) | 4 * p[2] | 2 * p[3] | 8 * p[4]
OUT = [Z("A 跳", "A jump"), Z("放開右", "no Right"), Z("下", "Down"), Z("左", "Left"), Z("上", "Up")]
def label(g, k, mp):
    if k < NP: return Z(f"方框 {mp[k]} 是實心", f"Box {mp[k]} is solid")
    if k < NP + NE: e = k - NP; a = g["ex"][e] - 32; b = a + g["ew"][e]; return Z(f"敵人在前方 {a}～{b}", f"Enemy {a} to {b} px ahead") + (Z("（限高度）", " *") if g["eh"][e] != 255 else "")
    if k < NP + NE + NX: i = k - NP - NE; a = g["xa"][i] * 16; q = g["xw"][i] >> 6; return Z(f"走到 {a}～{a + (g['xw'][i] & 63) * 16}", f"At x {a}–{a + (g['xw'][i] & 63) * 16}") + ["", Z("，低處", ", low"), Z("，高處", ", high")][q]
    return [Z(f"高度在 {g['yt']} 以下", f"Below height {g['yt']}"), Z("正在上升", "Moving up"), Z("在空中", "In the air"), Z("固定值", "Fixed value")][k - NP - NE - NX]
def frame(f, r, pr, scr, hold=None):
    im = Image.new("RGB", (1920, 1080), "#fff"); d = ImageDraw.Draw(im); im.paste(Image.fromarray(MES[scr]).resize((1024, 960), 0), (GX, GY)); i = max([q for q, l in enumerate(LD) if l < f], default=-1); g = GS[i]
    live = pr is not None and i in NET_NO and r[0x772] == 3 and r[0x770] in (1, 0x39) and r[0xe] == 8 and not r[0x776] & 1
    if live:
        px, V, s, btn = pr; u = used(g); mp = {k: q + 1 for q, k in enumerate(k for k in u if k < NP)}; ov = Image.new("RGBA", im.size, (0, 0, 0, 0)); o = ImageDraw.Draw(ov); at = {}
        for k in mp: at.setdefault(((px + g["dx"][k]) // 16 * 16 - prev[0], 32 + g["row"][k] * 16), []).append(k)
        for (x, y), ks in at.items():
            if -16 < x < 256: on = V[ks[0]]; q = (GX + max(0, x) * S, GY + y * S, GX + min(256, x + 16) * S - 1, GY + (y + 16) * S - 1); o.rectangle(q, fill=(200, 30, 30, 120) if on else (255, 255, 255, 70), outline=(200, 30, 30, 255) if on else (20, 92, 214, 255), width=5); o.text(((q[0] + q[2]) / 2, (q[1] + q[3]) / 2), "/".join(str(mp[k]) for k in ks), (255, 255, 255, 255), F(30 if len(ks) == 1 else 22, True), anchor="mm", stroke_width=4, stroke_fill=(0, 0, 0, 255))
        im.paste(ov, (0, 0), ov); d = ImageDraw.Draw(im); d.rectangle((GX + 1024, 0, 1920, 1080), fill="#fff"); d.rectangle((0, 0, 1920, GY - 1), fill="#fff"); d.rectangle((0, GY + 960, 1920, 1080), fill="#fff")
    d.text((GX, 12), Z("構想：Will Echols　1-2 漏洞與按鍵：Mikola Lysenko　擴充：ntuaha", "Idea: Will Echols · 1-2 exploit and inputs: Mikola Lysenko · Extension: ntuaha"), INK, F(Z(26, 22), True)); t = f / HZ; d.text((GX + 1024, 18), f"{int(t // 60)}:{t % 60:04.1f}", MID, F(24, False), anchor="ra"); y = 54
    if hold: d.rounded_rectangle((X0 - 14, y, X1, y + 940), 14, fill=SOFT); d.text((X0 + 14, y + 26), hold[0], INK, F(Z(42, 38), True)); wrap(d, X0 + 14, y + 110, hold[1], Z(31, 29), X1 - X0 - 50, lh=1.5); d.text((X0 + 14, y + 885), Z("畫面暫停中", "Paused for explanation"), MID, F(24)); return im
    if f < P0:
        d.text((X0, y), Z("用漏洞取得控制權", "Taking control with a bug"), INK, F(38, True)); y = pads(d, y + 80, f)
        wrap(d, X0, y + 30, Z("這一段的按鍵是 Mikola Lysenko 的，我們只用前 3,450 幀。\n\n在 1-2 打破兩塊磚之後，遊戲會把兩支手把的按鍵當成程式碼執行。", "These inputs are by Mikola Lysenko. We use the first 3,450 frames.\n\nAfter two bricks break in World 1-2, the game starts running the controller buttons as program code."), 30, X1 - X0)
    elif f <= FIRST:
        d.text((X0, y), Z("放進常駐程式", "Installing the resident code"), INK, F(38, True)); y = pads(d, y + 80, f)
        wrap(d, X0, y + 30, Z("先用按鍵拼出一支小載入器，再收下 79 bytes 的常駐程式。\n\n常駐程式每一幀做兩件事：執行目前的網路，再讓遊戲照常進行。每進一個場地，它就暫停遊戲，收下一個網路。\n\n然後從 1-1 重新開始。", "The buttons first spell a small loader, which then receives 79 bytes of resident code.\n\nEvery frame, that code runs the current network and then lets the game continue. At each new area it pauses the game and receives the next network.\n\nThen World 1-1 restarts."), 30, X1 - X0)
    elif f <= LD[i] + KLOAD:
        k = f - LD[i]; y = chips(d, i, y); auto = i not in NET_NO; d.text((X0, y), Z(f"收下：{NAME[i]}", f"Loading: {NAME[i]}"), INK, F(38, True)); y = pads(d, y + 66, f); a, b = m[f]
        d.text((X0, y + 4), Z(f"遊戲暫停，已收 {k} / {KLOAD} bytes", f"Game paused, {k} / {KLOAD} bytes received"), RED, F(30, True)); y += 56
        for q in range(KLOAD):
            x, yy = X0 + q % 28 * 28.6, y + q // 28 * 28; c = "#d5e3fb" if q < BLK else "#dff3e5" if q >= KLOAD - BLK else "#fde2c8"; d.rectangle((x, yy, x + 26, yy + 25), fill=c if q < k else SOFT, outline=RED if q == k - 1 else None, width=2)
            if q < k: v = m[LD[i] + 1 + q]; d.text((x + 13, yy + 13), f"{v[0] ^ v[1]:02X}", INK, F(14, False, True), anchor="mm")
        y += 20 * 28 + 14
        for c, t in (("#d5e3fb", Z("載入器", "Loader")), ("#fde2c8", Z("放進零碎空位的程式和權重（0 是補滿長度）", "Code and weights for scattered free memory (0 = padding)")), ("#dff3e5", Z("網路的主程式", "Main part of the network"))): d.rectangle((X0, y + 5, X0 + 24, y + 29), fill=c, outline=LINE); d.text((X0 + 38, y), t, INK, F(24)); y += 38
        if auto: wrap(d, X0, y + 4, Z("接下來是遊戲自動走路，這次收的是空網路。", "The next part is an automatic walk, so this network is empty."), 25, X1 - X0, MID)
    elif r[0x770] == 2 or f >= AXE:
        d.text((X0, y), Z("破關！", "The game is beaten!"), GRN, F(60, True)); wrap(d, X0, y + 120, Z(f"第 {AXE:,} 幀碰到斧頭，從開機算起約 {int(AXE / HZ // 60)} 分 {AXE / HZ % 60:.0f} 秒，沒有掉命。\n\n{NN} 個小網路，共 {TOTW} 個權重。遊玩時手把全部放開。", f"Mario touches the axe on frame {AXE:,}, {int(AXE / HZ // 60)} min {AXE / HZ % 60:.0f} s after power-on, without losing a life.\n\n{NN} small networks, {TOTW} weights in all. The controllers are released whenever a network plays."), 32, X1 - X0)
    else:
        y = chips(d, i, y); d.text((X0, y), Z(f"{NAME[i]}", f"{NAME[i]}") + (Z(f"：第 {NET_NO[i]} 個網路", f": network {NET_NO[i]}") if i in NET_NO else ""), INK, F(38, True)); y += 60; assert m[f] == (0, 0), f; d.text((X0, y), Z("手把全部放開，沒有人在按。", "Both controllers released. Nobody is pressing."), GRN, F(25, True)); y += 46
        if i not in NET_NO: wrap(d, X0, y + 20, Z("遊戲自動走路，不需要網路。", "The game walks by itself here. No network needed."), 32, X1 - X0)
        elif not live: wrap(d, X0, y + 20, Z("網路的按鍵現在沒有作用，等遊戲進入下一段。", "The network's buttons have no effect right now. Waiting for the game."), 32, X1 - X0)
        else:
            fs = u + [NI - 1]; os_ = [o for o in range(NO) if any(g["w"][o])]; cw = 84; cx = lambda q: X1 - cw * (len(os_) - q) + cw // 2; rh = min(44, 610 // len(fs)); fz = min(25, rh - 9)
            d.text((X0 + 6, y), Z("看到什麼", "What it sees"), MID, F(22))
            for q, o in enumerate(os_): d.text((cx(q), y + 14), OUT[o], MID, F(Z(21, 18)), anchor="mm")
            y += 34
            for k in fs:
                on = V[k] > 0; d.rounded_rectangle((X0 - 6, y, X1, y + rh - 3), 5, fill="#e4e5de" if on else "#fff"); d.text((X0 + 6, y + rh / 2 - 2), label(g, k, mp), INK if on else "#7d8087", F(fz, on), anchor="lm")
                for q, o in enumerate(os_):
                    w = g["w"][o][k]
                    if w: d.text((cx(q), y + rh / 2 - 2), f"{w:+d}", (RED if w > 0 else BLUE) if on else "#a0a3aa", F(fz, on, True), anchor="mm")
                y += rh
            y += 6; d.line((X0, y, X1, y), fill=INK, width=3); d.text((X0 + 6, y + 26), Z("加總（大於 0 就啟動）", "Sum (above 0 = on)"), INK, F(25, True), anchor="lm")
            for q, o in enumerate(os_): d.text((cx(q), y + 26), f"{s[o]:+d}", RED if s[o] > 0 else INK, F(27, True, True), anchor="mm")
            y += 58
            for q, (t, bit) in enumerate(((Z("左", "Left"), 2), (Z("右", "Right"), 1), (Z("上", "Up"), 8), (Z("下", "Down"), 4), ("B", 0x40), ("A", 0x80))): x = X0 + q * 135; on = btn & bit; d.rounded_rectangle((x, y, x + 125, y + 62), 10, fill=(RED if bit == 0x80 else INK) if on else SOFT, outline=LINE); d.text((x + 62, y + 31), t, "#fff" if on else MID, F(30, True), anchor="mm")
            d.text((X0, y + 74), Z(f"走到 {px}", f"At x = {px}") + (Z("　＊號敵人另有高度限制", "   * also limited by height") if EN and any(NP <= k < NP + NE and g["eh"][k - NP] != 255 for k in u) else ""), MID, F(24))
    return im
HOLD = {90: (11, Z("構想來自 Will Echols", "The idea is Will Echols'"), Z("用 ACE 把神經網路放進瑪利歐，讓它自己玩，是 Will Echols 的作品（echo.ls/smb1-ace）。他示範的是 1-1。\n\n1-2 的漏洞和前 3,450 幀按鍵，來自 Mikola Lysenko（ratnes，MIT 授權）。\n\n這支影片是在他們的成果上往下做：用自己寫的程式和自己訓練的權重，從 1-1 玩到 8-4 破關。", "Running a neural network inside Super Mario Bros. through ACE is the work of Will Echols (echo.ls/smb1-ace). He showed it on World 1-1.\n\nThe 1-2 exploit and the first 3,450 frames of input are by Mikola Lysenko (ratnes, MIT licence).\n\nThis video builds on their work, with our own code and our own trained weights, and goes from World 1-1 to the end of 8-4.")),
        FIRST: (12, Z("為什麼要在這裡暫停", "Why the game stops here"), Z(f"遊戲的空記憶體很少，放不下一個能玩完全部關卡的網路。所以分成 {NN} 個小網路，一個場地用一個。\n\n每進一個場地，常駐程式就暫停遊戲，從手把收 {KLOAD} bytes，每幀 1 byte，約 9 秒。\n\n這時沒有人在玩，手把剛好可以用來送資料。收完就把手把放開。", f"The game has little free memory, too little for one network that plays every level. So there are {NN} small networks, one per area.\n\nAt each new area the resident code pauses the game and receives {KLOAD} bytes from the controllers, one per frame, in about 9 seconds.\n\nNobody is playing at that moment, so the controllers are free to carry data. Then they are released.")),
        LD[0] + KLOAD + 60: (13, Z("怎麼看右邊的表", "How to read the table"), Z("左邊畫面的方框是網路在看的位置，紅色表示那裡是實心。\n\n右邊每一列是一件它看到的事，深色底表示現在成立。數字是權重，也就是這件事對每個按鍵的影響。\n\n成立的權重加起來大於 0，就啟動那個動作。B 一直按著，右平常也按著，除非「放開右」啟動。\n\n權重是事先在電腦上反覆試出來的，遊戲裡只負責計算，不會學習。", "Boxes on the game screen show where the network looks. Red means solid.\n\nEach row on the right is one thing it sees; a dark row is true right now. The numbers are weights: how much that fact pushes each button.\n\nIf the true weights add up to more than 0, the action turns on. B is always held. Right is held too, unless “no Right” turns on.\n\nThe weights were found beforehand on a computer. The game only does the sums; it does not learn.")),
        END - 2: (15, Z("要老實說的限制", "Honest limits"), Z("它有一部分是背路線：13 個網路裡有 10 個會看「走到哪裡」。換成沒訓練過的關卡，應該不會玩。\n\n8-1、8-2、8-3 很吃時機。晚 0 到 15 幀開始，16 種時機裡只各過 9、3、3 種。其他 10 個網路全過。\n\n在自己寫的模擬器和 BizHawk 都從開機重播成功。真的主機還沒測。\n\n由 ntuaha 主導，Claude Code 協助製作。", "It partly memorises the route: 10 of the 13 networks use Mario's position. We do not expect it to play levels it was not trained on.\n\n8-1, 8-2 and 8-3 depend on timing. Starting 0 to 15 frames late, they clear only 9, 3 and 3 of 16 timings. The other 10 clear all 16.\n\nReplayed from power-on in our own emulator and in BizHawk. Not tested on a real console.\n\nMade by ntuaha with help from Claude Code."))}
shots = [int(x) for x in sys.argv[sys.argv.index("--shot") + 1:]] if "--shot" in sys.argv else None; prev = [0]; n = Nes(); cur = 1; pr = None; chk = bad = lag = 0
def step():
    global cur, pr, chk, bad, lag
    r = n.ram; i = max([q for q, l in enumerate(LD) if l < cur + 1], default=-1); act = i in NET_NO and cur + 1 > LD[i] + KLOAD and r[0x772] == 3 and r[0x770] in (1, 0x39) and not r[0x776] & 1
    prev[0] = int(r[0x71a]) * 256 + int(r[0x71c]); new = think(r, GS[i]) if act else None; ctl = r[0xe] == 8; cur += 1; fc0 = int(r[9]); n.frame(*m[cur])
    if act and int(r[9]) == fc0: lag += 1                                   # 這一幀遊戲沒跑主程式 (掉幀)，沿用上一次
    else: pr = new
    if pr and ctl and r[0xe] == 8 and int(r[9]) != fc0 and r[0x772] == 3 and not r[0x776] & 1: chk += 1; bad += int(n.ram[0x6fc]) != pr[3]
if shots:
    for f in shots:
        while cur < f: step()
        frame(f, n.ram, pr, n.img(), HOLD[f][1:] if f in HOLD else None).save(f"{H}/../tmp/nnf{Z('', '_en')}_{f}.png")
    print("收資料", LD, "斧頭", AXE, "權重", TOTW, "核對", chk, "不同", bad, "掉幀", lag); sys.exit()
w = wave.open(sys.argv[1]); sr, ch = w.getframerate(), w.getnchannels(); A = np.frombuffer(w.readframes(w.getnframes()), np.int16).reshape(-1, ch); aud, vid, t0 = [], [], 0; WAV = H + "/../tmp/nnf" + Z("", "_en") + ".wav"
for h_ in sorted(HOLD) + [END]:
    k1 = round(h_ / HZ * 30); vid += [(max(2, round(k / 30 * HZ)), None) for k in range(t0, k1)]; aud.append(A[t0 * sr // 30:k1 * sr // 30]); t0 = k1
    if h_ in HOLD: vid += [(h_, HOLD[h_][1:])] * (HOLD[h_][0] * 30); aud.append(np.zeros((HOLD[h_][0] * sr, ch), np.int16))
aud = np.concatenate(aud); q = wave.open(WAV, "wb"); q.setnchannels(ch); q.setsampwidth(2); q.setframerate(sr); q.writeframes(aud.tobytes()); q.close()
ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1920x1080", "-r", "30", "-i", "-", "-i", WAV, "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,setsar=1", "-c:v", "libx264", "-profile:v", "high", "-level", "4.0", "-preset", "slow", "-crf", "24", "-maxrate", "2M", "-bufsize", "6M", "-g", "90", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv", "-af", "volume=1.8", "-c:a", "aac", "-b:a", "96k", "-shortest", "-movflags", "+faststart", sys.argv[2]], stdin=subprocess.PIPE)
lastk = buf = None
for f, hold in vid:
    while cur < f: step()
    if (f, hold) != lastk: buf = frame(cur, n.ram, pr, n.img(), hold).tobytes(); lastk = (f, hold)
    ff.stdin.write(buf)
ff.stdin.close(); assert ff.wait() == 0; print("影片", len(vid) / 30, "秒；按鍵核對", chk, "幀，不同", bad, "掉幀", lag)
