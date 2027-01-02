// play ROM.nes LIST page line stage_address lives_address [starts] [picture.pgm]
// Plays a clear list on the 110-in-1, from power-on through the menu. One line of the list = one reading of the pads by the game, counted from its first reading.
// Set LATE=4 to let the interrupt come one dot later (see README.md). Every start uses another moment of power-on and other values in memory. Prints when the stage byte changes, and at which reading.
#include "boot.h"
static u8 p1[1 << 20], p2[1 << 20]; static int N, at;
static void latch(NES *n) { n->pad[0] = at < N ? p1[at] : 0; n->pad[1] = at < N ? p2[at] : 0; at++; }
int main(int c, char **v) {
  if (c < 7 || nes_load(v[1])) { puts("play ROM.nes LIST page line stage_address lives_address [starts] [picture.pgm]"); return 2; }
  FILE *f = fopen(v[2], "r"); char l[256]; unsigned a, b; while (f && fgets(l, 256, f)) if (l[0] != '#' && sscanf(l, "%x %x", &a, &b) == 2) { p1[N] = a; p2[N++] = b; }
  int page = atoi(v[3]), line = atoi(v[4]), S = strtol(v[5], 0, 16), L = strtol(v[6], 0, 16), T = c > 7 ? atoi(v[7]) : 1; if (getenv("LATE")) nmi_late = atoi(getenv("LATE")); static NES n; char first[4096] = ""; int same = 0;
  for (int s = 0; s < T; s++) {
    char o[4096]; int k = 0; h_latch = 0; boot(&n, page, line, s); at = 0; h_latch = latch; int was = -1, fr = 0, none = 0, more = 0;
    while (at < N && fr < N + 4000 && !n.jam) { nes_frame(&n, 0, 0); fr++; none += !n.polls; more += n.polls > 1; if (n.ram[S] != was) { was = n.ram[S]; k += sprintf(o + k, "  reading %5d: stage byte $%02X = %02X, lives byte $%02X = %02X\n", at, S, was, L, n.ram[L]); } }
    k += sprintf(o + k, "  end: reading %d, stage %02X, lives %02X, crashed %d; pictures without a reading %d, with more than one %d\n", at, n.ram[S], n.ram[L], n.jam, none, more);
    if (!s) { strcpy(first, o); printf("start 0:\n%s", o); } if (!strcmp(o, first)) same++; else printf("start %d differs: %s", s, strstr(o, "  end"));
    if (!s && c > 8) { static u8 g[61440]; render(&n, g); FILE *h = fopen(v[8], "wb"); fprintf(h, "P5 256 240 63\n"); fwrite(g, 1, sizeof g, h); fclose(h); } }
  printf("%d of %d starts gave exactly this result\n", same, T); return same != T; }
