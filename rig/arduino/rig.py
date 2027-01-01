#!/usr/bin/env python3
"""rig.py : 電腦端。只用 Python 標準函式庫。未在真機驗證。
  rig.py convert 檔案.bk2|.fm2 輸出.pads [--reads 讀取紀錄.csv]     轉成「每次 Latch 一筆」
  rig.py play  PORT 檔案.pads [--window 0] [--skip 0] [--log 紀錄.csv]
  rig.py listen PORT                                                  只聽: 每秒幾次 Latch、每次幾個 Clock
  rig.py live  PORT fc|sfc                                            鍵盤即時控制 (方向鍵, z x a s q w, Enter=Start, 空白=Select)
"""
import sys, os, time, json, struct, zipfile, argparse, select, termios, tty
SFC = ["B", "Y", "Select", "Start", "Up", "Down", "Left", "Right", "A", "X", "L", "R"]; FC = ["A", "B", "Select", "Start", "Up", "Down", "Left", "Right"]
word = lambda order, on: sum(0x8000 >> i for i, k in enumerate(order) if k in on)

# ---------- 轉檔
def frames(path):                                   # → (主機, [(1P, 2P)])
    if path.endswith(".bk2"):
        L = zipfile.ZipFile(path).read("Input Log.txt").decode("utf-8-sig").splitlines(); key = next(x for x in L if x.startswith("LogKey:"))[7:]; G = [[k for k in g.split("|") if k] for g in key.strip("#").split("#")]
        sfc = any(k == "P1 X" for g in G for k in g); order = SFC if sfc else FC; F = []
        for x in (x for x in L if x.startswith("|")):
            on = [set(), set()]
            for g, s in zip(G, x.strip("|").split("|")):
                for k, c in zip(g, s):
                    if c != "." and k[:2] in ("P1", "P2"): on[int(k[1]) - 1].add(k[3:])
                    elif c != ".": raise SystemExit(f"第 {len(F)} 幀按了 {k}：真機要自己按，不能播放")
            F.append((word(order, on[0]), word(order, on[1])))
        return ("sfc" if sfc else "fc"), F
    F = []; names = ["Right", "Left", "Down", "Up", "Start", "Select", "B", "A"]
    for x in open(path, encoding="utf-8", errors="replace"):
        if not x.startswith("|"): continue
        q = x.split("|"); F.append(tuple(word(FC, {n for n, c in zip(names, s) if c not in " ."}) for s in (q[2], q[3])))
        if int(q[1] or 0) & 3 and len(F) > 1: raise SystemExit(f"第 {len(F) - 1} 幀有重置，不能播放")
    return "fc", F
def convert(a):
    con, F = frames(a.src); E = []
    if a.reads:                                      # reads.lua 的紀錄: 幀,次數
        R = [tuple(map(int, x.split(",")[:2])) for x in open(a.reads) if x[:1].isdigit()]; miss = [f for f, _ in R if f >= len(F)]
        for f, n in R: E += [F[f] if f < len(F) else (0, 0)] * n
        note = f"讀取紀錄 {len(R)} 幀，其中 {sum(n == 0 for _, n in R)} 幀沒有 Latch、{sum(n > 1 for _, n in R)} 幀超過一次" + (f"；{len(miss)} 幀超出按鍵檔，當成放開" if miss else "")
    else: E = F; note = "沒有讀取紀錄：假設每幀剛好讀一次。有延遲幀的遊戲會對不上"
    open(a.out, "wb").write(json.dumps({"console": con, "bits": 16 if con == "sfc" else 8, "entries": len(E), "source": os.path.basename(a.src)}).encode() + b"\n" + b"".join(struct.pack(">HH", *e) for e in E)); print(f"{con} {len(F)} 幀 → {len(E)} 筆。{note}")
def load(p): d = open(p, "rb").read(); h, b = d.split(b"\n", 1); return json.loads(h), b

# ---------- 序列埠
def crc(b):
    c = 0
    for x in b:
        c ^= x
        for _ in range(8): c = (c << 1 ^ 7) & 255 if c & 128 else c << 1
    return c
class Pad:
    def __init__(s, port):
        s.fd = os.open(port, os.O_RDWR | os.O_NOCTTY | os.O_NONBLOCK); t = termios.tcgetattr(s.fd); tty.setraw(s.fd); t = termios.tcgetattr(s.fd); t[4] = t[5] = termios.B115200; t[2] |= termios.CLOCAL | termios.CREAD; termios.tcsetattr(s.fd, termios.TCSANOW, t)
        s.b = b""; s.seq = 0; s.room = 0; s.want = 0; s.stat = None; s.bad = s.resend = 0; s.on_stat = lambda x: None
    def packets(s, wait):                            # 讀到一包就回傳型別
        end = time.monotonic() + wait
        while True:
            i = s.b.find(b"\xa5"); s.b = s.b[i:] if i >= 0 else b""
            if len(s.b) >= 5 and len(s.b) >= 5 + s.b[3]:
                n = s.b[3]; p = s.b[:5 + n]
                if n <= 36 and crc(p[1:-1]) == p[-1]:
                    s.b = s.b[5 + n:]; ty, d = chr(p[1]), p[4:-1]
                    if ty in "KN": s.want, s.room = d
                    if ty == "T": v = struct.unpack("<IIHBBBB", d); s.stat = dict(zip(("latches", "used", "under", "clk1", "clk2", "room", "mode"), v)); s.on_stat(s.stat)
                    return ty
                s.b = s.b[1:]; s.bad += 1; continue
            r = end - time.monotonic()
            if r <= 0: return None
            if select.select([s.fd], [], [], r)[0]:
                try: s.b += os.read(s.fd, 256)
                except BlockingIOError: pass
    def raw(s, ty, d): p = bytes([ord(ty), s.seq, len(d)]) + d; os.write(s.fd, b"\xa5" + p + bytes([crc(p)]))
    def send(s, ty, d=b""):                          # 送一包，等到確認。回傳 False = 緩衝滿
        for _ in range(40):
            s.raw(ty, d); end = time.monotonic() + .15
            while time.monotonic() < end:
                k = s.packets(end - time.monotonic())
                if k == "K" and s.want == (s.seq + 1) & 255: s.seq = s.want; return True
                if k == "N" and ty == "D" and s.want == s.seq and s.room < len(d) // 4: return False
                if k == "N": break
            s.resend += 1
        raise SystemExit("板子沒有回應")
    def hello(s, wait=3):                            # 開序列埠時 Uno 會重開機，等它說 H
        end = time.monotonic() + wait
        while time.monotonic() < end:
            if s.packets(.2) in ("H", "T"): return
        print("沒收到開機訊息，直接試試看", file=sys.stderr)
    def config(s, mode, bits, window=0, skip=0): s.send("C", struct.pack("<BBHH", mode, bits, window, skip))
