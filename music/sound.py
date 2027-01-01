"""sound.py LOG OUT.wav : turns the log of check.c into sound (two pulse channels and the triangle) and checks every note of the tune."""
import sys, wave, numpy as np, player
CPU = 1789773; SR = 48000; L = [tuple(int(x, 16 if i == 1 else 10) for i, x in enumerate(l.split())) for l in open(sys.argv[1])]; t0 = next(c for c, a, v in L if a == 0x4015 and v == 15)
end = L[-1][0] + CPU // 60; n = (end - t0) * SR // CPU; R = {a: np.zeros(n, int) for a in range(0x4000, 0x4010)}; cur = dict.fromkeys(R, 0)
ev = {}
for c, a, v in L:
    if c >= t0 and a in R: ev.setdefault(a, []).append(((c - t0) * SR // CPU, v))
for a, e in ev.items():
    for (i, v), (j, _) in zip(e, e[1:] + [(n, 0)]): R[a][i:j] = v
def pulse(b, duty):
    p = R[b + 2] | (R[b + 3] & 7) << 8; ph = np.cumsum(CPU / 16 / (p + 1) / SR) % 1; return np.where(ph < duty, 1., 0) * (R[b] & 15) * (p > 7)
p1, p2 = pulse(0x4000, .5), pulse(0x4004, .25); p = R[0x400a] | (R[0x400b] & 7) << 8; ph = np.cumsum(CPU / 32 / (p + 1) / SR) % 1; tr = np.where(R[0x4008] & 127, np.abs(ph * 31 - 15.5), 7.5)
x = 95.52 / (8128 / np.maximum(p1 + p2, 1e-9) + 100) + 163.67 / (24329 / np.maximum(3 * tr, 1e-9) + 100); x = x - np.convolve(x, np.ones(2400) / 2400, "same"); x = x / np.abs(x).max() * .8
w = wave.open(sys.argv[2], "wb"); w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((x * 32767).astype("<i2").tobytes()); w.close()
# the notes, from the sound itself
names = "C C# D D# E F F# G G# A A# B".split(); beat = player.BEAT / 60.0988; good = bad = 0; out = []
for i, c in enumerate(player.TUNE):
    if c == "-": continue
    s = x[int((i * beat + .05) * SR):int((i * beat + .3) * SR)]; 
    if len(s) < 9000: break
    f = np.abs(np.fft.rfft(s * np.hanning(len(s)), 1 << 18)); k = np.fft.rfftfreq(1 << 18, 1 / SR); m = (k > 500) & (k < 920); hz = k[m][f[m].argmax()]; d = 69 + 12 * np.log2(hz / 440); ok = names[round(d) % 12] == c and abs(d - round(d)) < .15; good += ok; bad += not ok; out.append(f"{c}{hz:.0f}")
print(" ".join(out[:16]), "...", good, "notes right,", bad, "wrong; the tune lasts", round(len(player.TUNE) * beat, 1), "s")
