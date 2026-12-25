// 為什麼是 2-1: 讓遊戲自己的地圖程式把每一關解出來，檢查各項必要條件。
// 載入時改寫「世界、關卡、區域」(只為掃描地圖)，再讓捲軸一直往右，讀每欄剛解好的 13 個方塊 ($06A1)。
#include "nes.h"
static u8 map[600][13]; static int ptr[600], off[600]; static int cols; static u8 en[600];
static void wrh(NES *n, u16 pc, u16 a, u8 o, u8 v) { if (a == 0x6a0) { int c = n->ram[0x725] * 16 + n->ram[0x726]; c--; if (c >= 0 && c < 600) { memcpy(map[c], n->ram + 0x6a1, 13); ptr[c] = n->ram[0xe7] | n->ram[0xe8] << 8; off[c] = n->ram[0x72c]; if (c + 1 > cols) cols = c + 1; } } }
int main(int c, char **v) { nes_load(v[1]); static NES t; nes_power(&t); for (int i = 0; i < 60; i++) nes_frame(&t, 0, 0);
  static const u8 na[8] = {5,5,4,5,4,4,5,4};
  for (int w = 0; w < 8; w++) for (int a = 0; a < na[w]; a++) { NES n = t; for (int i = 0; i < 4; i++) nes_frame(&n, 0x10, 0); 
    // 開始後等到載入畫面，再改成目標關卡並重跑載入
    n.ram[0x75f] = w; n.ram[0x760] = a; n.ram[0x75c] = a; n.ram[0x770] = 1; n.ram[0x772] = 0; n.ram[0x773] = 0; n.ram[0x75a] = 2; 
    memset(map, 0, sizeof map); cols = 0;
    static const u8 A[8][5] = {{0x25,0x29,0xc0,0x26,0x60},{0x28,0x29,0x01,0x27,0x62},{0x24,0x35,0x20,0x63},{0x22,0x29,0x41,0x2c,0x61},{0x2a,0x31,0x26,0x62},{0x2e,0x23,0x2d,0x60},{0x33,0x29,0x01,0x27,0x64},{0x30,0x32,0x21,0x65}};
    n.ram[0x750] = A[w][a]; int tries = 0;
    h_write = wrh;
    for (int f = 0; f < 5000 && !n.jam; f++) { nes_frame(&n, 0, 0); 
      if (n.ram[0x772] == 3) { // 捲軸往右: 直接推進畫面與瑪利歐位置
        n.ram[0x747] = 0; n.ram[0x0e] = 8; n.ram[0xb5] = 1; n.ram[0xce] = 32; n.ram[0x9f] = 0; n.ram[0x79f] = 30; for (int k = 0; k < 6; k++) n.ram[0x0f + k] = 0; n.ram[0x7f8] = 4; n.ram[0x57] = 40; n.ram[0x723] = 0; }
      if (n.ram[0x770] != 1 || n.ram[0x75f] != w || n.ram[0x760] != a) break; }
    h_write = 0; printf("L %d %d %02X %d %04X %04X\n", w + 1, a, A[w][a], cols, ptr[20], n.ram[0xe9] | n.ram[0xea] << 8); for (int x = 0; x < cols; x++) { printf("%d %d", x, off[x]); for (int k = 0; k < 13; k++) printf(" %02X", map[x][k]); puts(""); } } }
