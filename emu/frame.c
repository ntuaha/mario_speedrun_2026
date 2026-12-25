// 一幀裡 CPU 走過哪些程式: 依 JSR/JumpEngine 目的地分類，附每段佔的時間；並列出手把每一位元的讀取。
#include "nes.h"
typedef struct { u16 a; const char *n; } S; static const S T[] = {{0x8082,"NMI"},{0x8edd,"UpdateScreen"},{0xf2d0,"SoundEngine"},{0x8e5c,"ReadJoypads"},{0x8182,"PauseRoutine"},{0x81c6,"SpriteShuffler"},{0x8212,"OperMode"},{0,0}};
static int st, last; static u16 lp;
static void ex(NES *n, u16 pc, u8 op) { static int depth; 
  if (op == 0x20) printf("%6d %04X JSR %04X\n", n->dot, pc, PRG[pc - 0x8000 + 1] | PRG[pc - 0x8000 + 2] << 8);
  if (op == 0x6c) printf("%6d %04X JMP ind -> %04X\n", n->dot, pc, n->ram[6] | n->ram[7] << 8);
  if (op == 0x40) printf("%6d %04X RTI\n", n->dot, pc);
  if (pc == 0x8057 ) { if (lp != pc) printf("%6d 8057 IDLE\n", n->dot); } lp = pc;
  if (pc >= 0x8e5c && pc <= 0x8e91) printf("%6d   %04X op %02X A=%02X X=%d Y=%d C=%d\n", n->dot, pc, op, n->a, n->x, n->y, n->p & 1); }
int main(int c, char **v) { nes_load(v[1]); FILE *f = fopen(v[2], "r"); unsigned x, y; int F = atoi(v[3]), i = 0; static NES n; nes_power(&n); while (fscanf(f, "%x %x", &x, &y) == 2) { if (i == F) { h_exec = ex; nes_frame(&n, x, y); printf("dot total %d; 6FC %02X 6FD %02X 74A %02X 74B %02X\n", n.flen, n.ram[0x6fc], n.ram[0x6fd], n.ram[0x74a], n.ram[0x74b]); return 0; } if (i >= 2) nes_frame(&n, x, y); i++; } }
