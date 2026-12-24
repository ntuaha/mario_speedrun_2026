// 從影片反推按鍵：集束搜尋。每幀嘗試按鍵組合、合併相同狀態，在有影格的幀比對畫面，留下差異最少者。
// match ROM video.raw 影格數 輸入檔(已知前綴,每列 "p1 p2" 十六進位) 起始幀 結束幀 集束寬 輸出檔 [L+R=0/1] 環境: SEED
#include "nes.h"
#include <omp.h>
static const u8 MES[64][3] = {{0x66,0x66,0x66},{0,0x2a,0x88},{0x14,0x12,0xa7},{0x3b,0,0xa4},{0x5c,0,0x7e},{0x6e,0,0x40},{0x6c,6,0},{0x56,0x1d,0},{0x33,0x35,0},{0xb,0x48,0},{0,0x52,0},{0,0x4f,8},{0,0x40,0x4d},{0},{0},{0},
{0xad,0xad,0xad},{0x15,0x5f,0xd9},{0x42,0x40,0xff},{0x75,0x27,0xfe},{0xa0,0x1a,0xcc},{0xb7,0x1e,0x7b},{0xb5,0x31,0x20},{0x99,0x4e,0},{0x6b,0x6d,0},{0x38,0x87,0},{0xc,0x93,0},{0,0x8f,0x32},{0,0x7c,0x8d},{0},{0},{0},
{0xff,0xfe,0xff},{0x64,0xb0,0xff},{0x92,0x90,0xff},{0xc6,0x76,0xff},{0xf3,0x6a,0xff},{0xfe,0x6e,0xcc},{0xfe,0x81,0x70},{0xea,0x9e,0x22},{0xbc,0xbe,0},{0x88,0xd8,0},{0x5c,0xe4,0x30},{0x45,0xe0,0x82},{0x48,0xcd,0xde},{0x4f,0x4f,0x4f},{0},{0},
{0xff,0xfe,0xff},{0xc0,0xdf,0xff},{0xd3,0xd2,0xff},{0xe8,0xc8,0xff},{0xfb,0xc2,0xff},{0xfe,0xc4,0xea},{0xfe,0xcc,0xc5},{0xf7,0xd8,0xa5},{0xe4,0xe5,0x94},{0xcf,0xef,0x96},{0xbd,0xf4,0xab},{0xb3,0xf3,0xcc},{0xb5,0xeb,0xf2},{0xb8,0xb8,0xb8},{0},{0}};
#define VF(v) ((int)(33 + 1.0016472 * (v) + .5))
typedef struct { NES n; float cost; int hist; u8 last; uint64_t h; } St;
typedef struct { int par; u8 in; } H;   // 歷史樹
static u8 *V; static int NV;
static int vcost(const NES *n, const u8 *v) { static __thread u8 o[61440]; render(n, o); int s = 0; for (int i = 0; i < 59392; i++) { const u8 *c = MES[o[i]]; int d = abs(c[0] - v[3 * i]) + abs(c[1] - v[3 * i + 1]) + abs(c[2] - v[3 * i + 2]); s += d > 150; } return s; }
static uint64_t hash(const NES *n) { uint64_t h = 1469598103934665603ull; for (int i = 8; i < 0x800; i++) { if ((i >= 0x200 && i < 0x300) || i == 0x6ff || i == 0x700 || (i >= 0x4ac && i <= 0x4c7) || (!PADK && ((i >= 0x0a && i <= 0x0c) || i == 0x6fc || i == 0x6fd)) || (!PADK &&  (i == 0x74a || i == 0x74b)) || (i >= 0x100 && i < 0x200)) continue; h = (h ^ n->ram[i]) * 1099511628211ull; } return h ^ (uint64_t)n->pc << 48; }
static int cc(const void *a, const void *b) { const St *x = *(St *const *)a, *y = *(St *const *)b; return x->cost < y->cost ? -1 : x->cost > y->cost ? 1 : x->h < y->h ? -1 : x->h > y->h; }
static u8 *PR2;
static void save(const char *fn, u8 *pre, H *hist, int h, int f1) { for (int i = 0; h >= 0; h = hist[h].par, i++) pre[f1 - i] = hist[h].in; FILE *f = fopen(fn, "w"); for (int i = 0; i <= f1; i++) fprintf(f, "%02x %02x\n", pre[i], PR2[i]); fclose(f); }
int main(int c, char **v) {
  nes_load(v[1]); NV = atoi(v[3]); V = malloc((size_t)NV * 184320); FILE *f = fopen(v[2], "rb"); if (fread(V, 184320, NV, f) != NV) return 1; fclose(f);
  int f0 = atoi(v[5]), f1 = atoi(v[6]), B = atoi(v[7]), lr = c > 9 ? atoi(v[9]) : 0;
  u8 A[40]; int nA = 0; static const u8 dir[] = {0, 1, 2, 4, 3, 5, 6, 8}; int nd = lr ? 8 : 4; for (int d = 0; d < nd; d++) for (int b = 0; b < 4; b++) if (nA < 24 || lr) { if (nA == 24) break; A[nA++] = dir[d] | b << 6; }
  if (getenv("ST")) { A[nA++] = 0x10; A[nA++] = 0x11; A[nA++] = 0x12; A[nA++] = 0x50; A[nA++] = 0x52; A[nA++] = 0x51; A[nA++] = 0x53; A[nA++] = 0x13; } St *cur = calloc(B, sizeof(St)), *nx = malloc((size_t)B * nA * sizeof(St)); St **p = malloc((size_t)B * nA * sizeof(St *)), *tmp = malloc((size_t)B * sizeof(St)); H *hist = malloc(sizeof(H) * (size_t)B * (f1 - f0 + 2)); int nh = 0;
  size_t hs = 1; while (hs < (size_t)B * nA * 2) hs <<= 1; int *tab = malloc(hs * sizeof(int));
  u8 *pre = calloc(f1 + 2, 1), *pr2 = PR2 = calloc(f1 + 2, 1); { FILE *g = fopen(v[4], "r"); int i = 0; unsigned a, b; while (fscanf(g, "%x %x", &a, &b) == 2 && i <= f1) { pr2[i] = b; pre[i++] = a; } fclose(g); }
  nes_power(&cur[0].n); for (int i = 2; i < f0; i++) nes_frame(&cur[0].n, pre[i], pr2[i]);
  cur[0].hist = -1; int nc = 1; 
  for (int fr = f0; fr <= f1; fr++) {
    #pragma omp parallel for schedule(dynamic, 16)
    for (int k = 0; k < nc * nA; k++) { St *s = nx + k; s->n = cur[k / nA].n; s->cost = cur[k / nA].cost; { u8 q = cur[k / nA].last, z = A[k % nA]; s->cost += CH * __builtin_popcount(q ^ z) + ((z & 3) == 3 ? CH : 0) + ((z & 4) ? CH : 0); s->last = z; } nes_frame(&s->n, A[k % nA], 0); s->h = hash(&s->n); s->hist = k; }
    memset(tab, -1, hs * sizeof(int)); int m = 0;
    for (int k = 0; k < nc * nA; k++) { size_t q = nx[k].h & (hs - 1); while (tab[q] >= 0 && nx[tab[q]].h != nx[k].h) q = (q + 1) & (hs - 1); if (tab[q] >= 0) { if (nx[k].cost < nx[tab[q]].cost) { p[0] = p[0]; int o = tab[q]; for (int z = 0; z < 0; z++); nx[o].cost = nx[k].cost; nx[o].hist = nx[k].hist; nx[o].last = nx[k].last; } } else { tab[q] = k; p[m++] = nx + k; } }
    int vf = (int)((fr - 33) / 1.0016472 + .5), has = vf < NV && VF(vf) == fr; float mn = 1e9;
    if (has) {
      #pragma omp parallel for schedule(dynamic, 16)
      for (int k = 0; k < m; k++) p[k]->cost += vcost(&p[k]->n, V + (size_t)vf * 184320); }
    qsort(p, m, sizeof *p, cc); { static uint64_t *kt; if (!kt) kt = malloc((1 << 22) * 8); memset(kt, 0, (1 << 22) * 8); int w = 0; float lm = p[0]->cost + MARG;   // 每組 (位置、速度、次像素、計時) 只留最便宜的 QUOTA 個
      for (int k = 0; k < m && w < B && p[k]->cost <= lm; k++) { const u8 *r = p[k]->n.ram; static const u16 ky[] = {PADK ? 0x6fc : 0x776, PADK ? 0x0a : 0x777, PADK ? 0x0c : 0x777, PADK ? 0x3ce : 0x777,  0x0e, 0x770, 0x772, 0x75f, 0x6de, 0x704, 0x747, 0x79f, 0x86, 0x6d, 0x400, 0x57, 0xce, 0x9f, 0x416, 0x433, 0x0d, 0x1d, 0x33, 0x45, 0x781, 0x782, 0x783, 0x71c, 0x24, 0x25, 0x8d, 0x8e, 0xd5, 0xd6, 0x3a, 0x3b, 0x6ce, 0x711, 0x754, 0x714}; uint64_t z = r[0x705] >> KS; for (int q = 0; q < sizeof ky / 2; q++) z = (z ^ r[ky[q]]) * 1099511628211ull; z ^= z >> 29; z |= 1;
        int c2 = 0; size_t h = z & ((1 << 22) - 1); while (kt[h]) { if (kt[h] == z && ++c2 >= QUOTA) break; h = (h + 1) & ((1 << 22) - 1); } if (c2 >= QUOTA) continue; kt[h] = z; p[w++] = p[k]; } m = w; }
    int keep = m < B ? m : B; { float lim = p[0]->cost + MARG; while (keep > 1 && p[keep - 1]->cost > lim) keep--; }
    for (int k = 0; k < keep; k++) { int o = p[k]->hist; hist[nh + k] = (H){cur[o / nA].hist, A[o % nA]}; }
    #pragma omp parallel for
    for (int k = 0; k < keep; k++) { tmp[k] = *p[k]; tmp[k].hist = nh + k; }
    nh += keep; St *t = cur; cur = tmp; tmp = t; nc = keep; mn = cur[0].cost;
    if (getenv("DV") && fr == atoi(getenv("DV"))) { for (int a = 0; a < 2048; a++) { int cn[256] = {0}, d = 0; for (int k = 0; k < nc; k++) d += !cn[cur[k].n.ram[a]]++; if (d > 1) printf("$%03x:%d ", a, d); } printf("\n"); return 0; }
    if (has && (vf % EVERY == 0 || fr >= f1 - 1)) { static float last; const u8 *r = cur[0].n.ram; printf("幀 %d 影格 %d 狀態 %d 累計差異 %.0f (+%.0f) 末位 %.0f | %d-%d x %d y %d\n", fr, vf, m, mn, mn - last, cur[nc - 1].cost, r[0x75f] + 1, r[0x75c] + 1, r[0x6d] * 256 + r[0x86], r[0xce]); if (mn - last > 1500) { printf("脫節，停止\n"); save(v[8], pre, hist, cur[0].hist, fr); return 3; } last = mn; fflush(stdout); }
  }
  save(v[8], pre, hist, cur[0].hist, f1); }
