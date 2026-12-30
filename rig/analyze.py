#!/usr/bin/env python3
"""analyze.py CAPTURE.mkv [--out DIR]
Cleans up a console capture and counts how its frames differ from the emulator's.
Record the title screen untouched for a minute or more: the built-in demo plays the same way every time, so it needs no controller.

1. Picture area: fit the emulator's title screen to the capture (position, size, overscan).
2. Colour and blur: fit how the cable, converter and card changed the picture.
3. Frame match: for every captured frame, find which game frame it shows. Path search: game time may stand still or jump, never go back.
4. Count: repeats, skips, mixed frames, timestamp gaps, clock speed."""
import argparse, json, os, time
import cv2, numpy as np
from scipy.optimize import minimize
from common import *
W, H = 256, 240; IW, IH = 512, 480; DW, DH = 64, 60

def gray(x): return x.astype(np.float32) @ np.float32([.299, .587, .114])
def ncc(a, b): a = a - a.mean(); b = b - b.mean(); return float((a * b).sum() / np.sqrt((a * a).sum() * (b * b).sum() + 1e-6))
def grid(g):       # g = left, right, top, bottom of the full 256x240 picture, in capture pixels
    x = g[0] + (np.arange(W) + .5) * (g[1] - g[0]) / W - .5; y = g[2] + (np.arange(H) + .5) * (g[3] - g[2]) / H - .5
    return np.meshgrid(x.astype(np.float32), y.astype(np.float32))
def sample(im, g): return cv2.remap(im, *grid(g), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)

def edges(x, s): return cv2.GaussianBlur(x, (0, 0), s) - cv2.GaussianBlur(x, (0, 0), s * 3)      # outlines only: uneven brightness does not matter

