// 第一次 (或第二次) 手把跳躍那一幀: 兩支手把 65536 種組合各跑一次，看遊戲變成什麼。之後不按任何鍵。
// weird ROM final.txt 幀 之後跑幾幀 > tsv
#include "nes.h"
#include <omp.h>
typedef struct { u8 jam; u8 r[0x800]; uint32_t h; int polls; } R;
int main(int c, char **v) { nes_load(v[1]); FILE *f = fopen(v[2], "r"); unsigned x, y; int F0 = atoi(v[3]), K = atoi(v[4]), i = 0; static NES n; nes_power(&n);
  while (fscanf(f, "%x %x", &x, &y) == 2 && i < F0) { if (i >= 2) nes_frame(&n, x, y); i++; }
  static R o[65536];
  #pragma omp parallel for schedule(dynamic, 64)
  for (int p = 0; p < 65536; p++) { NES s = n; u8 g[256 * 240]; nes_frame(&s, p & 255, p >> 8); int k, dead = 0; for (k = 0; k < K && !s.jam; k++) { nes_frame(&s, 0, 0); dead = s.polls ? 0 : dead + 1; if (dead > 60) break; } o[p].jam = s.jam ? 1 : dead > 60 ? 2 : 0; memcpy(o[p].r, s.ram, 0x800); if (!s.jam) { render(&s, g); uint32_t h = 2166136261u; for (int j = 0; j < 61440; j++) h = (h ^ g[j]) * 16777619u; o[p].h = h; } }
  static const u16 A[] = {0x770, 0x772, 0x75f, 0x75c, 0x760, 0x74e, 0x750, 0x754, 0x756, 0x75a, 0x75e, 0x704, 0x76a, 0x79f, 0x0e, 0x1d, 0x7f8, 0x7f9, 0x7fa, 0x753, 0x77a, 0x70a, 0x747};
  printf("p1\tp2\tjam\thash"); for (int k = 0; k < sizeof A / 2; k++) printf("\t%03x", A[k]); puts("");
  for (int p = 0; p < 65536; p++) { printf("%02X\t%02X\t%d\t%08x", p & 255, p >> 8, o[p].jam, o[p].h); for (int k = 0; k < sizeof A / 2; k++) printf("\t%d", o[p].r[A[k]]); puts(""); } }
