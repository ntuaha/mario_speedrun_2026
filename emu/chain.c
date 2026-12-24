// 證據鏈: 列出關鍵位址的每次寫入 (幀、PC、舊→新)、磁磚欄上傳位置、物件格使用量
#include "nes.h"
static int F; static u16 W[] = {0x340, 0x398, 0x399, 0x90, 0x91, 0x99, 0x9a, 0x9b, 0x117, 0x118, 0x1f7, 0xe8, 0x75f, 0x770, 0x4c9, 0x4ca, 0x4cb, 0x4cc, 0x4cd, 0x4ce, 0x4cf, 0x15, 0}; static int from[24], to = 99999;
static void wh(NES *n, u16 pc, u16 a, u8 o, u8 v) { a &= 0x7ff; for (int i = 0; W[i]; i++) if (a == W[i] && o != v && F >= from[i]) { if (a == 0x1f7 && F != 5313) return; printf("幀%d PC%04X $%04X %02X→%02X (X%02X Y%02X)\n", F, pc, a, o, v, n->x, n->y); } }
int main(int c, char **v) { nes_load(v[1]); FILE *f = fopen(v[2], "r"); int i = 0; unsigned x, y; static NES n; nes_power(&n); int mx = 0, m7 = 0, fmx = 0;
  for (int k = 0; W[k]; k++) from[k] = 4756; for (int k = 3; k < 8; k++) from[k] = 5040; from[8] = from[9] = 4751; for (int k = 14; k < 21; k++) from[k] = k < 17 ? 5336 : 5529; from[0] = 4752;
  h_write = wh; while (fscanf(f, "%x %x", &x, &y) == 2 && i <= 5536) { if (i >= 2) { F = i; nes_frame(&n, x, y); int k = 0; for (int s = 0; s < 6; s++) k += n.ram[0xf + s] != 0; if (i > 3940 && k > mx) mx = k, fmx = i; m7 |= n.ram[0x15]; } i++; }
  printf("2-1 內敵人/道具格同時使用最多 %d 格 (幀 %d)；第 7 格 $0015 曾為非零: %s\n", mx, fmx, m7 ? "是" : "否"); }
