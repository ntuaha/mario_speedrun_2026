#!/usr/bin/env python3
"""Tests what joins in beside the Bluetooth pads, without any hardware: python3 rig/arduino/trial2/test_pc.py   (needs a C++ compiler; about 35 s)
The real programs of the Mac (keys.py, check_wiring.py, run.py) -> the Pico's part (pad_usb/wired.h) -> the ESP32's part (pad_bt/pc.h, link.h) -> the pretend Unos of ../test_check.py and ../test_stream.py, in real time.
And pad_usb.ino: its grammar against the function names of its libraries, its pins against pins.json. This is no real Pico build."""
import json, os, pty, re, socket, struct, subprocess, sys, tempfile, threading, time, tty
HERE = os.path.dirname(os.path.abspath(__file__)); UP = f"{HERE}/.."; sys.path.insert(0, UP); from test_check import fake
CPP = r'''
#include "pad_bt/pc.h"
#include "pad_usb/wired.h"
#include <cstdio>
#include <cstdlib>
#include <unistd.h>
#include <fcntl.h>
#include <time.h>
#include <termios.h>
static int mac, uno; static Link l; static Pc pc(l); static Wired pico; static uint32_t now;
static int line(const char *p) { int f = open(p, O_RDWR | O_NOCTTY | O_NONBLOCK); termios m; tcgetattr(f, &m); cfmakeraw(&m); tcsetattr(f, TCSANOW, &m); return f; }
static void put(int f, const uint8_t *d, int n) { while (n > 0) { int k = write(f, d, n); if (k > 0) d += k, n -= k; else usleep(100); } }
int main(int, char **v) {                                           // mac tty, uno tty, 1 = with the Pico. Standard input: b = words of the Bluetooth pads, r = report of a pad on a cable, g = cable out, s = tell
    mac = line(v[1]); uno = line(v[2]); bool with = atoi(v[3]); l.write = [](const uint8_t *d, int n) { put(uno, d, n); }; pc.write = [](const uint8_t *d, int n) { put(mac, d, n); }; l.told = [](const uint8_t *d) { pc.status(d, now); };
    pico.write = [](const uint8_t *d, int n) { while (n--) pc.byte(*d++, now); }; fcntl(0, F_SETFL, O_NONBLOCK); uint16_t bt[2] = {0, 0}; bool have[2] = {false, false}; char in[300]; int n = 0;
    for (;;) {
        timespec s; clock_gettime(CLOCK_MONOTONIC, &s); now = s.tv_sec * 1000 + s.tv_nsec / 1000000; uint8_t x; char c; int k;
        while ((k = read(0, &c, 1)) == 1) { if (c != '\n') { in[n++] = c; continue; } in[n] = 0; n = 0; unsigned a, b, p, q; int o;
            if (sscanf(in, "b %x %x %u %u", &a, &b, &p, &q) == 4) bt[0] = a, bt[1] = b, have[0] = p, have[1] = q;
            else if (sscanf(in, "r %u %n", &p, &o) == 1) { uint8_t r[64] = {}; int j = 0; for (char *t = in + o; sscanf(t, "%2x", &a) == 1; t += 2) r[j++] = a; pico.report(p, r, 64); }
            else if (sscanf(in, "g %u", &p) == 1) pico.gone(p);
            else if (in[0] == 's') { printf("%d %d %d %d %04x %04x\n", l.state, pc.through, pc.there[0], pc.there[1], pc.wired[0], pc.wired[1]); fflush(stdout); } }
        if (!k) return 0;
        while (read(mac, &x, 1) == 1) { if (with) pico.byte(x); else pc.byte(x, now); }
        if (with) pico.tick(now);
        while (read(uno, &x, 1) == 1) pc.from_uno(x, now);
        uint16_t w[2] = {bt[0], bt[1]}; bool on[2] = {have[0], have[1]}; pc.tick(w, on, now); usleep(300);
    }
}
'''
PICO = """#pragma once
#include <stdint.h>
#include <stddef.h>
#define OUTPUT 1
#define LED_BUILTIN 25
void pinMode(uint8_t, uint8_t); void digitalWrite(uint8_t, uint8_t); unsigned long millis();
struct SerialUART { bool setTX(int), setRX(int), setFIFOSize(size_t); void begin(unsigned long); size_t write(const uint8_t *, size_t); int available(), read(); }; extern SerialUART Serial1;
"""
TINY = """#pragma once
#include <stdint.h>
typedef struct { uint8_t rhport, hub_addr, hub_port, speed; } tuh_bus_info_t;
struct Adafruit_USBH_Host { bool begin(uint8_t); void task(uint32_t = 0xFFFFFFFF, bool = false); };
extern "C" { bool tuh_bus_info_get(uint8_t, tuh_bus_info_t *); bool tuh_vid_pid_get(uint8_t, uint16_t *, uint16_t *); bool tuh_hid_receive_report(uint8_t, uint8_t);
void tuh_hid_mount_cb(uint8_t, uint8_t, const uint8_t *, uint16_t); void tuh_hid_umount_cb(uint8_t, uint8_t); void tuh_hid_report_received_cb(uint8_t, uint8_t, const uint8_t *, uint16_t); }
"""
R = []
def check(name, ok, more=""): R.append(bool(ok)); print("ok  " if ok else "FAIL", name, more if not ok else "", flush=True)
B, Y, SEL, STA, UPP, DOWN, LEFT, RIGHT, A, X = (0x8000 >> i for i in range(10))
def report(hat=8, b0=0, b1=0, x=128, y=128): return bytes([1, x, y, 128, 128, 0, 0, 0, hat | b0, b1, 0]).hex()
class Rig:
    """One ESP32 with everything around it."""
    def __init__(s, exe, clocks=8, pico=1, uno=None):
        s.log = []; s.stop = threading.Event(); (m1, s1), (m2, s2) = pty.openpty(), pty.openpty(); [tty.setraw(f) for f in (s1, s2)]; s.fds = (m1, s1, m2, s2); s.mac = os.ttyname(s1); mac2, mac_s = pty.openpty(); tty.setraw(mac_s); s.port = os.ttyname(mac_s); s.fds += (mac2, mac_s)
        os.set_blocking(m1, False); os.set_blocking(mac2, False)
        def join():                                                 # a serial cable between the two ends that look like ports
            while not s.stop.is_set():
                for a, b in ((m1, mac2), (mac2, m1)):
                    try: os.write(b, os.read(a, 4096))
                    except (BlockingIOError, OSError): pass
                time.sleep(.0003)
        threading.Thread(target=join, daemon=True).start(); threading.Thread(target=uno, args=(m2, s), daemon=True).start() if uno else threading.Thread(target=fake, args=(m2, 60.1, [clocks], [clocks], s.log, s.stop), daemon=True).start()
        s.p = subprocess.Popen([exe, s.mac, os.ttyname(s2), str(pico)], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True); time.sleep(1)
    def tell(s, *L):
        for l in L: s.p.stdin.write(l + "\n")
        s.p.stdin.flush()
    def ask(s): s.tell("s"); return s.p.stdout.readline().split()
    def last(s): return next((d for ty, d, _ in reversed(s.log) if ty == "M"), None)
    def modes(s): return [d[0] for ty, d, _ in s.log if ty == "C"]
    def end(s): s.p.stdin.close(); s.p.wait(3); s.stop.set(); time.sleep(.05); [os.close(f) for f in s.fds]
