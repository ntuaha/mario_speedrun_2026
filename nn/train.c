// 訓練一個單層感知器玩 1-1。 ./train ROM 按鍵前段.txt 代數 種子 [起始網路]
// 輸入: NP 個「前方某格是不是實心」、敵人是否在前方 T 像素內 (每隻各加一次)、正在上升、在空中。輸出: 總和 < 0 → 按 A。永遠按 右+B。
// 演化法: 每代突變，留下在 NV 種開始時機平均走最遠的。
#include "../emu/nes.h"
#include <omp.h>
#define NP 4
#define NV 8
typedef struct { u8 dx[NP], row[NP]; int8_t w[NP]; u8 T; int8_t we, wr, wa, b; } G;
static NES ST[64];
static int pol(const u8 *r, const G *g) {
  int s = g->b; for (int i = 0; i < NP; i++) { int x = r[0x86] + g->dx[i], c = (((r[0x6d] + (x >> 8)) & 1) << 4) | ((x & 255) >> 4); if (r[0x500 + (c >> 4) * 0xd0 + g->row[i] * 16 + (c & 15)]) s += g->w[i]; }
  for (int k = 0; k < 5; k++) if (r[0xf + k]) { int d = (r[0x6e + k] * 256 + r[0x87 + k]) - (r[0x6d] * 256 + r[0x86]); if (d >= 0 && d < g->T) s += g->we; }
  if (r[0x9f] & 0x80) s += g->wr; if (r[0x1d]) s += g->wa; return (int8_t)s < 0; }
static double play(const G *g, int v, int *frames, int *win) {
  NES n = ST[v]; int best = 0, stuck = 0; *win = 0;
  for (int f = 0; f < 3000; f++) { u8 *r = n.ram; nes_frame(&n, pol(r, g) ? 0xC1 : 0x41, 0); *frames = f;
    int x = r[0x6d] * 256 + r[0x86]; if (r[0x772] == 3 && r[0xe] == 8) { if (x > best) best = x, stuck = 0; else if (++stuck > 150) break; }
    if (n.jam || r[0xe] == 0xb || r[0xb5] > 1 || r[0x1d] == 0 && r[0xe] == 6) break;
    if (r[0xe] == 4) { *win = 1; break; } }
  return best + (*win ? 1000 - *frames * .2 : 0); }
static uint64_t R; static uint32_t rnd() { R ^= R << 13; R ^= R >> 7; R ^= R << 17; return R >> 16; }
static int cl(int v) { return v > 100 ? 100 : v < -100 ? -100 : v; }
static void mut(G *g) { int k = 1 + rnd() % 4; while (k--) switch (rnd() % 9) {
    case 0: g->dx[rnd() % NP] = rnd() % 112; break; case 1: { int i = rnd() % NP; int q = g->dx[i] + (int)(rnd() % 17) - 8; g->dx[i] = q < 0 ? 0 : q > 127 ? 127 : q; break; }
    case 2: g->row[rnd() % NP] = 5 + rnd() % 8; break; case 3: case 4: { int i = rnd() % NP; g->w[i] = cl(g->w[i] + (int)(rnd() % 41) - 20); break; }
    case 5: g->T = 8 + rnd() % 80; break; case 6: g->we = cl(g->we + (int)(rnd() % 41) - 20); break; case 7: g->b = cl(g->b + (int)(rnd() % 31) - 15); break; case 8: if (rnd() & 1) g->wr = cl(g->wr + (int)(rnd() % 41) - 20); else g->wa = cl(g->wa + (int)(rnd() % 41) - 20); }
  int s = abs(g->b) + abs(g->wr) + abs(g->wa) + 2 * abs(g->we); for (int i = 0; i < NP; i++) s += abs(g->w[i]);   // 最大可能總和不超過 8 位元
  if (s > 120) { double q = 120. / s; g->b *= q; g->wr *= q; g->wa *= q; g->we *= q; for (int i = 0; i < NP; i++) g->w[i] *= q; } }
