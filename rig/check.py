#!/usr/bin/env python3
"""check.py FAKE.mkv ... : compare analyze.py's answer with the known answer from synth.py."""
import json, sys, numpy as np
bad = 0
for p in sys.argv[1:]:
    b = p.rsplit(".", 1)[0]; T = json.load(open(b + ".json")); R = json.load(open(b + "_analysis/result.json")); z = np.load(b + "_analysis/map.npz"); g = np.array(T["game"]); mix = np.array(T["mix"]); k = z["game"]; s = z["sure"]; n = min(len(g), len(k)); off = np.bincount((k[:n] - g[:n])[s[:n]] + 9000).argmax() - 9000
    e = (k[:n] - g[:n] - off)[s[:n] & (mix[:n] == 0)]; i = np.where(s)[0]; tr = np.diff(g[i]) - np.diff(i); found = z["mix"] > .25; real = (mix[:n] > 0) & s[:n]
    chk = {"picture area within 1.5 px": np.abs(np.array(R["picture_area"]) - T["area"]).max() < 1.5, "frame match right >= 99.5%": (e == 0).mean() >= .995, "lost frames": R["frames_lost_in_gaps"] == len(T["lost"]),
           "skipped": R["skipped"] == tr[tr > 0].sum(), "repeated": R["repeated"] == -tr[tr < 0].sum(), "mixed found >= 90%": (found[:n] & real).sum() >= .9 * real.sum(), "false mixed <= 1%": (found[:n] & ~real).sum() <= .01 * s.sum()}
    print(p, "offset", off, "sure", int(s.sum()), "/", n, f"right {(e == 0).mean():.4f} worst {np.abs(e).max()}", "skipped", R["skipped"], tr[tr > 0].sum(), "repeated", R["repeated"], -tr[tr < 0].sum(), "mixed", int((found[:n] & real).sum()), "/", int(real.sum()), "false", int((found[:n] & ~real).sum()), "area error", np.round(np.array(R["picture_area"]) - T["area"], 2))
    for c, v in chk.items(): print("  PASS" if v else "  FAIL", c); bad += not v
sys.exit(bad > 0)
