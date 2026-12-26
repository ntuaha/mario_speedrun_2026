// 最後階段求解：手把每幀執行一條指令，最少幾幀能「世界=8 且模式=勝利」並播完結局？ tail ROM 候選檔...
#include "nes.h"
#include <omp.h>
#define G(n) ((n)->ram[0x770] == 2 && (n)->ram[0x75f] == 7)
static int text(NES *n) { static const u8 q[] = {0x22,0x18,0x1e,0x1b,0x24,0x1a,0x1e,0x0e,0x1c,0x1d}; for (int i = 0; i + 10 < 2048; i++) if (!memcmp(n->nt + i, q, 10)) return 1; return 0; }
static int okend(NES n) { for (int i = 0; i < 1300 && !n.jam; i++) nes_frame(&n, 0, 0); return !n.jam && text(&n); }
// 位元組 v 用一條指令能變成什麼 (C=0, A=06 X=FF Y=0E)
static const u8 OPS[] = {0x0e, 0x4e, 0xee, 0xce, 0x8d, 0x8e, 0x8c, 0x8f};
static u8 ap(int o, u8 v) { switch (o) { case 0: return v << 1; case 1: return v >> 1; case 2: return v + 1; case 3: return v - 1; case 4: return 6; case 5: return 255; case 6: return 14; } return 6; }
typedef struct { u8 p1, p2; } Mv; typedef struct { int c; Mv m[8]; } Seq;
static u8 path[256][256][4]; static u8 dist[256][256];   // dist[v][w] <=3
static void prep() { memset(dist, 9, sizeof dist); for (int v = 0; v < 256; v++) { dist[v][v] = 0; u8 q[256]; int h = 0, t = 0; q[t++] = v; while (h < t) { u8 a = q[h++]; if (dist[v][a] >= 3) continue; for (int o = 0; o < 8; o++) { u8 b = ap(o, a); if (dist[v][b] > 8) { dist[v][b] = dist[v][a] + 1; memcpy(path[v][b], path[v][a], 4); path[v][b][dist[v][a]] = o; q[t++] = b; } } } } }
static int jt[2][65536], nj[2];
static int cost(const u8 *z, int t, int p) { int a = dist[z[p]][t & 255], b = dist[z[(p + 1) & 255]][t >> 8]; return a + b; }
int main(int c, char **v) { nes_load(v[1]); prep(); int best = 99999; 
  for (int fi = 2; fi < c; fi++) { FILE *f = fopen(v[fi], "r"); unsigned x, y; NES b; nes_power(&b); int F = 0; while (fscanf(f, "%x %x", &x, &y) == 2) { if (F >= 2) nes_frame(&b, x, y); F++; } fclose(f); nes_frame(&b, 0, 0); F++;   // 觸發幀
    if (b.ram[0x772] != 6 || b.jam) { continue; }
    if (fi == 2 || !nj[0]) { NES z = b; nj[0] = nj[1] = 0; static u8 r[65536]; 
      #pragma omp parallel for schedule(dynamic,256)
      for (int t = 0; t < 65536; t++) { NES n = b; n.ram[0x1d] = 0x80; n.ram[0x10] = t; n.ram[0x11] = t >> 8; /* 借用 $10 當指標 */ nes_frame(&n, 0x6c, 0x10); r[t] = n.jam ? 0 : (n.ram[0x75f] == 7 ? 1 : 0) | (n.ram[0x770] == 2 ? 2 : 0) | (n.ram[0x772] == 6 || n.ram[0x770] == 2 ? 4 : 0); }
      int both = 0; for (int t = 0; t < 65536; t++) { if ((r[t] & 5) == 5) jt[0][nj[0]++] = t; if (r[t] & 2) jt[1][nj[1]++] = t; if ((r[t] & 3) == 3) { both++; printf("一次做兩件事的位址 %04x\n", t); } } printf("能改世界=8 的位址 %d 個；能改模式=勝利 %d 個；兩者一次 %d\n", nj[0], nj[1], both); fflush(stdout); }
    // 每個目標集合的最低花費
    typedef struct { int c, p, t, zi; } B; static B L[2][200000]; int nl[2] = {0, 0}; static u8 Z[8][256]; int nz = 0; { NES n = b; memcpy(Z[nz++], n.ram, 256); nes_frame(&n, 0x0e, 0x1d); memcpy(Z[nz++], n.ram, 256); nes_frame(&n, 0x0c, 0x0c); memcpy(Z[nz++], n.ram, 256); n = b; n.ram[0x1d] = 0x80; n.ram[0x10] = jt[0][0]; n.ram[0x11] = jt[0][0] >> 8; nes_frame(&n, 0x6c, 0x10); memcpy(Z[nz++], n.ram, 256); nes_frame(&n, 0x0c, 0x0c); memcpy(Z[nz++], n.ram, 256); nes_frame(&n, 0x0c, 0x0d); memcpy(Z[nz++], n.ram, 256); }
    for (int k = 0; k < 2; k++) for (int zi = 0; zi < (k ? nz : 3); zi++) for (int j = 0; j < nj[k]; j++) for (int p = 0; p < 255; p++) { if (zi && Z[zi][p] == Z[0][p] && Z[zi][p + 1] == Z[0][p + 1]) continue; int q = cost(Z[zi], jt[k][j], p); if (q <= 3 && nl[k] < 200000) L[k][nl[k]++] = (B){q, p, jt[k][j], zi}; }
    int cur = best - F; if (cur > 9) cur = 9;    // 需比目前最好更短：總幀數 < cur
    int tried = 0;
    for (int tot = 2; tot < cur; tot++) { int done = 0; 
      #pragma omp parallel for schedule(dynamic,8) reduction(+:tried)
      for (int i = 0; i < nl[0]; i++) { if (done) continue; for (int j = 0; j < nl[1] && !done; j++) { int base = L[0][i].c + L[1][j].c + 3; if (base != tot) continue; 
          Mv m[12]; int dep[12], n = 0, a0, a1; for (int k = 0; k < 2; k++) { B *q = &L[k][k ? j : i]; for (int s = 0; s < 2; s++) { u8 cell = q->p + s, from = Z[q->zi][cell], to = s ? q->t >> 8 : q->t; for (int g = 0; g < dist[from][to]; g++) { m[n] = (Mv){OPS[path[from][to][g]], cell}; dep[n++] = g ? 1 << (n - 1) : 0; } } if (!k) a0 = n; }
          a1 = n; m[n] = (Mv){0x0e, 0x1d}; dep[n++] = 0; int I0 = n; m[n] = (Mv){0x6c, L[0][i].p}; dep[n++] = ((1 << a0) - 1) | 1 << a1; int I1 = n; m[n] = (Mv){0x6c, L[1][j].p}; dep[n++] = (1 << I1) - 1;
          // 深度優先列舉合法順序；Start/Select 不能連兩幀
          int st_[12], used = 0, d = 0, it[12] = {0}; NES stk[12]; stk[0] = b; 
          while (d >= 0 && !done) { if (it[d] >= n) { d--; if (d >= 0) { used &= ~(1 << st_[d]); it[d]++; } continue; } int g = it[d]; if ((used >> g & 1) || (dep[g] & ~used) || (d && ((m[st_[d - 1]].p1 & m[g].p1 & 0x30) || (m[st_[d - 1]].p2 & m[g].p2 & 0x30)))) { it[d]++; continue; }
            stk[d + 1] = stk[d]; nes_frame(&stk[d + 1], m[g].p1, m[g].p2); NES *q = &stk[d + 1]; if (q->jam) { it[d]++; continue; } st_[d] = g; used |= 1 << g; 
            if (g == I0 && q->ram[0x75f] != 7) { used &= ~(1 << g); it[d]++; continue; }
            if (d + 1 == n) { tried++; if (G(q) && okend(*q)) {
              #pragma omp critical
              { int end = F + d; if (!done && end < best) { done = 1; best = end; printf("%s: 進結局 第 %d 幀 (總長 %d)，%d 條指令:", v[fi], end, end - 40, n); for (int h = 0; h < n; h++) printf(" %02x/%02x", m[st_[h]].p1, m[st_[h]].p2); puts(""); fflush(stdout); char fn[99]; sprintf(fn, "tmp/dallas/best_%d.txt", end); FILE *in = fopen(v[fi], "r"), *o = fopen(fn, "w"); while (fscanf(in, "%x %x", &x, &y) == 2) fprintf(o, "%02x %02x\n", x, y); fprintf(o, "00 00\n"); for (int h = 0; h < n; h++) fprintf(o, "%02x %02x\n", m[st_[h]].p1, m[st_[h]].p2); for (int h = 0; h < 2600; h++) fprintf(o, "00 00\n"); fclose(in); fclose(o); } } } used &= ~(1 << g); it[d]++; continue; }
            d++; it[d] = 0; } } }
      if (done) break; } }
  printf("最好: %d (總長 %d)\n", best, best - 40); }
