#!/usr/bin/env python3
"""Keyboard -> Uno -> real console. Started by `mario-view --pad`, which sends one line "1P 2P" (two hexadecimal numbers) for every change and ten times a second.
Nothing is sent to the console until it reads its pads. The buttons are let go when the lines stop for half a second, and the Data pins are let go when the window closes or the console is switched off.
  keys.py [--port /dev/cu.usbmodem…] [--udp 8766]      (or UNO_PORT=/dev/… if there are several boards)
state, as shown in the window: nouno, wait (console off), noclock (Latch without 1P Clock), ready"""
import argparse, os, select, struct, sys, time
from check_wiring import Link, find
SHORT = .05                                          # a press lasts at least this long: three readings of the pads
class Keys(Link):
    def __init__(s, port, udp): s.udp = udp; s.state = "wait"; super().__init__(port)
    def tell(s, m): s.u.sendto(m if isinstance(m, bytes) else f"{m} state={s.state}".encode(), ("127.0.0.1", s.udp))
class Gone(Exception): pass
class Lines:
    """Keys down now, from standard input."""
    def __init__(s): s.b = b""; s.down = 0; s.seen = 0; s.since = [0] * 16; s.out = 0
    def read(s, wait):
        if select.select([0], [], [], wait)[0]:
            d = os.read(0, 4096)
            if not d: raise Gone
            *L, s.b = (s.b + d).split(b"\n")
            for l in L: a, b = (int(x, 16) for x in l.split()); s.turn(a << 8 | b); s.seen = time.monotonic()
        if s.down and time.monotonic() - s.seen > .5: s.turn(0)
    def turn(s, w):
        t = time.monotonic()
        for i in range(16):
            if w & ~s.down & 1 << i: s.since[i] = t
        s.out |= w; s.down = w
    def now(s):
        t = time.monotonic()
        for i in range(16):
            if not s.down >> i & 1 and t - s.since[i] >= SHORT: s.out &= ~(1 << i)
        return s.out
def serve(p, k):
    p.begin(); p.config(0, 16); sent = None; last = (time.monotonic(), 0); told = 0; good = quiet = 0; p.got.clear()
    try:
        while True:
            k.read(.002); p.packets(.001); t = time.monotonic()
            for _, x in p.got:
                new = x["latches"] - last[1]; last = (t, x["latches"])
                if new > 0: quiet = 0; good = good + 1 if x["clk1"] >= 8 else 0; p.state = "ready" if p.state == "ready" else "wait" if x["clk1"] >= 8 else "noclock"
                else: quiet += 1; good = 0
            p.got.clear()
            if t - last[0] > 2: raise OSError("the Uno stopped answering")
            if p.state != "ready" and good >= 4: p.config(2, 8); p.state = "ready"; sent = None; last = (t, 0); quiet = 0
            elif p.state != "wait" and quiet >= 8: p.config(0, 16); p.state = "wait"; last = (t, 0)
            w = k.now() if p.state == "ready" else 0
            if p.state == "ready" and w != sent: p.send("M", struct.pack(">HH", w & 0xff00, (w & 255) << 8)); sent = w; told = 0
            if t - told > .1: told = t; p.tell(bytes([w >> 8, w & 255]))
    finally:
        try:
            if p.state == "ready": p.send("M", bytes(4))
            p.config(0, 16)
        except (OSError, SystemExit): pass
def main():
    q = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); q.add_argument("--port"); q.add_argument("--udp", type=int, default=8766); a = q.parse_args()
    import socket; u = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); k = Lines()
    try:
        while True:
            p = None
            try: p = Keys(a.port or os.environ.get("UNO_PORT") or find(), a.udp); serve(p, k)
            except (OSError, SystemExit) as e: print(f"keys.py: {e}", file=sys.stderr, flush=True)
            finally:
                if p: os.close(p.fd)
            end = time.monotonic() + 1
            while time.monotonic() < end: u.sendto(b"arduino state=nouno", ("127.0.0.1", a.udp)); k.read(.2); time.sleep(.05)
    except (Gone, KeyboardInterrupt): pass
if __name__ == "__main__": main()
