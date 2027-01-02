/* The part of pad_bt.ino that needs no ESP32, so that test_esp32.py can run it on a computer: pad buttons -> one word per player, and the talk with the Uno (packets of ../../pad.c).
   Like ../../shield2/pad_bt/link.h, plus the Super Famicom: the Uno counts the Clock pulses after each Latch, 8 on a Famicom and 16 on a Super Famicom. So the program knows by itself which console it is.
   It says nothing at all until a pad is connected: then the Mac can use the Uno. */
#pragma once
#include <stdint.h>
#include <string.h>
// One word per player, in the order of the Super Famicom pad, first button sent = highest bit
enum { B_ = 0x8000, Y_ = 0x4000, SELECT_ = 0x2000, START_ = 0x1000, UP_ = 0x800, DOWN_ = 0x400, LEFT_ = 0x200, RIGHT_ = 0x100, A_ = 0x80, X_ = 0x40, L_ = 0x20, R_ = 0x10 };
/* Bluepad32: dpad 1 up, 2 down, 4 right, 8 left; buttons 1 cross, 2 circle, 4 square, 8 triangle, 0x10 L1, 0x20 R1, 0x40 L2, 0x80 R2; misc 2 Create, 4 Options; stick -511 (left, up) to 512.
   Same places as on the Super Famicom pad: cross = B, circle = A, square = Y, triangle = X. The cross pad wins over the stick, opposite directions never go out together. */
static inline uint16_t pad_word(uint8_t dpad, int x, int y, uint16_t buttons, uint16_t misc) {
    bool u = dpad & 1, d = dpad & 2, r = dpad & 4, l = dpad & 8;
    if (!l && !r) { l = x < -205; r = x > 205; }
    if (!u && !d) { u = y < -307; d = y > 307; }                    // further for up and down, so that running does not turn into crouching
    if (l && r) l = r = false;
    if (u && d) u = d = false;
    return (buttons & 1 ? B_ : 0) | (buttons & 2 ? A_ : 0) | (buttons & 4 ? Y_ : 0) | (buttons & 8 ? X_ : 0) | (buttons & 0x50 ? L_ : 0) | (buttons & 0xA0 ? R_ : 0) | (misc & 2 ? SELECT_ : 0) | (misc & 4 ? START_ : 0) | (u ? UP_ : 0) | (d ? DOWN_ : 0) | (l ? LEFT_ : 0) | (r ? RIGHT_ : 0);
}
/* What the Uno must send. Famicom: A B Select Start Up Down Left Right, then nothing; cross or circle = A, square or triangle = B. */
static inline uint16_t on_wire(uint16_t w, bool sfc) { return sfc ? w : (w & (A_ | B_) ? 0x8000 : 0) | (w & (X_ | Y_) ? 0x4000 : 0) | (w & 0x3F00); }
/* Turbo, like on the Famicom pads that have it: there L = B again and again, R = A, 15 times a second (two readings down, two up). The Super Famicom needs L and R themselves. held = how long L and R have been down. */
static inline uint16_t turbo(uint16_t w, uint32_t held_l, uint32_t held_r) { return w | (w & L_ && held_l / 33 % 2 == 0 ? Y_ : 0) | (w & R_ && held_r / 33 % 2 == 0 ? A_ : 0); }

/* Two hands on the same player (pad by Bluetooth, pad by cable, computer): every button counts. If one says left and the other right, neither goes out. */
static inline uint16_t both(uint16_t a, uint16_t b) { uint16_t w = a | b; for (uint16_t m = UP_ | DOWN_; m >= (LEFT_ | RIGHT_); m >>= 2) if ((w & m) == m && (a & m) != m && (b & m) != m) w &= ~m; return w; }

