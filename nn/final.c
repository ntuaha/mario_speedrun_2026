// 正式版訓練: 起點是「從開機到這個場地收完資料」的按鍵檔，不改記憶體選關。輸入輸出和 rt.py 的遊戲內程式完全一致。
// ./final ROM 前段按鍵.txt 場地 代數 種子 起始網路|- 輸出檔   代數 0 = 追蹤  <0 = 刪減
// 場地: 11 41 81 82 83 過關; 12 傳送到 4-1; 42 爬藤蔓; 43 傳送到 8-1; 84 各房間 (進到更後面的房間或碰到斧頭); 99 自動走路
#include "nes_r.h"
#include <omp.h>
#define NP 10
#define NE 3
#define NX 8
#define NI (NP + NE + NX + 4)
#define NO 5
typedef struct { u8 dx[NP], row[NP], ex[NE], ew[NE], ey[NE], eh[NE], xa[NX], xw[NX], yt; int8_t w[NO][NI]; } G;   // 權重 -127..127，總和用 16 位元
static int SOL(int m) { return m != 0 && m != 0xc2; }
static void feat(const u8 *r, const G *g, u8 *f) {
  for (int i = 0; i < NP; i++) { int x = r[0x86] + g->dx[i], c = (((r[0x6d] + (x >> 8)) & 1) << 4) | ((x & 255) >> 4); f[i] = SOL(r[0x500 + (c >> 4) * 0xd0 + g->row[i] * 16 + (c & 15)]); }
  int px = r[0x6d] * 256 + r[0x86]; for (int e = 0; e < NE; e++) { f[NP + e] = 0; for (int k = 0; k < 6; k++) if (r[0xf + k]) { if ((u8)(r[0x87 + k] - r[0x86] - g->ex[e] + 32) < g->ew[e] && (g->eh[e] == 255 || (u8)(r[0xcf + k] - r[0xce] - g->ey[e] + 128) < g->eh[e])) f[NP + e] = 1; } }
  int lw = r[0xce] >= 96; for (int i = 0; i < NX; i++) { int q = g->xw[i] >> 6; f[NP + NE + i] = (u8)((px >> 4) - g->xa[i]) < (g->xw[i] & 63) && (!q || q == (lw ? 1 : 2)); }   // 1: 只在低處  2: 只在高處
  f[NI - 4] = r[0xce] >= g->yt; f[NI - 3] = r[0x9f] >> 7; f[NI - 2] = r[0x1d] != 0; f[NI - 1] = 1; }
static int pol(const u8 *r, const G *g) { u8 f[NI]; feat(r, g, f); int s[NO] = {0}; for (int o = 0; o < NO; o++) { for (int i = 0; i < NI; i++) if (f[i]) s[o] -= g->w[o][i]; s[o] = (int8_t)s[o] < 0; }
  return 0x40 | (s[0] ? 0x80 : 0) | (s[1] ? 0 : 1) | (s[2] ? 4 : 0) | (s[3] ? 2 : 0) | (s[4] ? 8 : 0); }   // 每個輸出直接對一個鍵；左右、上下同按就照遊戲的反應
static void used(const G *g, int *nz, int *cost) { int c = 0, z = 0, ty = 0, out = 0; for (int k = 0; k < NI - 1; k++) { int u = 0; for (int o = 0; o < NO; o++) if (g->w[o][k]) u++, out |= 1 << o; if (!u) continue; z += u; int t = k < NP ? 0 : k < NP + NE ? 1 : k < NP + NE + NX ? 2 : 3 + k - (NI - 4); ty |= 1 << t; if (t == 2 && g->xw[k - NP - NE] >> 6) ty |= 64; if (t == 1 && g->eh[k - NP] != 255) ty |= 128; c += u + (int[]){2, 3, 3, 2, 1, 1}[t]; }
  if (ty & 128) for (int e = 0; e < NE; e++) for (int o = 0; o < NO; o++) if (g->w[o][NP + e]) { c += 2; break; }
  c -= !(ty & 128) && ty & 2 ? 18 : 0;
  c += (ty & 1) * 35 + (ty >> 1 & 1) * 55 + (ty >> 2 & 1) * 38 + (ty >> 6 & 1) * 22 + (ty >> 3 & 1) * 10 + (ty >> 4 & 1) * 9 + (ty >> 5 & 1) * 10 + 60 + (out & ~1 ? 60 : 0); *nz = z; *cost = c; }
