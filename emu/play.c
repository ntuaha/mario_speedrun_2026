// 重播 FM2: play ROM 電影 [略過開頭幾列] ; DUMP=檔 存逐幀 RAM
#include "nes.h"
#include "fm2.h"
int main(int c, char **v) { u8 *a, *b; if (nes_load(v[1])) return 1; int N = fm2(v[2], &a, &b), sk = c > 3 ? atoi(v[3]) : 0; static NES n; nes_power(&n); FILE *d = getenv("DUMP") ? fopen(getenv("DUMP"), "wb") : 0; int lw = -1, lm = -1, lag = 0;
  for (int i = sk; i < N; i++) { nes_frame(&n, a[i], b[i]); lag += !n.polls; if (d) fwrite(n.ram, 1, 2048, d); int w = n.ram[0x75f] * 256 + n.ram[0x760] * 4, m = n.ram[0x770]; if (w != lw || m != lm) { printf("%d: %d-%d mode %d lag %d\n", i, n.ram[0x75f] + 1, n.ram[0x75c] + 1, m, lag); lw = w; lm = m; } if (n.jam) { printf("JAM %04x @%d\n", n.pc, i); break; } }
  printf("end mode %d world %d-%d cyc/frame %.1f\n", n.ram[0x770], n.ram[0x75f] + 1, n.ram[0x75c] + 1, (double)n.cyc / n.frame); }
