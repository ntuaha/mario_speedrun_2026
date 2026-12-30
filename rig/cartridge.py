#!/usr/bin/env python3
"""cartridge.py CAPTURE.mkv OUT.nes [--rom smb1.nes] : work out this cartridge's own graphics from a recording of its title screen and demo.
The program is the known one; only the pictures differ. The emulator knows which tile every pixel comes from, the capture shows its colour.
Each tile dot has 4 possible values. Take the one that fits all its appearances best, then match the frames again, and repeat."""
import argparse, ctypes as C, time
from analyze import *
q = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); q.add_argument("capture"); q.add_argument("out"); q.add_argument("--rom", default=os.environ.get("SMB1_ROM", ROOT + "/smb1.nes")); q.add_argument("--skip", type=float, default=2); q.add_argument("--rounds", type=int, default=3); q.add_argument("--better", type=float, default=2, help="keep an original background tile unless the new one fits this many times better; moving figures need twice that, they are harder to measure"); q.add_argument("--calm", type=float, default=150, help="how strongly to avoid sideways stripes"); q.add_argument("--trust", type=float, default=150, help="how strongly to prefer the original dot (squared colour distance)"); q.add_argument("--keep-logo", action="store_true"); a = q.parse_args()
clock = time.time(); say = lambda *x: print(f"[{time.time() - clock:5.1f}s]", *x, flush=True); os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
so = ROOT + "/rig/libsrc.so"; subprocess.run(["cc", "-O2", "-shared", "-fPIC", "-w", "-o", so, ROOT + "/rig/src.c"], check=True); S = C.CDLL(so); ptr = lambda x: x.ctypes.data_as(C.c_void_p)
rom = bytearray(open(a.rom, "rb").read()); base = 16 + 0x8000
if not a.keep_logo:                                     # this cartridge shows no logo: blank rows 4-15 of the title data stored in the graphics chip
    i = base + 0x1ec0
    while rom[i]:
        ad = rom[i] << 8 | rom[i + 1]; n = 1 if rom[i + 2] & 64 else rom[i + 2] & 63
        if 4 <= (ad - 0x2000) // 32 <= 15: rom[i + 3:i + 3 + n] = b"\x24" * n
        i += 3 + n