struct Link {
    enum State { NO_UNO, WAIT, READY };                             // WAIT: the Uno answers, but the console is off or its Clock is missing
    void (*write)(const uint8_t *, int); State state = NO_UNO; bool sfc = false;
    uint32_t down = 0, out = 0, sent = 0, since[32] = {};           // 1P in the high half, 2P in the low half
    bool talking = false, busy = false; uint8_t seq = 0, tries = 0, pk[16], pn = 0; uint32_t at = 0, heard = 0; bool any = false, again = false;
    uint16_t far[2] = {0, 0};                                       // from the computer, already in the order of the console
    void (*told)(const uint8_t *) = nullptr; bool passive = false;  // every status of the Uno; passive: only look at it, the computer talks with the Uno (pc.h)
    int16_t config = -1; bool fresh = false; uint32_t latches = 0; uint8_t good = 0, quiet = 0;
    uint8_t st = 0, ty = 0, len = 0, n = 0, c = 0, buf[36];
    static uint8_t crc(uint8_t c, uint8_t x) { c ^= x; for (int i = 0; i < 8; i++) c = c & 0x80 ? c << 1 ^ 7 : c << 1; return c; }
    void packet(char t, const uint8_t *d, uint8_t k, uint32_t now) {
        pk[0] = 0xA5; pk[1] = t; pk[2] = seq; pk[3] = k; memcpy(pk + 4, d, k); uint8_t x = 0; for (int i = 1; i < 4 + k; i++) x = crc(x, pk[i]); pk[4 + k] = x; pn = 5 + k; busy = true; tries = 0; at = now; write(pk, pn);
    }
    void press(uint16_t p1, uint16_t p2, uint32_t now) { uint32_t w = (uint32_t)p1 << 16 | p2; for (int i = 0; i < 32; i++) if (w & ~down & 1u << i) since[i] = now; out |= w; down = w; }
    void wait_again() { state = WAIT; good = quiet = 0; config = 0; }
    void got(uint32_t now) {
        heard = now; any = true; if (ty == 'T' && len == 14 && told) told(buf);
        if (passive) return;
        if (ty == 'H') { state = WAIT; good = quiet = 0; fresh = true; busy = false; config = talking ? 0 : -1; }      // the Uno has just started
        else if (ty == 'K' && busy && buf[0] == (uint8_t)(seq + 1)) { busy = false; seq = buf[0]; if (pk[1] == 'C') { fresh = true; good = quiet = 0; } }
        else if (ty == 'N' && busy && now - at > 20) { at = now; if (++tries > 40) { busy = false; wait_again(); } else write(pk, pn); }
        else if (ty == 'T' && len == 14) {
            uint32_t l = buf[0] | buf[1] << 8 | buf[2] << 16 | (uint32_t)buf[3] << 24; bool more = !fresh && l != latches; fresh = false; latches = l; if (state == NO_UNO) { state = WAIT; good = quiet = 0; }
            if (more) {
                quiet = 0; bool wide = buf[10] >= 12;               // while it only listens, the Uno counts up to 16
                if (state != READY && wide != sfc) { sfc = wide; good = 0; }       // the same kind four times in a row
                good = buf[10] >= 8 ? good + (good < 9) : 0;
            } else { good = 0; if (quiet < 99) quiet++; }
            if (!talking) { state = good >= 4 || (state == READY && quiet < 8) ? READY : WAIT; return; }
            if (state != READY && good >= 4 && config < 0) { state = READY; config = 2; again = true; }
            else if (state == READY && quiet >= 8) wait_again();
        }
    }
    void byte(uint8_t x, uint32_t now) {
        switch (st) {
        case 0: if (x == 0xA5) st = 1; return;
        case 1: ty = x; c = crc(0, x); st = 2; return;
        case 2: c = crc(c, x); st = 3; return;
        case 3: len = x; c = crc(c, x); n = 0; st = x > sizeof buf ? 0 : x ? 4 : 5; return;
        case 4: buf[n++] = x; c = crc(c, x); if (n == len) st = 5; return;
        default: st = 0; if (x == c) got(now);
        }
    }
    /* Call it all the time. pads: is any pad connected, or does the computer want to press? */
    void tick(bool pads, uint32_t now) {
        if (pads && !talking) { talking = true; busy = false; if (state == READY) { config = 2; again = true; } else { wait_again(); if (!any) state = NO_UNO; } }
        if (!pads && talking && config < 0 && !busy) {              // the last pad is gone: back to listening, then silence
            if (state == READY) wait_again(); else talking = false;
        }
        for (int i = 0; i < 32; i++) if (!(down >> i & 1) && now - since[i] >= 50) out &= ~(1u << i);      // a press lasts at least 0.05 s: three readings of the pads
        if (any && now - heard > 2000) { any = false; state = NO_UNO; busy = false; good = quiet = 0; config = talking ? 0 : -1; }
        if (!talking || !any) return;
        if (busy) { if (now - at > 150) { at = now; if (++tries > 40) { busy = false; wait_again(); } else write(pk, pn); } return; }
        if (config >= 0) { uint8_t d[6] = {(uint8_t)config, (uint8_t)(config && !sfc ? 8 : 16), 0, 0, 0, 0}; config = -1; packet('C', d, 6, now); }
        else if (state == READY) {
            uint16_t a = out >> 16, b = out; if (!sfc) { a = turbo(a, now - since[21], now - since[20]); b = turbo(b, now - since[5], now - since[4]); }      // bits of L and R
            a = both(on_wire(a, sfc), far[0]); b = both(on_wire(b, sfc), far[1]); uint32_t w = (uint32_t)a << 16 | b; if (!again && w == sent) return;
            uint8_t d[4] = {(uint8_t)(a >> 8), (uint8_t)a, (uint8_t)(b >> 8), (uint8_t)b}; sent = w; again = false; packet('M', d, 4, now);
        }
    }
};
