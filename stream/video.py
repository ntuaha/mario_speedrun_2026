"""video.py vivaldi|text zh|en FILM SOUND PICTURE PACKETS OUT.mp4 [--still SECONDS PNG] : the real console at the left; at the right what the computer sends and what it means.
SOUND, PICTURE: where the piece begins in the film (time stamps of the sound and of the picture; they differ from film to film). PACKETS: the file that was played."""
import argparse, json, subprocess, sys, multiprocessing as mp
from PIL import Image, ImageDraw, ImageFont
q = argparse.ArgumentParser(); [q.add_argument(x) for x in ("kind", "lang", "film", "sound", "picture", "packets", "out")]; q.add_argument("--still", nargs=2); a = q.parse_args()
HZ = 60.0988; W, H = 690, 1080; BG, INK, DIM, GOLD, BLUE, GREEN = "#101418", "#ffffff", "#93a1b1", "#d8d23a", "#3aa0b4", "#8aa52f"; zh = a.lang == "zh"; viv = a.kind == "vivaldi"; P = open(a.packets, "rb").read(); P = [P[i:i + 10] for i in range(0, len(P), 10)]
F = lambda s, b=1: ImageFont.truetype(f"/System/Library/Fonts/STHeiti {'Medium' if b else 'Light'}.ttc", s) if zh else ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", s, index=b); MONO = ImageFont.truetype("/System/Library/Fonts/Menlo.ttc", 27, index=1)
T = lambda c, e: c if zh else e; NAMES = "C Db D Eb E F F# G Ab A Bb B".split(); START, END = (-.6, 165.0) if viv else (.9, len(P) / HZ + 1.5)
VOICE = [(GOLD, T("黃色台階：獨奏小提琴", "Yellow steps: solo violin"), T("方波 1", "pulse 1")), (BLUE, T("藍色台階：第二小提琴等", "Blue steps: other strings"), T("方波 2", "pulse 2")), (GREEN, T("地面高低：大提琴", "Ground: cello"), T("三角波", "triangle")), ("#b9c4d0", T("雷聲：全體合奏的重拍", "Thunder: full orchestra"), T("雜音", "noise"))]
SAY = [(0, T("真的紅白機正在演奏韋瓦第。\n用的是《超級瑪利歐兄弟》，我們沒有改卡帶。", "A real Famicom clone plays Vivaldi. The game is\nSuper Mario Bros., and we did not change the cartridge.")), (14, T("Arduino 代替兩支手把，先用 1-2 的漏洞，\n打進一支 689 bytes 的小程式。", "An Arduino takes the place of both controllers. It uses\na bug in World 1-2 to type in a 689-byte program.")), (30, T("之後電腦每格送 10 bytes，從手把孔進去：\n畫什麼、發什麼聲音，都由電腦決定。", "From then on the computer sends 10 bytes per frame\nthrough the controller ports: all pictures and sound.")), (48, T("每個十六分音符是一格台階。\n音越高，台階越高，馬力歐踩著旋律跑。", "Each sixteenth note is one step. The higher the note,\nthe higher the step. Mario runs on the melody.")), (68, T("主機同時只能發四種聲音，\n所以從五個聲部的樂譜重新編曲。", "The console has only a few sound channels, so the\nfive string parts were arranged again for it.")), (88, T("電腦一共送了約 49,000 筆按鍵，\n一筆都沒有漏。", "About 49,000 button readings were sent in all,\nand not one was lost.")), (108, T("拿錄音和模擬器比對，\n整首最多差約 0.01 秒。", "Compared with our emulator, the whole piece\nis never off by more than about 0.01 second.")), (128, T("曲子和畫面可以換成別的，\n不用重開主機，也不用換卡帶。", "Music and pictures can be changed without\na restart and without another cartridge.")), (148, T("做法和接線都在說明欄的連結。\n謝謝觀看！", "How it works and how to wire it: see the links\nin the description. Thank you for watching!"))]
if not viv: SAY = [(0, T("電腦把文字一個個送到真的紅白機上。\n遊戲是《超級瑪利歐兄弟》，我們沒有改卡帶。", "A computer sends text to a real Famicom clone.\nThe game is Super Mario Bros.; the cartridge is unchanged.")), (12, T("卡帶裡沒有中文字形，也不能新增。\n每個字都用現有的 64 塊圖案拼出來。", "The cartridge has no Chinese characters and none can\nbe added: each is made of 64 tiles that are in the game.")), (19, T("一個中文字約 0.3 秒。\n資料從兩個手把孔送進去。", "One Chinese character takes about 0.3 second.\nThe data goes in through the two controller ports."))]
NOTES = [(None, 0)] * 4; STATE = []
for i, p in enumerate(P):                                # what sounds in each picture: (note, picture in which it began)
    if p[0] & 0xC0 == 0xC0 and viv:
        N = list(NOTES)
        for k in (0, 1):
            if p[3 + k]: N[k] = (p[3 + k] + 47, i) if p[7 + k] & 15 else (None, i)
        if p[5] == 255: N[2] = (None, i)
        elif p[5]: N[2] = (p[5] + 47 - 12, i)
        if p[9]: N[3] = (1, i)
        NOTES = N
    STATE.append(NOTES)
