/* The part of pad_usb.ino that needs no Pico, so that ../test_esp32.py can run it on a computer: the report of a PS5 pad on a cable -> 6 bytes for the ESP32, and passing on the computer's packets.
   Bytes of the report: struct dualsense_input_report in the Linux driver hid-playstation.c. What the ESP32 does with it: ../pad_bt/pc.h */
#pragma once
#include <stdint.h>
#include <string.h>
struct Wired {
    void (*write)(const uint8_t *, int) = nullptr; uint8_t pad[12] = {}, told[12] = {}, seq = 0, in[41], n = 0; uint32_t last = 0;
    static uint8_t crc(uint8_t c, uint8_t x) { c ^= x; for (int i = 0; i < 8; i++) c = c & 0x80 ? c << 1 ^ 7 : c << 1; return c; }
    /* One report. Number 1: x, y, right x, right y, L2, R2, counter, then the buttons. */
    void report(int p, const uint8_t *r, int k) {
        static const uint8_t HAT[8] = {1, 1 | 4, 4, 4 | 2, 2, 2 | 8, 8, 8 | 1};      // clockwise from up -> Bluepad32: 1 up, 2 down, 4 right, 8 left
        if (k < 11 || r[0] != 1) return;
        uint8_t a = r[8], b = r[9], *o = pad + 6 * p; o[0] = 1; o[1] = (a & 15) < 8 ? HAT[a & 15] : 0; o[2] = r[1] - 128; o[3] = r[2] - 128;
        o[4] = (a & 0x20 ? 1 : 0) | (a & 0x40 ? 2 : 0) | (a & 0x10 ? 4 : 0) | (a & 0x80 ? 8 : 0) | (b & 15) << 4;      // cross, circle, square, triangle, L1 R1 L2 R2
        o[5] = (b & 0x10 ? 2 : 0) | (b & 0x20 ? 4 : 0);             // Create, Options
    }
    void gone(int p) { memset(pad + 6 * p, 0, 6); }
    /* From the computer: a packet is passed on when all of it is here, so that none of ours gets into the middle. */
    void byte(uint8_t x) {
        if (!n && x != 0xA5) return;
        in[n++] = x; if (n == 4 && x > 36) { n = 0; return; }
        if (n >= 5 && n == 5 + in[3]) { write(in, n); n = 0; }
    }
    /* At every change of a button, and 50 times a second. A stick that only trembles does not count as a change. */
    void tick(uint32_t now) {
        bool change = false; for (int i = 0; i < 12; i++) if (i % 6 != 2 && i % 6 != 3) change |= pad[i] != told[i];
        if (!change && now - last < 20) return;
        uint8_t p[17] = {0xA5, 'U', seq++, 12}; memcpy(p + 4, pad, 12); uint8_t c = 0; for (int i = 1; i < 16; i++) c = crc(c, p[i]); p[16] = c; write(p, 17); memcpy(told, pad, 12); last = now;
    }
};
