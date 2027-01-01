#!/usr/bin/env python3
"""Tests check_wiring.py without any hardware: a pretend Uno on a pseudo terminal speaks the packets of pad.c and plays back right and wrong wirings. About 10 s."""
import os, pty, select, struct, subprocess, sys, threading, time, tty
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from rig import crc
def fake(fd, rate, c1, c2, log, stop, firmware=True):
    buf = b""; seq = want = mode = 0; t0 = last = time.monotonic()
    def send(ty, d): nonlocal seq; p = bytes([ord(ty), seq, len(d)]) + d; seq = seq + 1 & 255; os.write(fd, b"\xa5" + p + bytes([crc(p)]))
    while not stop.is_set():
        if select.select([fd], [], [], .01)[0]:
            try: buf += os.read(fd, 256)
            except OSError: return
        while firmware and len(buf) >= 5 and len(buf) >= 5 + buf[3]:
            n = buf[3]; p = buf[:5 + n]; buf = buf[5 + n:]; assert p[0] == 0xa5 and crc(p[1:-1]) == p[-1]; ty, s, d = chr(p[1]), p[2], p[4:-1]; log.append((ty, d, time.monotonic()))
            if ty == "C": mode = d[0]; t0 = time.monotonic(); want = s
            if s == want: want = want + 1 & 255
            send("K", bytes([want, 255]))
        now = time.monotonic()
        if firmware and now - last >= .125: last = now; k = int((now - t0) * rate); send("T", struct.pack("<IIHBBBB", k, 0, 0, c1[k % len(c1)] if k else 0, c2[k % len(c2)] if k else 0, 255, mode))
CASES = [  # name, arguments, latches/s, clocks 1P, clocks 2P, exit code, words that must appear
    ("board", "board", 0, [0], [0], 0, "韌體正確"), ("other firmware", "board", None, [0], [0], 1, "不是我們的韌體"),
    ("quiet", "quiet --sec 2", 0, [0], [0], 0, "通過"), ("hum on Latch", "quiet --sec 2", 60, [0], [0], 1, "10kΩ"),
    ("all right", "listen --sec 2", 60.1, [8], [8], 0, "通過"), ("nothing", "listen --sec 2", 0, [0], [0], 1, "完全沒有 Latch"),
    ("Latch and Clock swapped", "listen --sec 2", 481, [0, 1], [0], 1, "接反"), ("1P Clock missing", "listen --sec 2", 60.1, [0], [8], 1, "1P Clock 沒有訊號"),
    ("2P Clock missing", "listen --sec 2", 60.1, [8], [0], 1, "2P Clock 沒有訊號"), ("loose wire", "listen --sec 2", 60.1, [8, 7, 8, 5, 9], [8], 1, "接觸不良"),
    ("game loading", "listen --sec 2", 31, [8], [8], 1, "不在標題畫面"), ("press 1P", "press 1P Select", 60.1, [8], [8], 0, "已送出"), ("press 2P", "press 2P Right", 60.1, [8], [8], 0, "已送出"), ("press refused", "press 1P Select", 60.1, [0], [8], 1, "先不按")]
def run(c):
    name, args, rate, c1, c2, code, words = c; m, s = pty.openpty(); tty.setraw(s); log = []; stop = threading.Event(); th = threading.Thread(target=fake, args=(m, rate or 0, c1, c2, log, stop, rate is not None), daemon=True); th.start()
    r = subprocess.run([sys.executable, f"{HERE}/check_wiring.py", *args.split(), "--port", os.ttyname(s)], capture_output=True, text=True, timeout=30); stop.set(); th.join(1); out = r.stdout + r.stderr; bad = []
    if r.returncode != code: bad.append(f"exit {r.returncode}, wanted {code}")
    if words not in out: bad.append("text missing: " + words)
    M = [(d, t) for ty, d, t in log if ty == "M"]; modes = [d[0] for ty, d, _ in log if ty == "C"]
    if name == "press 1P" and [d for d, _ in M] != [b"\x20\0\0\0", bytes(4)] or name == "press 2P" and [d for d, _ in M] != [b"\0\0\x01\0", bytes(4)]: bad.append(f"wrong keys {M}")
    if name in ("press 1P", "press 2P") and (not .09 < M[1][1] - M[0][1] < .3 or modes != [0, 2, 0]): bad.append(f"timing or modes {modes}")
    if name not in ("press 1P", "press 2P") and (M or any(modes)): bad.append("drove the Data pins")
    os.close(m); os.close(s); return f"{'FAIL' if bad else 'ok  '} {name}: {out.strip()} {'; '.join(bad)}", not bad
if __name__ == "__main__":
    with ThreadPoolExecutor(7) as e: R = list(e.map(run, CASES))
    print(*(x for x, _ in R), sep="\n"); n = sum(o for _, o in R); print(f"{n}/{len(R)}"); sys.exit(n != len(R))
