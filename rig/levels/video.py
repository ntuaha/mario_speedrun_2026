"""video.py FILM T0 LEVELS.json LIST.txt OUT.mp4 [--late .324] [--still FRAME PICTURE.png] : the real console plays all 32 levels; at the right the level, times, progress and buttons.
T0: film time of the game's frame 0. LEVELS.json: [frame, world, level, lives, mode, ...] from the emulator. LIST.txt: buttons of each frame. --hz: game frames per film second (the two clocks drift apart a little). --late: seconds the film's picture is later than its sound."""
import argparse, json, os, subprocess, sys, multiprocessing as mp
from PIL import Image, ImageDraw, ImageFont
q = argparse.ArgumentParser(); [q.add_argument(x) for x in ("film", "t0", "levels", "list", "out")]; q.add_argument("--late", type=float, default=.324); q.add_argument("--hz", type=float, default=60.0988, help="game frames per second of film"); q.add_argument("--still", nargs=2); q.add_argument("--tail", type=float, default=14); a = q.parse_args()
HZ = a.hz; T0 = float(a.t0); BG, INK, DIM, GOLD, GREEN = "#101418", "#ffffff", "#8c99a8", "#ffb300", "#2f9e6e"; W, H = 700, 1080
LV = []; END = None
for x in json.load(open(a.levels)):
    if x[4] == 2 and (x[1], x[2]) == (8, 4): END = x[0]
    if x[4] == 1 and (not LV or LV[-1][1:] != (x[1], x[2])): LV.append((x[0], x[1], x[2]))
assert len(LV) == 32 and END; LIST = [tuple(int(v, 16) for v in l.split()) for l in open(a.list)]; A = T0 + 4 / HZ; B = T0 + END / HZ + a.tail; N = int((B - A) * 60)
F = lambda s, b=1: ImageFont.truetype(f"/System/Library/Fonts/STHeiti {'Medium' if b else 'Light'}.ttc", s); f20, f22, f26, f30, f40, f64, f130 = (F(s) for s in (20, 22, 26, 30, 40, 64, 130)); small = F(19, 0)
clock = lambda s: f"{int(s // 60)}:{s % 60:04.1f}"
def base(i):                                         # everything that stays the same inside a level; i = 32: all done
    im = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(im); d.text((0, 22), "真的紅白機，32 關不跳關全破", font=f40, fill="#cfd8e2")
    if i < 32: d.text((0, 112), "世界", font=f64, fill=DIM); d.text((150, 86), f"{LV[i][1]}-{LV[i][2]}", font=f130, fill=GOLD)
    else: d.text((0, 96), "救出公主，全部過關！", font=f64, fill=GOLD)
    for k in range(8): d.text((k * 87 + 40, 372), f"世界 {k + 1}", font=f20, fill=DIM, anchor="mm")
    for j, (s, w, l) in enumerate(LV):
        x, y = (w - 1) * 87, 392 + (l - 1) * 74; done = j < i; d.rounded_rectangle((x, y, x + 80, y + 66), 8, fill=GREEN if done else GOLD if j == i else "#222b35"); c = "#101418" if j == i else INK if done else "#66727f"
        d.text((x + 40, y + (21 if done else 33)), f"{w}-{l}", font=f26, fill=c, anchor="mm")
        if done: d.text((x + 40, y + 48), f"{((LV[j + 1][0] if j < 31 else END) - s) / HZ:.1f} 秒", font=f20, fill="#d8f5e8", anchor="mm")
    for k, s in enumerate(("Arduino 代替手把，照按鍵清單一路玩到底，中途沒有停。", "按鍵：HappyLee & Mars608（TASVideos），68,017 格中為這張卡改了 735 格", "真機：小天才 IQ-2000，110 合 1 卡，2027-01-02 實錄", "每關時間含過場。非官方專案，與任天堂無關。")): d.text((0, 940 + k * 32), s, font=f22 if k == 0 else small, fill="#cfd8e2" if k == 0 else DIM)
    return im