MARKS = [] if viv else json.load(open(a.packets + ".json"))["marks"]
def base():
    im = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(im); d.text((0, 34), T("紅白機演奏韋瓦第" if viv else "電腦的文字，馬力歐來寫", "A Famicom plays Vivaldi" if viv else "Your text, drawn by Mario"), font=F(56 if zh else 54), fill=INK)
    d.text((0, 112), T("《四季》之〈夏〉，第三樂章" if viv else "真機，中文和英文", "The Four Seasons: Summer, III. Presto" if viv else "Real console, English and Chinese"), font=F(31, 0), fill=DIM)
    for k, s in enumerate((T("主機：小天才 IQ-2000（紅白機相容機）", "Console: Micro Genius IQ-2000 (Famicom clone)"), T("樂譜檔：Mutopia（CC BY-SA 4.0），編曲依同樣條款分享", "Score: Mutopia (CC BY-SA 4.0); arrangement shared alike") if viv else T("做法和接線：連結在說明欄", "How it works: links in the description"), T("非官方專案，與任天堂無關。有 AI 協助。", "Unofficial, not connected with Nintendo. Made with AI help."))): d.text((0, 960 + k * 34), s, font=F(23, 0), fill=DIM)
    if viv:
        for k, (c, n, w) in enumerate(VOICE): y = 200 + k * 96; d.rounded_rectangle((0, y, 30, y + 66), 6, fill=c); d.text((52, y), n, font=F(31), fill=INK); d.text((52, y + 40), w, font=F(23, 0), fill=DIM)
    else: d.text((0, 190), T("電腦送出的文字", "Text from the computer"), font=F(28), fill=DIM); d.rounded_rectangle((0, 236, W - 30, 556), 14, outline="#3a4550", width=3, fill="#161c23")
    d.text((0, 606), T("這一格送進主機的 10 bytes", "The 10 bytes of this frame"), font=F(28), fill=DIM); return im
B = base(); f20, f34, f44, f29 = F(23, 0), F(34, 0), F(42), F(31 if zh else 27, 0)
def wrap(t):                                            # English lines as long as the panel allows
    L = [""]
    for w in t.split(): x = (L[-1] + " " + w).strip(); L[len(L) - 1 if f29.getlength(x) <= W - 30 else len(L):] = [x if f29.getlength(x) <= W - 30 else w]
    return "\n".join(L)
