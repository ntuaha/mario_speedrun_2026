// 人按得出來嗎: 從進入 2-1 開始，把每個「按下/放開」的時間挪動，看還會不會進結局 (世界 8 + 勝利模式)。
// jitter ROM final.txt 起始幀 次數     Part 1: move one press/release by 1 frame. Part 2: move all of them by random normal errors.
#include "nes.h"
#include <math.h>
#include <omp.h>
#define END 5534
typedef struct { int f, b; } E; static E e[4000]; static int ne, F0; static u16 in[6000]; static NES base;
static double u(uint64_t *s) { *s ^= *s << 13; *s ^= *s >> 7; *s ^= *s << 17; return (*s >> 11) / 9007199254740992.0; }
static int ok(const int *d) {   // d[i] = 第 i 個動作挪動幾幀
  static __thread u16 k[6000]; int last[16]; u16 tog[6000] = {0};
  for (int b = 0; b < 16; b++) last[b] = F0;
  for (int i = 0; i < ne; i++) { int t = e[i].f + d[i]; if (t < last[e[i].b]) t = last[e[i].b]; last[e[i].b] = t; if (t < 6000) tog[t] ^= 1 << e[i].b; }
  u16 c = in[F0 - 1]; NES n = base;
  for (int f = F0; f < END + 60; f++) { c ^= tog[f]; nes_frame(&n, c & 255, c >> 8); if (n.jam) return 0; if (n.ram[0x770] == 2) return n.ram[0x75f] == 7; }
  return 0; }
int main(int c, char **v) { nes_load(v[1]); FILE *f = fopen(v[2], "r"); unsigned x, y; F0 = atoi(v[3]); int N = atoi(v[4]), i = 0; nes_power(&base);
  while (i < 6000 && fscanf(f, "%x %x", &x, &y) == 2) { in[i] = x | y << 8; if (i >= 2 && i < F0) nes_frame(&base, x, y); i++; }
  for (int g = F0; g < END; g++) for (int b = 0; b < 16; b++) if ((in[g] ^ in[g - 1]) >> b & 1) e[ne++] = (E){g, b};
  int z[4000] = {0}; printf("from frame %d (%.1f s), %d presses/releases, unchanged run ok=%d\n", F0, (END - 1 - F0) / 60.0988, ne, ok(z));
  int both = 0, one = 0;
  #pragma omp parallel for schedule(dynamic) reduction(+:both,one)
  for (int k = 0; k < ne; k++) { int d[4000] = {0}; d[k] = -1; int a = ok(d); d[k] = 1; int b = ok(d); both += !a && !b; one += a != b; }
  printf("moving one by 1 frame: %d fail both early and late, %d fail in one direction, %d tolerate both\n", both, one, ne - both - one);
  double S[] = {0.1, 0.2, 0.3, 0.5, 1, 2};
  for (int q = 0; q < 6; q++) { int w = 0;
    #pragma omp parallel for schedule(dynamic, 16) reduction(+:w)
    for (int t = 0; t < N; t++) { uint64_t s = 88172645463325252ULL + 7919ULL * t + q * 1000003ULL; for (int k = 0; k < 20; k++) u(&s); int d[4000] = {0}; for (int k = 0; k < ne; k++) d[k] = (int)lround(S[q] * sqrt(-2 * log(1 - u(&s))) * cos(6.283185307 * u(&s))); w += ok(d); }
    printf("random error sd %.1f frames (%.1f ms): %d / %d reach the ending\n", S[q], S[q] * 16.64, w, N); fflush(stdout); } }
