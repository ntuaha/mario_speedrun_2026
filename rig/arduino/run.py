#!/usr/bin/env python3
"""Plays a list of buttons on the real console, starting from the title screen, as often as needed without switching anything off.
The Uno gets one entry for every reading of the pads, from now on without a gap, so "reading number" is a clock that never slips. What the game does depends on its 21-frame timer, so a try is given as the
reading number modulo 21 at which the list begins. Lines on standard input (or --commands FILE, which is read as it grows):
  tap Start            one press of 6 readings        hold Right+B 300     held for 300 readings
  run 7                begin the list at the next reading with number % 21 == 7
  boot                 wait until a game starts (one reading, about 50 ms without any, then one in every picture) and give entry 0 to the game's very first reading. Use it before Start in a menu
  send 5AA5...         bytes for the program in dump/scan.py, two for every reading (pad 1, pad 2)
  quit
  run.py LIST.pads [--commands FILE] [--udp 8766]"""
import argparse, json, os, struct, sys, time
from check_wiring import Link, find
from rig import FC, load, word
AHEAD = 48                                           # entries waiting in the Uno: 0.8 s. A list may ask for more ("ahead" in its first line): stream/ reads the pads 5 times in every picture
READY = 16                                           # fewer while we wait for a game to start, so that there is time for its first buttons
class Player(Link):
    def __init__(s, port, udp): s.udp = udp; s.begin_at = None; s.at = None; s.boot = None; s.told = 0; super().__init__(port)
    def keep(s, x):
        t = time.monotonic(); s.at = (t, x); y = dict(x); y["used"] = 0 if s.begin_at is None else max(0, x["used"] - s.begin_at)
        if s.boot is not None and (not s.boot or x["used"] != s.boot[-1][1]): s.boot.append((t, x["used"]))
        if t - s.told > .1: s.told = t; s.tell("arduino " + " ".join(f"{k}={v}" for k, v in {"port": os.path.basename(s.port), **y}.items()))
    def started(s):
        """The number of the game's first reading, once the pattern of a start has been seen: pause, 1 reading, pause of 35 to 80 ms, readings."""
        q = s.boot or []
        for a, b, c in zip(q[-12:], q[-11:], q[-10:]):
            if b[1] - a[1] == 1 and b[0] - a[0] > .03 and .03 < c[0] - b[0] < .085: return a[1]
    def tell(s, m): s.u.sendto(m if isinstance(m, bytes) else m.encode(), ("127.0.0.1", s.udp))
def main():
    q = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); q.add_argument("list"); q.add_argument("--commands"); q.add_argument("--port"); q.add_argument("--udp", type=int, default=8766); a = q.parse_args()
    h, d = load(a.list); L = [d[i:i+4] for i in range(0, len(d), 4)]; say = lambda *x: print(f"{time.time():.2f}", *x, flush=True)
    if h["console"] != "fc": sys.exit("this list is not for this console")
    c = open(a.commands) if a.commands else sys.stdin; p = Player(a.port or os.environ.get("UNO_PORT") or find(), a.udp); p.begin(); p.config(1, 8, 0, 0); p.at = None; None_ = bytes(4)
    plan = {}; fed = 0; shown = (0, None); under = 0; sent = []; b = ""
    if not a.commands: os.set_blocking(0, False)
    try:
        while True:
            b += c.read() or ""
            while "\n" in b:
                l, b = b.split("\n", 1); w = l.split(); k = max([fed] + [max(plan) + 1] if plan else [fed])
                if not w: continue
                if w[0] == "quit": return
                if w[0] in ("tap", "hold"):
                    e = struct.pack(">HH", word(FC, set(w[1].split("+"))), 0); n = int(w[2]) if len(w) > 2 else 6
                    for i in range(n): plan[k + i] = e
                    plan[k + n] = None_; say(l, "at reading", k)
                elif w[0] == "wait": plan[k + int(w[1])] = None_
                elif w[0] == "stop": plan.clear(); say("stopped")
                elif w[0] == "send": q = bytes.fromhex(w[1]); plan.update({k + i: bytes([q[2 * i], 0, q[2 * i + 1], 0]) for i in range(len(q) // 2)}); plan[k + len(q) // 2] = None_; say("send", len(q), "bytes at reading", k)
                elif w[0] == "boot": p.boot = []; say("waiting for a game to start")
                elif w[0] == "run":
                    k += (int(w[1]) - k) % 21; p.begin_at = k; say("run", w[1], "begins at reading", k, "of", len(L)); plan.update({k + i: e for i, e in enumerate(L)})
            if p.boot is not None: p.raw("Q", b"")
            p.packets(.004); t = time.monotonic(); now = 0; k = p.started()
            if k is not None:
                q = p.boot; p.boot = None; p.begin_at = k; say("the game's first reading is number", k, "| list goes on from entry", fed - k, "| times", " ".join(f"{y[1]}:{(y[0] - q[-1][0]) * 1000:.0f}ms" for y in q[-9:]))
                if any(e != None_ for e in L[:fed - k]): say("TOO LATE for the first buttons")
                plan = {k + i: e for i, e in enumerate(L) if k + i >= fed}
            if p.at: now = min(fed, p.at[1]["used"] + int(60.1 * (t - p.at[0])) if p.at[1]["used"] else 0)
            if p.at and p.at[1]["under"] > under: under = p.at[1]["under"]; say("GAP: the Uno ran out of entries,", under, "readings so far; numbers have slipped")
            if p.at and t - p.at[0] > 2: sys.exit("the Uno stopped answering")
            if fed - now < (h.get("ahead", AHEAD) if p.boot is None else READY):
                e = [plan.pop(fed + i, None_) for i in range(8)]
                if p.send("D", b"".join(e)): fed += 8; sent += e; sent = sent[-400:]
                else: plan.update({fed + i: x for i, x in enumerate(e) if x != None_})
            e = sent[len(sent) - (fed - now)] if 0 < fed - now <= len(sent) else None_
            if e != shown[1] or t - shown[0] > .1: shown = (t, e); p.tell(bytes([e[0], e[2]]))
    finally: p.config(0, 16); p.tell(bytes(2)); say("Uno let go")
if __name__ == "__main__": main()
