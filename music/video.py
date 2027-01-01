"""video.py FILM OUT.mp4 zh|en : cuts the film of the real console into the video. Times are seconds in the film of 2027-01-01 22:28."""
import sys, subprocess, tempfile, os
from PIL import Image, ImageDraw, ImageFont
F, OUT, L = sys.argv[1:4]; zh = L == "zh"; T = tempfile.mkdtemp(); RUN, HIT, SONG, END = 341.9, 399.2, 416.3, 459.2
font = lambda s, b=0: ImageFont.truetype("/System/Library/Fonts/STHeiti Medium.ttc" if b else "/System/Library/Fonts/STHeiti Light.ttc", s)
S = [  # start, end, speed, step, title, lines
 (RUN, HIT, 4, "1", "手把照清單玩到 1-2" if zh else "Play to World 1-2", ["按鍵由 Arduino 送進", "真的紅白機", "", "最後觸發漏洞，", "讓主機執行手把送來的指令", "", "（這段 4 倍速）"] if zh else ["An Arduino presses the", "buttons of a real console", "", "Then a glitch makes it run", "what the pads send", "", "(shown at 4x speed)"]),
 (HIT, SONG, 2, "2", "用按鍵送進一段程式" if zh else "Type in a program", ["共 742 bytes，", "每 1/60 秒送 1 byte", "", "畫面停住是正常的", "", "（這段 2 倍速）"] if zh else ["742 bytes in all,", "one byte every 1/60 second", "", "The game is paused here", "", "(shown at 2x speed)"]),
 (SONG, END, 1, "3", "主機自己唱小星星" if zh else "The console sings", ["手把已經全部放開", "", "卡帶沒有改過，", "程式只在記憶體裡", "", "錄音核對：", "兩輪各 42 個音全部正確"] if zh else ["Both pads are let go", "", "The cartridge is unchanged:", "the program is in memory", "", "Checked from this sound:", "all 42 notes are right,", "two rounds in a row"])]
CRED = ["小天才 IQ-2000，110 合 1 卡，2027-01-01 實錄", "1-2 漏洞與前 3,450 幀按鍵：Mikola Lysenko（MIT）", "在遊戲裡載入程式的構想：Will Echols", "曲：小星星（公有領域）"] if zh else ["Famicom clone IQ-2000, 110-in-1 cartridge, 2027-01-01", "1-2 glitch and first 3,450 frames: Mikola Lysenko (MIT)", "Loading a program in the game: after Will Echols", "Tune: Twinkle, Twinkle, Little Star (public domain)"]
cmd = ["ffmpeg", "-v", "error", "-y"]; flt = ""; n = len(S)
for i, (a, b, v, k, t, ls) in enumerate(S):
    im = Image.new("RGB", (1920, 1080), "#101418"); d = ImageDraw.Draw(im); x = 1240
    d.text((x, 84), k, font=font(110, 1), fill="#ffb300"); d.text((x, 226), t, font=font(58 if zh else 62, 1), fill="#ffffff"); y = 340
    for l in ls: d.text((x, y), l, font=font(42), fill="#dfe6ee"); y += 58 if l else 26
    for j in range(n): d.rounded_rectangle((x + j * 120, 800, x + j * 120 + 100, 810), 5, fill="#ffb300" if j <= i else "#39424d")
    y = 862
    for l in CRED: d.text((x, y), l, font=font(24), fill="#93a0ae"); y += 36
    p = f"{T}/{i}.png"; im.save(p); cmd += ["-ss", str(a), "-t", str(b - a), "-i", F, "-loop", "1", "-t", str((b - a) / v), "-i", p]
    flt += f"[{2*i}:v]crop=1280:1200:0:88,scale=1120:1050:flags=lanczos,setpts=(PTS-STARTPTS)/{v},fps=60[g{i}];[{2*i+1}:v]fps=60[c{i}];[c{i}][g{i}]overlay=60:15:shortest=1,format=yuv420p,setsar=1[v{i}];[{2*i}:a]asetpts=PTS-STARTPTS," + {4: "atempo=2,atempo=2,volume=0.5", 2: "atempo=2,volume=0.5", 1: f"volume=1.3,afade=t=out:st={b - a - 1.5}:d=1.5"}[v] + f",aresample=48000[a{i}];"
flt += "".join(f"[v{i}][a{i}]" for i in range(n)) + f"concat=n={n}:v=1:a=1[v][a]"
subprocess.run(cmd + ["-filter_complex", flt, "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", OUT], check=True)