static __thread const G *cur; static __thread int gon;
static void hgame(NES *n) {      // 和遊戲內的掛鉤同一個時間點: 算網路、寫 $06FC，並扣掉它花的 CPU 時間 (由 cyc.py 量測後迴歸)
  int cy = 40; if (n->ram[0x772] == 3 && gon) { u8 f[NI]; int en = 0; const G *g = cur; n->ram[0x6fc] = pol(n->ram, g); feat(n->ram, g, f); for (int k = 0; k < 6; k++) en += n->ram[0xf + k] != 0;
    int ey = 0, fl = 0; for (int k = 0; k < NP + NE + NX; k++) for (int o = 0; o < NO; o++) if (g->w[o][k]) { if (k >= NP + NE) fl |= g->xw[k - NP - NE] >> 6; else if (k >= NP) ey |= g->eh[k - NP] != 255; }
    double c = 86.5; for (int k = 0; k < NI - 1; k++) { int u = 0; for (int o = 0; o < NO; o++) u += g->w[o][k] != 0; if (!u) continue; c += u * (f[k] ? 61 : 36.4);
      if (k < NP) c += f[k] ? 131 : 138; else if (k < NP + NE) c += f[k] ? 125 + 30 * ey : 127 + 30 * ey + (37 - 5 * ey) * en; else if (k < NP + NE + NX) c += f[k] ? 140 - 13 * fl : 115 + 23 * fl; else c += k == NI - 4 ? 93 : k == NI - 3 ? 82 : 90; } cy += c; }
  n->cyc += cy; n->dot += 3 * cy; }
