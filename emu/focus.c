// 同 seek.c，但只留下比公開版更早的狀態 (環境變數 L1 金幣、L2 第一塊磚、L3 第二塊磚的最晚幀)。focus ROM 按鍵檔 起始幀 秒/段 種子 輪數 輸出資料夾 最晚手把幀
#include "nes.h"
#include <omp.h>
#define M 12000
static unsigned K[20000][2]; static int N;
static u8 D_[256][256]; static const u16 T0_[] = {0x829e,0x82a0}; static const u16 T1_[] = {0x82d9,0x82da,0x82db,0x82dc,0x82dd,0x82de,0x82df,0x82e0,0x82e1,0x82e2,0x82e3,0x82e4,0x82e5,0x82e6,0x82e7,0x82e9,0x82ea,0x82eb,0x82ec,0x82ed,0x82ee,0x82ef,0x82f0,0x82f2,0x8359,0x835c,0x8360,0x8361,0x8363,0xdd2a,0xde0d,0xde0e,0xde10,0xde13};
static void dprep() { memset(D_, 9, sizeof D_); for (int v = 0; v < 256; v++) { u8 q[256]; int h = 0, t = 0; q[t++] = v; D_[v][v] = 0; while (h < t) { u8 a = q[h++]; if (D_[v][a] >= 3) continue; u8 b[7] = {a << 1, a >> 1, a + 1, a - 1, 6, 255, 14}; for (int o = 0; o < 7; o++) if (D_[v][b[o]] > 8) { D_[v][b[o]] = D_[v][a] + 1; q[t++] = b[o]; } } } }
static long VB[256];
static long HB[256][4][3];
static int cst(const u8 *z) { int m0 = 9, m1 = 9; for (int p = 1; p < 255; p++) { for (int j = 0; j < 2; j++) { int c = D_[z[p]][T0_[j] & 255] + D_[z[p + 1]][0x82]; if (c < m0) m0 = c; } for (int d = 0; d < 2; d++) for (int j = 0; j < 34; j++) { int c = D_[(u8)(z[p] + (d && p == 0x86))][T1_[j] & 255] + D_[z[p + 1]][T1_[j] >> 8]; if (c < m1) m1 = c; } } return m0 + m1; }

