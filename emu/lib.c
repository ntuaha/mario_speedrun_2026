#include "nes.h"
int L_load(const char *f) { return nes_load(f); } int L_size(void) { return sizeof(NES); }
void L_power(NES *n) { nes_power(n); } void L_frame(NES *n, u8 a, u8 b) { nes_frame(n, a, b); } void L_render(NES *n, u8 *o) { render(n, o); }
u8 *L_ram(NES *n) { return n->ram; }   // 後面依序接 nt[0x800], pal[32]
// 幀內快照: 第一次執行到 pc (且 X==x，x<0 不限) 時複製 RAM
static __thread int s_pc, s_x, s_ok; static __thread u8 *s_out;
static void snap(NES *n, u16 pc, u8 op) { if (!s_ok && pc == s_pc && (s_x < 0 || n->x == s_x)) { memcpy(s_out, n->ram, 0x800); s_ok = 1; } }
int L_snap(NES *n, u8 a, u8 b, int pc, int x, u8 *out) { s_pc = pc; s_x = x; s_ok = 0; s_out = out; h_exec = snap; nes_frame(n, a, b); h_exec = 0; return s_ok; }
// 一幀的時間分配: out[0..5] = 送畫面 聲音 手把 計時與捲軸 遊戲邏輯 等待 (點數); bins[384] = 程式區 32 KB 各段是否執行; ram = 有沒有在 RAM 執行
static __thread int q_st, q_last, *q_o, q_ram; static __thread u8 *q_b;
static void prof(NES *n, u16 pc, u8 op) { int d = n->dot - q_last; if (d > 0) q_o[q_st] += d; q_last = n->dot; if (pc < 0x8000) q_ram = 1; else q_b[(pc - 0x8000) * 384 / 0x8000] = 1;
  if (pc == 0x8057) q_st = 5; else if (pc == 0x8082) q_st = 0; else if (pc == 0x80e4) q_st = 1; else if (pc == 0x80e7) q_st = 2; else if (pc == 0x80ea) q_st = 3; else if (pc == 0x8175) q_st = 4; }
int L_prof(NES *n, u8 a, u8 b, int *out, u8 *bins) { q_o = out; q_b = bins; q_ram = 0; q_last = n->dot - n->flen; if (q_st < 0 || q_st > 5) q_st = 5; h_exec = prof; nes_frame(n, a, b); h_exec = 0; return q_ram; }
