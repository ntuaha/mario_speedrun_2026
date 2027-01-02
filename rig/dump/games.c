// The menu of the 110-in-1, run in the emulator: which program and picture banks does every entry use?  cc -O2 -w -dynamiclib -o out/multi/games.dylib rig/dump/games.c
// Buttons come from a queue, one entry for every reading of the pad, as the Uno does it; an empty queue gives no button.
#define MULTI
#include "../../emu/nes.h"
static NES n; static int q[4096], head, tail, launched, first = -1;
static void look(NES *x, u16 pc, u8 op) { if (pc == 0x0400) launched = 1; if (launched && first < 0 && pc >= 0x8000) first = pc; }   // the menu copies 16 bytes to $0400 and jumps there to start a game
static void lat(NES *x) { x->pad[0] = head != tail ? q[tail++ & 4095] : 0; }
int sim_load(char *p) { h_exec = look; h_latch = lat; return nes_load(p); }
void sim_power(int s) { memset(&n, 0, sizeof n); n.p = 0x24; n.flen = 262 * LINE; n.ev = 1; n.hit = -1; srand(s); n.dot = D_VIS + (s * 7919) % 60000; for (int i = 0; i < 2048; i++) n.ram[i] = rand(); multi(&n, 0x8000); n.p1 = 1; nes_reset(&n); run_to_vbl(&n); head = tail = launched = 0; first = -1; }
void sim_frame(void) { begin_frame(&n); n.pad[0] = n.pad[1] = 0; run_to_vbl(&n); lines(&n, 240); }
int sim_ram(int a) { return n.ram[a]; } void uno_clear(void) { head = tail = 0; } void uno_push(int b) { q[head++ & 4095] = b; }
int g_first(void) { return first; } void g_nt(u8 *o) { memcpy(o, n.nt, 2048); }
int g_bank(int i) { return i == 0 ? n.p0 : i == 1 ? n.p1 : i == 2 ? n.bank : n.mir; }
