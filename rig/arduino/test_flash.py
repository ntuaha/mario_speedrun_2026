#!/usr/bin/env python3
"""Tests flash.py against a pretend boot loader (no hardware)."""
import os, pty, subprocess, sys, tempfile, threading, tty
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); import flash
def chip(fd, mem, sig, spoil):
    a = 0
    def need(n):
        b = b""
        while len(b) < n: b += os.read(fd, n - len(b))
        return b
    while True:
        try: c = need(1); r = b""
        except OSError: return
        if c == b"U": a = int.from_bytes(need(2), "little") * 2
        elif c == b"t": n = int.from_bytes(need(3)[:2], "big"); r = bytes(mem[a:a + n])
        elif c == b"d":
            n = int.from_bytes(need(3)[:2], "big"); d = bytearray(need(n)); assert a % 128 == 0 and a + n <= 0x7e00; mem[a:a + n] = d
            if spoil and a == 256: mem[a] ^= 1
        elif c == b"u": r = sig
        assert need(1) == b" "; os.write(fd, b"\x14" + r + b"\x10")
def run(args, mem, sig=b"\x1e\x95\x0f", spoil=False):
    m, s = pty.openpty(); tty.setraw(s); threading.Thread(target=chip, args=(m, mem, sig, spoil), daemon=True).start()
    r = subprocess.run([sys.executable, f"{HERE}/flash.py", *args, "--port", os.ttyname(s)], capture_output=True, text=True, timeout=40); return r.returncode, (r.stdout + r.stderr).strip()
want = flash.load(f"{HERE}/pad.hex"); old = os.urandom(0x8000); d = tempfile.mkdtemp(); ok = []
def t(n, c): ok.append(bool(c)); print("ok  " if c else "FAIL", n)
m = bytearray(old); r = run(["read", d + "/a.hex"], m); t("read saves all, changes nothing", r[0] == 0 and m == old); 
b = bytearray(0x8000); [b.__setitem__(slice(x[1] << 8 | x[2], (x[1] << 8 | x[2]) + x[0]), x[4:-1]) for x in (bytes.fromhex(l[1:].strip()) for l in open(d + "/a.hex")) if x[3] == 0]; t("saved file is right", b == old)
r = run(["check"], m); t("check sees a different program", r[0] == 1 and "DIFFER" in r[1])
r = run(["write"], m); t("write: " + r[1], r[0] == 0 and m[:len(want)] == want and m[0x7e00:] == old[0x7e00:])
m = bytearray(old); r = run(["write"], m, spoil=True); t("a bad bit is noticed", r[0] == 1 and "DIFFER" in r[1])
m = bytearray(old); r = run(["write"], m, sig=b"\x1e\x95\x14"); t("another chip is refused", r[0] == 1 and m == old)
print(f"{sum(ok)}/{len(ok)}"); sys.exit(not all(ok))
