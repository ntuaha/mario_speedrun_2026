/* The second serial line of the ESP32: what comes in from the computer (../../rig.py, keys.py, run.py) and from the Pico with the two pads on cables (../pad_usb). Needs no ESP32, so that test_esp32.py can run it.
   Towards the computer the ESP32 behaves like the Uno of ../../pad.c, so the programs on the Mac stay as they are:
   - keys by hand (mode 2): they join the buttons of the pads, see both() in link.h
   - a recorded run (mode 1): every packet goes straight through to the Uno and back, and the pads do nothing until the run is over. A run must hit every single frame, so nothing may be mixed in
   The Pico passes the computer's packets on and puts its own in between: type U, for each pad 6 bytes: there, dpad, x, y, buttons, misc (the numbers of Bluepad32; x and y -128 to 127). */
#pragma once
#include "link.h"
struct Pc {
    Link &l; void (*write)(const uint8_t *, int) = nullptr;         // to the computer
    bool drive = false, through = false; uint8_t want = 0, oseq = 0, st = 0, ty = 0, seq = 0, len = 0, n = 0, c = 0, buf[36];
    bool there[2] = {false, false}; uint16_t wired[2] = {0, 0}; uint32_t cable = 0, heard = 0;
    Pc(Link &link) : l(link) {}
    static int frame(uint8_t *p, char t, uint8_t s, const uint8_t *d, uint8_t k) { p[0] = 0xA5; p[1] = t; p[2] = s; p[3] = k; memcpy(p + 4, d, k); uint8_t x = 0; for (int i = 1; i < 4 + k; i++) x = Link::crc(x, p[i]); p[4 + k] = x; return 5 + k; }
    void say(char t, const uint8_t *d, uint8_t k) { uint8_t p[41]; write(p, frame(p, t, oseq++, d, k)); }
    void answer(char t) { uint8_t d[2] = {want, 255}; say(t, d, 2); }
    void leave() { through = l.passive = false; l.busy = false; l.again = true; l.wait_again(); }
    void status(const uint8_t *d, uint32_t now) {                   // from Link::told
        if (!through) { say('T', d, 14); return; }
        bool used = d[4] | d[5] | d[6] | d[7]; if (used && d[12] == 255 && now - heard > 5000) leave();      // the run is over and the computer has gone without a word
    }
    void from_uno(uint8_t x, uint32_t now) { if (through) write(&x, 1); l.byte(x, now); }
    void pass(bool good) { uint8_t p[41]; int k = frame(p, ty, seq, buf, len); if (!good) p[k - 1] ^= 0xFF; l.write(p, k); }      // broken stays broken: the Uno asks again
    void got(bool good, uint32_t now) {
        if (good && ty == 'U') { if (len == 12) { cable = now; for (int i = 0; i < 2; i++) { const uint8_t *b = buf + 6 * i; there[i] = b[0]; wired[i] = b[0] ? pad_word(b[1], (int8_t)b[2] * 4, (int8_t)b[3] * 4, b[4], b[5]) : 0; } } return; }
        heard = now;
        if (good && ty == 'C' && len == 6) {
            if (buf[0] == 1) { through = l.passive = true; drive = false; l.far[0] = l.far[1] = 0; l.busy = false; pass(true); return; }
            if (through) leave();
            drive = buf[0] == 2; l.far[0] = l.far[1] = 0; want = seq + 1; answer('K'); return;
        }
        if (through) { pass(good); return; }
        if (!good) { answer('N'); return; }
        if (ty == 'Q') return;                                      // the next status comes within 1/8 second anyway
        if (seq != want) { answer((uint8_t)(want - seq) == 1 ? 'K' : 'N'); return; }
        if (ty == 'M' && len == 4) { if (drive) { l.far[0] = buf[0] << 8 | buf[1]; l.far[1] = buf[2] << 8 | buf[3]; } }
        else if (ty != 'E') { answer('N'); return; }
        want++; answer('K');
    }
    void byte(uint8_t x, uint32_t now) {
        switch (st) {
        case 0: if (x == 0xA5) st = 1; return;
        case 1: ty = x; c = Link::crc(0, x); st = 2; return;
        case 2: seq = x; c = Link::crc(c, x); st = 3; return;
        case 3: len = x; c = Link::crc(c, x); n = 0; st = x > sizeof buf ? 0 : x ? 4 : 5; return;
        case 4: buf[n++] = x; c = Link::crc(c, x); if (n == len) st = 5; return;
        default: st = 0; got(x == c, now);
        }
    }
    /* Call it all the time, with the pads that are there by Bluetooth. w and on come back with the pads on cables added. */
    void tick(uint16_t w[2], bool on[2], uint32_t now) {
        if (now - cable > 200) for (int i = 0; i < 2; i++) { there[i] = false; wired[i] = 0; }      // the Pico speaks 50 times a second
        for (int i = 0; i < 2; i++) { on[i] |= there[i]; w[i] = both(w[i], wired[i]); }
        l.press(w[0], w[1], now); if (!through) l.tick(on[0] || on[1] || drive, now);
    }
    /* For the screen: the computer's keys as buttons of the pad. */
    uint16_t seen(int i) const { uint16_t f = l.far[i]; return l.sfc ? f : (f & 0x8000 ? A_ : 0) | (f & 0x4000 ? B_ : 0) | (f & 0x3F00); }
};
