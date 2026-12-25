// 哪個位址的指令改了哪一格: writers ROM 按鍵檔 起始幀 結束幀 位址(hex)...
#include "nes.h"
static u8 W[0x800]; static int F; static void wh(NES *n, u16 pc, u16 a, u8 o, u8 v) { if (W[a & 0x7ff] && o != v) printf("幀%d $%04X %02X->%02X 由 $%04X\n", F, a & 0x7ff, o, v, pc); }
int main(int c, char **v) { nes_load(v[1]); FILE *f = fopen(v[2], "r"); unsigned x, y; int a = atoi(v[3]), b = atoi(v[4]); for (int i = 5; i < c; i++) W[strtol(v[i], 0, 16)] = 1; static NES n; nes_power(&n); for (F = 0; fscanf(f, "%x %x", &x, &y) == 2 && F <= b; F++) { h_write = F >= a ? wh : 0; if (F >= 2) nes_frame(&n, x, y); } }
