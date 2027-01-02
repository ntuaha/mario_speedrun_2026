#!/usr/bin/env python3
"""Tests the ESP32 program without an ESP32: python3 rig/arduino/shield2/test_esp32.py   (needs a C++ compiler; a few seconds)
1. link.h against a pretend Uno that answers by the rules of ../pad.c, on a simulated clock: lost and broken packets, console off, Uno restarted, pad gone.
2. link.h against the other pretend Uno, the one that tests keys.py (../test_check.py), over a serial line in real time.
3. pad_bt.ino: its pins against pins.json, and its grammar against the function names of Bluepad32. This is no real ESP32 build."""
import json, os, pty, re, subprocess, sys, tempfile, threading, tty
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, f"{HERE}/.."); from test_check import fake
CPP = r'''
#include "link.h"
#include <cstdio>
#include <cstdlib>
#include <vector>
#include <deque>
#include <unistd.h>
#include <fcntl.h>
#include <time.h>
#include <termios.h>
typedef std::vector<uint8_t> V; static std::deque<uint8_t> wire, back; static int fails, lose, count, tty_fd;
static void ok(bool b, const char *t) { printf("%s %s\n", b ? "ok  " : "FAIL", t); fails += !b; }
struct Uno {                                                        // frame() and parse() of pad.c
    uint8_t mode = 0, want = 0, oseq = 0; uint16_t a = 0, b = 0; uint32_t latches = 0; bool console = true, clock = true, alive = true; V in; std::vector<uint32_t> keys; int configs = 0, bytes = 0;
    void send(char t, V d) { V p = {(uint8_t)t, oseq++, (uint8_t)d.size()}; p.insert(p.end(), d.begin(), d.end()); uint8_t c = 0; for (uint8_t x : p) c = Link::crc(c, x); back.push_back(0xA5); for (uint8_t x : p) back.push_back(x); back.push_back(c); }
    void reset() { mode = want = oseq = 0; a = b = 0; latches = 0; in.clear(); send('H', {'P', 'A', 'D', '1'}); }
    void run(uint32_t t) {
        while (!wire.empty()) { in.push_back(wire.front()); wire.pop_front(); bytes++; }
        if (!alive) { in.clear(); return; }
        while (in.size() >= 5 && in.size() >= 5u + in[3]) {
            int n = in[3]; V p(in.begin(), in.begin() + 5 + n); in.erase(in.begin(), in.begin() + 5 + n); uint8_t c = 0; for (int i = 1; i < 4 + n; i++) c = Link::crc(c, p[i]);
            if (c != p[4 + n]) { send('N', {want, 255}); continue; }
            uint8_t s = p[2];
            if (p[1] == 'C') { mode = p[4]; configs++; if (mode == 2 && p[5] != 8) ok(false, "8 bits in mode 2"); latches = 0; a = b = 0; want = s + 1; send('K', {want, 255}); continue; }
            if (s != want) { send((uint8_t)(want - s) == 1 ? 'K' : 'N', {want, 255}); continue; }
            if (p[1] == 'M') { a = p[4] << 8 | p[5]; b = p[6] << 8 | p[7]; if (mode == 2) keys.push_back((uint32_t)a << 16 | b); }
            want++; send('K', {want, 255});
        }
        if (console && t % 17 == 0) latches++;
        if (t % 125 == 0) send('T', {(uint8_t)latches, (uint8_t)(latches >> 8), 0, 0, 0, 0, 0, 0, 0, 0, (uint8_t)(latches && clock ? 8 : 0), 8, 255, mode});
    }
};
static void to_wire(const uint8_t *d, int n) { if (lose && ++count % lose == 0) return; for (int i = 0; i < n; i++) wire.push_back(lose && count % 5 == 0 && i == 4 ? d[i] ^ 1 : d[i]); }
struct Sim { Uno u; Link l; uint32_t t = 1; bool pads = false; uint16_t w = 0;
    Sim() { l.write = to_wire; wire.clear(); back.clear(); lose = count = 0; }
    void run(int ms) { while (ms--) { u.run(t); l.press(w, t); int k = 12; while (!back.empty() && k--) { uint8_t x = back.front(); back.pop_front(); if (!(lose && ++count % 97 == 0)) l.byte(x, t); } l.tick(pads, t); t++; } } };
static int serial(const char *path) {                               // test 2: in real time
    tty_fd = open(path, O_RDWR | O_NOCTTY | O_NONBLOCK); termios m; tcgetattr(tty_fd, &m); cfmakeraw(&m); tcsetattr(tty_fd, TCSANOW, &m); Link l; l.write = [](const uint8_t *d, int n) { if (::write(tty_fd, d, n) < 0) exit(3); };
    auto ms = [] { timespec s; clock_gettime(CLOCK_MONOTONIC, &s); return (uint32_t)(s.tv_sec * 1000 + s.tv_nsec / 1000000); }; uint32_t t0 = ms(); const struct { uint32_t t; uint16_t w; bool pads; } plan[] = {{0, 0, true}, {2000, 0x4100, true}, {2200, 0xC100, true}, {2400, 0xC110, true}, {2600, 0, true}, {2800, 0, false}};
    while (ms() - t0 < 3500) { uint32_t t = ms(); auto p = plan[0]; for (auto &q : plan) if (t - t0 >= q.t) p = q; l.press(p.w, t); uint8_t x; while (read(tty_fd, &x, 1) == 1) l.byte(x, t); l.tick(p.pads, t); usleep(500); }
    return 0;
}
int main(int n, char **v) {
    if (n > 1) return serial(v[1]);
    ok(pad_byte(0, 0, 0, 1, 0) == A_ && pad_byte(0, 0, 0, 2, 0) == A_, "cross and circle = A"); ok(pad_byte(0, 0, 0, 4, 0) == B_ && pad_byte(0, 0, 0, 8, 0) == B_, "square and triangle = B"); ok(pad_byte(0, 0, 0, 0, 2) == SELECT_ && pad_byte(0, 0, 0, 0, 4) == START_ && !pad_byte(0, 0, 0, 0x3F0, 1), "Create, Options; other buttons do nothing");
    ok(pad_byte(1, 0, 0, 0, 0) == UP_ && pad_byte(2, 0, 0, 0, 0) == DOWN_ && pad_byte(4, 0, 0, 0, 0) == RIGHT_ && pad_byte(8, 0, 0, 0, 0) == LEFT_ && pad_byte(5, 0, 0, 0, 0) == (UP_ | RIGHT_), "cross pad");
    ok(pad_byte(0, -511, 0, 0, 0) == LEFT_ && pad_byte(0, 512, 0, 0, 0) == RIGHT_ && pad_byte(0, 0, -511, 0, 0) == UP_ && pad_byte(0, 0, 512, 0, 0) == DOWN_ && !pad_byte(0, 100, -150, 0, 0) && pad_byte(0, 460, 250, 0, 0) == RIGHT_, "stick"); ok(pad_byte(8, 512, 0, 0, 0) == LEFT_ && !pad_byte(15, 0, 0, 0, 0), "opposite directions never together");
    { Sim s; s.run(3000); ok(s.u.bytes == 0 && s.l.state == Link::READY, "no pad: not one byte to the Uno, READY still shown"); s.w = 0; s.pads = true; s.run(1500); ok(s.u.mode == 2 && s.l.state == Link::READY, "pad connected: mode 2");
      s.w = 0x8000; s.run(10); s.w = 0; s.run(20); ok(s.u.a == 0x8000, "a short press is still down after 0.03 s"); s.run(60); ok(s.u.a == 0 && s.u.b == 0, "and up after 0.09 s"); s.w = 0x4110; s.run(30); ok(s.u.a == 0x4100 && s.u.b == 0x1000, "1P Right + B, 2P Start");
      s.pads = false; s.w = 0; s.run(500); int b = s.u.bytes; ok(s.u.mode == 0 && s.u.a == 0, "pad gone: let go, the Uno only listens"); s.run(3000); ok(s.u.bytes == b, "then silence"); s.pads = true; s.run(1500); ok(s.u.mode == 2, "pad back: mode 2 again"); }
    { Sim s; s.u.console = false; s.pads = true; s.w = 0x8000; s.run(4000); ok(s.u.mode == 0 && s.u.keys.empty() && s.l.state == Link::WAIT, "console off: nothing is sent"); s.w = 0; s.u.console = true; s.run(1500); ok(s.u.mode == 2, "console on: ready"); s.u.console = false; s.run(2000); ok(s.u.mode == 0 && s.l.state == Link::WAIT, "console off again: back to listening"); }
    { Sim s; s.u.clock = false; s.pads = true; s.run(3000); ok(s.u.mode == 0 && s.l.state == Link::WAIT, "no Clock: nothing is sent"); }
    { Sim s; s.pads = true; s.run(1500); s.u.reset(); s.w = 0x0100; s.run(2000); ok(s.u.mode == 2 && s.u.a == 0x0100, "Uno restarted: found again"); s.u.alive = false; s.run(3000); ok(s.l.state == Link::NO_UNO, "Uno gone: READY blinks fast"); s.u.alive = true; s.u.mode = s.u.want = 0; s.u.latches = 0; s.run(2000); ok(s.u.mode == 2 && s.u.a == 0x0100, "Uno back without a greeting"); }
    { Sim s; s.pads = true; lose = 4; s.run(3000); bool good = true; for (int i = 0; i < 60; i++) { s.w = (i * 2654435761u >> 16) & 0xffff; s.run(1200); good &= (s.u.mode == 2) && (uint16_t)(s.u.a | s.u.b >> 8) == s.w; } ok(good, "every 4th packet lost, others broken: 60 of 60 states arrive"); }
    return fails != 0;
}
'''
ARDUINO = "#pragma once\n#include <stdint.h>\n#include <stddef.h>\n#define OUTPUT 1\n#define INPUT_PULLUP 5\n#define SERIAL_8N1 0\nvoid pinMode(uint8_t, uint8_t); void digitalWrite(uint8_t, uint8_t); int digitalRead(uint8_t); void delay(uint32_t); unsigned long millis();\nstruct HardwareSerial { void begin(unsigned long, uint32_t, int8_t, int8_t); size_t write(const uint8_t *, size_t); int available(); int read(); }; extern HardwareSerial Serial2;\n"
BLUE = "#pragma once\n#include <stdint.h>\nstruct Controller { uint8_t dpad() const; int32_t axisX() const, axisY() const; uint16_t buttons() const, miscButtons() const; bool isConnected() const, isGamepad() const; void disconnect(); void setPlayerLEDs(uint8_t) const; void setColorLED(uint8_t, uint8_t, uint8_t) const; };\ntypedef Controller *ControllerPtr; typedef void (*Cb)(ControllerPtr);\nstruct Bluepad32 { void setup(const Cb &, const Cb &); bool update(); void forgetBluetoothKeys(); void enableVirtualDevice(bool); }; extern Bluepad32 BP32;\n"
def main():
    fail = 0
    with tempfile.TemporaryDirectory() as d:
        for n, t in (("t.cpp", CPP), ("Arduino.h", ARDUINO), ("Bluepad32.h", BLUE)): open(f"{d}/{n}", "w").write(t)
        subprocess.run(["c++", "-std=c++17", "-O1", "-Wall", "-Wextra", "-fsanitize=undefined,address", f"-I{HERE}/pad_bt", f"{d}/t.cpp", "-o", f"{d}/t"], check=True)
        r = subprocess.run([f"{d}/t"], capture_output=True, text=True); print(r.stdout + r.stderr, end=""); fail |= r.returncode
        m, s = pty.openpty(); tty.setraw(s); log = []; stop = threading.Event(); threading.Thread(target=fake, args=(m, 60.1, [8], [8], log, stop), daemon=True).start(); subprocess.run([f"{d}/t", os.ttyname(s)], check=True, timeout=20); stop.set()
        modes = [x[0] for ty, x, _ in log if ty == "C"]; keys = [x.hex() for ty, x, _ in log if ty == "M"]; ok = modes == [0, 2, 0] and keys == ["00000000", "41000000", "c1000000", "c1001000", "00000000"]; fail |= not ok; print("ok  " if ok else "FAIL", "real time, with the pretend Uno of test_keys.py", "" if ok else (modes, keys))
        r = subprocess.run(["c++", "-std=c++17", "-fsyntax-only", "-Wall", f"-I{d}", "-x", "c++", f"{HERE}/pad_bt/pad_bt.ino"], capture_output=True, text=True); fail |= r.returncode; print("ok  " if not r.returncode else "FAIL", "pad_bt.ino: grammar", r.stderr[:1500])
    M = json.load(open(f"{HERE}/pins.json")); t = open(f"{HERE}/pad_bt/pad_bt.ino").read(); L = [[int(x) for x in g.split(",")] for g in re.findall(r"\{([\d, ]+)\}", t[t.index("LIGHT[2][8] ="):t.index("READY_LIGHT =")])]
    one = lambda n: int(re.search(rf"\b{n} = (\d+)", t)[1]); K = ["A", "B", "Select", "Start", "Up", "Down", "Left", "Right"]; ok = L == [[M["lights"][p][k] for k in K] for p in ("1P", "2P")] and (one("READY_LIGHT"), one("TO_UNO"), one("FROM_UNO")) == (M["ready"], M["to_uno"], M["from_uno"]); fail |= not ok; print("ok  " if ok else "FAIL", "pad_bt.ino: pins equal pins.json")
    print("FAILED" if fail else "PASS"); return bool(fail)
if __name__ == "__main__": sys.exit(main())
