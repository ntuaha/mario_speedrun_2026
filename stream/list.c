// list ROM LIST.pads FIRST : gives one entry to each reading of the pads, as the Uno does (entry 0 to reading number FIRST since power-on), and prints every value written to the sound chip after the program has started.
#include "../emu/nes.h"
#include "../emu/multicart.h"
static u8 (*E)[4]; static long N, F, r; static int on; static void latch(NES *n) { long i = r++ - F; int k = i >= 0 && i < N; n->pad[0] = k ? E[i][0] : 0; n->pad[1] = k ? E[i][2] : 0; }
static void ex(NES *n, u16 pc, u8 op) { if (pc < 0x400 || pc >= 0x700 || (op != 0x8d && op != 0x8e && op != 0x8c && op != 0x9d)) return; u16 a = n->ram[pc + 1] | n->ram[pc + 2] << 8; if (op == 0x9d) a += n->x; int v = op == 0x8e ? n->x : op == 0x8c ? n->y : n->a;
  if (a == 0x4015 && v == 15) on = 1; if (on && a >= 0x4000 && a <= 0x400f) printf("%x %x\n", a, v); }
int main(int c, char **v) { nes_load(v[1]); FILE *f = fopen(v[2], "rb"); while (fgetc(f) != '\n'); E = malloc(4 << 20); N = fread(E, 4, 1 << 20, f); F = atol(v[3]); static NES n; cart_power(&n); h_latch = latch; h_exec = ex;
  while (r < N + F && !n.jam) nes_frame(&n, n.pad[0], n.pad[1]); return 0; }
