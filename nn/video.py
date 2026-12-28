"""神經網路版影片。 video.py 網路.json 按鍵.txt 聲音.wav 輸出.mp4 [--shot 幀 ...]
畫面由自己的模擬器重畫，聲音是 BizHawk NesHawk 播同一份按鍵錄的。1080p30、H.264 Level 4.0。
右邊的輸入與總和是用遊戲記憶體另外算的，每幀都和遊戲裡那段程式按下的鍵核對。"""
import re, sys, json, os, subprocess, wave; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from build import *
import contextlib, io; from PIL import Image, ImageDraw, ImageFont
EN = os.environ.get("LG") == "en"; Z = lambda z, e: e if EN else z
g = json.load(open(sys.argv[1])); m = [tuple(int(x, 16) for x in l.split()) for l in open(sys.argv[2])]
with contextlib.redirect_stdout(io.StringIO()): out, I = build(g)
assert m[:len(out)] == out; P0, TY, LAST = 3450, I["typed"], len(out); L = I["L"]; HZ = 60.0988139; END = 6380
src = open(H + "/../scripts/cmp.py").read(); a = src.index("MES = np.array"); exec(src[a:src.index("\n", a)])
INK, SOFT, MID, RED, BLUE, GRN, LINE = "#16181d", "#f3f3ef", "#5c5f66", "#c81e1e", "#145cd6", "#0b7a3b", "#c9cac4"; FC = {}
def F(s, b=False, m=False):
    if (s, b, m) not in FC: FC[s, b, m] = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansMono" + ("-Bold" if b else "") + ".ttf", s) if m else ImageFont.truetype("/usr/share/fonts/opentype/noto/NotoSansCJK-" + ("Bold" if b else "Regular") + ".ttc", s, index=3)
    return FC[s, b, m]
S = 4; GX, GY, X0, X1 = 30, 60, 1084, 1890            # 遊戲畫面 1024×960，右欄
def wrap(d, x, y, t, s, w, fill=INK, b=False, lh=1.45):
    for para in t.split("\n"):
        cur = ""
        for ch in (re.findall(r"\S+\s*", para) if EN else re.findall(r"[A-Za-z0-9./$,-]+|.", para)):
            if d.textlength(cur + ch, font=F(s, b)) > w and ch not in "，。、：）」" and cur: d.text((x, y), cur, fill, F(s, b)); y += int(s * lh); cur = ""
            cur += ch
        d.text((x, y), cur, fill, F(s, b)); y += int(s * lh)
    return y
NM = [(0x80, "A"), (0x40, "B"), (0x20, Z("選擇", "Sel")), (0x10, Z("開始", "Start")), (8, Z("上", "U")), (4, Z("下", "D")), (2, Z("左", "L")), (1, Z("右", "R"))]
def pads(d, y, f, idle):
    for i, v in enumerate(m[f]):
        d.text((X0, y + 5), Z(f"{i + 1}P 手把", f"Pad {i + 1}"), INK, F(26, True))
        for k, (bit, n_) in enumerate(NM):
            x = X0 + 130 + k * 72; on = v & bit; d.rounded_rectangle((x, y, x + 66, y + 44), 8, fill=INK if on else SOFT, outline=LINE); d.text((x + 33, y + 22), n_, "#fff" if on else MID, F(22, bool(on)), anchor="mm")
        d.text((X0 + 725, y + 22), f"${v:02X}", INK, F(26, True, True), anchor="lm"); y += 56
    if idle: d.text((X0, y + 4), Z("手把全部放開，沒有人在按。", "Both controllers released. Nobody is pressing."), GRN, F(26, True))
    return y
def probe(r):                                         # 網路看到的東西
    px = int(r[0x6d]) * 256 + int(r[0x86]); R = []
    for i in range(4):
        x = int(r[0x86]) + g["dx"][i]; c = (((int(r[0x6d]) + (x >> 8)) & 1) << 4) | ((x & 255) >> 4); R.append(int(r[0x500 + (c >> 4) * 0xd0 + g["row"][i] * 16 + (c & 15)] != 0))
    e = sum(1 for k in range(5) if r[0xf + k] and 0 <= int(r[0x6e + k]) * 256 + int(r[0x87 + k]) - px < g["T"]); up, air = int(r[0x9f] >= 128), int(r[0x1d] != 0)
    con = [w * v for w, v in zip(g["w"], R)] + [g["we"] * e, g["wr"] * up, g["wa"] * air, g["b"]]; return px, R + [e, up, air, 1], con, sum(con)