if not zh: SAY = [(k, wrap(v)) for k, v in SAY]
assert all(f29.getlength(l) <= W - 10 for _, v in SAY for l in v.split("\n"))
def panel(n):
    t = START + n / 60; f = int(t * HZ); im = B.copy(); d = ImageDraw.Draw(im); i = f - 1; p = P[i] if 0 <= i < len(P) else None
    if viv:
        for k, (v, s) in enumerate(STATE[min(i, len(STATE) - 1)] if i >= 0 else []):
            y = 200 + k * 96; on = v is not None and (k < 3 or i - s < 24); L = 0 if not on else max(.12, 1 - (i - s) / (70 if k < 2 else 24 if k == 3 else 400)); d.rounded_rectangle((460, y + 16, 590, y + 50), 8, fill="#222b35")
            if L: d.rounded_rectangle((460, y + 16, 460 + int(130 * L), y + 50), 8, fill=VOICE[k][0])
            if on and k < 3: d.text((610, y + 33), NAMES[v % 12] + str(v // 12 - 1), font=F(30), fill=INK, anchor="lm")
    else:
        cur = [m for m in MARKS if m[0] <= i]
        if cur:
            g = cur[-1][1]; s = "".join(m[2] for m in cur if m[1] == g); big = any(ord(c) > 127 for c in s); ft = ImageFont.truetype("/System/Library/Fonts/STHeiti Medium.ttc", 64 if big else 27); L = s.split("\n"); L = L if not big else [s[j:j + 8] for j in range(0, len(s), 8)]; lh = 84 if big else 42
            for j, l in enumerate(L): d.text((26, 256 + j * lh), l, font=ft, fill=INK)
            x = 26 + d.textlength(L[-1], font=ft); y = 256 + (len(L) - 1) * lh
            if (i // 20) % 2 == 0: d.rectangle((x + 4, y, x + 8, y + lh - 20), fill=GOLD)
    for k in range(10): x = k * 66; used = p is not None and (k < 3 or any(p[3:])); d.rounded_rectangle((x, 652, x + 58, 706), 8, fill="#222b35"); d.text((x + 29, 679), f"{p[k]:02X}" if p else "--", font=MONO, fill=(GOLD if k < 3 else "#ff9a62" if p[0] & 64 else "#7fd0e0") if used else "#55606c", anchor="mm")
    d.text((0, 720), T("黃：馬力歐和捲動", "yellow: Mario, scroll"), font=f20, fill=GOLD); d.text((222 if zh else 232, 720), T("藍：畫面", "blue: picture"), font=f20, fill="#7fd0e0"); d.text((350 if zh else 390, 720), T("橘：聲音" if viv else "", "orange: sound" if viv else ""), font=f20, fill="#ff9a62")
    s = [x for x in SAY if x[0] <= max(0, t)][-1]; d.multiline_text((0, 800), s[1], font=f29, fill=INK, spacing=16); D = END - START; d.rectangle((0, 1066, W - 30, 1070), fill="#222b35"); d.rectangle((0, 1066, int((W - 30) * min(1, n / 60 / D)), 1070), fill=GOLD); return im
def raw(n): return panel(n).tobytes()
if __name__ == "__main__":
    SND, PIC = float(a.sound) + START, float(a.picture) + START; D = END - START; N = int(D * 60); vf = "crop=1280:1200:0:88,eq=gamma=1.5:saturation=1.2,scale=1120:1050:flags=lanczos"
    if a.still:
        t = float(a.still[0]); subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(PIC + t), "-i", a.film, "-frames:v", "1", "-vf", vf, a.still[1]], check=True); im = Image.new("RGB", (1920, 1080), BG); im.paste(Image.open(a.still[1]).convert("RGB"), (40, 15)); im.paste(panel(int(t * 60)), (1210, 0)); im.save(a.still[1]); sys.exit()
    fl = f"[1:v]{vf},setpts=PTS-STARTPTS,fps=60[g];color={BG.replace('#', '0x')}:s=1920x1080:r=60[c];[c][g]overlay=40:15[h];[h][0:v]overlay=1210:0:shortest=1,format=yuv420p,setsar=1[v];[2:a]aresample=48000,asetpts=PTS-STARTPTS,volume=1.5,alimiter=limit=.95,afade=t=out:st={D - 1.5}:d=1.5[a]"
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", "60", "-i", "-", "-ss", str(PIC), "-t", str(D), "-i", a.film, "-ss", str(SND), "-t", str(D), "-i", a.film, "-filter_complex", fl, "-map", "[v]", "-map", "[a]", "-t", str(D), "-c:v", "h264_videotoolbox", "-b:v", "7M", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", a.out], stdin=subprocess.PIPE)
    with mp.Pool(3) as pool:
        for r in pool.imap(raw, range(N), 60): p.stdin.write(r)
    p.stdin.close(); sys.exit(p.wait())
