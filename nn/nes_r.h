// 自寫的 NROM NES 核心，只為重播與追蹤《超級瑪利歐兄弟》。依 NESdev 公開文件實作：
// 6502 全部指令 (含常見非官方)、逐指令時脈、NMI、sprite-0、OAM DMA、奇數幀少 1 點。不含聲音。
// 一「幀」= 從 vblank 開始到下一次 vblank 之前。
#pragma once
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
typedef uint8_t u8; typedef uint16_t u16;
typedef struct {
  u16 pc; u8 a, x, y, s, p, jam;
  u8 ram[0x800], nt[0x800], pal[32], oam[256];
  u8 ctrl, mask, vbl, sp0, w, fx, rbuf, oama, odd, nmi, strobe, bus;
  u16 v, t; u8 pad[2], sh[2];
  int dot, flen, hit;      // dot: 本幀已過的 PPU 點數; hit: sprite-0 命中時刻 (-1 = 無)
  u16 sc[240]; int scy;   // 每條線實際使用的水平捲軸
  int late;                // 開畫面晚了幾條線 (背景往下移)
  u8 ev;                   // 本幀已處理的事件數
  uint32_t frame, polls; uint64_t cyc;
} NES;
static u8 PRG[0x8000], CHR[0x2000];
// 追蹤掛鉤 (每個執行緒各自)；NULL = 關閉
static __thread void (*h_exec)(NES *, u16 pc, u8 op);
static __thread void (*h_write)(NES *, u16 pc, u16 addr, u8 old, u8 val);
static __thread u16 cur_pc;

static int nes_load(const char *f) {
  FILE *h = fopen(f, "rb"); u8 b[16]; if (!h) return 1;
  int ok = fread(b, 1, 16, h) == 16 && b[4] == 2 && b[5] == 1 && fread(PRG, 1, 0x8000, h) == 0x8000 && fread(CHR, 1, 0x2000, h) == 0x2000;
  fclose(h); return !ok;
}
#define LINE 341
#define D_CLR (20 * LINE)          // 預繪線: 清除旗標 (vblank 開始 = 241 線)
#define D_VIS (21 * LINE)          // 可見線 0
static inline u8 ppu_rd(NES *n, u16 a) { a &= 0x3fff; if (a < 0x2000) return CHR[a]; if (a < 0x3f00) return n->nt[a & 0x7ff]; a &= 31; if ((a & 19) == 16) a &= 15; return n->pal[a]; }
static inline void ppu_wr(NES *n, u16 a, u8 d) { a &= 0x3fff; if (a < 0x2000) return; if (a < 0x3f00) { n->nt[a & 0x7ff] = d; return; } a &= 31; if ((a & 19) == 16) a &= 15; n->pal[a] = d & 63; }
static void find_hit(NES *n, int L0) {      // 可見畫面開始時算出 sprite 0 命中點 (此時捲軸為 v)
  n->hit = -1; if ((n->mask & 0x18) != 0x18) return;
  int sy = n->oam[0] + 1, sx = n->oam[3], at = n->oam[2]; u16 sp = ((n->ctrl & 8) ? 0x1000 : 0) + n->oam[1] * 16, bg = (n->ctrl & 0x10) ? 0x1000 : 0;
  int cx = ((n->v & 31) << 3) + n->fx + ((n->v & 0x400) ? 256 : 0), cy = ((n->v >> 5) & 31) * 8 + (n->v >> 12 & 7) - L0 + 240;   // L0: 開畫面的線 (正常 0)
  for (int r = 0; r < 8; r++) {
    int y = sy + r; if (y >= 240) break; if (y < L0) continue; int q = (at & 0x80) ? 7 - r : r; u8 o = CHR[sp + q] | CHR[sp + q + 8];
    for (int c = 0; c < 8; c++) {
      int x = sx + c; if (x >= 255) break; if (x < 8 && (n->mask & 6) != 6) continue;
      if (!(o >> ((at & 0x40) ? c : 7 - c) & 1)) continue;
      int wx = (cx + x) & 511, wy = (cy + y) % 240; u8 t = n->nt[((wx >> 8) * 0x400 + (wy >> 3) * 32 + ((wx & 255) >> 3)) & 0x7ff]; u16 b = bg + t * 16 + (wy & 7);
      if ((CHR[b] | CHR[b + 8]) >> (7 - (wx & 7)) & 1) { n->hit = D_VIS + y * LINE + x + 2; return; }
    } } }