static NES ST[16]; static int LV, goalw; static long FR;
static int TR; static __thread int DX; typedef struct { NES n; int best, stuck, sub, on, hb, vine, climb, wat, ytop, f, ph; double extra; } PS;
static void ps0(PS *p, int v) { memset(p, 0, sizeof *p); p->n = ST[v]; p->on = 1; p->ytop = 999; }
static double run(PS *p, const G *g, int stop, int *win) {
#define n (p->n)
#define best p->best
#define stuck p->stuck
#define sub p->sub
#define on p->on
#define hb p->hb
#define vine p->vine
#define climb p->climb
#define wat p->wat
#define ytop p->ytop
#define extra p->extra
  int f, w0 = ST[0].ram[0x75f], l0 = ST[0].ram[0x75c], x0 = ST[0].ram[0x6d] * 256 + ST[0].ram[0x86], ar0 = ST[0].ram[0x750] & 0x7f, f0 = p->f; *win = 0; cur = g; gon = 1; h_game = hgame;
  for (f = f0; f < 9000; f++) { p->f = f; if (f == stop) { h_game = 0; return 0; } u8 *r = n.ram; nes_frame(&n, 0, 0); int x = r[0x6d] * 256 + r[0x86];
    if (TR) { static FILE *tf; if (!tf && getenv("TRF")) tf = fopen(getenv("TRF"), "w"); if (tf) fprintf(tf, "%d %d %d %d %d %d %d\n", x, r[0xce], r[0x6fc], r[0xe], r[9], r[0x7a7], r[0x57]), fflush(tf); }
    if (TR) { static int k0 = -1; int k = r[0x770] << 24 | r[0x772] << 20 | r[0xe] << 12 | r[0x75f] << 8 | r[0x750]; if (k != k0 || f % 200 == 0) printf("幀%d 模式%d/%d 動作%d 世界%d-%d 區域%02x x=%d y=%d 狀態%d 命%d\n", f, r[0x770], r[0x772], r[0xe], r[0x75f] + 1, r[0x75c] + 1, r[0x750], x, r[0xce], r[0x1d], r[0x75a]); k0 = k; }
    if (n.jam) break; if (r[0x770] != 1) { *win = r[0x770] == 2 && LV == 84; break; }
    if (r[0x75f] != w0) { *win = r[0x75f] == goalw && (LV == 12 || LV == 43); break; } if (r[0x75c] != l0) { *win = goalw == w0 && LV != 84; break; }
    if (r[0xe] == 0xb || r[0x75a] != ST[0].ram[0x75a] || r[0xb5] > 1 && r[0x772] == 3 && r[0xe] == 8) break;
    if (r[0x772] != 3) { on = 0; if (LV == 99) { *win = 1; break; } if (LV == 42) { *win = climb; if (climb) extra += 3000; break; } if (LV != 84) break; if (++stuck > 900) break; continue; }
    if (!on) { int ar = r[0x750] & 0x7f; if (r[0xe] != 7 && x == 0) continue; *win = ar != ar0 || x > x0 + 256 && x > best - 64; if (TR) printf("到 區域%02x x=%d\n", ar, x); if (ar0 == 2 && x < 4000) *win = 0; if (!*win) extra -= 1500; break; }
    if (r[0xe] != 8) { if (LV == 42 && r[0x1d] == 3 && !climb) climb = 1, extra += 800; if (++stuck > 900) break; continue; }
    if (LV == 42 && !climb) { if (x > 71 * 16) break; if (x > 55 * 16) { int k = (r[0x500 + 0 * 0xd0 + 0] , 0); static const u8 hc[4][2] = {{62, 6}, {63, 5}, {64, 6}, {66, 7}}; for (int i = 0; i < 4; i++) { int c = hc[i][0] & 31; k += r[0x500 + (c >> 4) * 0xd0 + hc[i][1] * 16 + (c & 15)] == 0xc4; } if (k > hb) extra += 500 * (k - hb), hb = k, stuck = 0; if (r[0x398] && !vine) vine = 1, extra += 2000, stuck = 0; if (hb && r[0x1d] == 0 && r[0xce] < ytop && r[0xce] > 32) { if (ytop < 999) extra += (ytop - r[0xce]) * 3; ytop = r[0xce]; stuck = 0; } } }
    if (LV == 42 && r[0x1d] == 3 && !climb) climb = 1, extra += 800;
    if (LV == 12 && x > 2200 && r[0x1d] == 0 && r[0xb5] == 1 && r[0xce] < ytop) { if (ytop == 999) ytop = 176; if (r[0xce] < ytop) extra += (ytop - r[0xce]) * 5, ytop = r[0xce], stuck = 0; }   // 引導: 站得越高越好 (傳送區在天花板上面)
    if (LV == 43) {   // 傳送區: 走過屋頂、從右邊 (x≈970) 掉下去、往左走到第一根水管 (x=800)
      if (!p->ph && x > 950 && x < 992 && r[0xb5] == 1 && r[0xce] > 60) p->ph = 1, extra += 1500, best = 0, stuck = 0; if (p->ph) { if (x >= 797 && x <= 818 && r[0x1d] == 0 && r[0xce] <= 130) { if (wat < 1) wat = 1, extra += 300; if (x >= 802 && x <= 812 && wat < 2) wat = 2, extra += 100; if (r[0xb] & 4 && wat < 3) wat = 3, extra += 50; } x = x < 797 ? 203 : 1000 - x; } else if (x > 975) x = 975; }
    DX = x; if (x > best) best = x, stuck = 0; else if (++stuck > (LV == 42 ? 500 : LV == 43 && p->ph ? 180 : 330)) break;
    if ((r[0xe] == 4 || r[0xe] == 5) && goalw == w0) { *win = 1; break; } }
#pragma omp atomic
  FR += f - f0; h_game = 0;
  return extra + best + (*win ? 4000 - f * .3 : 0);
#undef n
#undef best
#undef stuck
#undef sub
#undef on
#undef hb
#undef vine
#undef climb
#undef wat
#undef ytop
#undef extra
}
static double play(const G *g, int v, int *win) { PS p; ps0(&p, v); return run(&p, g, -1, win); }
static int FM;     // 不准用的東西: 位元 0–4 輸出、5 敵人、6 敵人上下範圍、7 位置的高低條件、8 高度、9 位置
static void lim(G *g) { if (!FM) return; for (int o = 0; o < NO; o++) for (int k = 0; k < NI; k++) if (FM >> o & 1 && o || FM >> 5 & 1 && k >= NP && k < NP + NE || FM >> 9 & 1 && k >= NP + NE && k < NP + NE + NX || FM >> 8 & 1 && k == NI - 4) g->w[o][k] = 0; if (FM >> 6 & 1) for (int e = 0; e < NE; e++) g->eh[e] = 255; if (FM >> 7 & 1) for (int i = 0; i < NX; i++) g->xw[i] &= 63; }
static uint64_t R; static uint32_t rnd() { R ^= R << 13; R ^= R >> 7; R ^= R << 17; return R >> 16; }
static int cl(int v, int a, int b) { return v < a ? a : v > b ? b : v; }
static void mut(G *g) { int k = 1 + rnd() % 5; while (k--) { int o = rnd() % 11, i; if (o < 2) { i = rnd() % NP; g->dx[i] = rnd() & 1 ? rnd() % 128 : cl(g->dx[i] + (int)(rnd() % 33) - 16, 0, 127); } else if (o == 2) g->row[rnd() % NP] = rnd() % 13;
    else if (o == 3) { i = rnd() % NE; switch (rnd() % 4) { case 0: g->ex[i] = rnd() % 128; break; case 1: g->ew[i] = 8 + rnd() % 64; break; case 2: g->ey[i] = 64 + rnd() % 128; break; default: g->eh[i] = 8 + rnd() % 120; } }
    else if (o == 4) { i = rnd() % NX; if (rnd() & 1) g->xa[i] = rnd() % 3 ? cl(g->xa[i] + (int)(rnd() % 9) - 4, 0, 255) : rnd(); else g->xw[i] = 1 + rnd() % (rnd() & 1 ? 8 : 40); }
    else { i = rnd() % 12; int q = i < 6 ? 0 : i < 8 ? 1 : i < 10 ? 2 : i < 11 ? 3 : 4; i = rnd() % NI; g->w[q][i] = rnd() % 5 ? cl(g->w[q][i] + (int)(rnd() % 9) - 4, -15, 16) : 0; } } }