static void show(const G *g) { for (int i = 0; i < NP; i++) printf("%d %d %d  ", g->dx[i], g->row[i], g->w[i]); printf("| T%d e%d r%d a%d b%d\n", g->T, g->we, g->wr, g->wa, g->b); }
int main(int c, char **v) { if (nes_load(v[1])) return 1; NES n; nes_power(&n); FILE *f = fopen(v[2], "r"); unsigned a, b; int k = 0;
  while (fscanf(f, "%x %x", &a, &b) == 2 && k < 100) { if (k++ >= 2) nes_frame(&n, a, b); }     // 正常按 Start 進 1-1
  while (n.ram[0x772] != 3 || n.ram[0xe] != 8) nes_frame(&n, 0, 0);
  for (int i = 0; i < 64; i++) { ST[i] = n; nes_frame(&n, 0, 0); if (i % 3 == 0) nes_frame(&n, 0, 0);     // 不同時機開始
    if (i >= 4) { uint32_t q = i * 2654435761u; for (int k = 0; k < 10 + i; k++) { if (k % 9 == 0) q = q * 1103515245u + 12345; nes_frame(&ST[i], (q >> 16 & 3) == 3 ? 2 : 1 | (q >> 18 & 1) << 6 | ((q >> 19 & 3) == 0 && k % 9 < 6) << 7, 0); } } }   // 前 4 個正常，其他先亂動 14–73 幀
  if (!strcmp(v[3], "eval")) { G g; int x[17]; for (int i = 0; i < 17; i++) x[i] = atoi(v[4 + i]); for (int i = 0; i < NP; i++) g.dx[i] = x[i * 3], g.row[i] = x[i * 3 + 1], g.w[i] = x[i * 3 + 2]; g.T = x[12]; g.we = x[13]; g.wr = x[14]; g.wa = x[15]; g.b = x[16];
    const char *nm[] = {"完整", "沒有敵人輸入", "沒有上升", "沒有空中", "沒有地圖1", "沒有地圖2", "沒有地圖3", "沒有地圖4"}; for (int t = 0; t < 8; t++) { G q = g; if (t == 1) q.we = 0; if (t == 2) q.wr = 0; if (t == 3) q.wa = 0; if (t > 3) q.w[t - 4] = 0; int ok = 0, fr, wi; for (int i = 0; i < 64; i++) { play(&q, i, &fr, &wi); ok += wi; } printf("%s: 64 種開局過關 %d\n", nm[t], ok); } return 0; }
  int gen = atoi(v[3]); R = 88172645463325252ull * (2 * atoi(v[4]) + 1); enum { M = 256, E = 24 }; static G P[M]; static double S[M]; static int W[M];
  for (int i = 0; i < M; i++) { memset(&P[i], 0, sizeof(G)); P[i].T = 30; for (int q = 0; q < NP; q++) P[i].dx[q] = rnd() % 100, P[i].row[q] = 5 + rnd() % 8; for (int q = 0; q < 12; q++) mut(&P[i]); }
  for (int t = 0; t < gen; t++) {
#pragma omp parallel for schedule(dynamic)
    for (int i = 0; i < M; i++) { double s = 0; int w = 0; for (int q = 0; q < NV; q++) { int fr, wi; s += play(&P[i], (q * 7 + (q > 3 ? t : 0)) % 32, &fr, &wi); w += wi; } S[i] = s / NV; W[i] = w; }
    for (int i = 0; i < E; i++) { int m = i; for (int j = i; j < M; j++) if (S[j] > S[m]) m = j; G g = P[i]; P[i] = P[m]; P[m] = g; double s = S[i]; S[i] = S[m]; S[m] = s; int w = W[i]; W[i] = W[m]; W[m] = w; }
    if (t % 10 == 0 || t == gen - 1 || W[0] == NV) { printf("%d %.0f win%d/%d  ", t, S[0], W[0], NV); show(&P[0]); fflush(stdout); }
    if (W[0] == NV) { int ok = 0; for (int q = 0; q < 64; q++) { int fr, wi; play(&P[0], q, &fr, &wi); ok += wi; } printf("  64 種時機過關 %d\n", ok); if (ok >= 62) break; }
    for (int i = E; i < M; i++) { P[i] = P[rnd() % E]; if (rnd() % 4 == 0) { G *o = &P[rnd() % E]; int q = rnd() % NP; P[i].dx[q] = o->dx[q]; P[i].row[q] = o->row[q]; P[i].w[q] = o->w[q]; } mut(&P[i]); } }
}
