"""render.py LOG PICTURES OUT.mp4 [--from SECONDS] [--to SECONDS] : makes a film from what play.c wrote. Sound: both pulse channels, triangle and noise, from the writes to the sound chip (NESdev formulas). --sheet OUT.png: 24 pictures instead."""
import argparse, os, subprocess, sys, wave, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H + "/../rig")
CPU = 1789773; FPS = 60.0988; SR = 48000
NP = [4, 8, 16, 32, 64, 96, 128, 160, 202, 254, 380, 508, 762, 1016, 2034, 4068]
def sound(log):
    L = [l.split() for l in open(log)]; L = [(int(c), int(a, 16), int(v)) for c, a, v in L]; t0 = L[0][0]; n = (L[-1][0] - t0) * SR // CPU + SR // 2; R = {}
    for a in range(0x4000, 0x4010):
        e = [((c - t0) * SR // CPU, v) for c, b, v in L if b == a]; r = np.zeros(n, np.int32)
        if e: p = np.array([x[0] for x in e] + [n]); r[p[0]:] = np.repeat([x[1] for x in e], np.diff(p))
        R[a] = r
    def pulse(b):
        p = R[b + 2] | (R[b + 3] & 7) << 8; f = CPU / 16 / (p + 1); ph = np.cumsum(f / SR) % 1; d = np.array([.125, .25, .5, .75])[R[b] >> 6]
        dt = f / SR; w = np.where(ph < d, 1., 0.)                       # soft edges against false tones
        for e, s in ((ph, 1), ((ph - d) % 1, -1)): x = e / dt; w += s * np.where(x < 1, -(1 - x) ** 2 / 2, 0); y = (1 - e) / dt; w += s * np.where(y < 1, (1 - y) ** 2 / 2, 0)
        return w * (R[b] & 15) * (p > 7)
    p1, p2 = pulse(0x4000), pulse(0x4004); p = R[0x400A] | (R[0x400B] & 7) << 8; on = (R[0x4008] & 127) > 0; ph = np.cumsum(np.where(on, CPU / 32 / (p + 1) / SR, 0)) % 1; tr = np.abs(np.floor(ph * 32) - 15.5) - .5
    reg = 1; bits = np.zeros(32767, np.float32)
    for i in range(32767): bits[i] = 1 - (reg & 1); k = (reg ^ reg >> 1) & 1; reg = reg >> 1 | k << 14
    ck = np.cumsum(CPU / np.array(NP)[R[0x400E] & 15] / SR); cs = np.concatenate([[0], np.cumsum(bits)]); tot = cs[-1]; I = lambda x: np.floor(x / 32767) * tot + np.interp(x % 32767, np.arange(32768), cs)
    g = I(ck); no = np.diff(g, prepend=g[0]) / np.maximum(np.diff(ck, prepend=ck[0] - 1), 1e-9) * (R[0x400C] & 15)
    a, b = p1 + p2, tr / 8227 + no / 12241; x = 95.88 / (8128 / np.maximum(a, 1e-6) + 100) + 159.79 / (1 / np.maximum(b, 1e-9) + 100)
    c = np.cumsum(np.insert(x, 0, 0)); m = 1200; lo = np.empty(n); k = np.arange(n); i0, i1 = np.maximum(0, k - m), np.minimum(n, k + m); lo = (c[i1] - c[i0]) / (i1 - i0); return x - lo
def main():
    q = argparse.ArgumentParser(); q.add_argument("log"); q.add_argument("pictures"); q.add_argument("out"); q.add_argument("--from", dest="a", type=float, default=0); q.add_argument("--to", dest="b", type=float, default=1e9); q.add_argument("--sheet", action="store_true"); a = q.parse_args()
    from common import PAL
    V = np.memmap(a.pictures, np.uint8, "r").reshape(-1, 240, 256); f0 = int(a.a * FPS); f1 = min(len(V), int(a.b * FPS))
    if a.sheet:
        from PIL import Image
        k = np.linspace(f0, f1 - 1, 24).astype(int); W = Image.new("RGB", (6 * 262, 4 * 246), "#555")
        for i, f in enumerate(k): W.paste(Image.fromarray(PAL[V[f] & 63]), (i % 6 * 262, i // 6 * 246))
        W.save(a.out); return
    x = sound(a.log); x = x[int(f0 / FPS * SR):int(f1 / FPS * SR)]; x = x / np.abs(x).max() * .8; t = a.out + ".wav"; w = wave.open(t, "wb"); w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((x * 32767).astype("<i2").tobytes()); w.close()
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "256x240", "-r", str(FPS), "-i", "-", "-i", t, "-vf", "scale=1024:960:flags=neighbor,setsar=8/7,format=yuv420p", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-shortest", a.out], stdin=subprocess.PIPE)
    for f in range(f0, f1): p.stdin.write(PAL[V[f] & 63].tobytes())
    p.stdin.close(); p.wait(); os.remove(t)
if __name__ == "__main__": main()
