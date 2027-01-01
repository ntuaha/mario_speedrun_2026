"""sync_video.py FILM OUT.mp4 [SECONDS PICTURE.png] : the real console on the left; on the right, in step with it, the buttons, the program
entering the memory, and the note being sung.  Times belong to the film of 2027-01-01 22:28; the film's picture is 324 ms later than its sound."""
import sys, subprocess, numpy as np, multiprocessing as mp, os
from PIL import Image, ImageDraw, ImageFont
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H); import player
FILM, OUT = sys.argv[1:3]; FPS = 60; HZ = 60.0988; SONG = 416.833 - 1 / 60; FIRST = 4489; T0 = SONG - FIRST / HZ; LATE = .324; BEAT = player.BEAT / HZ
CODE, SYM = player.program(); N = len(CODE); LIST = [tuple(int(v, 16) for v in l.split()) for l in open(H + "/../out/run/music.txt")]
BEG = bytes(a ^ b for a, b in LIST).find(bytes(CODE)); A, B, C, SP = T0 - .2, T0 + 3400 / HZ, SONG + 96 * BEAT - .03, 4; L1 = (B - A) / SP; LEN = L1 + C - B
W, HH = 700, 1080; BG, INK, DIM, GOLD = "#101418", "#ffffff", "#8c99a8", "#ffb300"
cjk = {s: ImageFont.truetype("/System/Library/Fonts/STHeiti Medium.ttc", s) for s in (20, 22, 24, 26, 28, 30, 34, 40, 54, 60)}; mono = {s: ImageFont.truetype("/System/Library/Fonts/Menlo.ttc", s) for s in (22, 26, 30, 40)}
PARTS = [("清掉舊畫面", player.ORG, "#4f8fe8"), ("每幀畫圖、發聲", SYM["frame"], "#35b58a"), ("換下一個音", SYM["note"], "#d77be0"), ("音高、圖案", SYM["mel"], "#9aa7b5"), ("小星星樂譜", SYM["tune"], "#ffb300")]
part = lambda i: max(k for k, p in enumerate(PARTS) if player.ORG + i >= p[1])
COL, CS, GX, GY = 41, 17, 0, 454; ROWS = -(-N // COL); rgb = lambda c: tuple(int(c[i:i + 2], 16) for i in (1, 3, 5))
def cell(i): return GX + i % COL * CS, GY + i // COL * CS
def grid(full):
    im = Image.new("RGB", (W, HH), BG); d = ImageDraw.Draw(im)
    for i, v in enumerate(CODE):
        x, y = cell(i); k = .35 + .65 * v / 255; d.rectangle((x, y, x + CS - 3, y + CS - 3), fill=tuple(int(c * k) for c in rgb(PARTS[part(i)][2])) if full else "#1f2730")
    return im
FULL, EMPTY = grid(1), grid(0)
def sound():
    r = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(SONG - LATE - 1), "-t", str(C - SONG + 2), "-i", FILM, "-vn", "-ac", "1", "-ar", "48000", "-f", "s16le", "-"], capture_output=True).stdout
    return np.frombuffer(r, "<i2").astype(float)
SND = sound(); PEAK = np.abs(SND).max()
def pad(d, x, y, v, who):
    on = lambda m: GOLD if v & m else "#36404b"; d.rounded_rectangle((x, y, x + 335, y + 118), 14, fill="#1b222a", outline="#3a4550", width=2); d.text((x + 14, y + 8), who, font=cjk[20], fill=DIM)
    cx, cy, s = x + 68, y + 68, 22; d.rectangle((cx - 11, cy - 11, cx + 11, cy + 11), fill="#36404b")
    for m, dx, dy in ((8, 0, -1), (4, 0, 1), (2, -1, 0), (1, 1, 0)): d.rectangle((cx + dx * s - 11, cy + dy * s - 11, cx + dx * s + 11, cy + dy * s + 11), fill=on(m))
    for m, px in ((0x20, 128), (0x10, 174)): d.rounded_rectangle((x + px, y + 66, x + px + 36, y + 80), 7, fill=on(m))
    for m, px, t in ((0x40, 228, "B"), (0x80, 278, "A")): d.ellipse((x + px, y + 50, x + px + 42, y + 92), fill=on(m)); d.text((x + px + 21, y + 71), t, font=cjk[22], fill="#101418" if v & m else DIM, anchor="mm")