def locate(path, n, w, h, title, skip=2.):
    """Find the title screen in the capture, then fit the picture area to it. The console may fill the sides with the sky colour, so try many sizes."""
    q = 4; step = max(1, n // 40); sel = f"select='gte(t,{skip})*not(mod(n,{step}))'"; s = np.stack(list(frames(path, w // q, h // q, f"{sel},scale={w // q}:{h // q}:flags=area"))); T = gray(PAL[title])
    if gray(s).max() < 40: sys.exit("The capture is dark: no console picture found.")
    R = edges(T, 3.); r = R[1::3, 1::3]; g = [edges(gray(x), 5.) for x in s]
    def scan(i, cs):
        best = (-1,)
        for c in cs:
            x = ((np.arange(W) + .5)[1::3] * (c[1] - c[0]) / W + c[0]) / q; y = ((np.arange(H) + .5)[1::3] * (c[3] - c[2]) / H + c[2]) / q; X = np.clip(x, 0, g[i].shape[1] - 1).astype(int); Y = np.clip(y, 0, g[i].shape[0] - 1).astype(int)
            a = (x >= 0) & (x < w / q); b = (y >= 0) & (y < h / q); v = ncc(g[i][Y[b]][:, X[a]], r[b][:, a]); best = max(best, (v, i, c))
        return best
    mk = lambda fw, cx, fh, cy: (w * (.5 + cx - fw / 2), w * (.5 + cx + fw / 2), h * (.5 + cy - fh / 2), h * (.5 + cy + fh / 2)); A = lambda a, b, k: np.linspace(a, b, k)
    C = [mk(a, b, c, d) for a in A(.70, 1.03, 23) for b in A(-.04, .04, 9) for c in A(.94, 1.12, 10) for d in A(-.03, .03, 7)]
    title_like = sorted((scan(i, C[i % 5::23]) for i in range(len(g))), reverse=True)[:3]; best = max(scan(b[1], C) for b in title_like); i, c = best[1], np.array(best[2])
    im = np.stack(list(frames(path, w, h, sel)))[i]; G = gray(im)
    def ins(p):
        X, Y = grid(p); return (X > 0) & (X < w - 1) & (Y > 0) & (Y < h - 1)
    text = np.zeros((H, W), bool); text[14:34] = True; text[140:196, 84:204] = True      # the letters: the part of the picture that graphics hacks leave alone
    for sig in (3, 1.5, .7, .7):              # coarse to fine
        R = edges(T, sig); src = edges(G, sig * w / W * .8)
        def cost(p):
            o = ins(p) & text; return 1 - ncc(sample(src, p)[o], R[o])
        c = minimize(cost, c, method="Nelder-Mead", options=dict(initial_simplex=np.vstack([c, *(c + 5 * sig * np.eye(4))]), xatol=.02, fatol=1e-7, maxiter=600)).x
    return c, ins(c), 1 - cost(c), im

def cut(path, n, w, h, geo):
    """Every frame of the capture as a 256x240 picture."""
    L, R = max(0, int(geo[0])) & ~1, min(w, int(np.ceil(geo[1]))); T, B = max(0, int(geo[2])) & ~1, min(h, int(np.ceil(geo[3]))); cw, ch = (R - L) & ~1, (B - T) & ~1
    g2 = np.array([(geo[0] - L) * IW / cw, (geo[1] - L) * IW / cw, (geo[2] - T) * IH / ch, (geo[3] - T) * IH / ch]); cap = np.empty((n, H, W, 3), np.uint8); ms = 0.; m = 0
    for f in frames(path, IW, IH, f"crop={cw}:{ch}:{L}:{T},scale={IW}:{IH}:flags=area"):
        if m >= n: break
        s = time.perf_counter(); cap[m] = sample(f, g2); ms += time.perf_counter() - s; m += 1
    return cap[:m], ms / m * 1000

def rough(cap, ref, ok):
    """Coarse frame match from small pictures. Returns the average misfit and the game frame of every captured frame."""
    dok = cv2.resize(ok.astype(np.float32), (DW, DH), interpolation=cv2.INTER_AREA) > .99; PL = gray(PAL)
    C = np.stack([desc(gray(x), dok) for x in cap]); G = np.stack([desc(PL[x], dok) for x in ref]); cost = (1 - C @ G.T) * 100; k = path(cost, [5, 0, 5, 10, 15, 20]); return float(cost[np.arange(len(k)), k].mean() + (np.diff(k) != 1).mean()), k

def clockline(t, k):
    """The console's clock is steady: fit game frame = a * time + b, ignoring stretches that were matched wrongly."""
    r = k - NES_FPS * t; c = np.median(r); w = 6.
    for _ in range(6): u = np.abs(r - c) < w; a, b = np.polyfit(t[u], k[u], 1); c = a * t + b - NES_FPS * t; w = 3.
    return a, b, float(u.mean())

def tune(cap, t, ref, ok, a, b):
    """Shift the clock line by parts of a frame until moving pictures fit best (outlines only, half size). Returns the new b and the misfit curve."""
    half = lambda x: cv2.resize(edges(x, 1.), (128, 120), interpolation=cv2.INTER_AREA)[cv2.resize(ok.astype(np.uint8), (128, 120)) > 0]; PL = gray(PAL); q = np.round(a * t + b).astype(int); inside = np.where((q > 8) & (q < len(ref) - 8))[0]
    mv = np.array([(ref[q[i]] != ref[q[i] - 1]).mean() for i in inside]); s = inside[mv > .03]; s = s[::max(1, len(s) // 250)]; memo = {}; X = [half(gray(cap[i])) for i in s]
    def R(j):
        if j not in memo: memo[j] = half(PL[ref[j]])
        return memo[j]
    d = np.arange(-5, 5.01, .25); v = np.array([np.mean([1 - ncc(x, R(int(round(a * t[i] + b + e)))) for x, i in zip(X, s)]) for e in d]); return b + float(np.mean(d[v <= v.min() + 1e-4])), dict(zip(d.tolist(), v.round(4).tolist()))

def exact(cap, ref, line, ok, COL, blur, reach=8):
    """Compare every frame with the few game frames around the clock line, at full 256x240. Returns game frame, misfit table, noise, and the picture model."""
    PM = COL @ np.float32([.299, .587, .114]); cache = {}
    def model(j):
        if j not in cache:
            x = PM[ref[j]]; cache[j] = (cv2.GaussianBlur(x, (0, 0), sigmaX=blur, sigmaY=.01) if blur else x)[ok]
            if len(cache) > 64: cache.pop(next(iter(cache)))
        return cache[j]
    n = len(cap); lo = np.clip(line - reach, 0, len(ref) - 1); fine = np.full((n, len(ref)), 1e4, np.float32)
    for i in range(n):
        y = gray(cap[i])[ok]
        for j in range(lo[i], min(len(ref), lo[i] + 2 * reach + 1)): fine[i, j] = ((y - model(j)) ** 2).mean()
    noise = float(np.median(fine.min(1))); return path(fine / noise, [.6, 0, .6, 1.2, 1.8, 2.4]), fine, noise, model, PM

def best_round(cap, ok, n, rom=None, phases=(1, 3, 9, None)):
    """The untouched demo settles into one of two repeating patterns; which one depends on when the console was switched on. Try both, and a fresh power-on."""
    r = []
    for p in phases:
        ref = reference(n, rom, phase=p); r.append((*rough(cap, ref, ok), p, ref))
    r.sort(key=lambda x: x[0]); print("        demo pattern: " + ", ".join(f"{x[2]} misfit {x[0]:.2f}" for x in r), flush=True); return r[0][1:]

def fit_colour(ref, cap, ok):
    """Measure each palette number's colour directly: clones and converters do not follow the usual palette. Numbers never seen use a straight-line fit.
    Returns average error, sideways blur, 64 x 3 colours."""
    same = ok.copy()
    for d in (1, 2, 3): same[:, d:] &= ref[:, d:] == ref[:, :-d]; same[:, :-d] &= ref[:, d:] == ref[:, :-d]
    same[1:] &= ref[1:] == ref[:-1]; same[:-1] &= ref[1:] == ref[:-1]; A = np.c_[PAL, np.ones(64)]; n = np.bincount(ref[same], minlength=64); col = np.zeros((64, 3)); u = np.where(n >= 150)[0]
    for i in u: col[i] = np.median(cap[same & (ref == i)], 0)
    M = np.linalg.lstsq(np.r_[A[u] * np.sqrt(np.minimum(n[u], 20000))[:, None], 3 * np.c_[np.eye(3), np.zeros(3)]], np.r_[col[u] * np.sqrt(np.minimum(n[u], 20000))[:, None], 3 * .8 * np.eye(3)], rcond=None)[0]; rest = n < 150; fit_colour.small = rest; col[rest] = (A @ M)[rest]
    col = col.astype(np.float32); best = None
    for b in (0, .4, .6, .8, 1, 1.2, 1.5, 1.9):
        r = col[ref]; r = cv2.GaussianBlur(r, (0, 0), sigmaX=b, sigmaY=.01) if b else r; e = float(np.abs(r - cap)[ok].mean())
        if best is None or e < best[0]: best = (e, b, col)
    return best

def desc(luma, ok):        # small version, brightness and contrast removed
    a = cv2.resize(luma, (DW, DH), interpolation=cv2.INTER_AREA)[ok]; a = a - a.mean(); return a / (np.linalg.norm(a) + 20)

def path(cost, pen):
    """Cheapest path through cost[capture, game]; each step advances the game by 0..len(pen)-1 frames."""
    n, m = cost.shape; D = cost[0].copy(); back = np.zeros((n, m), np.uint8)
    for i in range(1, n):
        c = np.full((len(pen), m), np.inf, np.float32)
        for s, p in enumerate(pen): c[s, s:] = D[:m - s] + p
        back[i] = c.argmin(0); D = c.min(0) + cost[i]
    k = int(D.argmin()); out = [k]
    for i in range(n - 1, 0, -1): k -= int(back[i, k]); out.append(k)
    return np.array(out[::-1])

def main():
    q = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); q.add_argument("capture"); q.add_argument("--out"); q.add_argument("--rom", help="ROM that looks like this cartridge (cartridge.py makes one)"); q.add_argument("--skip", type=float, default=2, help="ignore the first seconds: the card starts badly"); a = q.parse_args()
    out = a.out or os.path.splitext(a.capture)[0] + "_analysis"; os.makedirs(out, exist_ok=True); clock = time.time(); say = lambda *x: print(f"[{time.time() - clock:5.1f}s]", *x, flush=True)
    t, w, h = probe(a.capture); n = len(t); say(f"{n} frames, {w}x{h}, {t[-1] - t[0]:.1f} s")
    ref = reference(int((t[-1] - t[0]) * NES_FPS) + 3400, a.rom); say("reference ready:", len(ref), "game frames")      # 3,178 frames = two demo rounds, the full repeat
    geo, ok, score, shot = locate(a.capture, n, w, h, ref[200], a.skip); say("picture area (left right top bottom):", np.round(geo, 1), f"similarity {score:.3f}")
    if score < .6: sys.exit(f"Title screen not found clearly (similarity {score:.2f}). Is the game at the title screen, with nobody pressing buttons?")
    cap, ms = cut(a.capture, n, w, h, geo); keep = t[:len(cap)] - t[0] >= a.skip; cap, t = cap[keep], t[:len(keep)][keep]; n = len(cap); say("frames cut to 256x240"); k, phase, ref = best_round(cap, ok, len(ref), a.rom); say("rough frame match done, demo pattern", phase)
    la, lb, share = clockline(t, k); lb, curve = tune(cap, t, ref, ok, la, lb); line = np.round(la * t + lb).astype(int).clip(0, len(ref) - 1); say(f"game clock {la:.4f} fps, {share:.0%} of the frames agree")
    if share < .5: sys.exit("The game does not run at a steady speed in this recording; the frame match cannot be trusted.")
    k = np.where(np.abs(k - line) <= 6, k, line)
    # Colour from frames spread over the capture, then an exact comparison near the rough match.
    pick = np.linspace(0, n - 1, 12).astype(int); err, blur, COL = fit_colour(np.concatenate([ref[k[i]] for i in pick]), np.concatenate([cap[i] for i in pick]), np.concatenate([ok] * len(pick))); say(f"colour error {err:.1f}/255, blur {blur} px")
    k, fine, noise, model, PM = exact(cap, ref, line, ok, COL, blur); say(f"exact comparison done, noise {noise ** .5:.1f}/255")
    # A frame is "sure" when its neighbours in game time fit clearly worse (still scenes are not sure).
    near = np.minimum(fine[np.arange(n), np.maximum(k - 1, 0)], fine[np.arange(n), np.minimum(k + 1, len(ref) - 1)]); sure = near - fine[np.arange(n), k] > .15 * noise
    # Mixed frames: capture = (1-w) * frame k + w * neighbour.
    mix = np.full(n, np.nan)
    for i in np.where(sure)[0]:
        y = gray(cap[i])[ok]; b = model(k[i]); v = []
        for j in (k[i] - 1, k[i] + 1):
            if 0 <= j < len(ref): d = model(j) - b; dd = float(d @ d); v.append(float((y - b) @ d) / dd if dd > 0 else 0)
        mix[i] = max(v)
    s = np.where(sure)[0]; dk = np.diff(k[s]); di = np.diff(s); extra = dk - di; dt = np.diff(t); per = np.median(dt)
    if len(s) < 60: sys.exit("Too few moving frames could be matched. Record at least 60 s of the untouched title screen.")
    slope, icpt = np.polyfit(t[s], k[s], 1); lag = (t - (k - k[s[0]]) / slope) * 1000; lag -= np.median(lag[s])
    res = dict(capture=os.path.basename(a.capture), demo_pattern=phase, frames=n, seconds=round(float(t[-1] - t[0]), 3), size=[w, h], picture_area=[round(float(x), 2) for x in geo], similarity=round(score, 4), blur_px=blur, colour_error=round(err, 2), noise=round(noise ** .5, 2),
               card_fps=round(float((n - 1 + sum(np.round(dt / per) - 1)) / (t[-1] - t[0])), 4), timestamp_gaps=int((dt > 1.5 * per).sum()), frames_lost_in_gaps=int(sum(np.round(dt / per) - 1)),
               game_fps_by_clock=round(float(la), 4), missing_by_clock=round(float((t[-1] - t[0]) * la - (n - 1)), 1), game_fps_seen=round(float(slope), 4), game_fps_ntsc=round(NES_FPS, 4), sure_frames=int(sure.sum()), game_frames_covered=int(k[s[-1]] - k[s[0]]), captured_in_same_span=int(s[-1] - s[0]),
               skipped=int(extra[extra > 0].sum()), repeated=int(-extra[extra < 0].sum()), mixed_over_25pct=int((mix > .25).sum()), mixed_share=round(float((mix[s] > .25).mean()), 4), lag_spread_ms=[round(float(x), 1) for x in np.percentile(lag[s], [1, 99])], cut_ms_per_frame=round(ms, 2),
               events=[dict(captured=int(s[i + 1]), after=int(s[i]), time=round(float(t[s[i + 1]]), 3), game=int(k[s[i + 1]]), change=int(extra[i])) for i in np.where(extra)[0]])
    json.dump(res, open(out + "/result.json", "w"), indent=1); np.savez_compressed(out + "/map.npz", t=t, game=k, sure=sure, mix=mix, lag=lag); np.save(out + "/clean.npy", cap)
    q = s[np.linspace(0, len(s) - 1, 6).astype(int)]; rows = [np.concatenate([cap[i], PAL[ref[k[i]]], np.repeat(np.clip(np.abs(gray(cap[i]) - cv2.GaussianBlur(PM[ref[k[i]]], (0, 0), sigmaX=max(blur, .01), sigmaY=.01)) * 3, 0, 255).astype(np.uint8)[..., None], 3, 2)], 1) for i in q]
    cv2.imwrite(out + "/compare.png", np.concatenate([np.concatenate(rows[:3]), np.concatenate(rows[3:])], 1)[..., ::-1]); say("done"); print(json.dumps({x: y for x, y in res.items() if x != "events"}, indent=1))
if __name__ == "__main__": main()