static inline int next_ev(NES *n) { return n->ev == 0 ? D_CLR + 1 : n->ev == 1 ? D_VIS : n->hit >= 0 && !n->sp0 ? n->hit : n->flen; }
static int events(NES *n) {         // 回傳 1 = 幀結束
  for (;;) {
    if (n->dot < next_ev(n)) return 0;
    if (n->ev == 0) { n->vbl = n->sp0 = 0; n->ev = 1; }
    else if (n->ev == 1) { if (n->mask & 0x18) { n->v = n->t; if (n->odd) n->flen--; } n->ev = 2; find_hit(n, 0); }
    else if (n->hit >= 0 && !n->sp0) n->sp0 = 1;
    else return 1;
  } }
static void lines(NES *n, int to) { if (to > 240) to = 240; u16 h = ((n->t >> 10 & 1) << 8) + ((n->t & 31) << 3) + n->fx; while (n->scy < to) n->sc[n->scy++] = h; }
static __thread void (*h_game)(NES *); static __thread u8 *h_rd;   // 記錄哪些 RAM 被讀過
static u8 rd(NES *n, u16 a) { if (h_rd && a < 0x2000) h_rd[a & 0x7ff] = 1;
  u8 d = n->bus;
  if (a < 0x2000) d = n->ram[a & 0x7ff];
  else if (a >= 0x8000) d = PRG[a - 0x8000];
  else if (a < 0x4000) switch (a & 7) {
    case 2: d = n->vbl << 7 | n->sp0 << 6 | (d & 31); n->vbl = 0; n->w = 0; break;
    case 4: d = n->oam[n->oama]; break;
    case 7: { u16 v = n->v & 0x3fff; if (v >= 0x3f00) { d = ppu_rd(n, v); n->rbuf = n->nt[v & 0x7ff]; } else { d = n->rbuf; n->rbuf = ppu_rd(n, v); } n->v += (n->ctrl & 4) ? 32 : 1; } }
  else if (a == 0x4016 || a == 0x4017) { int i = a & 1; if (n->strobe) n->sh[i] = n->pad[i]; d = 0x40 | (n->sh[i] >> 7); n->sh[i] = n->sh[i] << 1 | 1; }   // pad 位元序: A B Sel St U D L R
  return n->bus = d; }
static void wr(NES *n, u16 a, u8 d) {
  n->bus = d;
  if (a < 0x2000) { if (h_write) h_write(n, cur_pc, a, n->ram[a & 0x7ff], d); n->ram[a & 0x7ff] = d; return; }
  if (a < 0x4000) { if (n->ev == 2 && ((a & 7) == 0 || (a & 7) == 5 || (a & 7) == 6)) lines(n, (n->dot - D_VIS + 84) / LINE + 1); switch (a & 7) {
    case 0: if ((d & 0x80) && !(n->ctrl & 0x80) && n->vbl) n->nmi = 1; n->ctrl = d; n->t = (n->t & ~0xc00) | (d & 3) << 10; break;
    case 1: { u8 o = n->mask; n->mask = d; if (!(o & 0x18) && (d & 0x18) == 0x18 && n->ev == 2 && n->hit < 0) { n->late = (n->dot - D_VIS) / LINE + ((n->dot - D_VIS) % LINE >= 256); find_hit(n, n->late); } break; } case 3: n->oama = d; break; case 4: n->oam[n->oama++] = d; break;
    case 5: if (!n->w) { n->t = (n->t & ~31) | d >> 3; n->fx = d & 7; } else n->t = (n->t & ~0x73e0) | (d & 7) << 12 | (d & 0xf8) << 2; n->w ^= 1; break;
    case 6: if (!n->w) n->t = (n->t & 0xff) | (d & 63) << 8; else { n->t = (n->t & 0xff00) | d; n->v = n->t; } n->w ^= 1; break;
    case 7: ppu_wr(n, n->v, d); n->v += (n->ctrl & 4) ? 32 : 1; } return; }
  if (a == 0x4014) { for (int i = 0; i < 256; i++) n->oam[(u8)(n->oama + i)] = rd(n, d << 8 | i); int c = 513 + (n->cyc & 1); n->cyc += c; n->dot += 3 * c; }
  if (a == 0x4016) { if (n->strobe && !(d & 1)) { n->sh[0] = n->pad[0]; n->sh[1] = n->pad[1]; n->polls++; } n->strobe = d & 1; } }