SOL = dict(zip("CDEFGA", "123456")); SAY = dict(zip("CDEFGA", ("Do", "Re", "Mi", "Fa", "Sol", "La")))
def panel(n):
    t = n / FPS; ft = A + t * SP if t < L1 else B + t - L1; f = int((ft - T0) * HZ); song = (ft - SONG) / BEAT; sing = song >= 0
    got = N if f > BEG + N - 1 else max(f - BEG + 1, 0); im = (FULL if got >= N else EMPTY).copy(); d = ImageDraw.Draw(im)
    if 0 < got < N:
        r = got // COL; im.paste(FULL.crop((0, GY, W, GY + r * CS)), (0, GY)); im.paste(FULL.crop((0, GY + r * CS, GX + got % COL * CS, GY + (r + 1) * CS)), (0, GY + r * CS)); x, y = cell(got - 1); d.rectangle((x - 3, y - 3, x + CS, y + CS), outline=INK, width=3)
    step = 2 if sing else 1 if f >= 3450 else 0
    for k, s in enumerate(("1 玩遊戲", "2 送程式", "3 唱歌")):
        x = k * 236; d.rounded_rectangle((x, 24, x + 224, 72), 24, fill=GOLD if k == step else "#222b35"); d.text((x + 112, 48), s, font=cjk[26], fill="#101418" if k == step else DIM, anchor="mm")
    a, b = LIST[f] if 0 <= f < len(LIST) else (0, 0)
    if not sing:
        big, small = ("還是原本的瑪利歐", "Arduino 照清單按，準備觸發 1-2 的漏洞（4 倍速）" if t < L1 else "漏洞快觸發了（以下都是原速）") if f < 3450 else ("先拼出接收程式", "遊戲被打斷，主機開始執行手把送來的指令") if f < BEG else ("正在送進小星星程式", "每 1/60 秒送 1 byte，畫面停住是正常的") if f < BEG + N else ("送完，手把放開", "主機開始執行新程式")
        d.text((0, 100), big, font=cjk[54], fill=INK); d.text((0, 176), small, font=cjk[28], fill="#cfd8e2"); pad(d, 0, 236, a, "1P 手把"); pad(d, 350, 236, b, "2P 手把")
    else:
        i = int(song) % 48; c = player.TUNE[i]; c = c if c != "-" else player.TUNE[i - 1]; d.text((0, 92), "主機自己唱小星星", font=cjk[54], fill=INK); d.text((0, 164), "手把已全部放開，聲音是真機錄音", font=cjk[28], fill="#cfd8e2")
        for j, m in enumerate(player.TUNE):
            x, y = 22 + j % 16 * 42 + j % 16 // 8 * 14, 228 + j // 16 * 56; now = j == i
            if now: d.rounded_rectangle((x - 20, y - 25, x + 20, y + 25), 8, fill=GOLD)
            d.text((x, y), SOL.get(m, "–"), font=cjk[34], fill="#101418" if now else "#cfd8e2" if j < i else "#66727f", anchor="mm")
    d.text((0, 384 if not sing else 386), f"主機記憶體 $0400–$06E5：{got} / {N} bytes" if got else "主機記憶體 $0400–$06E5：新程式還沒進來", font=cjk[28], fill=INK)
    if sing: q = SYM["tune"] - player.ORG + i; x, y = cell(q); d.rectangle((x - 4, y - 4, x + CS + 1, y + CS + 1), outline=INK, width=4); msg = f"白框＝正在讀第 {i + 1} 拍（${player.ORG + q:04X}）"
    elif 0 < got < N: msg = f"1P {a:02X}  XOR  2P {b:02X}  =  {a ^ b:02X}  →  ${player.ORG + got - 1:04X}"
    elif got: msg = "程式已經完整在記憶體裡"
    else: msg = "卡帶內容完全沒有改，新程式只存在記憶體"
    d.text((0, 418), msg, font=mono[22] if 0 < got < N else cjk[22], fill=GOLD)
    y = GY + ROWS * CS + 14
    for k, (s, _, pc) in enumerate(PARTS): x = k % 3 * 236; yy = y + k // 3 * 34; lit = got > PARTS[k][1] - player.ORG; d.rectangle((x, yy + 5, x + 16, yy + 21), fill=pc if lit else "#2b343e"); d.text((x + 26, yy), s, font=cjk[22], fill="#cfd8e2" if lit else "#66727f")
    y0 = 916
    if sing:
        ch = player.CHORDS[i // 2]; d.text((0, 906), f"{SAY[c]}", font=cjk[60], fill=GOLD); d.text((0, 976), f"和弦 {ch}", font=cjk[24], fill="#cfd8e2")
        s = int((ft - SONG + 1) * 48000) - 600; w = SND[s:s + 2400]
        if len(w) == 2400: z = np.nonzero((w[:800] < 0) & (w[1:801] >= 0))[0]; z = z[0] if len(z) else 0; w = w[z:z + 1400]; d.line([(150 + k * 550 / 1400, 956 - w[k] / PEAK * 50) for k in range(0, 1400, 4)], fill="#35d0a0", width=3)
        d.text((700, 1006), "真機聲音的波形", font=cjk[20], fill=DIM, anchor="ra")
    else: d.text((0, 906), f"第 {max(f, 0):,} 幀", font=cjk[40], fill=INK); d.text((0, 962), "遊戲每秒跑 60 幀", font=cjk[24], fill=DIM)
    for k, s in enumerate(("2027-01-01 真機實錄（小天才 IQ-2000）　1-2 漏洞與按鍵：Mikola Lysenko（MIT）", "遊戲內載入程式的構想：Will Echols　曲：小星星（公有領域）")): d.text((0, 1030 + k * 24), s, font=ImageFont.truetype("/System/Library/Fonts/STHeiti Light.ttc", 18), fill=DIM)
    return im
def raw(n): return panel(n).tobytes()
if __name__ == "__main__":
    vf = "crop=1280:1200:0:88,scale=1120:1050:flags=lanczos"
    if len(sys.argv) > 3:
        t = float(sys.argv[3]); ft = A + t * SP if t < L1 else B + t - L1; subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(ft), "-i", FILM, "-frames:v", "1", "-vf", vf, sys.argv[4]], check=True)
        g = Image.open(sys.argv[4]).convert("RGB"); im = Image.new("RGB", (1920, 1080), BG); im.paste(g, (40, 15)); im.paste(panel(int(t * FPS)), (1195, 0)); im.save(sys.argv[4]); sys.exit()
    n = int(LEN * FPS); print(f"{LEN:.2f} s, {n} frames")
    fl = (f"[1:v]{vf},setpts=(PTS-STARTPTS)/{SP},fps=60[a];[2:v]{vf},setpts=PTS-STARTPTS,fps=60[b];[a]trim=end_frame={round(L1 * FPS)}[a1];[a1][b]concat=n=2:v=1:a=0[g];color={BG.replace('#', '0x')}:s=1920x1080:r=60[c];[c][g]overlay=40:15[h];[h][0:v]overlay=1195:0:shortest=1,format=yuv420p,setsar=1[v];"
          f"[3:a]atempo=2,atempo=2,volume=0.4,aresample=48000,atrim=end={L1}[x];[4:a]volume=1.3,aresample=48000,afade=t=in:d=0.2,afade=t=out:st={C - B - .6}:d=0.6[y];[x][y]concat=n=2:v=0:a=1[s]")
    cut = lambda a, b: ["-ss", str(a), "-t", str(b - a), "-i", FILM]
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{HH}", "-r", "60", "-i", "-", *cut(A, B), *cut(B, C), *cut(A - LATE, B - LATE), *cut(B - LATE, C - LATE), "-filter_complex", fl, "-map", "[v]", "-map", "[s]",
        "-c:v", "libx264", "-preset", "medium", "-crf", "21", "-maxrate", "1000k", "-bufsize", "4000k", "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", OUT], stdin=subprocess.PIPE)
    with mp.Pool(6) as pool:
        for r in pool.imap(raw, range(n), 12): p.stdin.write(r)
    p.stdin.close(); sys.exit(p.wait())
