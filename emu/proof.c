// Proof run: how is victory mode reached? Counts executions of the game's own axe routine and
// lists every write that changes World ($075F) or mode ($0770), plus the player's key actions.
// proof ROM inputs.txt        證明: 勝利模式是怎麼來的；斧頭程式執行了幾次
#include "nes.h"
static int F, axe, axeA = -1, out;
static void ex(NES *n, u16 pc, u8 op) { if (pc == axeA) { axe++; printf("frame %d: axe routine $%04X executed\n", F, pc); } if (pc < 0x8000 && F > 5000) { if (out < 40) printf("frame %d: CPU runs RAM at $%04X: %02X %02X %02X\n", F, pc, op, n->ram[(pc + 1) & 0x7ff], n->ram[(pc + 2) & 0x7ff]); out++; } }
static void wr_(NES *n, u16 pc, u16 a, u8 o, u8 v) { if (o != v && (a == 0x75f || a == 0x770) && F > 41) printf("frame %d: $%04X %02X -> %02X, written by $%04X\n", F, a, o, v, pc); }
int main(int c, char **v) {
  if (c < 3 || nes_load(v[1])) return 1; static const u8 sig[] = {0xa9, 0, 0x8d, 0x72, 7, 0xa9, 2, 0x8d, 0x70, 7, 0xa9, 0x18, 0x85, 0x57}; int hits = 0;
  for (int i = 0; i < 0x7ff0; i++) if (!memcmp(PRG + i, sig, sizeof sig)) { axeA = 0x8000 + i; hits++; }
  printf("axe routine (HandleAxeMetatile) at $%04X, matches %d\n", axeA, hits);
  FILE *f = fopen(v[2], "r"); unsigned x, y; int i = 0; static NES n, p; nes_power(&n); h_exec = ex; h_write = wr_; int ev = c > 3;
  while (fscanf(f, "%x %x", &x, &y) == 2) { if (i >= 2) { F = i; p = n; nes_frame(&n, x, y); if (ev && i > 3936) { if (n.ram[0x756] != p.ram[0x756]) printf("  %d power %d\n", i, n.ram[0x756]); if (n.ram[0x6ce] != p.ram[0x6ce]) printf("  %d fireball x%d\n", i, n.ram[0x6d] * 256 + n.ram[0x86]);
      for (int k = 0; k < 2; k++) if (n.ram[0x26 + k] && !p.ram[0x26 + k]) printf("  %d block %02x col %d y %d\n", i, n.ram[0x26 + k], (n.ram[0x76 + k] * 256 + n.ram[0x8f + k]) / 16, n.ram[0xd7 + k]); if ((n.ram[0x776] ^ p.ram[0x776]) & 1) printf("  %d pause %d\n", i, n.ram[0x776] & 1); for (int k = 0; k < 6; k++) if ((n.ram[0x1e + k] & 0x20) && !(p.ram[0x1e + k] & 0x20)) printf("  %d enemy%d id %02x defeated\n", i, k, n.ram[0x16 + k]); } } i++; }
  printf("axe routine executions in the whole run: %d\nend: world %d, mode %d, step %d\n", axe, n.ram[0x75f] + 1, n.ram[0x770], n.ram[0x772]); }