def play(a):
    h, d = load(a.src); p = Pad(a.port); p.hello(); p.config(1, h["bits"], round(a.window * 250), a.skip); i = 0; N = len(d); K = 32; ended = False; log = open(a.log, "w") if a.log else None; t0 = time.monotonic(); last = [0]
    if log: log.write("秒,latch,用掉,緩衝用完,1P_clock,2P_clock,空位\n")
    def st(x):
        if log: log.write(f"{time.monotonic() - t0:.3f}," + ",".join(str(x[k]) for k in ("latches", "used", "under", "clk1", "clk2", "room")) + "\n"); log.flush()
        if time.monotonic() - last[0] > 1: last[0] = time.monotonic(); print(f"\r{x['used']}/{N // 4} 筆  Latch {x['latches']}  緩衝 {255 - x['room']}  用完 {x['under']} 次  ", end="", flush=True)
    p.on_stat = st
    while i < N and p.send("D", d[i:i + K]): i += K
    print(f"已預填 {min(i, N) // 4} 筆。現在可以打開主機。")
    while True:
        if i < N:
            if p.room >= K // 4 or p.packets(.05) == "T" and p.stat["room"] >= K // 4:
                p.room = 0
                if p.send("D", d[i:i + K]): i += K
        elif not ended: p.send("E"); ended = True
        else: p.packets(.2)
        if ended and p.stat and p.stat["used"] >= N // 4: break
    print(f"\n完成：{p.stat['used']} 筆，緩衝用完 {p.stat['under']} 次，重送 {p.resend} 次，壞封包 {p.bad} 個"); return p
def listen(a):
    p = Pad(a.port); p.hello(); p.config(0, 16); q = []; t0 = time.monotonic()
    def st(x): q.append((time.monotonic(), x["latches"])); r = [y for y in q if y[0] > q[-1][0] - 1.05]; print(f"Latch 每秒 {(r[-1][1] - r[0][1]) / max(1e-9, r[-1][0] - r[0][0]):6.1f}  上一次 Clock：1P {x['clk1']}，2P {x['clk2']}", flush=True)
    p.on_stat = st
    while not a.sec or time.monotonic() - t0 < a.sec: p.packets(.2)
def live(a):                                         # 終端機收不到「放開」，所以每次按鍵維持 0.12 秒，長按靠鍵盤連發
    order = SFC if a.console == "sfc" else FC; M = {"\x1b[A": "Up", "\x1b[B": "Down", "\x1b[D": "Left", "\x1b[C": "Right", "z": "B", "x": "A", "a": "Y", "s": "X", "q": "L", "w": "R", "\r": "Start", " ": "Select"}
    p = Pad(a.port); p.hello(); p.config(2, len(order) > 8 and 16 or 8); old = termios.tcgetattr(0); tty.setcbreak(0); print("Esc 離開"); up = {}; cur = -1
    try:
        while True:
            if select.select([0], [], [], .008)[0]:
                k = os.read(0, 8).decode(errors="ignore")
                if k == "\x1b": break
                if k in M: up[M[k]] = time.monotonic() + (.12 if M[k] in up else .5 if a.hold else .12)
            up = {b: t for b, t in up.items() if t > time.monotonic()}; w = word(order, up)
            if w != cur: p.send("M", struct.pack(">HH", w, 0)); cur = w
            p.packets(0)
    finally: termios.tcsetattr(0, termios.TCSANOW, old); p.send("M", bytes(4))
def main():
    q = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); s = q.add_subparsers(dest="cmd", required=True)
    c = s.add_parser("convert"); c.add_argument("src"); c.add_argument("out"); c.add_argument("--reads"); c.set_defaults(f=convert)
    c = s.add_parser("play"); c.add_argument("port"); c.add_argument("src"); c.add_argument("--window", type=float, default=0, help="毫秒。這段時間內重複的 Latch 送同一筆，例如 8"); c.add_argument("--skip", type=int, default=0, help="先略過幾次 Latch"); c.add_argument("--log"); c.set_defaults(f=play)
    c = s.add_parser("listen"); c.add_argument("port"); c.add_argument("--sec", type=float, default=0); c.set_defaults(f=listen)
    c = s.add_parser("live"); c.add_argument("port"); c.add_argument("console", choices=("fc", "sfc")); c.add_argument("--hold", action="store_true"); c.set_defaults(f=live); a = q.parse_args(); a.f(a)
if __name__ == "__main__": main()
