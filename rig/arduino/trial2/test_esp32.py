#!/usr/bin/env python3
"""Tests the ESP32 program without an ESP32: python3 rig/arduino/trial2/test_esp32.py   (needs a C++ compiler; a few seconds)
1. link.h against a pretend Uno that answers by the rules of ../pad.c, on a simulated clock: lost and broken packets, console off, Uno restarted, pad gone.
2. link.h against the other pretend Uno, the one that tests keys.py (../test_check.py), over a serial line in real time.
3. pad_bt.ino: its pins against pins.json, and its grammar against the function names of Bluepad32. This is no real ESP32 build."""
import json, os, pty, re, subprocess, sys, tempfile, threading, tty
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, f"{HERE}/.."); from test_check import fake
CPP = r'''
#include "link.h"
#include "lcd.h"
#include <string>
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
    uint8_t mode = 0, want = 0, oseq = 0; uint16_t a = 0, b = 0; uint32_t latches = 0; bool console = true, clock = true, alive = true; uint8_t wide = 8, bits = 16; V in; std::vector<uint32_t> keys; int configs = 0, bytes = 0;
    void send(char t, V d) { V p = {(uint8_t)t, oseq++, (uint8_t)d.size()}; p.insert(p.end(), d.begin(), d.end()); uint8_t c = 0; for (uint8_t x : p) c = Link::crc(c, x); back.push_back(0xA5); for (uint8_t x : p) back.push_back(x); back.push_back(c); }
    void reset() { mode = want = oseq = 0; a = b = 0; latches = 0; in.clear(); send('H', {'P', 'A', 'D', '1'}); }
    void run(uint32_t t) {
        while (!wire.empty()) { in.push_back(wire.front()); wire.pop_front(); bytes++; }
        if (!alive) { in.clear(); return; }
        while (in.size() >= 5 && in.size() >= 5u + in[3]) {
            int n = in[3]; V p(in.begin(), in.begin() + 5 + n); in.erase(in.begin(), in.begin() + 5 + n); uint8_t c = 0; for (int i = 1; i < 4 + n; i++) c = Link::crc(c, p[i]);
            if (c != p[4 + n]) { send('N', {want, 255}); continue; }
            uint8_t s = p[2];
            if (p[1] == 'C') { mode = p[4]; bits = p[5]; configs++; if (bits != (mode == 2 ? wide : 16)) ok(false, "number of bits"); latches = 0; a = b = 0; want = s + 1; send('K', {want, 255}); continue; }
            if (s != want) { send((uint8_t)(want - s) == 1 ? 'K' : 'N', {want, 255}); continue; }
            if (p[1] == 'M') { a = p[4] << 8 | p[5]; b = p[6] << 8 | p[7]; if (mode == 2) keys.push_back((uint32_t)a << 16 | b); }
            want++; send('K', {want, 255});
        }
        if (console && t % 17 == 0) latches++;
        if (t % 125 == 0) send('T', {(uint8_t)latches, (uint8_t)(latches >> 8), 0, 0, 0, 0, 0, 0, 0, 0, (uint8_t)(latches && clock ? (wide < bits ? wide : bits) : 0), 8, 255, mode});
    }
};
static void to_wire(const uint8_t *d, int n) { if (lose && ++count % lose == 0) return; for (int i = 0; i < n; i++) wire.push_back(lose && count % 5 == 0 && i == 4 ? d[i] ^ 1 : d[i]); }
struct Sim { Uno u; Link l; uint32_t t = 1; bool pads = false; uint16_t w = 0, w2 = 0;
    Sim() { l.write = to_wire; wire.clear(); back.clear(); lose = count = 0; }
    void run(int ms) { while (ms--) { u.run(t); l.press(w, w2, t); int k = 12; while (!back.empty() && k--) { uint8_t x = back.front(); back.pop_front(); if (!(lose && ++count % 97 == 0)) l.byte(x, t); } l.tick(pads, t); t++; } } };
struct Panel {                                                      // test 4: what stands on the glass, from the two wires alone
    uint8_t address = 0; bool d = true, c = true, mine = false, four = false, high = true; int n = -1; uint8_t x = 0, count = 0, out = 0, first = 0, ram[128], cg[64], ac = 0; bool to_cg = false; uint32_t us = 0; int bad = 0, letters = 0;
    void letter(uint8_t v, bool rs) { if (rs) { if (to_cg) cg[ac++ & 63] = v; else { ram[ac++ & 127] = v; letters++; } return; } if (v == 1) memset(ram, ' ', sizeof ram), ac = 0, to_cg = false; else if (v & 0x80) ac = v & 127, to_cg = false; else if (v & 0x40) ac = v & 63, to_cg = true; }
    void port(uint8_t v) { if (out & 4 && !(v & 4)) { if (!four) { if ((out & 0xF0) == 0x20) four = true, high = true; } else { if (high) first = out & 0xF0; else letter(first | out >> 4, out & 1); high = !high; } } if (v & 2 || !(v & 8)) bad++; out = v; }
    void pins(bool nd, bool nc) {
        if (c && nc && nd != d) { if (!nd) n = 0, count = 0, x = 0; else n = -1; }      // start, stop
        else if (!c && nc && n >= 0) { if (n < 8) x = x << 1 | nd; if (++n == 9) { bad += !nd; if (!count) mine = x == address << 1; else if (mine) port(x); count++; n = 0; x = 0; } }
        d = nd; c = nc;
    }
};
static Panel panel; static bool pd = true, pc = true;
static void screen(uint8_t address) {
    panel = Panel(); panel.address = address; pd = pc = true; memset(panel.ram, '?', sizeof panel.ram); Lcd l; l.sda = [](bool b) { pd = b; panel.pins(pd, pc); }; l.scl = [](bool b) { pc = b; panel.pins(pd, pc); }; l.wait = [](uint32_t u) { panel.us += u; }; l.begin();
    auto glass = [] { return std::string((char *)panel.ram, 16) + "|" + std::string((char *)panel.ram + 64, 16); }; uint32_t worst = 0; auto all = [&] { for (;;) { uint32_t t = panel.us; if (!l.step()) break; if (panel.us - t > worst) worst = panel.us - t; } };
    Link k; char t[99]; auto see = [&](uint16_t a, uint16_t b, bool pa, bool pb, std::string want) { uint16_t w[2] = {a, b}; bool p[2] = {pa, pb}; l.show(w, p, k); all(); if (glass() != want) printf("     [%s]\n", glass().c_str()); return glass() == want; };
    bool g = see(0, 0, false, false, "1P no pad     !!|2P no pad       "); k.state = Link::WAIT; g &= see(0, 0, true, false, "1P            --|2P no pad       "); k.state = Link::READY; g &= see(RIGHT_ | B_, UP_ | START_, true, true, "1P   \x7E    B   OK|2P \x01   +      FC"); k.sfc = true;
    g &= see(0xFFF0, 0xFFF0, true, true, "1P\x7F\x01\x02\x7E-+YXBALROK|2P\x7F\x01\x02\x7E-+YXBALRSF"); int n = panel.letters; g &= see(0xFFF0, 0xFFF0, true, true, glass()) && panel.letters == n; see(0xFFF0 & ~A_, 0xFFF0, true, true, "1P\x7F\x01\x02\x7E-+YXB LROK|2P\x7F\x01\x02\x7E-+YXBALRSF"); g &= panel.letters == n + 1;
    for (int i = 0; i < 2000; i++) { uint16_t a = i * 40503u, b = i * 30011u, w[2] = {a, b}; bool p[2] = {i % 7 != 0, i % 5 != 0}; l.show(w, p, k); for (int j = i % 9; j--;) l.step(); } all(); g &= glass() == std::string(l.want[0]) + "|" + l.want[1];
    g &= panel.cg[8] == 4 && panel.cg[10] == 21 && panel.cg[20] == 21 && !panel.bad; snprintf(t, sizeof t, "screen at address %02X: right letters, only changes are sent, one letter takes %.1f ms", address, worst / 1000.); ok(g && worst < 4000, t);
}
static int serial(const char *path) {                               // test 2: in real time
    tty_fd = open(path, O_RDWR | O_NOCTTY | O_NONBLOCK); termios m; tcgetattr(tty_fd, &m); cfmakeraw(&m); tcsetattr(tty_fd, TCSANOW, &m); Link l; l.write = [](const uint8_t *d, int n) { if (::write(tty_fd, d, n) < 0) exit(3); };
    auto ms = [] { timespec s; clock_gettime(CLOCK_MONOTONIC, &s); return (uint32_t)(s.tv_sec * 1000 + s.tv_nsec / 1000000); }; uint32_t t0 = ms(); const struct { uint32_t t; uint16_t w, w2; bool pads; } plan[] = {{0, 0, 0, true}, {2000, Y_ | RIGHT_, 0, true}, {2200, Y_ | RIGHT_ | B_, 0, true}, {2400, Y_ | RIGHT_ | B_, START_, true}, {2600, 0, 0, true}, {2800, 0, 0, false}};
    while (ms() - t0 < 3500) { uint32_t t = ms(); auto p = plan[0]; for (auto &q : plan) if (t - t0 >= q.t) p = q; l.press(p.w, p.w2, t); uint8_t x; while (read(tty_fd, &x, 1) == 1) l.byte(x, t); l.tick(p.pads, t); usleep(500); }
    return 0;
}
int main(int n, char **v) {
    if (n > 1) return serial(v[1]);
    ok(pad_word(0, 0, 0, 1, 0) == B_ && pad_word(0, 0, 0, 2, 0) == A_ && pad_word(0, 0, 0, 4, 0) == Y_ && pad_word(0, 0, 0, 8, 0) == X_, "cross B, circle A, square Y, triangle X"); ok(pad_word(0, 0, 0, 0x10, 0) == L_ && pad_word(0, 0, 0, 0x40, 0) == L_ && pad_word(0, 0, 0, 0x20, 0) == R_ && pad_word(0, 0, 0, 0x80, 0) == R_, "L1 L2 = L, R1 R2 = R"); ok(pad_word(0, 0, 0, 0, 2) == SELECT_ && pad_word(0, 0, 0, 0, 4) == START_ && !pad_word(0, 0, 0, 0x300, 1), "Create, Options; other buttons do nothing");
    ok(pad_word(1, 0, 0, 0, 0) == UP_ && pad_word(2, 0, 0, 0, 0) == DOWN_ && pad_word(4, 0, 0, 0, 0) == RIGHT_ && pad_word(8, 0, 0, 0, 0) == LEFT_ && pad_word(5, 0, 0, 0, 0) == (UP_ | RIGHT_), "cross pad");
    ok(pad_word(0, -511, 0, 0, 0) == LEFT_ && pad_word(0, 512, 0, 0, 0) == RIGHT_ && pad_word(0, 0, -511, 0, 0) == UP_ && pad_word(0, 0, 512, 0, 0) == DOWN_ && !pad_word(0, 100, -150, 0, 0) && pad_word(0, 460, 250, 0, 0) == RIGHT_ && pad_word(8, 512, 0, 0, 0) == LEFT_ && !pad_word(15, 0, 0, 0, 0), "stick; opposite directions never together");
    // pad.c: SFC = B Y Select Start Up Down Left Right A X L R 0 0 0 0 ; FC = A B Select Start Up Down Left Right
    { const uint16_t W[12] = {B_, Y_, SELECT_, START_, UP_, DOWN_, LEFT_, RIGHT_, A_, X_, L_, R_}, F[12] = {0x8000, 0x4000, 0x2000, 0x1000, 0x800, 0x400, 0x200, 0x100, 0x8000, 0x4000, 0, 0}; bool good = true; for (int i = 0; i < 12; i++) good &= on_wire(W[i], true) == 0x8000 >> i && on_wire(W[i], false) == F[i]; ok(good, "order of the buttons on both consoles"); }
    screen(0x27); screen(0x3F);
    for (int wide = 8; wide <= 16; wide += 8) {
        bool S = wide == 16; printf("-- %s\n", S ? "Super Famicom" : "Famicom"); auto W = [S](uint16_t w) { return on_wire(w, S); }; struct Sim2 : Sim { Sim2(int k) { u.wide = k; } };
        { Sim2 s(wide); s.run(3000); ok(s.u.bytes == 0 && s.l.state == Link::READY, "no pad: not one byte to the Uno, READY still shown"); s.pads = true; s.run(1500); ok(s.u.mode == 2 && s.l.state == Link::READY && s.l.sfc == S, "pad connected: mode 2, right console");
          s.w = A_; s.run(10); s.w = 0; s.run(20); ok(s.u.a == W(A_), "a short press is still down after 0.03 s"); s.run(60); ok(s.u.a == 0 && s.u.b == 0, "and up after 0.09 s"); s.w = Y_ | RIGHT_ | (S ? R_ : 0); s.w2 = START_ | X_; s.run(60); ok(s.u.a == W(Y_ | RIGHT_ | (S ? R_ : 0)) && s.u.b == W(START_ | X_), "1P and 2P at the same time");
          s.pads = false; s.w = s.w2 = 0; s.run(500); int b = s.u.bytes; ok(s.u.mode == 0 && s.u.a == 0, "pad gone: let go, the Uno only listens"); s.run(3000); ok(s.u.bytes == b, "then silence"); s.pads = true; s.run(1500); ok(s.u.mode == 2, "pad back: mode 2 again"); }
        { Sim2 s(wide); s.u.console = false; s.pads = true; s.w = A_; s.run(4000); ok(s.u.mode == 0 && s.u.keys.empty() && s.l.state == Link::WAIT, "console off: nothing is sent"); s.w = 0; s.u.console = true; s.run(1500); ok(s.u.mode == 2, "console on: ready"); s.u.console = false; s.run(2000); ok(s.u.mode == 0 && s.l.state == Link::WAIT, "console off again: back to listening");
          s.u.wide = 24 - wide; s.u.console = true; s.run(1500); s.w = A_ | X_; s.run(60); ok(s.u.mode == 2 && s.l.sfc == !S && s.u.a == on_wire(A_ | X_, !S), "other console plugged in: found by itself"); }
        for (int p = 0; p < 2; p++) for (uint16_t k : {L_, R_}) {
            Sim2 s(wide); s.pads = true; s.run(1500); (p ? s.w2 : s.w) = k | RIGHT_; s.run(40); int downs = 0, frames = 0, same = 0, worst = 0; uint16_t bit = k == L_ ? 0x4000 : 0x8000, last = 0; bool rest = true;
            for (int i = 0; i < 60; i++) { s.run(17); uint16_t x = p ? s.u.b : s.u.a; rest &= (x & ~bit) == 0x100 && !(p ? s.u.a : s.u.b); frames += !!(x & bit); downs += x & bit && !(last & bit); same = (x & bit) == (last & bit) ? same + 1 : 1; if (i && same > worst) worst = same; last = x; }
            char t[99]; snprintf(t, sizeof t, "%dP %s held: %s", p + 1, k == L_ ? "L" : "R", S ? "stays down" : "turbo, other buttons stay"); if (S) ok((p ? s.u.b : s.u.a) == (k | RIGHT_), t); else { ok(rest && downs >= 13 && downs <= 17 && frames >= 24 && frames <= 36 && worst <= 3, t); (p ? s.w2 : s.w) = 0; s.run(120); ok(!s.u.a && !s.u.b, "and up when let go"); }
        }
        { Sim2 s(wide); s.u.clock = false; s.pads = true; s.run(3000); ok(s.u.mode == 0 && s.l.state == Link::WAIT, "no Clock: nothing is sent"); }
        { Sim2 s(wide); s.pads = true; s.run(1500); s.u.reset(); s.w = RIGHT_; s.run(2000); ok(s.u.mode == 2 && s.u.a == W(RIGHT_), "Uno restarted: found again"); s.u.alive = false; s.run(3000); ok(s.l.state == Link::NO_UNO, "Uno gone: READY blinks fast"); s.u.alive = true; s.u.mode = s.u.want = 0; s.u.bits = 16; s.u.latches = 0; s.run(2000); ok(s.u.mode == 2 && s.u.a == W(RIGHT_), "Uno back without a greeting"); }
        { Sim2 s(wide); s.pads = true; lose = 4; s.run(3000); int good = 0; for (int i = 0; i < 60; i++) { s.w = (i * 2654435761u >> 16) & (S ? 0xfff0 : 0xffc0); s.w2 = (i * 3266489917u >> 16) & (S ? 0xfff0 : 0xffc0); s.run(1200); good += s.u.mode == 2 && s.u.a == W(s.w) && s.u.b == W(s.w2); } ok(good == 60, "every 4th packet lost, others broken: 60 of 60 states arrive"); }
    }
    return fails != 0;
}
'''
ARDUINO = "#pragma once\n#include <stdint.h>\n#include <stddef.h>\n#define OUTPUT 1\n#include <string.h>\n#define INPUT_PULLUP 5\n#define SERIAL_8N1 0\nvoid pinMode(uint8_t, uint8_t); void digitalWrite(uint8_t, uint8_t); int digitalRead(uint8_t); void delay(uint32_t); void delayMicroseconds(uint32_t); unsigned long millis();\nstruct HardwareSerial { void begin(unsigned long, uint32_t, int8_t, int8_t); size_t write(const uint8_t *, size_t); int available(); int read(); }; extern HardwareSerial Serial1, Serial2;\n"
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
    M = json.load(open(f"{HERE}/pins.json"))["esp32"]; t = open(f"{HERE}/pad_bt/pad_bt.ino").read(); one = lambda n: int(re.search(rf"\b{n} = (\d+)", t)[1])
    ok = [one(k) for k in ("TO_UNO", "FROM_UNO", "SCREEN_SDA", "SCREEN_SCL", "FROM_PICO", "TO_PC")] == [M[k] for k in ("to_uno", "from_uno", "sda", "scl", "from_pico", "to_pc")]; fail |= not ok; print("ok  " if ok else "FAIL", "pad_bt.ino: pins equal pins.json")
    print("FAILED" if fail else "PASS"); return bool(fail)
if __name__ == "__main__": sys.exit(main())
