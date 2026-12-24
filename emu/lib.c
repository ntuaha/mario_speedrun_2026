#include "nes.h"
int L_load(const char *f) { return nes_load(f); } int L_size(void) { return sizeof(NES); }
void L_power(NES *n) { nes_power(n); } void L_frame(NES *n, u8 a, u8 b) { nes_frame(n, a, b); } void L_render(NES *n, u8 *o) { render(n, o); }
u8 *L_ram(NES *n) { return n->ram; }   // 後面依序接 nt[0x800], pal[32]
// 幀內快照: 第一次執行到 pc (且 X==x，x<0 不限) 時複製 RAM
static __thread int s_pc, s_x, s_ok; static __thread u8 *s_out;
static void snap(NES *n, u16 pc, u8 op) { if (!s_ok && pc == s_pc && (s_x < 0 || n->x == s_x)) { memcpy(s_out, n->ram, 0x800); s_ok = 1; } }
int L_snap(NES *n, u8 a, u8 b, int pc, int x, u8 *out) { s_pc = pc; s_x = x; s_ok = 0; s_out = out; h_exec = snap; nes_frame(n, a, b); h_exec = 0; return s_ok; }
