#!/usr/bin/env python3
"""Tests "boot" of run.py with a pretend Uno: a menu that reads the pads often, a pause, then a game that starts like Super Mario Bros. Every reading of the game must get its own entry. About 8 s."""
import json, os, pty, struct, subprocess, sys, tempfile, threading, time, tty
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); from rig import crc
def uno(m, menu, pause, got, stop):
    ring = []; used = 0; seq = [0]; want = [0]; b = b""; lock = threading.Lock(); os.set_blocking(m, False)
    def out(ty, d): p = bytes([ord(ty), seq[0], len(d)]) + d; seq[0] = seq[0] + 1 & 255; os.write(m, b"\xa5" + p + bytes([crc(p)]))
    def stat(): out("T", struct.pack("<IIHBBBB", used, used, 0, 8, 8, 255 - len(ring), 1))
    def read(): nonlocal used; e = ring.pop(0) if ring else None; used += e is not None; got.append((time.monotonic(), e))
    out("H", b"PAD1"); t = time.monotonic() + .5; nxt = time.monotonic(); phase = 0; end = t + 1.5; left = 0
    while not stop.is_set():
        now = time.monotonic()
        try: b += os.read(m, 512)
        except (BlockingIOError, OSError): pass
        while len(b) >= 5 and len(b) >= 5 + b[3]:
            n = b[3]; p = b[:5 + n]; b = b[5 + n:]; ty = chr(p[1]); d = p[4:-1]
            if ty == "Q": stat(); continue
            if ty == "C": ring.clear(); want[0] = p[2] + 1 & 255
            elif p[2] == want[0]:
                if ty == "D": ring += [d[i:i + 4] for i in range(0, len(d), 4)]
                want[0] = want[0] + 1 & 255
            out("K", bytes([want[0], 255 - len(ring)]))
        if now >= nxt and ring or phase:
            if now >= nxt:
                if phase == 0: read(); nxt += 1 / menu; phase = now > end
                if phase == 1: nxt = now + pause; phase = 2; got.append("game")
                elif phase == 2: read(); nxt = now + .050; phase = 3
                elif phase == 3: read(); nxt += .01664
        elif now >= nxt: nxt = now
        if now - t > .125: t = now; stat()
        time.sleep(.0003)
ok = []; L = [bytes(4)] * 34 + [bytes([1 + i % 250, 0, i // 250, 0]) for i in range(90)]
with tempfile.TemporaryDirectory() as T:
    open(T + "/l", "wb").write(json.dumps({"console": "fc", "bits": 8, "entries": len(L)}).encode() + b"\n" + b"".join(L)); J = []
    for menu, pause in ((60, .03), (90, .05), (120, .08), (120, .3), (100, 1.2)):
        m, s = pty.openpty(); tty.setraw(s); got = []; stop = threading.Event(); th = threading.Thread(target=uno, args=(m, menu, pause, got, stop), daemon=True); c = f"{T}/c{menu}{pause}"; open(c, "w").write("boot\n"); th.start()
        J.append((menu, pause, got, stop, s, c, subprocess.Popen([sys.executable, HERE + "/run.py", T + "/l", "--commands", c, "--port", os.ttyname(s), "--udp", "9"], stdout=subprocess.PIPE, text=True)))
    time.sleep(7)
    for menu, pause, got, stop, s, c, p in J:
        open(c, "a").write("quit\n"); o = p.communicate(timeout=5)[0]; stop.set(); k = got.index("game"); g = [x[1] for x in got[k + 1:k + 1 + len(L)]]; r = g == L; ok.append(r)
        print("ok  " if r else "FAIL", f"menu {menu}/s, pause {pause * 1000:.0f} ms", "" if r else (o, [i for i in range(len(g)) if g[i] != L[i]][:5]))
print(f"{sum(ok)}/{len(ok)}"); sys.exit(not all(ok))
