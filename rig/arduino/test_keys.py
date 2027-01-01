#!/usr/bin/env python3
"""Tests keys.py with the pretend Uno of test_check.py. About 12 s."""
import os, pty, socket, subprocess, sys, threading, time, tty
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from test_check import fake
def start(rate, c1, c2):
    m, s = pty.openpty(); tty.setraw(s); log = []; stop = threading.Event(); threading.Thread(target=fake, args=(m, rate, c1, c2, log, stop), daemon=True).start()
    u = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); u.bind(("127.0.0.1", 0)); u.settimeout(.2)
    p = subprocess.Popen([sys.executable, f"{HERE}/keys.py", "--port", os.ttyname(s), "--udp", str(u.getsockname()[1])], stdin=subprocess.PIPE); return p, log, stop, u, s
def hold(p, line, sec):                              # as the window does: at once, then ten times a second
    end = time.monotonic() + sec
    while True:
        p.stdin.write(line); p.stdin.flush()
        if time.monotonic() >= end: return
        time.sleep(min(.1, max(0, end - time.monotonic())))
def state(u):
    last = None; end = time.monotonic() + .3
    while time.monotonic() < end:
        try: d = u.recv(999)
        except TimeoutError: break
        if d.startswith(b"arduino") and b"state=" in d: last = d.split(b"state=")[1].split()[0].decode()
    return last
def drain(u):
    u.setblocking(False)
    try:
        while True: u.recv(999)
    except BlockingIOError: u.settimeout(.2)
R = []
def check(name, ok, more=""): R.append(ok); print("ok  " if ok else "FAIL", name, more if not ok else "")
p, log, stop, u, s = start(60.1, [8], [8]); hold(p, b"0 0\n", 4); drain(u); check("ready when the console reads", state(u) == "ready")
log.clear(); hold(p, b"20 0\n", 0); hold(p, b"0 0\n", .3); M = [(d, t) for ty, d, t in log if ty == "M"]
check("a very short Select still lasts 0.05 s", [d for d, _ in M] == [b"\x20\0\0\0", bytes(4)] and .045 < M[1][1] - M[0][1] < .12, M)
log.clear(); hold(p, b"1 80\n", .4); hold(p, b"81 80\n", .2); hold(p, b"0 0\n", .2); M = [d for ty, d, _ in log if ty == "M"]; check("1P Right, then A too, with 2P A", M == [b"\x01\0\x80\0", b"\x81\0\x80\0", bytes(4)], M)
log.clear(); hold(p, b"1 0\n", 0); time.sleep(.9); M = [(d, t) for ty, d, t in log if ty == "M"]; check("lines stop: let go", [d for d, _ in M] == [b"\x01\0\0\0", bytes(4)] and M[1][1] - M[0][1] < .7, M)
log.clear(); hold(p, b"1 0\n", .2); p.stdin.close(); p.wait(3); L = [(ty, d[:1]) for ty, d, _ in log]; check("window closes: let go, then only listen", L[-2:] == [("M", b"\0"), ("C", b"\0")], L); stop.set()
for name, rate, c1, want in (("console off: nothing is sent", 0, [0], "wait"), ("no 1P Clock: nothing is sent", 60.1, [0], "noclock")):
    p, log, stop, u, s = start(rate, c1, [8]); hold(p, b"1 0\n", 3); drain(u); g = state(u); check(name, g == want and not [1 for ty, d, _ in log if ty == "M" or ty == "C" and d[0]], (g, log[-3:])); p.stdin.close(); p.wait(3); stop.set()
print(f"{sum(R)}/{len(R)}"); sys.exit(not all(R))
