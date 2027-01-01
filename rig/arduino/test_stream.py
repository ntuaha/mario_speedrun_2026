#!/usr/bin/env python3
"""Tests run.py with a list for stream/: a pretend Uno, whose USB needs 4 to 11 ms for a packet, reads the pads once a picture, then 5 times at once in every picture. No reading may find it empty, and every one must get its own entry. About 25 s."""
import json, os, pty, random, struct, subprocess, sys, tempfile, threading, time, tty
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); from rig import crc
ONE, MANY = 120, 1200
def uno(m, slow, got, low, stop):
    ring = []; used = under = 0; seq = [0]; want = [0]; b = b""; os.set_blocking(m, False); R = random.Random(1); late = []
    def out(ty, d): p = bytes([ord(ty), seq[0], len(d)]) + d; seq[0] = seq[0] + 1 & 255; os.write(m, b"\xa5" + p + bytes([crc(p)]))
    out("H", b"PAD1"); t = time.monotonic(); nxt = 0; n = 0
    while not stop.is_set():
        now = time.monotonic()
        try: b += os.read(m, 512)
        except (BlockingIOError, OSError): pass
        while len(b) >= 5 and len(b) >= 5 + b[3]:
            k = b[3]; p = b[:5 + k]; b = b[5 + k:]; ty = chr(p[1]); d = p[4:-1]
            if ty == "Q": late.append((now, None)); continue
            if ty == "C": ring.clear(); want[0] = p[2] + 1 & 255; late.append((now, "K")); continue
            late.append((now + R.uniform(*slow), (p[2], ty, d)))
        while late and late[0][0] <= now:
            x = late.pop(0)[1]
            if x and x != "K" and x[0] == want[0]:
                if x[1] == "D" and len(ring) + len(x[2]) // 4 <= 255: ring += [x[2][i:i + 4] for i in range(0, len(x[2]), 4)]; want[0] = want[0] + 1 & 255
                elif x[1] != "D": want[0] = want[0] + 1 & 255
            out("K", bytes([want[0], 255 - len(ring)])) if x else out("T", struct.pack("<IIHBBBB", used, used, under, 8, 8, 255 - len(ring), 1))
        if not nxt and len(ring) > 30: nxt = now
        if nxt and now >= nxt:
            nxt += .01664; k = 1 if n < ONE else 5; n += 1
            if n > ONE: low.append(len(ring))
            for _ in range(k):
                if ring: got.append(ring.pop(0)); used += 1
                else: got.append(None); under += 1
        if now - t > .125: t = now; out("T", struct.pack("<IIHBBBB", used, used, under, 8, 8, 255 - len(ring), 1))
        time.sleep(.0003)
L = [bytes([1 + i % 250, 0, i // 250, 0]) for i in range(MANY * 5)]; ok = []; J = []
with tempfile.TemporaryDirectory() as T:
    open(T + "/l", "wb").write(json.dumps({"console": "fc", "bits": 8, "entries": len(L), "ahead": 200}).encode() + b"\n" + b"".join(L))
    for slow in ((.004, .011), (.011, .016)):
        m, s = pty.openpty(); tty.setraw(s); got = []; low = []; stop = threading.Event(); threading.Thread(target=uno, args=(m, slow, got, low, stop), daemon=True).start(); c = f"{T}/c{slow[0]}"; open(c, "w").write("run 15\n")
        J.append((slow, got, low, stop, s, c, subprocess.Popen([sys.executable, HERE + "/run.py", T + "/l", "--commands", c, "--port", os.ttyname(s), "--udp", "9"], stdout=subprocess.PIPE, text=True)))
    time.sleep(ONE / 60 + MANY / 60 + 2.5)
    for slow, got, low, stop, s, c, p in J:
        open(c, "a").write("quit\n"); o = p.communicate(timeout=5)[0]; stop.set(); k = next((i for i, e in enumerate(got) if e and any(e)), 0); g = got[k:k + len(L)]; n = sum(x == y for x, y in zip(g, L)); r = n == len(g) and len(g) > MANY * 4.5 and k % 21 == 15; ok.append(r)
        print("ok  " if r else "FAIL", f"{slow[0] * 1000:.0f}-{slow[1] * 1000:.0f} ms for a packet: {n} of {len(g)} readings right, begins at {k} ({k} % 21 = {k % 21}), never fewer than {min(low[20:-20])} entries waiting", "" if r else o[-600:])
print(f"{sum(ok)}/{len(ok)}"); sys.exit(not all(ok))