static const u8 CY[256] = {
7,6,2,8,3,3,5,5,3,2,2,2,4,4,6,6,2,5,2,8,4,4,6,6,2,4,2,7,4,4,7,7,6,6,2,8,3,3,5,5,4,2,2,2,4,4,6,6,2,5,2,8,4,4,6,6,2,4,2,7,4,4,7,7,
6,6,2,8,3,3,5,5,3,2,2,2,3,4,6,6,2,5,2,8,4,4,6,6,2,4,2,7,4,4,7,7,6,6,2,8,3,3,5,5,4,2,2,2,5,4,6,6,2,5,2,8,4,4,6,6,2,4,2,7,4,4,7,7,
2,6,2,6,3,3,3,3,2,2,2,2,4,4,4,4,2,6,2,6,4,4,4,4,2,5,2,5,5,5,5,5,2,6,2,6,3,3,3,3,2,2,2,2,4,4,4,4,2,5,2,5,4,4,4,4,2,4,2,4,4,4,4,4,
2,6,2,8,3,3,5,5,2,2,2,2,4,4,6,6,2,5,2,8,4,4,6,6,2,4,2,7,4,4,7,7,2,6,2,8,3,3,5,5,2,2,2,2,4,4,6,6,2,5,2,8,4,4,6,6,2,4,2,7,4,4,7,7};
#define PUSH(v) do { u8 _v = (v); if (h_write) h_write(n, cur_pc, 0x100 + n->s, n->ram[0x100 + n->s], _v); n->ram[0x100 + n->s--] = _v; } while (0)
#define POP() (n->ram[0x100 + (u8)++n->s])
static inline void nz_(NES *n, u8 v) { n->p = (n->p & 0x7d) | (v & 0x80) | (v ? 0 : 2); }
#define NZ(v) nz_(n, (v))
#define SETC(c) (n->p = (n->p & ~1) | ((c) ? 1 : 0))
static inline void adc(NES *n, u8 m) { int r = n->a + m + (n->p & 1); n->p = (n->p & ~0x41) | (r > 255) | ((~(n->a ^ m) & (n->a ^ r) & 0x80) >> 1); n->a = r; NZ(n->a); }
static inline void cmp(NES *n, u8 r, u8 m) { SETC(r >= m); NZ(r - m); }
static void step(NES *n) {
  if (n->nmi) { n->nmi = 0; cur_pc = 0xfffa; PUSH(n->pc >> 8); PUSH(n->pc); PUSH((n->p & ~0x10) | 0x20); n->p |= 4; n->pc = rd(n, 0xfffa) | rd(n, 0xfffb) << 8; n->cyc += 7; n->dot += 21; }
  u16 pc = cur_pc = n->pc; u8 op = rd(n, pc); if (h_exec) h_exec(n, pc, op);
  int c = CY[op], lo = op & 0x1f; u16 a = 0; u8 rmwpen = 0; n->pc = pc + 1;
#define I8() rd(n, n->pc++)
  // 定址
  int mode;  // 0 無 1 立即 2 zp 3 zpx 4 zpy 5 abs 6 abx 7 aby 8 izx 9 izy
  switch (lo) {
    case 0x01: case 0x03: mode = 8; break; case 0x11: case 0x13: mode = 9; break;
    case 0x04: case 0x05: case 0x06: case 0x07: mode = 2; break;
    case 0x14: case 0x15: mode = 3; break; case 0x16: case 0x17: mode = (op & 0xc0) == 0x80 ? 4 : 3; break;
    case 0x09: case 0x0b: mode = 1; break; case 0x19: case 0x1b: mode = 7; break;
    case 0x0c: case 0x0d: case 0x0e: case 0x0f: mode = 5; break;
    case 0x1c: case 0x1d: mode = 6; break; case 0x1e: case 0x1f: mode = (op & 0xc0) == 0x80 ? 7 : 6; break;
    case 0x00: case 0x02: mode = op >= 0x80 ? 1 : 0; break; default: mode = 0; }
  if (op == 0x4c || op == 0x6c) mode = 5;
  if (op == 0x82 || op == 0xc2 || op == 0xe2) mode = 1;
  switch (mode) {
    case 1: a = n->pc++; break; case 2: a = I8(); break; case 3: a = (u8)(I8() + n->x); break; case 4: a = (u8)(I8() + n->y); break;
    case 5: a = I8(); a |= I8() << 8; break;
    case 6: case 7: { u16 b = I8(); b |= I8() << 8; a = b + (mode == 6 ? n->x : n->y); rmwpen = (a ^ b) >> 8 != 0; break; }
    case 8: { u8 z = I8() + n->x; if (h_rd) h_rd[z] = h_rd[(u8)(z + 1)] = 1; a = n->ram[z] | n->ram[(u8)(z + 1)] << 8; break; }
    case 9: { u8 z = I8(); if (h_rd) h_rd[z] = h_rd[(u8)(z + 1)] = 1; u16 b = n->ram[z] | n->ram[(u8)(z + 1)] << 8; a = b + n->y; rmwpen = (a ^ b) >> 8 != 0; } }
  int g = op & 3, h = op >> 5; 
#define PEN (c += rmwpen)
#define TICK(k) do { n->cyc += (k); n->dot += 3 * (k); c -= (k); } while (0)
  if (mode && op != 0x20) { TICK(c - 1); if (a >= 0x2000 && a < 0x4000) { int e = events(n); (void)e; } }   // 讀寫發生在最後一個時脈
  if (lo == 0x10) {                                   // 分支
    static const u8 fl[4] = {0x80, 0x40, 1, 2}; int8_t r = I8(); if (!!(n->p & fl[op >> 6]) == (h & 1)) { u16 t = n->pc + r; c += 1 + ((t ^ n->pc) >> 8 != 0); n->pc = t; } }
  else if (g == 1 && op != 0x89 && !(lo == 0x09 && 0)) {
    if (h == 4) wr(n, a, n->a);
    else { u8 m = rd(n, a); PEN; switch (h) { case 0: NZ(n->a |= m); break; case 1: NZ(n->a &= m); break; case 2: NZ(n->a ^= m); break; case 3: adc(n, m); break; case 5: NZ(n->a = m); break; case 6: cmp(n, n->a, m); break; case 7: adc(n, ~m); } } }
  else if (g == 2 && (lo == 6 || lo == 0x16 || lo == 0xe || lo == 0x1e || (lo == 0xa && op < 0x80))) {
    int acc = lo == 0xa;
    if (h == 4) wr(n, a, n->x); else if (h == 5) { NZ(n->x = rd(n, a)); PEN; }
    else { u8 m = acc ? n->a : rd(n, a), k = n->p & 1; if (!acc) wr(n, a, m); switch (h) { case 0: SETC(m & 128); m <<= 1; break; case 1: SETC(m & 128); m = m << 1 | k; break; case 2: SETC(m & 1); m >>= 1; break; case 3: SETC(m & 1); m = m >> 1 | k << 7; break; case 6: m--; break; case 7: m++; } NZ(m); if (acc) n->a = m; else wr(n, a, m); } }
  else if (g == 3) {
    if (op == 0x0b || op == 0x2b) { NZ(n->a &= rd(n, a)); SETC(n->a & 128); }
    else if (op == 0x4b) { n->a &= rd(n, a); SETC(n->a & 1); n->a >>= 1; NZ(n->a); }
    else if (op == 0x6b) { u8 m = n->a & rd(n, a); n->a = m >> 1 | (n->p & 1) << 7; NZ(n->a); SETC(n->a & 64); n->p = (n->p & ~64) | ((n->a ^ n->a << 1) & 64); }
    else if (op == 0xcb) { u8 m = rd(n, a), q = n->a & n->x; SETC(q >= m); NZ(n->x = q - m); }
    else if (op == 0xeb) adc(n, ~rd(n, a));
    else if (op == 0x8b || op == 0xab) { n->a = (n->a | 0xee) & rd(n, a); if (op == 0x8b) n->a &= n->x; else n->x = n->a; NZ(n->a); }
    else if (h == 4) { if (lo == 3 || lo == 7 || lo == 0xf || lo == 0x17) wr(n, a, n->a & n->x); else n->jam = 2; }   // SHA/TAS 不穩定
    else if (h == 5) { if (op == 0xbb) { n->a = n->x = n->s = rd(n, a) & n->s; } else n->a = n->x = rd(n, a); NZ(n->a); PEN; }
    else { u8 m = rd(n, a), k = n->p & 1; wr(n, a, m); switch (h) { case 0: SETC(m & 128); m <<= 1; NZ(n->a |= m); break; case 1: SETC(m & 128); m = m << 1 | k; NZ(n->a &= m); break; case 2: SETC(m & 1); m >>= 1; NZ(n->a ^= m); break;
      case 3: SETC(m & 1); m = m >> 1 | k << 7; adc(n, m); break; case 6: m--; cmp(n, n->a, m); break; case 7: m++; adc(n, ~m); } wr(n, a, m); } }
  else switch (op) {
    case 0x00: n->pc++; PUSH(n->pc >> 8); PUSH(n->pc); PUSH(n->p | 0x30); n->p |= 4; n->pc = rd(n, 0xfffe) | rd(n, 0xffff) << 8; break;
    case 0x20: { u8 l = I8(); PUSH(n->pc >> 8); PUSH(n->pc); n->pc = l | rd(n, n->pc) << 8; break; }
    case 0x40: n->p = (POP() & ~0x10) | 0x20; n->pc = POP(); n->pc |= POP() << 8; break;
    case 0x60: n->pc = POP(); n->pc |= POP() << 8; n->pc++; break;
    case 0x4c: n->pc = a; break;
    case 0x6c: { u16 l = rd(n, a); n->pc = l | rd(n, (a & 0xff00) | (u8)(a + 1)) << 8; break; }
    case 0x08: PUSH(n->p | 0x30); break; case 0x28: n->p = (POP() & ~0x10) | 0x20; break; case 0x48: PUSH(n->a); break; case 0x68: NZ(n->a = POP()); break;
    case 0x18: n->p &= ~1; break; case 0x38: n->p |= 1; break; case 0x58: n->p &= ~4; break; case 0x78: n->p |= 4; break; case 0xb8: n->p &= ~64; break; case 0xd8: n->p &= ~8; break; case 0xf8: n->p |= 8; break;
    case 0x88: NZ(--n->y); break; case 0xc8: NZ(++n->y); break; case 0xca: NZ(--n->x); break; case 0xe8: NZ(++n->x); break;
    case 0x8a: NZ(n->a = n->x); break; case 0x98: NZ(n->a = n->y); break; case 0x9a: n->s = n->x; break; case 0xa8: NZ(n->y = n->a); break; case 0xaa: NZ(n->x = n->a); break; case 0xba: NZ(n->x = n->s); break;
    case 0x24: case 0x2c: { u8 m = rd(n, a); n->p = (n->p & 0x3d) | (m & 0xc0) | ((m & n->a) ? 0 : 2); break; }
    case 0x84: case 0x94: case 0x8c: wr(n, a, n->y); break;
    case 0xa0: case 0xa4: case 0xb4: case 0xac: case 0xbc: NZ(n->y = rd(n, a)); PEN; break; case 0xa2: NZ(n->x = rd(n, a)); break;
    case 0xc0: case 0xc4: case 0xcc: cmp(n, n->y, rd(n, a)); break; case 0xe0: case 0xe4: case 0xec: cmp(n, n->x, rd(n, a)); break;
    case 0x9c: case 0x9e: n->jam = 2; break;
    default: if (lo == 0x02 || lo == 0x12) { if (mode != 1) { n->jam = 1; n->pc = pc; } } else if (lo == 0x1c) PEN; }
  n->cyc += c; n->dot += 3 * c; }