BASE = {}
def pad(d, x, y, v):
    on = lambda m: GOLD if v & m else "#36404b"; d.rounded_rectangle((x, y, x + 460, y + 170), 18, fill="#1b222a", outline="#3a4550", width=2); cx, cy, s = x + 96, y + 86, 32; d.rectangle((cx - 16, cy - 16, cx + 16, cy + 16), fill="#36404b")
    for m, dx, dy in ((8, 0, -1), (4, 0, 1), (2, -1, 0), (1, 1, 0)): d.rectangle((cx + dx * s - 16, cy + dy * s - 16, cx + dx * s + 16, cy + dy * s + 16), fill=on(m))
    for m, px in ((0x20, 180), (0x10, 242)): d.rounded_rectangle((x + px, y + 92, x + px + 50, y + 112), 10, fill=on(m))
    for m, px, t in ((0x40, 314, "B"), (0x80, 382, "A")): d.ellipse((x + px, y + 66, x + px + 60, y + 126), fill=on(m)); d.text((x + px + 30, y + 96), t, font=f30, fill="#101418" if v & m else DIM, anchor="mm")
def panel(n):
    f = int((A + n / 60 - T0) * HZ); i = 32 if f >= END else max((k for k in range(32) if LV[k][0] <= f), default=0)
    if i not in BASE: BASE.clear(); BASE[i] = base(i)
    im = BASE[i].copy(); d = ImageDraw.Draw(im); g = min(f, END); s0 = LV[0][0]
    if i < 32: d.text((0, 232), "這關", font=f26, fill=DIM); d.text((0, 266), clock(max(0, g - LV[i][0]) / HZ), font=f64, fill=INK)
    d.text((300, 232), "總共", font=f26, fill=DIM); d.text((300, 266), clock(max(0, g - s0) / HZ), font=f64, fill=INK); pad(d, 0, 724, LIST[f][0] if 0 <= f < len(LIST) else 0); return im
def raw(n): return panel(n).tobytes()
if __name__ == "__main__":
    vf = "crop=1280:1200:0:88,scale=1120:1050:flags=lanczos"
    if a.still:
        f = int(a.still[0]); subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(T0 + f / HZ), "-i", a.film, "-frames:v", "1", "-vf", vf, a.still[1]], check=True); g = Image.open(a.still[1]).convert("RGB"); im = Image.new("RGB", (1920, 1080), BG); im.paste(g, (40, 15)); im.paste(panel(int((T0 + f / HZ - A) * 60)), (1195, 0)); im.save(a.still[1]); sys.exit()
    print("chapters:"); [print(f"{int((T0 + (s / HZ) - A) * (k > 0)) // 60}:{int((T0 + s / HZ - A) * (k > 0)) % 60:02d} {w}-{l}") for k, (s, w, l) in enumerate(LV)]; print(f"{N} pictures, {N / 60:.1f} s", flush=True)
    fl = f"[1:v]{vf},setpts=PTS-STARTPTS,fps=60[g];color={BG.replace('#', '0x')}:s=1920x1080:r=60[c];[c][g]overlay=40:15[h];[h][0:v]overlay=1195:0:shortest=1,format=yuv420p,setsar=1[v];[2:a]aresample=48000,afade=t=out:st={B - A - 1}:d=1[s]"
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", "60", "-i", "-", "-ss", str(A), "-t", str(B - A), "-i", a.film, "-ss", str(A - a.late), "-t", str(B - A), "-i", a.film, "-filter_complex", fl, "-map", "[v]", "-map", "[s]",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-maxrate", "9000k", "-bufsize", "18000k", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", a.out], stdin=subprocess.PIPE)
    with mp.Pool(4) as pool:
        for r in pool.imap(raw, range(N), 60): p.stdin.write(r)
    p.stdin.close(); sys.exit(p.wait())
