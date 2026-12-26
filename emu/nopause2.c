// 1-2 版不暫停的走法：第一塊磚盡早撞 → 跑去吃金幣 → 5 或 13 幀後撞第二塊磚。
// nopause2 ROM 按鍵檔 起始幀 秒/段 種子 輪數
#include "nes.h"
#include <omp.h>
#define M 8000
static unsigned K[20000][2]; static int N;
typedef struct { NES n; int f, len, sc; u8 in[420]; } St; static St *P[4]; static int np[4];
static __thread int padx; static void ex(NES *n, u16 pc, u8 op) { if (pc < 0x2000) { int a = pc & 0x7ff; if (a == 0x6fc || a == 0x74a) padx = 1; } }
int main(int c, char **v) { nes_load(v[1]); FILE *f = fopen(v[2], "r"); int st = atoi(v[3]), R = atoi(v[6]); double T = atof(v[4]); while (fscanf(f, "%x %x", &K[N][0], &K[N][1]) == 2) N++; for (int i = 0; i < 4; i++) P[i] = calloc(M, sizeof(St));
  static NES b; nes_power(&b); for (int i = 2; i < st; i++) nes_frame(&b, K[i][0], K[i][1]); static int H[4][4000], A[4000]; int best = 9999;
  // 段 0: 溢位 1: 第一塊磚 2: 吃到金幣 3: 第二塊磚
  for (int rd = 0; rd < R; rd++) for (int ph = 0; ph < 4; ph++) { double t0 = omp_get_wtime(); long tot = 0, ok = 0; if (ph && !np[ph - 1]) { printf("段 %d 沒有狀態\n", ph - 1); return 0; }
  #pragma omp parallel reduction(+:tot,ok)
  { uint64_t r = 88172645463325252ull * (omp_get_thread_num() + 1) + atoi(v[5]) * 7919ull + ph * 31 + rd * 1009;
    #define RN (r ^= r << 13, r ^= r >> 7, r ^= r << 17, (unsigned)(r >> 20))
    while (omp_get_wtime() - t0 < T) { tot++; static __thread St s; if (ph) s = P[ph - 1][RN % np[ph - 1]]; else { s.n = b; s.f = st; s.len = 0; }
      int fb = 0, seg = 0, d = 0, jl = 0, lim = ph == 0 ? 3346 - st : ph == 1 ? 45 : ph == 2 ? 75 : 24, tb = RN % 4 != 0, o = s.n.ram[0x3ee], cd = ph == 3 ? RN % 5 : RN % 20, good = 0, bias = 3 + RN % 8; u8 mut[64];
      if (!ph) { for (int i = 0; i < lim; i++) mut[i] = K[st + i][0]; int m = RN % 6; while (m--) { int a = RN % lim, l = 1 + RN % 6, w = RN % 7, x = RN % 4; for (int i = a; i < a + l && i < lim; i++) mut[i] = w < 3 ? (mut[i] & ~3) | (x < 2 ? x + 1 : x == 2 ? 0 : 3) : w == 3 ? mut[i] ^ 0x80 : w == 4 ? mut[i] ^ 0x40 : w == 5 ? mut[i ? i - 1 : 0] : mut[i + 1 < lim ? i + 1 : i]; } }
      for (int i = 0; i < lim; i++) { u8 k; if (!ph) k = mut[i]; else { if (seg-- <= 0) { seg = RN % (ph == 2 ? 30 : 12); unsigned q = RN % 12; d = q < (ph == 1 ? 4 : bias) ? 1 : q < 10 ? (ph == 2 && RN % 2 ? 1 : 2) : q < 11 ? 0 : 3; } if (jl > 0) jl--; else if (cd-- <= 0) { jl = 3 + RN % 18; cd = RN % (ph == 2 ? 14 : 5); } k = d | (jl ? 0x80 : 0) | (tb ? 0x40 : 0); if (fb > 0) { fb--; k ^= 0x40; } else if (RN % 30 == 0) fb = 1; }
        s.in[s.len++] = k; nes_frame(&s.n, k, 0); s.f++; u8 *m = s.n.ram; if (s.n.jam || m[0xe] != 8 || m[0xb5] != 1) break;
        if (ph == 0) { if (m[0x3ee] >= 0x40 && m[0x398] == 0) { good = 1; break; } }
        else if (ph == 1) { if (m[0x3ee] != o) { good = s.f <= 3376; break; } }
        else if (ph == 2) { if (m[0x3ee] != o) break; if (m[0x7bd] == 0x34) { good = 1; break; } }
        else if (m[0x1d] > 3) { good = m[0x7be] == 0x17 && (m[0x7bd] == 0x27 || m[0x7bd] == 0x2f) && m[0x1d] < 0xc0; break; } }
      if (!good) continue; ok++; int fin = 0; static __thread u8 pp[60][2]; int L = 0;
      if (ph == 3) { NES m = s.n; padx = 0; h_exec = ex; while (L < 20 && !m.jam && !padx) { pp[L][0] = RN & 0xef; pp[L][1] = RN & 0xef; if (L < 6) pp[L][0] = pp[L][1] = 0; nes_frame(&m, pp[L][0], pp[L][1]); L++; } h_exec = 0; if (padx) fin = s.f + L - 1; }
      #pragma omp critical
      { H[ph][s.f - 1]++; if (ph < 3) { St *Q = P[ph]; int *n = &np[ph]; if (*n < M) Q[(*n)++] = s; else { int w = RN % M; if (ph) for (int z = 0; z < 25; z++) { int q = RN % M; if (Q[q].f > Q[w].f) w = q; } if (!ph || Q[w].f >= s.f) Q[w] = s; } }
        if (fin) { A[fin]++; if (fin < best) { best = fin; printf("*** 不暫停！撞磚 %d (狀態 %02x)，手把在第 %d 幀被執行\n", s.f - 1, s.n.ram[0x1d], fin); fflush(stdout); char fn[99]; sprintf(fn, "tmp/dallas/n_%d.txt", fin); FILE *g = fopen(fn, "w"); for (int i = 0; i < st; i++) fprintf(g, "%02x %02x\n", K[i][0], K[i][1]); for (int i = 0; i < s.len; i++) fprintf(g, "%02x 00\n", s.in[i]); for (int i = 0; i < L; i++) fprintf(g, "%02x %02x\n", pp[i][0], pp[i][1]); fclose(g); } } } } }
  printf("輪 %d 段 %d: %ld 條, 成功 %ld |", rd, ph, tot, ok); int z = 0; for (int i = 0; i < 4000 && z < 10; i++) if (H[ph][i]) printf(" %d:%d", i, H[ph][i]), z++; puts(""); fflush(stdout); }
  for (int i = 0; i < 4000; i++) if (A[i]) printf("%d:%d ", i, A[i]); puts(""); }