static void show(const G *g) { const u8 *p = (const u8 *)g; for (unsigned i = 0; i < sizeof *g; i++) printf("%02x", p[i]); puts(""); }
static void rdg(const char *h, G *g) { for (unsigned q = 0; q < sizeof(G); q++) { unsigned z = 0; sscanf(h + 2 * q, "%2x", &z); ((u8 *)g)[q] = z; } }
#define KEEP(a) ((a) >= 0xf0 && (a) < 0x100 || (a) >= 0x13a && (a) < 0x200)   // 音效、網路本體、常駐程式與堆疊
static u8 WR[0x800], RD[0x800]; static void hwf(NES *n, u16 pc, u16 a, u8 o, u8 v) { if (n->ram[0x772] == 3) { h_rd = RD; if (a < 0x2000) WR[a & 0x7ff] = 1; } else h_rd = 0; }
static int room(void) { int u = 88; for (int i = 0x10; i < 0x800; i++) { if (WR[i] || RD[i] || KEEP(i)) continue; int j = i; while (j < 0x7ff && !WR[j + 1] && !RD[j + 1] && !KEEP(j + 1)) j++; if (j - i >= 9) u += j - i + 1 - 4; i = j; } return u; }   // 扣掉每塊尾端 JMP 和零頭
static void save(const char *fn, const G *g) {     // 驗證、記錄閒置記憶體，寫出 網路 + 空地
  int wi, nz, co; memset(WR, 0, 0x800); memset(RD, 0, 0x800); h_write = hwf; h_rd = RD; play(g, 0, &wi); h_write = 0; h_rd = 0; used(g, &nz, &co); FILE *f = fopen(fn, "w"); const u8 *p = (const u8 *)g; for (unsigned i = 0; i < sizeof *g; i++) fprintf(f, "%02x", p[i]); fprintf(f, "\n%d", wi);
  for (int i = 0x10; i < 0x800; i++) { if (WR[i] || RD[i] || KEEP(i)) continue; int j = i; while (j < 0x7ff && !WR[j + 1] && !RD[j + 1] && !KEEP(j + 1)) j++; if (j - i >= 8) fprintf(f, " %x-%x", i, j + 1); i = j; } fprintf(f, "\n"); fclose(f); printf("存檔 過關%d 權重%d 估計 %d bytes\n", wi, nz, co); }
