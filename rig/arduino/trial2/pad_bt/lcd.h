/* The small screen: 2 rows of 16 letters (1602) with an I2C board on its back (PCF8574). Needs no ESP32, so that test_esp32.py can run it on a computer.
   It only ever writes. The screen works with 5 V and the ESP32 stands 3.3 V only, so a diode sits in each of the two wires (see ../README.md): the ESP32 can pull a wire low but cannot hear the answer.
   So it never knows if the screen is there, and it talks to both usual addresses. One letter at a time, so that the game never waits for the screen. */
#pragma once
#include <stdint.h>
#include <string.h>
#include "link.h"
static const uint8_t ADDRESSES[] = {0x27, 0x3F};
struct Lcd {
    void (*sda)(bool), (*scl)(bool), (*wait)(uint32_t us); char want[2][17] = {"                ", "                "}, have[2][16] = {}; int at = -1;
    void bit(bool b) { sda(b); wait(2); scl(1); wait(5); scl(0); wait(3); }
    void byte(uint8_t x) { for (int i = 7; i >= 0; i--) bit(x >> i & 1); bit(1); }      // the ninth bit is for the answer
    void port(const uint8_t *d, int n) { for (uint8_t a : ADDRESSES) { sda(1); scl(1); wait(5); sda(0); wait(5); scl(0); byte(a << 1); for (int i = 0; i < n; i++) byte(d[i]); sda(0); wait(2); scl(1); wait(5); sda(1); wait(5); } }
    void half(uint8_t x, bool rs) { uint8_t b = (x & 0xF0) | 8 | rs, d[3] = {b, (uint8_t)(b | 4), b}; port(d, 3); }      // P0 RS, P1 RW, P2 E, P3 back light, P4-P7 data
    void send(uint8_t x, bool rs) { uint8_t h = (x & 0xF0) | 8 | rs, l = (uint8_t)(x << 4) | 8 | rs, d[6] = {h, (uint8_t)(h | 4), h, l, (uint8_t)(l | 4), l}; port(d, 6); }
    void begin() {
        static const uint8_t START[4] = {0x28, 0x0C, 0x06, 0x01};      // 4 wires, 2 rows; on; write to the right; clear
        static const uint8_t ARROWS[2][8] = {{4, 14, 21, 4, 4, 4, 4, 0}, {4, 4, 4, 4, 21, 14, 4, 0}};      // letters 1 and 2: up, down
        sda(1); scl(1); wait(60000); for (int i = 0; i < 3; i++) { half(0x30, 0); wait(5000); } half(0x20, 0); wait(200);
        for (uint8_t c : START) { send(c, 0); wait(2500); }
        send(0x48, 0); for (auto &g : ARROWS) for (uint8_t r : g) send(r, 1);
        memset(have, ' ', sizeof have); at = -1;
    }
    bool step() {                                                   // writes the next letter that is wrong; false = all done
        for (int i = 0; i < 32; i++) {
            int k = (at < 0 ? i : at + i) % 32, r = k / 16, c = k % 16; if (want[r][c] == have[r][c]) continue;
            if (k != at || c == 0) send(0x80 | (r ? 0x40 : 0) | c, 0);
            send(want[r][c], 1); have[r][c] = want[r][c]; at = (k + 1) % 32; return true;
        }
        return false;
    }
    void run() { memcpy(want[0], "COMPUTER PLAYS  ", 16); memcpy(want[1], "pads are off    ", 16); }      // a recorded run: pc.h
    /* Row 1 = 1P, row 2 = 2P: "1P", then a letter for every button that is down, each in its own place, then two letters of news:
       row 1: OK = play, -- = the console is off, !! = the Uno does not answer. row 2: FC or SF = which console. */
    void show(const uint16_t w[2], const bool pad[2], const Link &l) {
        static const struct { uint16_t b; char c; } KEY[12] = {{LEFT_, 0x7F}, {UP_, 1}, {DOWN_, 2}, {RIGHT_, 0x7E}, {SELECT_, '-'}, {START_, '+'}, {Y_, 'Y'}, {X_, 'X'}, {B_, 'B'}, {A_, 'A'}, {L_, 'L'}, {R_, 'R'}};
        for (int p = 0; p < 2; p++) {
            char *t = want[p]; memcpy(t, p ? "2P no pad       " : "1P no pad       ", 16); if (pad[p]) for (int i = 0; i < 12; i++) t[2 + i] = w[p] & KEY[i].b ? KEY[i].c : ' ';
            memcpy(t + 14, p ? (l.state == Link::READY ? (l.sfc ? "SF" : "FC") : "  ") : l.state == Link::READY ? "OK" : l.state == Link::WAIT ? "--" : "!!", 2);
        }
    }
};