static void run_to_vbl(NES *n) {
  while (!events(n)) {
    if (h_game && n->pc == 0xaedc) h_game(n);   // 遊戲每幀的主程式入口
    if (n->pc == 0x8057 && !n->nmi && !h_exec) { int k = (next_ev(n) - n->dot + 8) / 9; if (k > 1) { n->cyc += 3 * (k - 1); n->dot += 9 * (k - 1); n->bus = 0x80; continue; } }   // JMP 自己: 直接跳到下個事件
    if (n->jam) { n->dot = n->flen; continue; }
    step(n); } }
static void begin_frame(NES *n) { n->dot -= n->flen; n->flen = 262 * LINE; n->odd ^= 1; n->ev = 0; n->hit = -1; n->late = 0; n->scy = 0; n->vbl = 1; if (n->ctrl & 0x80) n->nmi = 1; n->frame++; n->polls = 0; }
static void nes_reset(NES *n) { n->pc = PRG[0x7ffc] | PRG[0x7ffd] << 8; n->s -= 3; n->p |= 4; n->ctrl = n->mask = n->w = n->nmi = n->jam = 0; n->t = 0; n->fx = 0; n->odd = 0; }
static void nes_power(NES *n) { memset(n, 0, sizeof *n); n->p = 0x24; n->flen = 262 * LINE; n->ev = 1; n->hit = -1; n->dot = D_VIS; nes_reset(n); run_to_vbl(n); }
static void nes_frame(NES *n, u8 p1, u8 p2) { begin_frame(n); n->pad[0] = p1; n->pad[1] = p2; run_to_vbl(n); lines(n, 240); }
// 畫面: 256x240 調色盤索引
static void render(const NES *n, u8 *o) {
  static __thread u8 bc[256 * 240]; u16 bg = (n->ctrl & 0x10) ? 0x1000 : 0, sp = (n->ctrl & 8) ? 0x1000 : 0; int sx = ((n->t >> 10 & 1) << 8) + ((n->t & 31) << 3) + n->fx;
  for (int y = 0; y < 240; y++) for (int x = 0; x < 256; x++) {
    int k = 0, q = 0, yy = y, L = n->late; if ((n->mask & 8) && y >= L) { int y = yy - L, wx = (n->sc[yy] + x) & 511, tx = (wx & 255) >> 3, b = (wx >> 8) * 0x400; u16 c = bg + n->nt[b + (y >> 3) * 32 + tx] * 16 + (y & 7); int s = 7 - (wx & 7);
      k = (CHR[c] >> s & 1) | (CHR[c + 8] >> s & 1) << 1; q = n->nt[b + 0x3c0 + (y >> 5) * 8 + (tx >> 2)] >> ((y >> 4 & 1) * 4 + (tx >> 1 & 1) * 2) & 3; }
    bc[y * 256 + x] = k; o[y * 256 + x] = n->pal[k ? q * 4 + k : 0]; }
  if (n->mask & 16) { static __thread u8 cnt[256], ok[64]; memset(cnt, 0, 256); for (int i = 0; i < 64; i++) { ok[i] = 0; for (int r = 0; r < 8; r++) { int y = n->oam[i * 4] + 1 + r; if (y < 240 && cnt[y]++ < 8) ok[i] |= 1 << r; } }   // 每線最多 8 個圖塊
   for (int i = 63; i >= 0; i--) { const u8 *s = n->oam + i * 4; for (int r = 0; r < 8; r++) { int y = s[0] + 1 + r; if (y >= 240) break; if (!(ok[i] >> r & 1)) continue; int f = (s[2] & 128) ? 7 - r : r; u8 l = CHR[sp + s[1] * 16 + f], h = CHR[sp + s[1] * 16 + f + 8];
    for (int c = 0; c < 8; c++) { int x = s[3] + c; if (x > 255) break; int b = (s[2] & 64) ? c : 7 - c, k = (l >> b & 1) | (h >> b & 1) << 1; if (k && !((s[2] & 32) && bc[y * 256 + x])) o[y * 256 + x] = n->pal[16 + (s[2] & 3) * 4 + k]; } } } } }