def tiles(): b = np.frombuffer(bytes(rom[base:base + 0x2000]), np.uint8).reshape(512, 2, 8); u = np.unpackbits(b[..., None], -1); return (u[:, 0] | u[:, 1] << 1).astype(np.uint8).reshape(-1)
def store(v): v = v.reshape(512, 8, 8); rom[base:base + 0x2000] = np.stack([np.packbits(v & 1, -1), np.packbits(v >> 1, -1)], 1).tobytes(); open(a.out, "wb").write(rom)
store(tiles()); orig = tiles(); t, w, h = probe(a.capture); N = int((t[-1] - t[0]) * NES_FPS) + 3400; seen = None; cap = None
title_data = np.zeros(512 * 64, bool); title_data[(0x1ec0 // 16) * 64:] = True      # not pictures
for rnd in range(a.rounds):
    if rnd == 0: geo, ok, score, _ = locate(a.capture, len(t), w, h, reference(201, a.out)[200], a.skip); say(f"round {rnd + 1}: picture area {np.round(geo, 1)} similarity {score:.3f}"); cap, _ = cut(a.capture, len(t), w, h, geo); cap = cap[t[:len(cap)] - t[0] >= a.skip]
    k, phase, ref = best_round(cap, ok, N, a.out, (1, 3, 9, None) if rnd == 0 else (phase,)); tt = t[t - t[0] >= a.skip][:len(k)]; la, lb, share = clockline(tt, k); b0 = lb; lb, curve = tune(cap, tt, ref, ok, la, lb); say(f'  shifted by {lb - b0:+.2f} frames;', {x: y for x, y in curve.items() if x % 1 == 0}); k = np.round(la * tt + lb).astype(int).clip(0, N - 1); say(f"  game clock {la:.4f} fps, {share:.0%} of the frames agree")
    pick = np.linspace(0, len(k) - 1, 40).astype(int); err, blur, COL = fit_colour(np.concatenate([ref[k[i]] for i in pick]), np.concatenate([cap[i] for i in pick]), np.concatenate([ok] * 40))
    if rnd: k, _, noise, _, _ = exact(cap, ref, k, ok, COL, blur, 3); say(f"  exact match, noise {noise ** .5:.1f}")
    use = {}
    for i in range(0, len(cap), 3): use.setdefault(int(k[i]), i)
    if len(use) > 500: use = {g: use[g] for g in sorted(use)[::len(use) // 500 + 1]}
    src = {}; hist = []
    def visit(i, c):
        if not any(i - d in use for d in range(-2, 3)): hist.clear(); return
        x = [np.zeros(61440, d) for d in (np.uint16, np.uint8, np.uint16, np.uint8, np.uint8)]; S.S_src(c.b, *map(ptr, x)); hist.append((i, x, (c.ppu()[0x800:] & 63).copy())); del hist[:-5]
        g = i - 2
        if g in use and len(hist) == 5:                 # first round: only dots that show the same thing for 5 frames, so timing cannot matter
            m = hist[2]; still = np.ones(61440, bool)
            if rnd == 0:
                for h_ in hist: still &= (h_[1][0] == m[1][0]) & (h_[1][2] == m[1][2]) & (h_[1][4] == m[1][4]) & (ref[h_[0]].ravel() == ref[g].ravel())
            src[g] = (*m[1], m[2], (still & ok.ravel()).astype(np.uint8))
    reference(min(max(use) + 3, N), a.out, visit, phase); use = {g: i for g, i in use.items() if g in src}
    ker = np.zeros((1, 31), np.float32); ker[0, 15] = 1; ker = cv2.GaussianBlur(ker, (0, 0), sigmaX=blur, sigmaY=.01) if blur else ker; s2 = float((ker ** 2).sum()); say(f"  {len(use)} frames, colour error {err:.1f}, blur {blur}")
    B = lambda x: cv2.GaussianBlur(x, (0, 0), sigmaX=blur, sigmaY=.01) if blur else x; v = tiles(); flat = ok.ravel()
    col = COL.astype(np.float32).copy()
    def one(g, v):
        bg, bq, sp, sq, nc, pal, oku = src[g]; bgv = np.where(bg < 65535, v[np.minimum(bg, 32767)], 0); bc = pal[np.where(bgv > 0, bq * 4 + bgv, 0)]; spv = np.where(nc == 1, v[np.minimum(sp, 32767)], 0)
        cur = np.where(spv > 0, pal[16 + sq * 4 + spv], bc); cur = np.where(nc > 1, ref[g].ravel(), cur).astype(np.uint8); return cur
    small = np.where(fit_colour.small)[0]
    def recolour(v):                                    # colours that only appear in small spots (Mario's red) are smeared by the cable: solve for them together with the smear
        gs = list(use)[::max(1, len(use) // 80)]; L_ = np.zeros((64, 64)); Rr = np.zeros((64, 3))
        for g in gs:
            cur = one(g, v).reshape(H, W); near = cv2.dilate(np.isin(cur, small).astype(np.uint8), np.ones((3, 9))) > 0; near &= ok & (src[g][6].reshape(H, W) > 0)
            if not near.any(): continue
            X = np.zeros((int(near.sum()), 64), np.float32)
            for k_ in np.unique(cur): X[:, k_] = B((cur == k_).astype(np.float32))[near]
            y = cap[use[g]][near] - np.delete(X, small, 1) @ np.delete(col, small, 0); X = X[:, small]; L_[np.ix_(small, small)] += X.T @ X; Rr[small] += X.T @ y
        s_ = [k_ for k_ in small if L_[k_, k_] > 30]
        if s_: col[s_] = np.clip(np.linalg.solve(L_[np.ix_(s_, s_)] + 20 * np.eye(len(s_)), Rr[s_] + 20 * col[s_]), 0, 255)
        return {f"{k_:02x}": col[k_].round().astype(int).tolist() for k_ in s_}
    v = orig.copy() if rnd == 0 else v; say("  small-spot colours", recolour(orig)); blur0 = blur; free = ~title_data; dots = np.arange(32768); side = dots % 8
    def improve(v, it, trust, calm):                    # one pass. trust: pull to the original dot. calm: pull to the dots left and right, because the cable smears sideways and hides fine stripes
        J = np.zeros((32768, 4)); cnt = np.zeros(32768)
        for g, i in use.items():
            bg, bq, sp, sq, nc, pal, oku = src[g]; cur = one(g, v); r = np.ascontiguousarray(B(cap[i].astype(np.float32) - B(col[cur].reshape(H, W, 3))), np.float32)
            S.S_cost(*map(ptr, (bg, bq, sp, sq, nc, oku, pal, v, cur, r, col)), C.c_float(s2), ptr(J), ptr(cnt))
        J[dots, v] -= 1e-3; J[dots, orig] -= trust * cnt
        for d, has in ((-1, side > 0), (1, side < 7)): e = dots[has]; J[e, v[e + d]] -= calm * cnt[e]
        new = J.argmin(1).astype(np.uint8); hold = (cnt < 3) | ~free; new[hold] = v[hold]; return (new if it < 1 else np.where(dots % 3 == it % 3, new, v)).astype(np.uint8), cnt
    def misfit(v):                                      # mean squared colour error of the pixels each tile draws, after the same blur
        e = np.zeros(512); n = np.zeros(512)
        for g, i in use.items():
            bg, bq, sp, sq, nc, pal, oku = src[g]; cur = one(g, v); x = ((cap[i].astype(np.float32) - B(col[cur].reshape(H, W, 3))) ** 2).sum(2).ravel(); id = np.where(nc == 1, sp, bg); u = (oku > 0) & (nc <= 1) & (id < 32768); e += np.bincount(id[u] // 64, x[u], 512); n += np.bincount(id[u] // 64, minlength=512)
        return e / np.maximum(n, 1)
    for it in range(8):                                 # first by plain colour, then allowing for blur
        blur = blur0 if it > 1 else 0; ker = np.zeros((1, 31), np.float32); ker[0, 15] = 1; ker = B(ker); s2 = float((ker ** 2).sum()); w_ = v; v, cnt = improve(v, it, a.trust, 0); ch = int((v != w_).sum())
    if rnd == a.rounds - 1:                             # whole tiles: keep the original picture unless the new one explains the capture clearly better
        recolour(orig); eo = misfit(orig); recolour(v); en = misfit(v); diff = (v != orig).reshape(512, 64).any(1); keep = diff & (eo > a.better * np.where(np.arange(512) < 256, 2, 1) * en); say("  original / new misfit:", " ".join(f"{i:x}:{eo[i] / en[i]:.2f}" for i in np.where(diff)[0]))
        free &= np.repeat(keep, 64); v = np.where(free, v, orig).astype(np.uint8); recolour(v)
        for it in range(1, 10): v, cnt = improve(v, it, a.trust, a.calm)
        eo, en = misfit(orig), misfit(v); say(f"  {int(keep.sum())} of {int(diff.sum())} tiles really differ; mean misfit {en[keep].mean():.0f} (original pictures {eo[keep].mean():.0f})")
    store(v); seen = cnt >= 3; say(f"  last pass changed {ch} dots; {int(seen.sum()) // 64} tiles seen; {int(((v != orig) & seen).sum())} dots differ from the original in {len(set(np.where((v != orig) & seen)[0] // 64))} tiles")
np.savez(os.path.splitext(a.out)[0] + "_tiles.npz", geo=geo, phase=-1 if phase is None else phase, new=v.reshape(512, 8, 8), old=orig.reshape(512, 8, 8), seen=seen.reshape(512, 8, 8)); say("wrote", a.out)
open(os.path.splitext(a.out)[0] + ".geo", "w").write(" ".join(f"{x:.3f}" for x in geo) + "\n")          # for the native window