OPN = {0x0e: ("ASL", Z("乘 2", "double")), 0x4e: ("LSR", Z("除 2", "halve")), 0xee: ("INC", Z("加 1", "add 1")), 0xce: ("DEC", Z("減 1", "subtract 1")), 0x8d: ("STA", Z("寫入 6", "write 6")), 0x8e: ("STX", Z("寫入 255", "write 255")), 0x8c: ("STY", Z("寫入 14", "write 14")), 0x4c: ("JMP", Z("跳到這裡執行", "run from here")), 0x0c: ("NOP", Z("什麼都不做", "do nothing")), 0x04: ("NOP", Z("什麼都不做", "do nothing"))}
ALL = I["s2"] + bytes(16) + I["net"] + I["tab"]; n2 = len(I["s2"]) + 16
def frame(f, r, pr, scr, hold=None):
    im = Image.new("RGB", (1920, 1080), "#fff"); d = ImageDraw.Draw(im); im.paste(Image.fromarray(MES[scr]).resize((1024, 960), 0), (GX, GY)); play = pr is not None and f > LAST
    d.text((GX, 12), Z("構想：Will Echols　1-2 漏洞與按鍵：Mikola Lysenko　重現：ntuaha", "Idea: Will Echols · 1-2 exploit and inputs: Mikola Lysenko · Rebuild: ntuaha"), INK, F(Z(26, 22), True)); d.text((GX + 1024, 18), f"{f / HZ:6.1f} " + Z("秒", "s"), MID, F(24, False), anchor="ra")
    if play and r[0x772] == 3 and r[0x770] == 0x39:
        px, V, con, tot = pr; sx = px - int(prev[0]); ov = Image.new("RGBA", im.size, (0, 0, 0, 0)); o = ImageDraw.Draw(ov)
        for i in range(4):
            x = (px + g["dx"][i]) // 16 * 16 - prev[0]; y = 32 + g["row"][i] * 16
            if x < 256: q = (GX + max(0, x) * S, GY + y * S, GX + min(256, x + 16) * S - 1, GY + (y + 16) * S - 1); o.rectangle(q, fill=(200, 30, 30, 120) if V[i] else (255, 255, 255, 70), outline=(200, 30, 30, 255) if V[i] else (20, 92, 214, 255), width=5); o.text(((q[0] + q[2]) / 2, (q[1] + q[3]) / 2), str(i + 1), (255, 255, 255, 255), F(34, True), anchor="mm", stroke_width=4, stroke_fill=(0, 0, 0, 255))
        im.paste(ov, (0, 0), ov); d = ImageDraw.Draw(im); d.rectangle((GX + 1024, 50, 1920, 1080), fill="#fff")
    y = 54
    if hold: d.rounded_rectangle((X0 - 14, y, X1, y + 940), 14, fill=SOFT); d.text((X0 + 14, y + 26), hold[0], INK, F(42, True)); wrap(d, X0 + 14, y + 110, hold[1], 31, X1 - X0 - 50, lh=1.55); d.text((X0 + 14, y + 885), Z("畫面暫停中", "Paused for explanation"), MID, F(24)); return im
    if f < P0:
        d.text((X0, y), Z("第 1 步：用漏洞取得控制權", "Step 1: take control with a bug"), INK, F(38, True)); y = pads(d, y + 80, f, False)
        wrap(d, X0, y + 30, Z("這一段的按鍵是 Mikola Lysenko 的，原本用來從 1-2 直接到結局。我們只用前 3,450 幀。\n\n在 1-2 打破兩塊磚之後，遊戲會把兩支手把的按鍵當成程式碼執行。", "These inputs are by Mikola Lysenko. They were made to reach the ending from World 1-2. We use only the first 3,450 frames.\n\nAfter two bricks break in World 1-2, the game starts running the controller buttons as program code."), 30, X1 - X0)
    elif f < TY:
        d.text((X0, y), Z("第 2 步：每幀執行一條指令", "Step 2: one instruction per frame"), INK, F(38, True)); y = pads(d, y + 80, f, False); op, ad = m[f]; k = OPN[op]
        d.text((X0, y + 22), f"{k[0]} ${ad:02X}" if op not in (0x0c, 0x04) else "NOP", RED, F(48, True, True)); d.text((X0 + 270, y + 30), k[1], INK, F(34)); y += 130; ok = 0
        for i in range(25):
            v = int(r[L + i]); t = I["s1"][i]; h_ = v == t; ok += h_; x, yy = X0 + i % 7 * 114, y + 60 + i // 7 * 92; d.rounded_rectangle((x, yy, x + 104, yy + 78), 8, fill="#dff3e5" if h_ else SOFT, outline=RED if L + i == ad and op not in (0x0c, 0x04) else LINE, width=5 if L + i == ad and op not in (0x0c, 0x04) else 1); d.text((x + 52, yy + 26), f"{v:02X}", GRN if h_ else INK, F(32, True, True), anchor="mm"); d.text((x + 52, yy + 60), f"${L + i:02X}", MID, F(17, False, True), anchor="mm")
        d.text((X0, y), Z(f"載入器 25 格，已拼對 {ok} 格", f"Loader: {ok} of 25 bytes correct"), INK, F(32, True)); wrap(d, X0, y + 470, Z("綠色 = 已經是需要的數值。用乘 2、除 2、加 1、減 1，把記憶體裡原本的數值改成一支小程式。", "Green = already the value we need. Doubling, halving, adding 1 and subtracting 1 turn what is in memory into a small program."), 28, X1 - X0, MID)
    elif f < LAST:
        d.text((X0, y), Z("第 3 步：每幀收下 1 個 byte", "Step 3: one byte per frame"), INK, F(38, True)); y = pads(d, y + 80, f, False); k = f - TY + 1; a, b = m[f]
        d.text((X0, y + 20), Z(f"${a:02X} 和 ${b:02X} 合成 ${a ^ b:02X}", f"${a:02X} and ${b:02X} make ${a ^ b:02X}"), RED, F(36, True)); y += 90; d.text((X0, y), Z(f"已收 {k} / {len(ALL)}", f"Received {k} / {len(ALL)}"), INK, F(32, True)); y += 56
        for i in range(len(ALL)):
            x, yy = X0 + i % 20 * 40, y + i // 20 * 44; c = "#d5e3fb" if i < n2 else "#dff3e5" if i < n2 + 128 else "#fde2c8"; d.rectangle((x, yy, x + 37, yy + 40), fill=c if i < k else SOFT, outline=RED if i == k - 1 else LINE, width=3 if i == k - 1 else 1)
            if i < k: d.text((x + 19, yy + 20), f"{ALL[i]:02X}", INK, F(20, False, True), anchor="mm")
        y += 11 * 44 + 24
        for c, t in (("#d5e3fb", Z(f"第二段載入器 {n2} bytes（含 16 個 0）", f"Second loader, {n2} bytes (16 are zeros)")), ("#dff3e5", Z("神經網路的程式 128 bytes", "Neural network code, 128 bytes")), ("#fde2c8", Z("看哪裡、權重多少 12 bytes", "Where to look, and weights, 12 bytes"))): d.rectangle((X0, y + 6, X0 + 28, y + 34), fill=c, outline=LINE); d.text((X0 + 44, y), t, INK, F(27)); y += 46
    else:
        d.text((X0, y), Z("第 4 步：網路自己玩", "Step 4: the network plays"), INK, F(38, True)); y = pads(d, y + 80, f, True) + 56
        if pr is None or r[0x772] != 3 or r[0x770] != 0x39: wrap(d, X0, y + 30, Z("重新開始 1-1，等遊戲載入關卡。", "World 1-1 restarts. Waiting for the level to load.") if r[0x75c] == 0 else Z("過關，準備進入 1-2。", "Cleared. World 1-2 is next."), 32, X1 - X0)
        elif r[0xe] in (4, 5): d.text((X0, y + 30), Z("碰到旗桿，過關！", "Flagpole reached!"), GRN, F(52, True)); wrap(d, X0, y + 130, Z("過關後由遊戲自己走完，網路的按鍵沒有作用。", "The game walks Mario to the castle. The network's buttons have no effect now."), 30, X1 - X0)
        else:
            px, V, con, tot = pr; Q = [Z(f"方框 {i + 1} 是實心", f"Box {i + 1} is solid") for i in range(4)] + [Z(f"前方 {g['T']} 點內有敵人", f"Enemy within {g['T']} px"), Z("正在上升", "Moving up"), Z("在空中", "In the air"), Z("固定值", "Fixed value")]
            d.text((X0, y), Z("看到什麼", "What it sees"), MID, F(24)); d.text((X0 + 440, y), Z("權重", "Weight"), MID, F(24), anchor="ra"); d.text((X0 + 560, y), Z("加上", "Adds"), MID, F(24), anchor="ra"); y += 40; W = g["w"] + [g["we"], g["wr"], g["wa"], g["b"]]; cx = X0 + 690
            for q, v, w, c in zip(Q, V, W, con):
                on = v > 0; d.rounded_rectangle((X0 - 6, y, X1, y + 50), 6, fill=SOFT if on else "#fff"); d.text((X0 + 6, y + 25), q, INK if on else "#8b8e95", F(27, on), anchor="lm"); d.text((X0 + 440, y + 25), f"{w:+d}", INK if on else "#8b8e95", F(26, False, True), anchor="rm"); d.text((X0 + 560, y + 25), f"{c:+d}" if on else "0", INK if on else "#8b8e95", F(26, on, True), anchor="rm")
                if on: x = cx + c * 3; d.rectangle((min(cx, x), y + 12, max(cx, x), y + 38), fill=RED if c < 0 else BLUE)
                d.line((cx, y, cx, y + 50), fill=LINE, width=2); y += 54
            J = tot < 0; y += 12; d.line((X0, y, X1, y), fill=INK, width=3); d.text((X0, y + 14), Z(f"總和 {tot:+d}", f"Sum {tot:+d}"), INK, F(44, True)); d.text((X0 + 270, y + 24), Z("小於 0 就按 A 起跳", "below 0 = press A"), MID, F(28)); y += 88
            for i, (t, on) in enumerate(((Z("右", "Right"), True), (Z("B 加速", "B run"), True), (Z("A 跳", "A jump"), J))): x = X0 + i * 260; d.rounded_rectangle((x, y, x + 240, y + 84), 12, fill=(RED if i == 2 else INK) if on else SOFT, outline=LINE); d.text((x + 120, y + 42), t, "#fff" if on else MID, F(36, True), anchor="mm")
            y += 104; d.text((X0, y), Z(f"走到 {px}（旗桿在 3161）", f"At {px} (flagpole at 3161)"), INK, F(28, True)); d.rounded_rectangle((X0, y + 48, X1, y + 66), 8, fill=SOFT); d.rounded_rectangle((X0, y + 48, X0 + max(12, (X1 - X0) * px // 3161), y + 66), 8, fill=GRN)
    return im
HOLD = {90: (10, Z("構想來自 Will Echols", "The idea is Will Echols'"), Z("用 ACE 把神經網路放進瑪利歐，讓它自己玩，是 Will Echols 的作品（echo.ls/smb1-ace）。我們是看了他的影片才做的。\n\n1-2 的漏洞和前 3,450 幀按鍵，來自 Mikola Lysenko（ratnes，MIT 授權）。\n\n我們沒查到 Will Echols 公開的程式碼或按鍵檔，所以照他的構想重做：載入器、網路程式和權重是自己寫、自己訓練的，和他的不同。", "Running a neural network inside Super Mario Bros. through ACE is the work of Will Echols (echo.ls/smb1-ace). We made this after watching his video.\n\nThe 1-2 exploit and the first 3,450 frames of input are by Mikola Lysenko (ratnes, MIT licence).\n\nWe found no published code or input file from Will Echols, so we rebuilt the idea. The loader, network code and weights here are our own and differ from his.")),
        P0: (7, Z("手把變成程式碼", "Buttons become code"), Z("從現在起，遊戲每一幀都會執行兩支手把組成的一條指令。\n\n1P 是「做什麼」，2P 是「對哪一格做」。\n\n一幀只能執行一條，太慢了。所以先拼出一支 25 格的載入器，讓它幫忙收資料。", "From now on the game runs one instruction per frame, made from the two controllers.\n\nPad 1 says what to do. Pad 2 says which memory cell.\n\nOne instruction per frame is slow, so we first spell a 25-byte loader that can receive data.")),
        TY: (7, Z("載入器開始工作", "The loader takes over"), Z("現在每一幀收下 1 個 byte。\n\n兩支手把的數值合成一個 byte（相同的位元變 0，不同的變 1），因為開始鍵和選擇鍵不能連續兩幀按住。", "Now one byte arrives per frame.\n\nThe two pads are combined into one byte (equal bits give 0, different bits give 1), because the game ignores Start and Select when they are held for two frames in a row.")),
        LAST + 162: (11, Z("網路接手", "The network takes over"), Z("手把從這裡開始全部放開。\n\n網路看 7 件事：4 個方框是不是實心、前方有沒有敵人、是不是正在上升、是不是在空中。\n\n每件事乘上一個權重再加起來，總和小於 0 就起跳。右和 B 一直按著。\n\n權重是事先在電腦上反覆試出來的，遊戲裡只負責計算，不會再學習。", "Both controllers are released from here on.\n\nThe network sees 7 things: whether 4 boxes are solid, whether an enemy is ahead, whether Mario is moving up, and whether he is in the air.\n\nEach is multiplied by a weight and added up. Below 0 means jump. Right and B are always held.\n\nThe weights were found beforehand on a computer. The game only does the sums; it does not learn."))}
shots = [int(x) for x in sys.argv[sys.argv.index("--shot") + 1:]] if "--shot" in sys.argv else None; prev = [0]
n = Nes(); cur = 1; pr = None; chk = bad = 0
def step():
    global cur, pr, chk, bad
    r = n.ram; act = cur + 1 >= LAST and r[0x770] == 0x39 and r[0x772] == 3; prev[0] = int(r[0x71a]) * 256 + int(r[0x71c]); pr = probe(r) if act else None; ctl = r[0xe] == 8
    cur += 1; n.frame(*m[cur])
    if act and ctl: chk += 1; bad += ((int(n.ram[0x6fc]) >> 7) != (pr[3] < 0))
if shots:
    for f in shots:
        while cur < f: step()
        frame(f, n.ram, pr, n.img(), HOLD[f][1:] if f in HOLD else None).save(f"{H}/../tmp/nnv{Z("","_en")}_{f}.png")
    print("核對", chk, "不同", bad); sys.exit()
w = wave.open(sys.argv[3]); sr, ch = w.getframerate(), w.getnchannels(); A = np.frombuffer(w.readframes(w.getnframes()), np.int16).reshape(-1, ch)
aud, vid, pos = [], [], 0; hs = sorted(HOLD)       # 先排好每格要播哪一幀，聲音照著補靜音
t0 = 0
for h_ in hs + [END]:
    k1 = round(h_ / HZ * 30); vid += [(max(2, round(k / 30 * HZ)), None) for k in range(t0, k1)]; aud.append(A[t0 * sr // 30:k1 * sr // 30]); t0 = k1
    if h_ in HOLD: vid += [(h_, HOLD[h_][1:])] * (HOLD[h_][0] * 30); aud.append(np.zeros((HOLD[h_][0] * sr, ch), np.int16))
aud = np.concatenate(aud); q = wave.open(H + "/../tmp/nnv" + Z("", "_en") + ".wav", "wb"); q.setnchannels(ch); q.setsampwidth(2); q.setframerate(sr); q.writeframes(aud.tobytes()); q.close()
ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1920x1080", "-r", "30", "-i", "-", "-i", H + "/../tmp/nnv" + Z("", "_en") + ".wav", "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,setsar=1", "-c:v", "libx264", "-profile:v", "high", "-level", "4.0", "-preset", "medium", "-crf", "19", "-g", "60", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv", "-af", "volume=1.8", "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", sys.argv[4]], stdin=subprocess.PIPE)
lastk, buf = None, None
for f, hold in vid:
    while cur < f: step()
    k = (f if not hold else f, hold)
    if k != lastk: buf = frame(cur, n.ram, pr, n.img(), hold).tobytes(); lastk = k
    ff.stdin.write(buf)
ff.stdin.close(); assert ff.wait() == 0; print("影片", len(vid) / 30, "秒；按鍵核對", chk, "幀，不同", bad)
