#!/usr/bin/env python3
"""synth.py OUT.mkv [--seconds 40] [--seed 1] : make a fake capture whose right answer is known (OUT.json), to test analyze.py.
Game at 60.0988 fps seen by a 60 fps card; stretched, overscan cut, blurred, recoloured, noisy; some frames lost, held or mixed."""
import argparse, json, cv2
from common import *
q = argparse.ArgumentParser(); q.add_argument("out"); q.add_argument("--seconds", type=float, default=40); q.add_argument("--seed", type=int, default=1); q.add_argument("--start", type=int, default=700); a = q.parse_args()
r = np.random.default_rng(a.seed); n = int(a.seconds * 60); ref = reference(a.start + n + 200); w, h = 1920, 1080; area = r.uniform([180, 1660, -45, 1085], [260, 1740, -20, 1125]); gx, gy = (area[1] - area[0]) / 256, (area[3] - area[2]) / 240
lost = set(r.choice(np.arange(60, n - 60), 5, False).tolist()); held = set(r.choice(np.arange(60, n - 60), 6, False).tolist()); mixed = set(r.choice(np.arange(60, n - 60), n // 20, False).tolist())
os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True); sel = "*".join(f"not(eq(n\\,{i}))" for i in sorted(lost))
p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-r", "60", "-i", "-", "-vf", f"select={sel}", "-fps_mode", "passthrough", "-c:v", "libx264", "-preset", "ultrafast", "-crf", "10", "-pix_fmt", "yuv420p", a.out], stdin=subprocess.PIPE)
X, Y = np.meshgrid(((np.arange(w) + .5 - area[0]) / gx - .5).astype(np.float32), ((np.arange(h) + .5 - area[2]) / gy - .5).astype(np.float32)); inside = ((X > -.5) & (X < 255.5))[..., None]
noise = [r.normal(0, 7, (h // 2, w // 2, 3)).astype(np.float32) for _ in range(8)]; noise = [cv2.resize(x, (w, h)) for x in noise]; truth = []; prev = None
for i in range(n):
    k = a.start + int(i / 60 * NES_FPS + .3)
    if i in held and prev is not None: k, m = prev
    else: m = .45 if i in mixed else 0.
    prev = (k, m); f = PAL[ref[k]].astype(np.float32); f = np.float32(f * (1 - m) + PAL[ref[k + 1]] * m) if m else f
    yc = cv2.cvtColor(f / 255, cv2.COLOR_RGB2YCrCb); yc[..., 0] = cv2.GaussianBlur(yc[..., 0], (0, 0), sigmaX=.7, sigmaY=.01); yc[..., 1:] = cv2.GaussianBlur(yc[..., 1:], (0, 0), sigmaX=2.5, sigmaY=.01)
    f = np.clip(cv2.cvtColor(yc, cv2.COLOR_YCrCb2RGB), 0, 1) ** 1.12 * np.float32([215, 200, 225]) + 14; g = cv2.remap(f, X, Y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE) * inside + noise[i % 8]
    p.stdin.write(np.clip(g, 0, 255).astype(np.uint8).tobytes())
    if i not in lost: truth.append([k, m])
p.stdin.close(); p.wait(); json.dump(dict(area=area.tolist(), lost=sorted(lost), held=sorted(held), game=[x[0] for x in truth], mix=[x[1] for x in truth]), open(os.path.splitext(a.out)[0] + ".json", "w"))
