/* The part of pad_bt.ino that needs no ESP32, so that test_esp32.py can run it on a computer: pad buttons -> one byte per player, and the talk with the Uno (packets of ../../pad.c, same behaviour as ../../keys.py).
   It says nothing at all until a pad is connected: then the Mac can use the Uno. */
#pragma once
#include <stdint.h>
#include <string.h>
enum { A_ = 128, B_ = 64, SELECT_ = 32, START_ = 16, UP_ = 8, DOWN_ = 4, LEFT_ = 2, RIGHT_ = 1 };
/* Bluepad32: dpad 1 up, 2 down, 4 right, 8 left; buttons 1 cross, 2 circle, 4 square, 8 triangle; misc 2 Create, 4 Options; stick -511 (left, up) to 512.
   The same rules as rig/native/src/gamepad.rs: the cross pad wins over the stick, opposite directions never go out together. */
static inline uint8_t pad_byte(uint8_t dpad, int x, int y, uint16_t buttons, uint16_t misc) {
    bool u = dpad & 1, d = dpad & 2, r = dpad & 4, l = dpad & 8;
    if (!l && !r) { l = x < -205; r = x > 205; }
    if (!u && !d) { u = y < -307; d = y > 307; }                    // further for up and down, so that running does not turn into crouching
    if (l && r) l = r = false;
    if (u && d) u = d = false;
    return (buttons & 3 ? A_ : 0) | (buttons & 12 ? B_ : 0) | (misc & 2 ? SELECT_ : 0) | (misc & 4 ? START_ : 0) | (u ? UP_ : 0) | (d ? DOWN_ : 0) | (l ? LEFT_ : 0) | (r ? RIGHT_ : 0);
}
struct Link {
    enum State { NO_UNO, WAIT, READY };                             // WAIT: the Uno answers, but the console is off or its Clock is missing
    void (*write)(const uint8_t *, int); State state = NO_UNO;
    uint16_t down = 0, out = 0, sent = 0; uint32_t since[16] = {};
    bool talking = false, busy = false; uint8_t seq = 0, tries = 0, pk[16], pn = 0; uint32_t at = 0, heard = 0; bool any = false;
    int16_t config = -1; bool fresh = false; uint32_t latches = 0; uint8_t good = 0, quiet = 0;
    uint8_t st = 0, ty = 0, len = 0, n = 0, c = 0, buf[36];
    static uint8_t crc(uint8_t c, uint8_t x) { c ^= x; for (int i = 0; i < 8; i++) c = c & 0x80 ? c << 1 ^ 7 : c << 1; return c; }
    void packet(char t, const uint8_t *d, uint8_t k, uint32_t now) {
        pk[0] = 0xA5; pk[1] = t; pk[2] = seq; pk[3] = k; memcpy(pk + 4, d, k); uint8_t x = 0; for (int i = 1; i < 4 + k; i++) x = crc(x, pk[i]); pk[4 + k] = x; pn = 5 + k; busy = true; tries = 0; at = now; write(pk, pn);
    }
    void press(uint16_t w, uint32_t now) { for (int i = 0; i < 16; i++) if (w & ~down & 1 << i) since[i] = now; out |= w; down = w; }      // 1P in the high byte, 2P in the low byte
    void wait_again() { state = WAIT; good = quiet = 0; config = 0; }
    void got(uint32_t now) {
        heard = now; any = true;
        if (ty == 'H') { state = WAIT; good = quiet = 0; fresh = true; busy = false; config = talking ? 0 : -1; }      // the Uno has just started
        else if (ty == 'K' && busy && buf[0] == (uint8_t)(seq + 1)) { busy = false; seq = buf[0]; if (pk[1] == 'C') { fresh = true; good = quiet = 0; } }
        else if (ty == 'N' && busy && now - at > 20) { at = now; if (++tries > 40) { busy = false; wait_again(); } else write(pk, pn); }
        else if (ty == 'T' && len == 14) {
            uint32_t l = buf[0] | buf[1] << 8 | buf[2] << 16 | (uint32_t)buf[3] << 24; bool more = !fresh && l != latches; fresh = false; latches = l; if (state == NO_UNO) { state = WAIT; good = quiet = 0; }
            if (more) { quiet = 0; good = buf[10] >= 8 ? good + (good < 9) : 0; } else { good = 0; if (quiet < 99) quiet++; }
            if (!talking) { state = good >= 4 || (state == READY && quiet < 8) ? READY : WAIT; return; }
            if (state != READY && good >= 4 && config < 0) { state = READY; config = 2; sent = 0xffff; }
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
    /* Call it all the time. pads: is any pad connected? */
    void tick(bool pads, uint32_t now) {
        if (pads && !talking) { talking = true; busy = false; wait_again(); if (!any) state = NO_UNO; }
        if (!pads && talking && config < 0 && !busy) {              // the last pad is gone: back to listening, then silence
            if (state == READY) wait_again(); else talking = false;
        }
        for (int i = 0; i < 16; i++) if (!(down >> i & 1) && now - since[i] >= 50) out &= ~(1 << i);      // a press lasts at least 0.05 s: three readings of the pads
        if (any && now - heard > 2000) { any = false; state = NO_UNO; busy = false; good = quiet = 0; config = talking ? 0 : -1; }
        if (!talking || !any) return;
        if (busy) { if (now - at > 150) { at = now; if (++tries > 40) { busy = false; wait_again(); } else write(pk, pn); } return; }
        if (config >= 0) { uint8_t d[6] = {(uint8_t)config, (uint8_t)(config ? 8 : 16), 0, 0, 0, 0}; config = -1; packet('C', d, 6, now); }
        else if (state == READY && out != sent) { uint8_t d[4] = {(uint8_t)(out >> 8), 0, (uint8_t)out, 0}; sent = out; packet('M', d, 4, now); }
    }
};
