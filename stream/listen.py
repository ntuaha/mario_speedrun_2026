"""listen.py FILM LOG : the recording of the real console against the emulator's run (LOG from play.c). Where each tenth of the piece is found in the recording shows whether anything slipped; then every held note is looked for in the recorded sound."""
import subprocess, sys, os, numpy as np; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import render
SR = 48000; H = 240; film, log = sys.argv[1:3]
x = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", film, "-vn", "-ac", "1", "-ar", str(SR), "-f", "s16le", "-"], capture_output=True).stdout, "<i2").astype(np.float32); y = render.sound(log).astype(np.float32)
def feat(a):
    w = np.hanning(2400).astype(np.float32); f = np.lib.stride_tricks.sliding_window_view(a, 2400)[::H]; E = np.concatenate([np.abs(np.fft.rfft(f[i:i + 4000] * w, axis=1))[:, 6:150] for i in range(0, len(f), 4000)]); E = np.log1p(E / (np.median(E.max(1)) * .02 + 1e-9)); E -= E.mean(1, keepdims=True); return E / (np.linalg.norm(E, axis=1, keepdims=True) + 1e-6)
X, Y = feat(x), feat(y); n = 1200; L = []; d = None; full = sum(np.fft.irfft(np.fft.rfft(X[:, k], 1 << 17) * np.conj(np.fft.rfft(Y[1000:9000, k], 1 << 17))) for k in range(X.shape[1])); d = int(full[:len(X)].argmax()) - 1000
for p in np.linspace(300, len(Y) - 1400 - n, 12).astype(int):
    r = range(-40, 41); s = [float((X[p + d + k:p + d + k + n] * Y[p:p + n]).sum()) / n if p + d + k >= 0 and p + d + k + n <= len(X) else -1 for k in r]; k = int(np.argmax(s)); L.append((p * H / SR, (k - 40) * H / SR * 1000, s[k]))
print(f"the piece begins at {d * H / SR:.2f} s of the film"); [print(f"  {t:6.1f} s: {o:+4.0f} ms, likeness {c:.2f}") for t, o, c in L]
W = [l.split() for l in open(log)]; W = [(int(c), int(a, 16), int(v)) for c, a, v in W]; t0 = W[0][0]; reg = {}; i = 0; ok = tot = 0; cents = []
for t in np.arange(3, len(y) / SR - 6, .1):
    while i < len(W) and (W[i][0] - t0) / render.CPU < t: reg[W[i][1]] = W[i][2]; i += 1
    nx = next(((c - t0) / render.CPU for c, a, v in W[i:i + 400] if a in (0x4002, 0x4006, 0x400A)), t + 1)
    if nx < t + .07: continue
    o = np.interp(t, [l[0] for l in L], [l[1] for l in L]) / 1000; a = int((t + .005 + d * H / SR + o) * SR); w = x[a:a + int(.06 * SR)]; s = np.abs(np.fft.rfft(w * np.hanning(len(w)), 1 << 17))
    for b, k in ((0x4000, 16), (0x4004, 16), (0x4008, 32)):
        p = reg.get(b + 2, 0) | (reg.get(b + 3, 0) & 7) << 8
        if (k == 16 and reg.get(b, 0) & 15 < 4) or (k == 32 and not reg.get(b, 0) & 127) or p < 8: continue
        f = render.CPU / k / (p + 1); q = f * (1 << 17) / SR; z = s[int(q * .97):int(q * 1.03) + 2]; g = z.max() > s.max() * .06 and 0 < z.argmax() < len(z) - 1; tot += 1; ok += g
        if g: cents.append(1200 * np.log2((int(q * .97) + z.argmax()) / q))
print(f"{ok} of {tot} notes found; pitch {np.median(cents):+.0f} cents in the middle, 90 % within {np.percentile(np.abs(np.array(cents) - np.median(cents)), 90):.0f} cents")