def wire(p1=0, p2=0): return struct.pack(">HH", p1, p2)
def main():
    with tempfile.TemporaryDirectory() as d:
        for n, t in (("t.cpp", CPP), ("Arduino.h", PICO), ("Adafruit_TinyUSB.h", TINY)): open(f"{d}/{n}", "w").write(t)
        subprocess.run(["c++", "-std=c++17", "-O1", "-Wall", "-Wextra", "-fsanitize=undefined,address", f"-I{HERE}", f"{d}/t.cpp", "-o", f"{d}/t"], check=True); exe = f"{d}/t"
        # pads on cables alone
        r = Rig(exe); check("nobody presses: not one packet to the Uno", not r.log, r.log); r.tell("r 0 " + report()); time.sleep(.5); check("one pad on a cable: mode 2, it is 1P", r.modes()[-1:] == [2] and r.ask()[2:4] == ["1", "0"], r.log)
        FC = {"cross": (dict(b0=0x20), 0x8000), "circle": (dict(b0=0x40), 0x8000), "square": (dict(b0=0x10), 0x4000), "triangle": (dict(b0=0x80), 0x4000), "Create": (dict(b1=0x10), 0x2000), "Options": (dict(b1=0x20), 0x1000), "up": (dict(hat=0), 0x800), "up right": (dict(hat=1), 0x900), "right": (dict(hat=2), 0x100), "down right": (dict(hat=3), 0x500), "down": (dict(hat=4), 0x400), "down left": (dict(hat=5), 0x600), "left": (dict(hat=6), 0x200), "up left": (dict(hat=7), 0xA00), "stick left": (dict(x=0), 0x200), "stick right": (dict(x=255), 0x100), "stick up": (dict(y=0), 0x800), "stick down": (dict(y=255), 0x400), "stick a little": (dict(x=150, y=100), 0)}
        bad = []
        for n, (k, w) in FC.items():
            for p in (0, 1):
                r.tell(f"r {p} " + report(**k), f"r {1 - p} " + report()); time.sleep(.09); g = r.last(); bad += [(n, p, g)] if g != (wire(0, w) if p else wire(w)) else []
        check("every button and the stick of a pad on a cable, 1P and 2P", not bad, bad)
        r.tell("r 0 " + report(hat=2), "r 1 " + report(b0=0x20)); time.sleep(.1); a = r.last(); r.tell("g 0"); time.sleep(.15); b = r.last(); check("cable of 1P out: its buttons go up, 2P stays", a == wire(0x100, 0x8000) and b == wire(0, 0x8000), (a, b))
        r.tell("b 0000 0000 1 0", f"b {B:x} 0 1 0"); time.sleep(.1); check("Bluetooth 1P and cable 2P together", r.last() == wire(0x8000, 0x8000), r.last()); r.end()
        # pads and the keys of the Mac window
        for pico in (1, 0):
            r = Rig(exe, pico=pico); u = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); u.bind(("127.0.0.1", 0)); k = subprocess.Popen([sys.executable, f"{UP}/keys.py", "--port", r.port, "--udp", str(u.getsockname()[1])], stdin=subprocess.PIPE)
            def keys(l, sec):
                end = time.monotonic() + sec
                while time.monotonic() < end: k.stdin.write(l); k.stdin.flush(); time.sleep(.05)
            t = "" if pico else " (no Pico, adapter straight to the ESP32)"; r.tell("b 0 0 1 0"); keys(b"0 0\n", 3); u.setblocking(False); s = b""
            try:
                while True: x = u.recv(999); s = x if b"state=" in x else s
            except BlockingIOError: pass
            check("keys.py takes the ESP32 for the Uno: ready" + t, b"state=ready" in s and r.modes()[-1] == 2, (s, r.log[-5:]))
            r.tell(f"b {RIGHT:x} 0 1 0"); keys(b"80 0\n", .2); a = r.last(); keys(b"0 80\n", .2); b = r.last(); keys(b"1 0\n", .2); c = r.last(); keys(b"2 0\n", .2); e = r.last(); keys(b"0 0\n", .2); f = r.last()
            check("pad runs right, the computer jumps, then plays 2P; same direction; opposite: neither; then the pad alone" + t, (a, b, c, e, f) == (wire(0x8100), wire(0x100, 0x8000), wire(0x100), wire(), wire(0x100)), (a, b, c, e, f))
            keys(b"80 0\n", .2); k.stdin.close(); k.wait(5); time.sleep(.2); a = r.last(); b = r.modes()[-1]; r.tell("b 0 0 0 0"); time.sleep(1); check("window closed: the pad plays on, pad gone: only listening" + t, a == wire(0x100) and b == 2 and r.modes()[-1] == 0, (a, b, r.modes())); r.end()
        # the checks of the wiring guide
        r = Rig(exe); q = lambda *a: subprocess.run([sys.executable, f"{UP}/check_wiring.py", *a, "--port", r.port], capture_output=True, text=True, timeout=20)
        for a, w in ((("board",), "韌體正確"), (("listen", "--sec", "2"), "通過")): o = q(*a); check("check_wiring.py " + a[0], not o.returncode and w in o.stdout, o.stdout + o.stderr)
        r.log.clear(); o = q("press", "1P", "Select"); M = [(x, t) for ty, x, t in r.log if ty == "M" ]; W = [x for x, _ in M if any(x)]; down = next((t for x, t in M if any(x)), 0); up = next((t for x, t in M if t > down and not any(x)), 0); check("check_wiring.py press: 0.1 s long", not o.returncode and W == [wire(0x2000)] and .08 < up - down < .2, (o.stdout, M)); r.end()
        # a recorded run while somebody plays with a pad
        src = open(f"{UP}/test_stream.py").read(); N = {"__file__": f"{UP}/test_stream.py"}; exec(src[:src.index("L = [bytes")], N); MANY = N["MANY"]; L = [bytes([1 + i % 250, 0, i // 250, 0]) for i in range(MANY * 5)]; open(d + "/l", "wb").write(json.dumps({"console": "fc", "bits": 8, "entries": len(L), "ahead": 200}).encode() + b"\n" + b"".join(L)); c = d + "/c"; open(c, "w").write("run 15\n"); got, low = [], []
        r = Rig(exe, uno=lambda m, s: N["uno"](m, (.008, .013), got, low, s.stop)); r.tell("b 0 0 1 0"); time.sleep(.3); p = subprocess.Popen([sys.executable, f"{UP}/run.py", d + "/l", "--commands", c, "--port", r.port, "--udp", "9"], stdout=subprocess.PIPE, text=True)
        end = time.monotonic() + N["ONE"] / 60 + MANY / 60 + 3; i = 0
        while time.monotonic() < end: i += 1; r.tell(f"b {(i * 40503) & 0xfff0:x} 0 1 0", "r 1 " + report(hat=i % 8)); time.sleep(.05)
        t = r.ask()[1]; open(c, "a").write("quit\n"); o = p.communicate(timeout=8)[0]; k = next((i for i, e in enumerate(got) if e and any(e)), 0); g = got[k:k + len(L)]; n = sum(x == y for x, y in zip(g, L)); time.sleep(.3)
        check(f"run.py while both pads press like mad: {n} of {len(g)} readings right, first at number {k} (% 21 = {k % 21})", t == "1" and n == len(g) and len(g) > MANY * 4.5 and k % 21 == 15, (t, o[-800:])); check("run over: the pads count again", r.ask()[1] == "0"); r.end()
        q = subprocess.run(["c++", "-std=c++17", "-fsyntax-only", "-Wall", f"-I{d}", "-x", "c++", f"{HERE}/pad_usb/pad_usb.ino"], capture_output=True, text=True); check("pad_usb.ino: grammar", not q.returncode, q.stderr[:1500])
    M = json.load(open(f"{HERE}/pins.json"))["pico"]; t = open(f"{HERE}/pad_usb/pad_usb.ino").read(); check("pad_usb.ino: pins equal pins.json", [int(re.search(rf"set{k}\((\d+)\)", t)[1]) for k in ("TX", "RX")] == [M["tx"], M["rx"]])
    print(f"{sum(R)}/{len(R)}"); return not all(R)
if __name__ == "__main__": sys.exit(main())
