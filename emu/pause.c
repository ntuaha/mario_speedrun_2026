// 中途的暫停有什麼用: 把暫停拿掉或改成別的長度，看兩次 JMP 是否還會成功。pause ROM final.txt
#include "nes.h"
#include <omp.h>
static int M0, W0, J1, J2; 
int main(int c, char **v) { nes_load(v[1]); FILE *f = fopen(v[2], "r"); unsigned x, y; static u8 a[9000], b[9000]; int n = 0; while (n < 9000 && fscanf(f, "%x %x", &x, &y) == 2) { a[n] = x; b[n++] = y; }
  // 找出實際暫停的起點和終點
  static NES s; nes_power(&s); int p0 = 0, p1 = 0; for (int i = 2; i < 5313; i++) { u8 o = s.ram[0x776] & 1; nes_frame(&s, a[i], b[i]); u8 q = s.ram[0x776] & 1; if (i > 5200) { if (!o && q) p0 = i; if (o && !q) p1 = i; } }
  printf("pause on at %d, off at %d: %d frames, %.2f s\n", p0, p1, p1 - p0, (p1 - p0) / 60.0988);
  static NES base; nes_power(&base); for (int i = 2; i < p0; i++) nes_frame(&base, a[i], b[i]);
  // L = 暫停幀數; 0 = 完全不按 Start
  static char out[400][120], st[400][300]; 
  #pragma omp parallel for schedule(dynamic)
  for (int L = 0; L <= 300; L++) { NES q = base; int t = p0; 
    if (L) { nes_frame(&q, a[p0], b[p0]); for (int k = 1; k < L; k++) nes_frame(&q, 0, 0); nes_frame(&q, a[p1], b[p1]); }
    else { nes_frame(&q, a[p0] & ~0x10, b[p0]); }   // 之後的 Start 也拿掉，否則又會暫停
    int w8 = 0, vic = 0, i; for (i = p1 + 1; i < 5600 && !q.jam; i++) { nes_frame(&q, L ? a[i] : a[i] & ~0x10, b[i]); if (i == 5312) sprintf(st[L], "vines=%02X fireX=%02X fireball2X=%02X marioX=%02X marioY=%02X rng=%02X 0099=%02X %02X %02X 0090=%02X %02X", q.ram[0x398], q.ram[0x3af], q.ram[0x3b0], q.ram[0x86], q.ram[0xce], q.ram[0x7a7], q.ram[0x99], q.ram[0x9a], q.ram[0x9b], q.ram[0x90], q.ram[0x91]); if (!w8 && q.ram[0x75f] == 7) w8 = i; if (q.ram[0x770] == 2) { vic = i; break; } }
    sprintf(out[L], "%3d %s %s", L, w8 ? "W8" : "--", vic ? "END" : q.jam ? "jam" : "--"); }
  int w = 0, e = 0; char r1[2000] = "", r2[2000] = ""; for (int L = 0; L <= 300; L++) { if (strstr(out[L], "W8")) { w++; sprintf(r1 + strlen(r1), "%d ", L); } if (strstr(out[L], "END")) { e++; sprintf(r2 + strlen(r2), "%d ", L); } }
  printf("no pause: %s\nWorld 8 for %d of 301 lengths: %s\nending for %d of 301 lengths: %s\n", out[0], w, w > 80 ? "(many)" : r1, e, r2);  for (int L = 0; L <= 300; L++) if (L == 0 || L == 44 || L == 45 || L == 46 || L == 89 || L == 173 || L == 100) printf("%s  at 5312: %s\n", out[L], st[L]); }
