// Which picture tile does each pixel come from? Used to work out the cartridge's own graphics. cc -O2 -shared -fPIC -w -o rig/libsrc.so rig/src.c
#include "../emu/nes.h"
// bg, sp: tile*64 + row*8 + column (sp = 65535 when no single sprite in front covers the pixel); bq, sq: palette 0-3; n: sprites covering the pixel
void S_src(const NES *n, u16 *bg, u8 *bq, u16 *sp, u8 *sq, u8 *cnt) {
  int B = (n->ctrl & 16) ? 256 : 0, P = (n->ctrl & 8) ? 256 : 0; memset(cnt, 0, 61440); memset(sp, 255, 122880);
  for (int y = 0; y < 240; y++) for (int x = 0; x < 256; x++) { int i = y * 256 + x, L = n->late; if (!(n->mask & 8) || y < L) { bg[i] = 65535; bq[i] = 0; continue; }
    int Y = y - L, w = (n->sc[y] + x) & 511, t = (w & 255) >> 3, b = (w >> 8) * 0x400; bg[i] = (B + n->nt[b + (Y >> 3) * 32 + t]) * 64 + (Y & 7) * 8 + (w & 7); bq[i] = n->nt[b + 0x3c0 + (Y >> 5) * 8 + (t >> 2)] >> ((Y >> 4 & 1) * 4 + (t >> 1 & 1) * 2) & 3; }
  if (n->mask & 16) for (int k = 0; k < 64; k++) { const u8 *s = n->oam + k * 4; for (int r = 0; r < 8; r++) for (int c = 0; c < 8; c++) { int y = s[0] + 1 + r, x = s[3] + c; if (y > 239 || x > 255) continue; int i = y * 256 + x; cnt[i]++;
    if (s[2] & 32) cnt[i] = 9; sp[i] = (P + s[1]) * 64 + ((s[2] & 128) ? 7 - r : r) * 8 + ((s[2] & 64) ? 7 - c : c); sq[i] = s[2] & 3; } } }
// Cost change of giving a tile dot each of its 4 values. cur: palette number drawn now, r: what is left over (already blurred), col: colour of each palette number
void S_cost(const u16 *bg, const u8 *bq, const u16 *sp, const u8 *sq, const u8 *cnt, const u8 *ok, const u8 *pal, const u8 *v, const u8 *cur, const float *r, const float *col, float s2, double *J, double *seen) {
  for (int i = 0; i < 61440; i++) { if (!ok[i] || cnt[i] > 1) continue; int s = cnt[i] == 1, id = s ? sp[i] : bg[i]; if (id == 65535) continue; int bv = bg[i] == 65535 ? 0 : v[bg[i]], bc = pal[bv ? bq[i] * 4 + bv : 0]; seen[id]++;
    for (int u = 0; u < 4; u++) { int p = s ? (u ? pal[16 + sq[i] * 4 + u] : bc) : pal[u ? bq[i] * 4 + u : 0]; const float *a = col + p * 3, *b = col + cur[i] * 3; float x = 0, y = 0; for (int c = 0; c < 3; c++) { float d = a[c] - b[c]; x += d * r[i * 3 + c]; y += d * d; } J[id * 4 + u] += -2 * x + s2 * y; } } }
