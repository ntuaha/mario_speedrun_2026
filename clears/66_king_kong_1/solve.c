// solve ROM.nes OUT.txt [beam] : find buttons that clear the three screens of Donkey Kong (no. 66 of the 110-in-1), whatever the moment of power-on.
// The game turns its random number while it waits for the next picture, so the barrels depend on the moment of power-on. There are few cases: 5 in emu/nes.h, 6 when
// the interrupt comes one dot later. 11 consoles get the same buttons; a path counts only while Mario lives in all of them.
// Breadth first, 6 pictures per step; of the paths that end with Mario in the same place, one goes on. RAM: $53 screen, $55 lives, $96 what Mario does (1 walk, 2 climb, FF dead), $0200/$0203 his place.
#include "../boot.h"
#include <dispatch/dispatch.h>
#include <time.h>
enum { E = 11, K = 6, MAX = 4000 };
static const int START[E] = {0, 1, 2, 3, 4, 0, 1, 2, 3, 4, 5}, LATE[E] = {3, 3, 3, 3, 3, 4, 4, 4, 4, 4, 4};
typedef struct { NES m[E]; } S; typedef struct { int par; u8 act; } L; typedef struct { int j, next; } C;
static const u8 ACT[8] = {0, 1, 2, 8, 4, 0x80, 0x81, 0x82};
static const int RV[8] = {264, 279, 424, 439, 584, 599, 744, 759}; static u8 R0[8];   // the eight rivets, as places on the screen
static u8 in[20000]; static int N, st, lives; static S now, *cur, *nxt;
static int rivets(const NES *n) { int m = 0; if (st == 4) for (int i = 0; i < 8; i++) m |= (n->nt[RV[i]] != R0[i]) << i; return m; }
static void all(u8 b) { for (int e = 0; e < E; e++) { nmi_late = LATE[e]; nes_frame(&now.m[e], b, 0); } in[N++] = b; }
static int run(NES *n, int e, u8 b) { nmi_late = LATE[e]; for (int k = 0; k < K; k++) nes_frame(n, b, 0); const u8 *r = n->ram; return n->jam || r[0x96] == 0xff || r[0x55] < lives || r[0x55] > lives + 1 ? 0 : r[0x53] != st && r[0x53] ? 2 : 1; }
static int screen(int beam) {
  NES *z = &now.m[0]; while (z->ram[0x96] != 1 || z->ram[0x200] == 255 || (z->ram[0x53] == 4 ? z->ram[0x200] != 199 || z->ram[0x203] > 70 : z->ram[0x53] == 3 && z->ram[0x200] < 100)) { all(0); if (N > 15000) return 1; }
  st = z->ram[0x53]; lives = z->ram[0x55]; for (int i = 0; i < 8; i++) R0[i] = z->nt[RV[i]];
  for (int e = 1; e < E; e++) if (now.m[e].ram[0x96] != 1 || now.m[e].ram[0x203] != z->ram[0x203] || now.m[e].ram[0x53] != st) { printf("console %d is not at the same point\n", e); return 1; }
  printf("screen %d: control at picture %d\n", st, N); fflush(stdout); static L *lay[2000]; static int cnt[2000]; static NES *kid; static u8 ok[MAX * 8], res[MAX * 8]; static short mk[MAX * 8]; static C cd[MAX * 8]; if (!kid) kid = malloc(sizeof(NES) * MAX * 8);
  cur[0] = now; cnt[0] = 1; int best = 0, since = 0, goal = -1, d = 0; time_t t0 = time(0);
  for (; d < 900 && goal < 0; d++) {
    int n = cnt[d]; S *cu = cur, *nx = nxt; u8 *o = ok, *rs = res; NES *kd = kid; short *mm = mk;
    dispatch_apply(n, dispatch_get_global_queue(0, 0), ^(size_t i) { int w = cu[i].m[0].ram[0x96], air = w != 1 && w != 2; for (int a = 0; a < 8; a++) { size_t j = i * 8 + a; o[j] = 0; if (air && a) continue; kd[j] = cu[i].m[0]; o[j] = run(&kd[j], 0, ACT[a]); mm[j] = rivets(&kd[j]); } });
    int top = best; for (int j = 0; j < n * 8; j++) if (ok[j]) { int k = __builtin_popcount(mk[j]); if (k > top) top = k; }
    // paths that end in the same place wait in one queue; the first that lives in all consoles goes on
    static int hk[1 << 16], head[MAX * 8], last[MAX * 8]; memset(hk, 0, sizeof hk); int q = 0;
    for (int lev = top; lev >= 0 && lev >= best - 1; lev--) for (int j = 0; j < n * 8; j++) if (ok[j] && __builtin_popcount(mk[j]) == lev) {
      const u8 *r = kid[j].ram; unsigned x = r[0x203] / 2 | r[0x200] << 7 | (r[0x96] & 15) << 15 | (unsigned)mk[j] << 19 | (unsigned)(ok[j] == 2) << 27, h = x * 2654435761u >> 16; static unsigned key[MAX * 8];
      while (hk[h] && key[hk[h] - 1] != x) h = (h + 1) & 65535; cd[j].j = j; cd[j].next = -1; if (!hk[h]) { key[q] = x; head[q] = last[q] = j; hk[h] = ++q; } else { int w = hk[h] - 1; cd[last[w]].next = j; last[w] = j; } }
    if (st != 4 && q > 1) { static int tmp[MAX * 8]; int at[257] = {0}; 
#define HIGH(j) (ok[j] == 2 ? 0 : kid[j].ram[0x200])
      for (int i = 0; i < q; i++) at[HIGH(head[i]) + 1]++; for (int i = 0; i < 256; i++) at[i + 1] += at[i]; for (int i = 0; i < q; i++) tmp[at[HIGH(head[i])]++] = head[i]; memcpy(head, tmp, q * sizeof *head); }   // too many paths: the highest ones stay
    int m = 0, from = 0, nb = best; lay[d + 1] = malloc(sizeof(L) * MAX); int *hd = head; C *cc = cd;
    while (from < q && m < beam && goal < 0) { int w = q - from < beam - m ? q - from : beam - m, base = from, mb = m; 
      static int got[MAX]; int *gg = got; dispatch_apply(w, dispatch_get_global_queue(0, 0), ^(size_t i) { gg[i] = -1; for (int j = hd[base + i]; j >= 0; j = cc[j].next) { S *t = &nx[mb + i]; int v = 1; t->m[0] = kd[j]; for (int e = 1; e < E && v; e++) { t->m[e] = cu[j / 8].m[e]; v = run(&t->m[e], e, ACT[j % 8]) == o[j]; } if (v) { gg[i] = j; break; } } });
      for (int i = 0; i < w; i++) if (got[i] >= 0) { int j = got[i], k = __builtin_popcount(mk[j]); if (m != mb + i) nxt[m] = nxt[mb + i]; lay[d + 1][m] = (L){j / 8, ACT[j % 8]}; if (ok[j] == 2 && goal < 0) goal = m; else if (k > nb) nb = k; m++; }
      from += w; }
    if (nb > best) { best = nb; since = d; printf("  picture %d: %d rivets\n", N + d * K, best); fflush(stdout); }
    if (d - since > 25 && best) { int k2 = 0; for (int i = 0; i < m; i++) if (i == goal || __builtin_popcount(rivets(&nxt[i].m[0])) >= best) { if (i == goal) goal = k2; if (k2 != i) { nxt[k2] = nxt[i]; lay[d + 1][k2] = lay[d + 1][i]; } k2++; } m = k2; }
    cnt[d + 1] = m; S *x = cur; cur = nxt; nxt = x; if (d % 25 == 0) { int y = 255; for (int i = 0; i < m; i++) if (cur[i].m[0].ram[0x200] < y) y = cur[i].m[0].ram[0x200]; printf("  picture %d: %d paths, highest y %d, %lds\n", N + d * K, m, y, time(0) - t0); fflush(stdout); } if (!m) break; }
  if (goal < 0) return 1; static u8 act[2000]; for (int k = d, g = goal; k > 0; k--) { act[k - 1] = lay[k][g].act; g = lay[k][g].par; } now = cur[goal]; for (int k = 0; k < d; k++) for (int i = 0; i < K; i++) in[N++] = act[k]; printf("screen %d cleared at picture %d\n", st, N); fflush(stdout); return 0; }
static FILE *out; static void w(NES *n) { fprintf(out, "%02X 00\n", n->pad[0]); }
int main(int c, char **v) {
  if (c < 3 || nes_load(v[1])) return 2; int beam = c > 3 ? atoi(v[3]) : 1500; cur = malloc(sizeof(S) * MAX); nxt = malloc(sizeof(S) * MAX);
  for (int e = 0; e < E; e++) { nmi_late = LATE[e]; boot(&now.m[e], 3, 1, START[e]); } while (N < 30) all(0); while (N < 36) all(0x10);
  for (int s = 0; s < 3; s++) { if (screen(beam)) { puts("no path"); return 1; } 
    out = fopen(v[2], "w"); static NES n; nmi_late = 3; h_latch = 0; boot(&n, 3, 1, 0); h_latch = w; for (int i = 0; i < N + 60; i++) nes_frame(&n, i < N ? in[i] : 0, 0); h_latch = 0; fclose(out); } return 0; }
