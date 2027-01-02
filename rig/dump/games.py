#!/usr/bin/env python3
"""games.py CARTRIDGE.nes [OUT.json] : the list of games of a 110-in-1 cartridge (iNES mapper 225) with the banks that each of them starts with.
It does what a player does: switch on, turn the page with Select, go to the line, press Start. Build first: see games.c."""
import ctypes, json, os, sys; from multiprocessing import Pool
HERE = os.path.dirname(os.path.abspath(__file__))
def start(rom):
    L = ctypes.CDLL(HERE + "/../../out/multi/games.dylib"); assert L.sim_load(rom.encode()) == 0; L.sim_power(1); [L.sim_frame() for _ in range(120)]; return L
def press(L, b):
    for _ in range(12): L.uno_push(b)
    for _ in range(28): L.sim_frame()
def page(a):
    """number and name of every line: the menu's picture codes are ASCII"""
    rom, p = a; L = start(rom); [press(L, 0x20) for _ in range(p)]; b = (ctypes.c_ubyte * 2048)(); L.g_nt(b); r = []
    for y in range(30):
        t = "".join(chr(c) if 32 < c < 127 else " " for c in b[y * 32:y * 32 + 32]).strip()
        if "." in t and t.split(".")[0].isdigit(): r.append((int(t.split(".")[0]), " ".join(t.split(".", 1)[1].split())))
    return r
def game(a):
    rom, p, line, no, name = a; L = start(rom); [press(L, 0x20) for _ in range(p)]
    while L.sim_ram(0x33) != line: press(L, 8 if L.sim_ram(0x33) > line else 4)                     # $32 = page, $33 = line
    assert L.sim_ram(0x32) == p + 1; L.uno_clear(); [L.uno_push(0x10) for _ in range(12)]
    for _ in range(80):
        L.sim_frame()
        if L.g_first() >= 0: break
    return dict(no=no, name=name, program=[L.g_bank(0), L.g_bank(1)], pictures=L.g_bank(2), horizontal=L.g_bank(3), start=L.g_first(), stub=bytes(L.sim_ram(0x400 + i) for i in range(16)).hex())
if __name__ == "__main__":
    rom = sys.argv[1]
    with Pool(4) as q: P = q.map(page, [(rom, p) for p in range(6)]); G = q.map(game, [(rom, p, i, *x) for p, r in enumerate(P) for i, x in enumerate(r)], 3)
    for g in G: print(f"{g['no']:3} {g['name']:22} program banks {g['program'][0]:3} {g['program'][1]:3}  pictures {g['pictures']:3}  start ${g['start'] & 65535:04X}")
    print(len(G), "entries,", len({tuple(g["program"]) for g in G}), "different programs; banks never used by a start:", [b for b in range(128) if not any(b in g["program"] for g in G)])
    if len(sys.argv) > 2: json.dump(G, open(sys.argv[2], "w"))
