#!/usr/bin/env python3
"""Puts pad.hex into an Uno (ATmega328P) through its boot loader, or only reads the chip. Standard library only; does what avrdude -c arduino does.
  flash.py read  OUT.hex     save what is in the chip now (32 KB); writes nothing
  flash.py write [pad.hex]   write, then read back and compare
  flash.py check [pad.hex]   only compare
Option: --port /dev/cu.usbmodem…   Do not pull the USB cable during write; if it happens, just write again."""
import argparse, fcntl, os, select, struct, sys, termios, time, tty
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
PAGE = 128; BOOT = 0x7E00                       # the last 512 bytes are the boot loader itself
def load(path):
    m = bytearray(); hi = 0
    for l in open(path):
        if l[:1] != ":": continue
        b = bytes.fromhex(l[1:].strip()); assert sum(b) & 255 == 0, "damaged hex file"; n, a, ty, d = b[0], b[1] << 8 | b[2], b[3], b[4:-1]; assert len(d) == n
        if ty == 0: a += hi; m.extend(b"\xff" * (a + n - len(m))); m[a:a + n] = d
        elif ty == 2: hi = int.from_bytes(d, "big") * 16
        elif ty == 4: hi = int.from_bytes(d, "big") << 16
    assert 0 < len(m) <= BOOT, "does not fit below the boot loader"; return bytes(m)
def save(path, m):
    rec = lambda b: ":" + (b + bytes([-sum(b) & 255])).hex().upper() + "\n"
    open(path, "w").write("".join(rec(bytes([len(m[i:i + 16]), i >> 8, i & 255, 0]) + m[i:i + 16]) for i in range(0, len(m), 16)) + ":00000001FF\n")
class Boot:
    def __init__(s, port):
        s.fd = os.open(port, os.O_RDWR | os.O_NOCTTY | os.O_NONBLOCK); tty.setraw(s.fd); t = termios.tcgetattr(s.fd); t[4] = t[5] = termios.B115200; t[2] |= termios.CLOCAL | termios.CREAD; termios.tcsetattr(s.fd, termios.TCSANOW, t); s.start()
    def start(s):
        lines = struct.pack("I", termios.TIOCM_DTR | termios.TIOCM_RTS)
        for _ in range(3):
            try: fcntl.ioctl(s.fd, termios.TIOCMBIC, lines); time.sleep(.25); fcntl.ioctl(s.fd, termios.TIOCMBIS, lines); time.sleep(.1)      # the edge resets the chip
            except OSError: pass                                                             # a pretend port has no such lines
            for _ in range(6):
                s.drain(.05); os.write(s.fd, b"0 ")
                if s.get(2, .3) == b"\x14\x10": s.drain(.1); return
        sys.exit("the boot loader does not answer")
    def drain(s, w):
        while select.select([s.fd], [], [], w)[0]: os.read(s.fd, 256)
    def get(s, n, w=1.5):
        r = b""; e = time.monotonic() + w
        while len(r) < n and time.monotonic() < e:
            if select.select([s.fd], [], [], .05)[0]: r += os.read(s.fd, n - len(r))
        return r
    def ask(s, cmd, n=0):
        os.write(s.fd, cmd + b" "); r = s.get(n + 2)
        if len(r) != n + 2 or r[0] != 0x14 or r[-1] != 0x10: sys.exit(f"bad answer to {cmd[:1]}: {r.hex()}")
        return r[1:-1]
    def page(s, a): s.ask(b"U" + struct.pack("<H", a // 2))
    def read(s, n): 
        o = b""
        for a in range(0, n, PAGE): s.page(a); k = min(PAGE, n - a); o += s.ask(b"t" + struct.pack(">H", k) + b"F", k)
        return o
def main():
    q = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); q.add_argument("what", choices=("read", "write", "check")); q.add_argument("file", nargs="?"); q.add_argument("--port"); a = q.parse_args()
    if a.what == "read":
        if not a.file: q.error("read needs a file name")
        if os.path.exists(a.file): sys.exit(a.file + " exists already; not overwritten")
    else: m = load(a.file or f"{HERE}/pad.hex"); m += b"\xff" * (-len(m) % 2)
    if not a.port: from check_wiring import find; a.port = find()
    b = Boot(a.port); sig = b.ask(b"u", 3)
    if sig != b"\x1e\x95\x0f": sys.exit(f"this is not an ATmega328P: {sig.hex(' ')}")
    if a.what == "read": m = b.read(0x8000); save(a.file, m); b.ask(b"Q"); print(f"saved 32 KB to {a.file}"); return
    if a.what == "write":
        b.ask(b"P")
        for i in range(0, len(m), PAGE): d = m[i:i + PAGE]; b.page(i); b.ask(b"d" + struct.pack(">H", len(d)) + b"F" + d)
    same = b.read(len(m)) == m; b.ask(b"Q"); print(f"{len(m)} bytes " + ("match" if same else "DIFFER") + f" {os.path.basename(a.file or 'pad.hex')}"); sys.exit(not same)
if __name__ == "__main__": main()