static uint64_t cy0, cy1; static void hcy(NES *n, u16 pc, u8 op) { if (pc == 0x13a && !cy0 && n->ram[0x772] == 3) cy0 = n->cyc; if (pc == 0xaedc) cy1 = n->cyc; }
int main(int c, char **v) { if (nes_load(v[1])) return 1; LV = atoi(v[3]); int gen = atoi(v[4]); if (getenv("FM")) FM = atoi(getenv("FM")); R = 88172645463325252ull * (2 * atoi(v[5]) + 1); const char *SG = v[6][0] == '-' ? 0 : v[6], *OUT = v[7];
  static NES n; nes_power(&n); FILE *fi = fopen(v[2], "r"); unsigned ka, kb; int k = 0; while (fscanf(fi, "%x %x", &ka, &kb) == 2) if (k++ >= 2) nes_frame(&n, ka, kb); fclose(fi); u8 *r = n.ram;
  if (getenv("CYC")) { G g; rdg(SG, &g); h_exec = hcy; for (int f = 0; f < 2500 && r[0x772] == 3; f++) { u8 fe[NI]; feat(r, &g, fe); int en = 0; for (int k = 0; k < 6; k++) en += r[0xf + k] != 0; cy0 = cy1 = 0; nes_frame(&n, 0, 0); if (cy0 && cy1 > cy0) { printf("C %d %d", (int)(cy1 - cy0), en); for (int k = 0; k < NI - 1; k++) { int u = 0; for (int o = 0; o < NO; o++) u += g.w[o][k] != 0; printf(" %d", u ? fe[k] ? u : -u : 0); } puts(""); } } return 0; }
  if (r[0x770] != 0x39 || r[0x772] != 3 || r[0x776] & 1) { printf("起點不對 %02x/%d 暫停%d\n", r[0x770], r[0x772], r[0x776]); return 1; } r[0x770] = 1; int w = r[0x75f]; goalw = LV == 12 ? 3 : LV == 43 ? 7 : w;
  printf("場地 %d: 世界 %d-%d 區域 %02x x=%d 幀 %d\n", LV, w + 1, r[0x75c] + 1, r[0x750], r[0x6d] * 256 + r[0x86], k); for (int i = 0; i < 16; i++) { ST[i] = n; nes_frame(&n, 0, 0); }
  enum { M = 384, E = 32 }; static G P[M]; static double S[M]; static int W[M], DD[M];   if (gen < 0) {      // 刪減: 盡量把權重改成 0，仍要過關
    G g; for (unsigned q = 0; q < sizeof(G); q++) { unsigned z; sscanf(SG + 2 * q, "%2x", &z); ((u8 *)&g)[q] = z; } int wi; play(&g, 0, &wi); if (!wi) { puts("起始網路沒過關"); return 1; }
    // 邊微調邊刪: 菁英 EL 個，每輪突變後仍過關的再刪，成本 = 程式 + 資料估計。放得進空地就停
    enum { EL = 24, RP = 96 }; static G el[EL], cand[RP]; static int ec[EL], cc[RP]; int nz, bn; used(&g, &nz, &bn); for (int i = 0; i < EL; i++) el[i] = g, ec[i] = bn; G bg = g; double tt = omp_get_wtime(); int fit = 0;
    for (int rd = 0; omp_get_wtime() - tt < -gen && !fit; rd++) {
#pragma omp parallel for schedule(dynamic)
      for (int rep = 0; rep < RP; rep++) { uint64_t z = 1234567 + rep * 7919 + rd * 1000003ull; 
#define ZR (z = z * 6364136223846793005ull + 1442695040888963407ull, (int)(z >> 40 & 0x7fffff))
        G h = el[ZR % EL]; int ww; if (rd && rep % 4) { G q = h; for (int m = 1 + ZR % 3; m; m--) { int o = ZR % NO, k = ZR % NI; if (ZR % 3 == 0) { int kk = ZR % (NP + NE + NX); if (kk < NP) { q.dx[kk] = ZR % 128; if (ZR & 1) q.row[kk] = ZR % 13; } else if (kk < NP + NE) q.ew[kk - NP] = 8 + ZR % 90, q.eh[kk - NP] = ZR % 3 ? 255 : 20 + ZR % 150; else { q.xw[kk - NP - NE] = q.xw[kk - NP - NE] & 0xc0 | 1 + ZR % 40; if (ZR & 1) q.xw[kk - NP - NE] &= 63; if (ZR & 1) q.xa[kk - NP - NE] += ZR % 5 - 2; } } else if (q.w[o][k] || k == NI - 1 && q.w[o][NI - 1]) q.w[o][k] = cl(q.w[o][k] + ZR % 9 - 4, -15, 16); }
          play(&q, 0, &ww); if (ww) h = q; }
        // 先試整種輸入、整個輸入、整個輸出一起刪，再試單一權重
        int seq[80], ns = 0; for (int i = 0; i < 6 + NI; i++) seq[ns++] = i; for (int i = 1; i < NO; i++) seq[ns++] = 100 + i; for (int i = ns - 1; i; i--) { int j = ZR % (i + 1), t = seq[i]; seq[i] = seq[j]; seq[j] = t; }
        for (int i = 0; i < ns; i++) { G q = h; int a = seq[i], any = 0; for (int o = 0; o < NO; o++) for (int k = 0; k < NI; k++) { int del = a >= 100 ? o == a - 100 : a == 0 ? k >= NP && k < NP + NE : a == 1 ? k >= NP + NE && k < NP + NE + NX : a == 5 ? k >= NI - 4 && k < NI - 1 : a >= 6 && k == a - 6 && k < NI - 1; if (del && q.w[o][k]) q.w[o][k] = 0, any = 1; } if (a == 3) for (int e = 0; e < NE; e++) if (q.eh[e] != 255) q.eh[e] = 255, any = 1; if (a == 2) for (int k = 0; k < NX; k++) if (q.xw[k] >> 6) q.xw[k] &= 63, any = 1; if (!any) continue; play(&q, 0, &ww); if (ww) h = q; }
        int ord[NO * NI]; for (int i = 0; i < NO * NI; i++) ord[i] = i; for (int i = NO * NI - 1; i; i--) { int j = ZR % (i + 1), t = ord[i]; ord[i] = ord[j]; ord[j] = t; }
        for (int i = 0; i < NO * NI; i++) { int8_t *w = &h.w[ord[i] / NI][ord[i] % NI]; if (!*w) continue; int8_t o = *w; *w = 0; play(&h, 0, &ww); if (!ww) *w = o; }
        int nz; used(&h, &nz, &cc[rep]); cand[rep] = h; }
      for (int r = 0; r < RP; r++) { int m = 0, dup = 0; for (int i = 1; i < EL; i++) if (ec[i] > ec[m]) m = i; for (int i = 0; i < EL; i++) dup |= !memcmp(&el[i], &cand[r], sizeof(G)); if (!dup && cc[r] <= ec[m]) el[m] = cand[r], ec[m] = cc[r]; if (cc[r] < bn) { bn = cc[r]; bg = cand[r]; int u; int wi; memset(WR, 0, 0x800); memset(RD, 0, 0x800); h_write = hwf; h_rd = RD; play(&bg, 0, &wi); h_write = 0; h_rd = 0; u = room(); used(&bg, &nz, &cc[r]); printf("%.0f 秒 權重 %d 個，估計 %d bytes，空地 %d\n", omp_get_wtime() - tt, nz, bn, u); fflush(stdout); if (bn <= u - 6) { fit = 1; break; } } } }
    int np = 0, ne = 0, nx = 0; for (int k = 0; k < NP + NE + NX; k++) { int u = 0; for (int o = 0; o < NO; o++) u |= bg.w[o][k]; if (u) k < NP ? np++ : k < NP + NE ? ne++ : nx++; } printf("地圖 %d 敵人 %d 位置 %d；各輸出權重數", np, ne, nx); for (int o = 0; o < NO; o++) { int z = 0; for (int k = 0; k < NI; k++) z += bg.w[o][k] != 0; printf(" %d", z); } printf("\n網路 "); show(&bg); save(OUT, &bg); return 0; }
double GB = -1, LB = -1; int lt = 0, rs = 0; init: for (int i = 0; i < M; i++) { memset(&P[i], 0, sizeof(G)); for (int q = 0; q < NX; q++) P[i].xa[q] = rnd() % 200, P[i].xw[q] = 1 + rnd() % 16; for (int q = 0; q < NP; q++) P[i].dx[q] = rnd() % 128, P[i].row[q] = rnd() % 13; for (int q = 0; q < NE; q++) P[i].ex[q] = 32 + rnd() % 60, P[i].ew[q] = 30, P[i].ey[q] = 100, P[i].eh[q] = 60; for (int q = 0; q < 14; q++) mut(&P[i]); if (SG) { const char *h = SG; for (unsigned q = 0; q < sizeof(G); q++) { unsigned z; sscanf(h + 2 * q, "%2x", &z); ((u8 *)&P[i])[q] = z; } if (i) for (int q = rnd() % 3; q >= 0; q--) mut(&P[i]); } }
  if (gen == 0) { TR = 1; int wi; double q = play(&P[0], 0, &wi); printf("分數 %.0f 過關 %d；16 種延遲過關 ", q, wi); TR = 0; int z = 0; for (int i = 0; i < 16; i++) { play(&P[0], i, &wi); z += wi; } printf("%d\n", z); save(OUT, &P[0]); return 0; }
  static double t0; if (!t0) t0 = omp_get_wtime(); int NV = 1; for (int t = lt; t < gen; t++) {
#pragma omp parallel for schedule(dynamic)
    for (int i = 0; i < M; i++) { lim(&P[i]); double s = 0; int w = 0; for (int q = 0; q < NV; q++) { int wi; s += play(&P[i], q * 3, &wi); w += wi; } S[i] = s / NV; W[i] = w; DD[i] = DX; }
    for (int i = 0; i < E; i++) { int m = i; for (int j = i; j < M; j++) { int dup = 0; for (int q = 0; q < i && !dup; q++) dup = S[j] == S[q] && i % 4; if (!dup && (S[j] > S[m] || (i % 4 && m == i))) m = j; } G g = P[i]; P[i] = P[m]; P[m] = g; double s = S[i]; S[i] = S[m]; S[m] = s; int w = W[i]; W[i] = W[m]; W[m] = w; w = DD[i]; DD[i] = DD[m]; DD[m] = w; }
    int b = 0; for (int i = 1; i < E; i++) if (S[i] > S[b]) b = i;
    if (W[b] == NV) { printf("%d %.0f 過關%d/%d %.0f 秒 %.1fM 幀\n", t, S[b], W[b], NV, omp_get_wtime() - t0, FR / 1e6); fflush(stdout); }
    if (W[b] == NV) { printf("網路 "); show(&P[b]); save(OUT, &P[b]); return 0; }
    if (t - lt >= 8 && t % 2 == 0) {        // 沒進步: 從最好那組死前的存檔反覆試，只改「走到哪裡」和高度
      static PS end, sn; int wi; G gb = P[b]; ps0(&end, 0); run(&end, &gb, -1, &wi); int lf = end.f - end.stuck + 30, back = 30 + rnd() % 400, sf = lf > back ? lf - back : 0; ps0(&sn, 0); run(&sn, &gb, sf, &wi); int xs = (sn.n.ram[0x6d] * 256 + sn.n.ram[0x86]) >> 4, xe = (end.n.ram[0x6d] * 256 + end.n.ram[0x86]) >> 4; if (xe < xs + 3) xe = xs + 3; if (xe < xs) { int z = xs; xs = xe; xe = z; }
      enum { K = 2500 }; static G Q[K]; static double SQ[K]; for (int i = 0; i < K; i++) { Q[i] = gb; int k = 1 + rnd() % 3; while (k--) { int q = rnd() % NX, z = 0; for (int o = 0; o < NO; o++) z |= Q[i].w[o][NP + NE + q]; if (z && rnd() % 4) { q = rnd() % NX; }
          Q[i].xa[q] = xs + rnd() % (xe - xs + 3); Q[i].xw[q] = 1 + rnd() % 6 | (LV / 2 == 21 || rnd() % 4 == 0 ? (rnd() & 3) % 3 << 6 : 0); for (int o = 0; o < NO; o++) Q[i].w[o][NP + NE + q] = 0; int o = rnd() % 8; o = o < 3 ? 0 : o < 5 ? 1 : o < 7 ? 3 : 2; Q[i].w[o][NP + NE + q] = (int)(rnd() % 32) - 15; if (o == 3) Q[i].w[1][NP + NE + q] = 8 + rnd() % 8; } if (rnd() % 4 == 0) mut(&Q[i]); if (LV / 2 == 21 && rnd() % 3 == 0) { Q[i].yt = 40 + rnd() % 130; int o = 1 + rnd() % 3; Q[i].w[o][NI - 4] = (int)(rnd() % 32) - 15; if (o == 3) Q[i].w[1][NI - 4] = rnd() % 16; } }
#pragma omp parallel for schedule(dynamic)
      for (int i = 0; i < K; i++) { PS p = sn; int wi; lim(&Q[i]); SQ[i] = run(&p, &Q[i], -1, &wi); }
      for (int k = 0; k < 24; k++) { int m = 0; for (int i = 1; i < K; i++) if (SQ[i] > SQ[m]) m = i; if (SQ[m] <= S[b] - 200) break; int tgt = M - 1 - k; P[tgt] = Q[m]; SQ[m] = -1; int wi; S[tgt] = play(&P[tgt], 0, &wi); W[tgt] = wi; DD[tgt] = DX; }
      for (int k = 0; k < 24; k++) { int tgt = M - 1 - k, lo = -1; for (int i = 0; i < E; i++) if (i != b && (lo < 0 || S[i] < S[lo])) lo = i; if (S[tgt] > S[lo]) { P[lo] = P[tgt]; S[lo] = S[tgt]; W[lo] = W[tgt]; DD[lo] = DD[tgt]; } }
      for (int i = 0; i < E; i++) if (S[i] > S[b]) b = i; if (W[b] == NV) { printf("%d %.0f 過關1/1 %.0f 秒\n網路 ", t, S[b], omp_get_wtime() - t0); show(&P[b]); save(OUT, &P[b]); return 0; } }
    if (S[b] > GB) { GB = S[b]; printf("新高 %.0f 第%d輪 %d代 %.0f秒 ", GB, rs, t, omp_get_wtime() - t0); show(&P[b]); fflush(stdout); } if (S[b] > LB + .5) LB = S[b], lt = t; if (t - lt > 200) { LB = -1; lt = t + 1; rs++; goto init; }
    for (int i = E; i < M; i++) { if (rnd() % 24 == 0) { P[i] = P[rnd() % E]; for (int q = 0; q < 30; q++) mut(&P[i]); continue; } int pp = rnd() % E; P[i] = P[pp]; if (rnd() % 3 == 0) { G *o = &P[rnd() % E]; int q = rnd() % NP; P[i].dx[q] = o->dx[q]; P[i].row[q] = o->row[q]; for (int k = 0; k < NO; k++) P[i].w[k][q] = o->w[k][q]; } mut(&P[i]); if (rnd() % 3 == 0) { int q = rnd() % NX, d = DD[pp] / 16; if (rnd() % 2) { int bq = 0; for (int z = 1; z < NX; z++) { int s1 = 0, s2 = 0; for (int o = 0; o < NO; o++) s1 += abs(P[i].w[o][NP + NE + z]), s2 += abs(P[i].w[o][NP + NE + bq]); if (s1 < s2) bq = z; } q = bq; }
      P[i].xa[q] = cl(d - (int)(rnd() % 14) + 2, 0, 255); P[i].xw[q] = 1 + rnd() % 8 | (rnd() % 3 == 0 ? 1 + rnd() % 2 << 6 : 0); for (int o = 0; o < NO; o++) P[i].w[o][NP + NE + q] = 0; int o = rnd() % 5; o = o < 3 ? 0 : o < 4 ? 1 : 1 + rnd() % 4; P[i].w[o][NP + NE + q] = (int)(rnd() % 32) - 15; } } } }
