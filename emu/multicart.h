// The Mario game of the 110-in-1 cartridge (its 32 KB were read from the real console, rig/dump/). Before it starts the game, the cartridge's menu leaves a short routine at $0140; the game calls it to ask for the B button.
// Its bytes were not read: this is the simplest routine that gives the same result as the console.
static void cart_power(NES *n) { static const u8 s[] = {0xa5, 0x0a, 0x29, 0x40, 0x60}; nes_power(n); if (PRG[0x353b] == 0x20 && PRG[0x353c] == 0x40) memcpy(n->ram + 0x140, s, sizeof s); }
