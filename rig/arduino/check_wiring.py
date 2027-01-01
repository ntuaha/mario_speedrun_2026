#!/usr/bin/env python3
"""Checks the wiring between the console and the Uno, one gate at a time. Standard library only. Expected values: pins.json. Pictures: svg/check_*.svg
  check_wiring.py board               the Uno answers and has our firmware
  check_wiring.py quiet               console OFF, wires 1-4 in: nothing may arrive
  check_wiring.py listen              console ON at Mario's title screen: Latch and both Clocks
  check_wiring.py press 1P Select     wires 5-6 in: press a button once (0.1 s), then look at the picture
  check_wiring.py watch               one line a second until Ctrl-C, to see a change while you touch a wire (wires only with everything switched off)
Options: --port /dev/cu.usbmodem…  (found by itself if there is only one)   --sec 5   --hold 0.1   --json
Exit code: 0 = passed, 1 = not. board, quiet, listen and watch never drive the Data pins. Every status also goes to the viewer (UDP 8766, as in rig/README.md)."""
import argparse, glob, json, os, socket, struct, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from rig import FC, Pad, word
PINS = json.load(open(f"{HERE}/pins.json")); LO, HI = PINS["expect"]["latch_per_s"]; CLK = PINS["expect"]["clocks"]; PD = PINS["pulldown"]
WIRE = {w["name"]: f'{w["port"]} 孔 {w["pin"]} 號針 → {w["hole"]} → {w["jump"]} → D{w["uno"]}' for w in PINS["wires"] if "jump" in w}

def judge_quiet(rate): return (True, "通過：主機關著，沒有雜訊") if rate < .5 else (False, f"Latch 每秒 {rate:.0f} 次，但主機應該是關的。檢查 10kΩ（{PD['from']}–{PD['to']}）和 {PD['gnd']} → Uno GND；也確認主機真的關了")
def judge_listen(rate, c1, c2):
    """rate: latches per second. c1, c2: every number of clocks seen after a latch. Returns (ok, what it means)."""
    s1, s2 = sorted(set(c1)), sorted(set(c2)); bad = []
    if rate < .5: return False, f"完全沒有 Latch。檢查：主機開了嗎、遊戲在跑嗎、GND（1 號針 → i1，j1 → Uno GND）、Latch（{WIRE['Latch']}）"
    if rate > 200: return False, f"Latch 每秒 {rate:.0f} 次，太多了。D2 上的應該是 Clock：Latch 和 Clock 接反（D2 要接 12 號針，D3 要接 9 號針）"
    for n, s in (("1P Clock", s1), ("2P Clock", s2)):
        if s == [0]: bad.append(f"{n} 沒有訊號（{WIRE[n]}）")
        elif s != [CLK]: bad.append(f"{n} 每次應該 {CLK} 下，看到 {s}：接觸不良、GND 鬆，或遊戲正在換畫面")
    if not LO <= rate <= HI: bad.append(f"Latch 每秒 {rate:.1f} 次，應該是 {LO}–{HI}：遊戲不在標題畫面，或接觸不良")
    return (not bad, "；".join(bad) or f"通過：Latch 每秒 {rate:.1f} 次，1P、2P 各 {CLK} 下 Clock")

def find():
    p = sorted(sum((glob.glob(f"/dev/cu.{k}*") for k in ("usbmodem", "usbserial", "wchusbserial")), []) + glob.glob("/dev/ttyACM*") + glob.glob("/dev/ttyUSB*"))
    if len(p) == 1: return p[0]
    sys.exit("找不到 Uno：USB 線插好了嗎？有些線只能充電。" if not p else "有好幾個序列埠，用 --port 指定：" + " ".join(p))

class Link(Pad):
    def __init__(s, port): super().__init__(port); s.port = port; s.u = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); s.got = []; s.on_stat = s.keep
    def keep(s, x): s.got.append((time.monotonic(), dict(x))); s.tell("arduino " + " ".join(f"{k}={v}" for k, v in {"port": os.path.basename(s.port), **x}.items()))
    def tell(s, m): s.u.sendto(m if isinstance(m, bytes) else m.encode(), ("127.0.0.1", 8766))
    def collect(s, sec):
        """Status packets for some seconds → latches per second, clock counts."""
        s.packets(.3); s.got.clear(); end = time.monotonic() + sec
        while time.monotonic() < end: s.packets(.1)
        if len(s.got) < 2: sys.exit("板子中途沒有回應：USB 線鬆了？")
        (t0, a), (t1, b) = s.got[0], s.got[-1]; q = [x for _, x in s.got] if b["latches"] != a["latches"] else [b]
        return (b["latches"] - a["latches"]) / (t1 - t0), [x["clk1"] for x in q], [x["clk2"] for x in q]
    def begin(s):
        s.hello()
        if not s.stat: end = time.monotonic() + 1; [s.packets(.1) for _ in iter(lambda: s.stat is None and time.monotonic() < end, False)]
        if not s.stat: sys.exit("序列埠開得起來，但不是我們的韌體：要先把 pad.hex 燒進去")

def main():
    q = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    q.add_argument("gate", choices=("board", "quiet", "listen", "press", "watch")); q.add_argument("who", nargs="?", choices=("1P", "2P")); q.add_argument("button", nargs="?", choices=FC)
    q.add_argument("--port"); q.add_argument("--sec", type=float, default=5); q.add_argument("--hold", type=float, default=.1); q.add_argument("--json", action="store_true"); a = q.parse_args()
    if a.gate == "press" and not a.button: q.error("press 要寫哪一支、哪個鍵，例如：press 1P Select")
    p = Link(a.port or find()); p.begin(); info = {}
    if a.gate == "press":
        p.config(0, 16); rate, c1, c2 = p.collect(1.5); ok, why = judge_listen(rate, c1, c2)
        if not ok: why = "先不按，聽的部分還沒過。" + why
        else:
            k = a.who == "2P"; w = word(FC, {a.button}); p.config(2, 8)
            try: p.tell(bytes([0, w >> 8] if k else [w >> 8, 0])); p.send("M", struct.pack(">HH", 0 if k else w, w if k else 0)); time.sleep(a.hold)
            finally: p.send("M", bytes(4)); p.tell(bytes(2)); time.sleep(.05); p.config(0, 16)         # let go, then back to listening: the Data pins stop driving
            why = f"已送出：{a.who} {a.button} 按住 {a.hold:g} 秒。成不成功要看遊戲畫面"
        info = {"latch_per_s": round(rate, 1)}
    else:
        p.config(0, 16)
        if a.gate == "board": ok, why = True, f"通過：{p.port} 有回應，韌體正確"
        elif a.gate == "watch":
            try:
                while True: rate, c1, c2 = p.collect(1); print(f"Latch {rate:6.1f}/秒  1P Clock {sorted(set(c1))}  2P Clock {sorted(set(c2))}  {judge_listen(rate, c1, c2)[1]}", flush=True)
            except KeyboardInterrupt: return
        else: rate, c1, c2 = p.collect(a.sec); ok, why = judge_quiet(rate) if a.gate == "quiet" else judge_listen(rate, c1, c2); info = {"latch_per_s": round(rate, 1), "clk1": sorted(set(c1)), "clk2": sorted(set(c2))}
    print(json.dumps({"gate": a.gate, "ok": ok, "why": why, **info}, ensure_ascii=False) if a.json else ("✔ " if ok else "✘ ") + why); sys.exit(not ok)
if __name__ == "__main__": main()
