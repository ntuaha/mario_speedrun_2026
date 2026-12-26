// 1-2 手把階段：把 JMP 目的地換成 $8000-$FFFF 每一個位址，各試一次，看遊戲變成什麼。
// alt ROM run3416.txt 觸發後第一幀 之後跑幾幀 > tsv      (目的地直接寫進 $10/$11，只用來普查；選中的再用真的按鍵做)
#include "nes.h"
#include <omp.h>
static uint32_t hs(NES *s) { static __thread u8 g[61440]; render(s, g); uint32_t h = 2166136261u; for (int j = 0; j < 61440; j++) h = (h ^ g[j]) * 16777619u; return h; }
int main(int c, char **v) { if (nes_load(v[1])) return 1; FILE *f = fopen(v[2], "r"); unsigned x, y; int F0 = atoi(v[3]), K = atoi(v[4]), i = 0; static NES n; nes_power(&n);
  while (i < F0 && fscanf(f, "%x %x", &x, &y) == 2) { if (i >= 2) nes_frame(&n, x, y); i++; }
  fprintf(stderr, "770=%d 772=%d 1d=%02x 0e=%02x\n", n.ram[0x770], n.ram[0x772], n.ram[0x1d], n.ram[0x0e]);
  nes_frame(&n, 0x0e, 0x1d); nes_frame(&n, 0x0c, 0); nes_frame(&n, 0x0e, 0x1d); nes_frame(&n, 0x0c, 0);
  fprintf(stderr, "770=%d 772=%d 1d=%02x 0e=%02x\n", n.ram[0x770], n.ram[0x772], n.ram[0x1d], n.ram[0x0e]);
  typedef struct { u8 st, m0, t0, m, t, w, l, area, sz, pw, e, sw; int polls; uint32_t h1, h2; } R; static R o[65536];
  #pragma omp parallel for schedule(dynamic, 64)
  for (int T = 0x8000; T < 65536; T++) { NES s = n; R *r = o + T; s.ram[0x10] = T; s.ram[0x11] = T >> 8; nes_frame(&s, 0x6c, 0x10); r->m0 = s.ram[0x770]; r->t0 = s.ram[0x772];
    int dead = 0; for (int k = 0; k < K && !s.jam; k++) { int idle = s.ram[0x770] == 1 && s.ram[0x772] == 6; int j = k % 50; if (idle) nes_frame(&s, 0x0c, 0); else nes_frame(&s, 0x41 | (j < 22 ? 0x80 : 0), 0); dead = s.polls ? 0 : dead + 1; if (dead > 60) break; if (k == 150) r->h1 = hs(&s); }
    r->st = s.jam ? 1 : dead > 60 ? 2 : 0; u8 *m = s.ram; r->m = m[0x770]; r->t = m[0x772]; r->w = m[0x75f]; r->l = m[0x75c]; r->area = m[0x74e]; r->sz = m[0x754]; r->pw = m[0x756]; r->e = m[0x0e]; r->sw = m[0x704]; r->h2 = hs(&s); }
  puts("T\tst\tm0\tt0\tm\tt\tw\tl\tarea\tsz\tpw\te\tsw\th1\th2");
  for (int T = 0x8000; T < 65536; T++) { R *r = o + T; printf("%04X\t%d\t%d\t%d\t%d\t%d\t%d\t%d\t%d\t%d\t%d\t%d\t%d\t%08x\t%08x\n", T, r->st, r->m0, r->t0, r->m, r->t, r->w, r->l, r->area, r->sz, r->pw, r->e, r->sw, r->h1, r->h2); } }