typedef struct { NES n; int f, len, pz; u8 in[300]; } St; static St *P[4]; static int np[4]; static int H[4][4000], C[4000][20], nf[4000][20];
#define MU(m) ((m)[0x7bd] == 0x21 && (m)[0x7be] == 0x17 && ((m)[0x7bf] & 7) == 2 && (m)[0x7bf] < 0x20)
int main(int c, char **v) { nes_load(v[1]); dprep(); FILE *f = fopen(v[2], "r"); int TY = atoi(getenv("TY")); int L1 = atoi(getenv("L1")), L2 = atoi(getenv("L2")), L3 = atoi(getenv("L3")); int st = atoi(v[3]), R = atoi(v[6]), late = atoi(v[8]); double T = atof(v[4]); while (fscanf(f, "%x %x", &K[N][0], &K[N][1]) == 2) N++; for (int i = 0; i < 4; i++) P[i] = calloc(M, sizeof(St));
  static NES b; nes_power(&b); for (int i = 2; i < st; i++) nes_frame(&b, K[i][0], K[i][1]);
  for (int rd = 0; rd < R; rd++) for (int ph = 0; ph < 4; ph++) { double t0 = omp_get_wtime(); long tot = 0, ok = 0; if (ph && !np[ph - 1]) { printf("段 %d 沒有狀態\n", ph - 1); break; }
  #pragma omp parallel reduction(+:tot,ok)
  { uint64_t r = 88172645463325252ull * (omp_get_thread_num() + 1) + atoi(v[5]) * 7919ull + ph * 31 + rd * 1009;
    #define RN (r ^= r << 13, r ^= r >> 7, r ^= r << 17, (unsigned)(r >> 20))
    static __thread St s; while (omp_get_wtime() - t0 < (ph == 3 ? 3 * T : ph ? 2 * T : T / 8)) { tot++; if (ph) s = P[ph - 1][RN % np[ph - 1]]; else { s.n = b; s.f = st; s.len = s.pz = 0; }
      int fb = 0, seg = 0, d = 0, jl = 0, lim = ph == 0 ? 3346 - st : ph == 1 ? 40 : ph == 2 ? 14 : 45, tb = RN % 2, o = s.n.ram[0x3ee], cd = ph == 2 ? RN % 5 : RN % 14, good = 0; u8 mut[64];
      if (ph && s.n.ram[0x1d] == 1 && RN % 2) { jl = RN % 10; }
      if (!ph) { for (int i = 0; i < lim; i++) mut[i] = K[st + i][0]; int m = RN % 6; while (m--) { int a = RN % lim, l = 1 + RN % 6, w = RN % 7, x = RN % 4; for (int i = a; i < a + l && i < lim; i++) mut[i] = w < 3 ? (mut[i] & ~3) | (x < 2 ? x + 1 : x == 2 ? 0 : 3) : w == 3 ? mut[i] ^ 0x80 : w == 4 ? mut[i] ^ 0x40 : w == 5 ? mut[i ? i - 1 : 0] : mut[i + 1 < lim ? i + 1 : i]; } }
      for (int i = 0; i < lim; i++) { u8 k, *m = s.n.ram; if (!ph) k = mut[i]; else { if (seg-- <= 0) { seg = RN % 10; unsigned q = RN % 10; d = q < 4 ? 1 : q < 8 ? 2 : q < 9 ? 0 : 3; } if (jl > 0) jl--; else if (cd-- <= 0) { jl = 4 + RN % 15; cd = RN % 5; } k = d | (jl ? 0x80 : 0) | (tb ? 0x40 : 0); if (fb > 0) { fb--; k ^= 0x40; } else if (RN % 14 == 0) fb = 1 + RN % 3;
          if (m[0x1d] == 0 && (k & 3) == m[0x45]) k = (k & ~3) | (RN % 4 ? 3 - m[0x45] : 0); if (m[0x1d] == 0 && !(k & 3) && RN % 2) k |= 4; if (ph == 3 && m[0x1d] == 0 && (k & 0x80) && RN % 8) k = (k & ~7) | (3 - m[0x45]);
          if (ph == 3 && !s.pz && MU(m) && RN % 16) { s.pz = s.f; for (int z = 0; z < 45; z++) { u8 q = z ? 0 : 0x10; s.in[s.len++] = q; nes_frame(&s.n, q, 0); s.f++; } k |= 0x10; } }
        s.in[s.len++] = k; nes_frame(&s.n, k, 0); s.f++; if (s.n.jam || m[0xe] != 8 || !m[0x703]) break; if (ph && s.f - 1 > (ph == 1 ? L1 : ph == 2 ? L2 : L3)) break;
        if (ph == 0) { if (m[0x3ee] >= 0x40 && m[0x398] == 0) { good = 1; break; } }
        else if (ph == 1) { if (m[0x3ee] != o) break; if (m[0x7bd] == 0x34) { good = 1; break; } }
        else if (ph == 2) { if (m[0x3ee] != o) { good = m[0x7be] == 0x17 && ((TY & 1 && m[0x7bd] == 0x27) || (TY & 2 && m[0x7bd] == 0x2f)); break; } }
        else if (m[0x1d] > 3) { good = s.pz > 0; if (good) {
#pragma omp critical(e)
 VB[m[0x7bb]]++; } break; } }
      if (!good) continue; ok++; int q = -1; if (ph == 3) { NES t = s.n; nes_frame(&t, 0, 0); q = cst(t.ram); if (q > 18) q = 18; NES u = t; nes_frame(&u, 0x0c, 0x0c); nes_frame(&u, 0x0e, 0x0c); nes_frame(&u, 0x0c, 0x0d); if (t.ram[0x772] != 6 || u.jam || u.ram[0x772] != 6 || u.ram[0x6fc] != 0x0c || u.ram[0x6fd] != 0x0d) q = 19; }
      #pragma omp critical
      { H[ph][s.f - 1]++; if (ph < 3) { St *Q = P[ph]; int *n = &np[ph]; if (*n < M) Q[(*n)++] = s; else { int w = RN % M; if (ph) for (int z = 0; z < (ph == 1 ? 6 : 40); z++) { int e = RN % M; if (Q[e].f > Q[w].f) w = e; } if (!ph || Q[w].f >= s.f) Q[w] = s; } }
        else { int F = s.f + 1; C[F][q]++; if (getenv("DUMP")) { u8 *z = s.n.ram; HB[z[0x6ff]][z[0x701] & 3][!z[0x703] ? 0 : q < 19 ? 2 : 1]++;  } if (F + q + 2 <= late && q < 9 && nf[F][q]++ < 300) { char fn[200]; sprintf(fn, "%s/c_%d_%d_%s_%d.txt", v[7], F, q, v[5], nf[F][q]); FILE *g = fopen(fn, "w"); for (int i = 0; i < st; i++) fprintf(g, "%02x %02x\n", K[i][0], K[i][1]); for (int i = 0; i < s.len; i++) fprintf(g, "%02x 00\n", s.in[i]); fclose(g); } } } } }
  printf("輪 %d 段 %d: %ld 條, 成功 %ld |", rd, ph, tot, ok); int z = 0; for (int i = 0; i < 4000 && z < 12; i++) if (H[ph][i]) printf(" %d:%d", i, H[ph][i]), z++; puts(""); fflush(stdout); }
  for (int a = 0; a < 256; a++) if (VB[a]) printf("打破第二塊時 07BB=%02X: %ld\n", a, VB[a]);
  if (getenv("DUMP")) for (int a = 0; a < 256; a++) for (int b = 0; b < 4; b++) for (int d = 0; d < 3; d++) if (HB[a][b][d]) printf("06FF=%02X 0701=%d %s: %ld\n", a, b, d == 0 ? "0703=0" : d == 1 ? "當掉" : "可用", HB[a][b][d]);
  for (int i = 3400; i < 3475; i++) { int t = 0; for (int k = 0; k < 20; k++) t += C[i][k]; if (!t || t == C[i][19]) continue; printf("手把第 %d 幀起 可用 %d/%d 花費", i, t - C[i][19], t); for (int k = 0; k < 19; k++) if (C[i][k]) printf(" %d:%d", k, C[i][k]); puts(""); } }
