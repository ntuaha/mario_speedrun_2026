// Start one game from the menu of the 110-in-1, the way a player does, and stop at the game's first instruction. Frame 0 of an input list is the next frame.
#define MULTI
#ifndef NES_H
#define NES_H "../emu/nes.h"
#endif
#include NES_H
static int b_menu, b_first;
static void b_look(NES *n, u16 pc, u8 op) { if (pc == 0x0400) b_menu = 1; if (b_menu && b_first < 0 && pc >= 0x8000) b_first = pc; }   // the menu copies 16 bytes to $0400 and jumps there
static void b_hold(NES *n, u8 b, int k) { while (k--) nes_frame(n, b, 0); }
// page 0-5, line 0-19; phase: where in the picture the power came on (0 = always the same), also fills the memory with other values
static int boot(NES *n, int page, int line, int phase) {
  b_menu = 0; b_first = -1; h_exec = b_look; memset(n, 0, sizeof *n); srand(phase); if (phase) for (int i = 0; i < 2048; i++) n->ram[i] = rand();
  n->p = 0x24; n->flen = 262 * LINE; n->ev = 1; n->hit = -1; n->dot = D_VIS + phase * 7919 % 60000; multi(n, 0x8000); n->p1 = 1; nes_reset(n); run_to_vbl(n);
  b_hold(n, 0, 120); for (int i = 0; i < page; i++) { b_hold(n, 0x20, 8); b_hold(n, 0, 28); }
  for (int t = 0; t < 60 && n->ram[0x33] != line; t++) { b_hold(n, n->ram[0x33] > line ? 8 : 4, 8); b_hold(n, 0, 28); }
  for (int i = 0; i < 80 && b_first < 0; i++) nes_frame(n, i < 6 ? 0x10 : 0, 0);
  h_exec = 0; return b_first; }
