"""把影片轉成 NES 解析度 (240x256x3) 的逐格陣列: data/v60.npy (.raw)"""
import subprocess, numpy as np, os
H = os.path.dirname(os.path.abspath(__file__)) + "/../"; SRC, OUT, W, Ht = "data/x/marionawfal.mp4", "data/v60", 1316, 1080
X = np.clip(np.round((np.arange(256) + .5) * W / 256 - .5).astype(int), 0, W - 1); Y = np.clip(np.round((np.arange(240) + .5) * Ht / 240 - .5).astype(int), 0, Ht - 1)
if __name__ == "__main__":
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", H + SRC, "-vsync", "0", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE); out = []
    while len(b := p.stdout.read(W * Ht * 3)) == W * Ht * 3: out.append(np.frombuffer(b, np.uint8).reshape(Ht, W, 3)[np.ix_(Y, X)])
    a = np.stack(out); np.save(H + OUT + ".npy", a); a.tofile(H + OUT + ".raw"); print(a.shape)
