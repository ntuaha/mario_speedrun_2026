// check ROM LIST FRAMES LOG PICTURE : plays the list, then measures how long the music program waits in a frame and how many pictures it misses.
// LOG gets every write to the sound chip: cycle, address, value. PICTURE gets one 256x240 picture (colour numbers) for each frame from 200 before the end of the list. MISS=20 hides 20% of the picture signals.
#include "../emu/nes.h"
static FILE *lg; static long it, wmin = 1 << 30, wmax, late, loops, vbad; static int wpc, gpc, on; static uint64_t w0; static int miss; static long missed; static uint32_t lastf;
static void ex(NES *n, u16 pc, u8 op) { u16 a = n->ram[(pc + 1) & 0x7ff] | n->ram[(pc + 2) & 0x7ff] << 8;
  if (pc >= 0x800) return; if (op == 0x8d || op == 0x8e || op == 0x8c) { int v = op == 0x8d ? n->a : op == 0x8e ? n->x : n->y;
    if (a >= 0x4000 && a < 0x4018 && a != 0x4014) fprintf(lg, "%llu %x %d\n", (unsigned long long)n->cyc, a, v);
    if (on && (a == 0x2007 || a == 0x2006) && n->ev >= 2 && (n->mask & 8)) vbad++; }
  if (pc == wpc && miss && n->vbl && n->ev < 2 && n->frame != lastf) { lastf = n->frame; if (rand() % 100 < miss) { n->vbl = 0; missed++; } }
  if (pc == wpc) { if (!w0) w0 = n->cyc; it++; } if (pc == gpc && w0) { long w = n->cyc - w0; if (on) { loops++; if (w < wmin) wmin = w; if (w > wmax) wmax = w; if (n->ev >= 2) late++; } w0 = 0; } }
int main(int c, char **v) { nes_load(v[1]); static u8 a[20000], b[20000], o[61440]; int N = 0, F = atoi(v[3]); unsigned x, y; FILE *f = fopen(v[2], "r"), *p = fopen(v[5], "wb"); while (fscanf(f, "%x %x", &x, &y) == 2) { a[N] = x; b[N++] = y; }
  lg = fopen(v[4], "w"); wpc = strtol(v[6], 0, 16); gpc = strtol(v[7], 0, 16); miss = getenv("MISS") ? atoi(getenv("MISS")) : 0; static NES n; nes_power(&n); h_exec = ex; int D = c > 8 ? atoi(v[8]) : -2;     // D: late start in frames (the console's own list starts late)
  for (int i = 0; i < N + F; i++) { int k = i - D; on = i > N + 30; nes_frame(&n, k >= 0 && k < N ? a[k] : 0, k >= 0 && k < N ? b[k] : 0); if (i >= N - 200) { render(&n, o); fwrite(o, 1, sizeof o, p); } if (n.jam) { printf("stopped in frame %d at %04x\n", k, n.pc); return 1; } }
  printf("%ld frames played in %d; waits %ld to %ld cycles; %ld late; %ld screen writes outside the blank; %ld signals taken away\n", loops, F - 30, wmin, wmax, late, vbad, missed); return 0; }
