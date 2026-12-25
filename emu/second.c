// 第二次 JMP ($1F4A): 第 5530-5533 幀兩支手把的 65,536 種組合，哪些會變成勝利模式。second ROM final.txt
#include "nes.h"
#include <omp.h>
int main(int c, char **v) { nes_load(v[1]); FILE *f = fopen(v[2], "r"); unsigned x, y; static NES n; nes_power(&n); for (int i = 0; i < 5530 && fscanf(f, "%x %x", &x, &y) == 2; i++) if (i >= 2) nes_frame(&n, x, y);
  static u8 o[65536];
  #pragma omp parallel for schedule(dynamic, 64)
  for (int p = 0; p < 65536; p++) { NES s = n; for (int k = 0; k < 4; k++) nes_frame(&s, p & 255, p >> 8); for (int k = 0; k < 60 && !s.jam; k++) nes_frame(&s, 0, 0); o[p] = !s.jam && s.ram[0x770] == 2 && s.ram[0x75f] == 7; }
  int w = 0; for (int p = 0; p < 65536; p++) if (o[p]) { w++; printf("$%04X ", p); } printf("\n%d / 65536\n", w); }
