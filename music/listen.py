"""listen.py SOUND.wav [OUT.png] : finds the tune in a recording of the real console and checks every note and the tempo."""
import sys, wave, numpy as np, player
w = wave.open(sys.argv[1]); SR = w.getframerate(); x = np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(float); beat = player.BEAT / 60.0988; hz = [440 * 2 ** ((n - 69) / 12) for n in player.NOTES]
real = [1789773 / 16 / (player.pulse(n) + 1) for n in player.NOTES]; H = 240; win = 4800; t = np.arange(win) / SR; han = np.hanning(win)
fr = np.lib.stride_tricks.sliding_window_view(np.pad(x, (win // 2, win // 2)), win)[::H]; E = np.stack([np.abs((fr * han) @ np.exp(-2j * np.pi * f * t)) for f in real], 1); E /= np.median(E.max(1)) + 1e-9
notes = [("CDEFGA".index(c), i) for i, c in enumerate(player.TUNE) if c != "-"]; best = (-9, 0)
for s in range(0, min(len(E) - int(len(player.TUNE) * beat * SR / H) - 9, int(24 * SR / H))):
    q = sum(E[s + int((i * beat + .15) * SR / H), k] for k, i in notes); best = max(best, (q, s))
s = best[1]; out = []; good = 0
for r in range(9):
    if s + int((r + 1) * len(player.TUNE) * beat * SR / H) > len(E): break
    g = 0; off = []
    for k, i in notes:
        t0 = ((r * len(player.TUNE) + i) * beat + .04) * SR + s * H; a = x[int(t0):int(t0 + .3 * SR)]; F = np.abs(np.fft.rfft(a * np.hanning(len(a)), 1 << 19)); f = np.fft.rfftfreq(1 << 19, 1 / SR)
        near = [F[(f > h * .985) & (f < h * 1.015)].max() for h in real]; m = (f > real[k] * .985) & (f < real[k] * 1.015); p = f[m][F[m].argmax()]; off.append(1200 * np.log2(p / real[k])); g += int(np.argmax(near)) == k
    print(f"round {r + 1}: {g} of {len(notes)} notes are the loudest of the six; pitch error {np.mean(off):+.1f} cents on average, {np.max(np.abs(off)):.1f} at most")
print(f"the tune starts at {s * H / SR:.2f} s in this file")
