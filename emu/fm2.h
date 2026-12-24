// 讀 FM2 按鍵列；位元序 R L D U Start Select B A = 1,2,4,8,16,32,64,128
static int fm2(const char *f, u8 **p1, u8 **p2) {
  FILE *h = fopen(f, "r"); char l[512]; int n = 0, cap = 1 << 18; *p1 = malloc(cap); *p2 = malloc(cap);
  while (fgets(l, 512, h)) { if (l[0] != '|') continue; char *e = strchr(l + 1, '|') + 1; u8 v[2] = {0, 0};
    for (int k = 0; k < 2; k++) { if (*e != '|' && *e != '\n' && *e) { for (int i = 0; i < 8; i++) if (e[i] != '.' && e[i] != ' ') v[k] |= 1 << i; e += 8; } if (*e != '|') break; e++; }
    (*p1)[n] = v[0]; (*p2)[n++] = v[1]; }
  fclose(h); return n; }
