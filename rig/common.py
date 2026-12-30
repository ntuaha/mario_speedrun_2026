"""Shared parts: reference pictures from our emulator, and video reading."""
import os, subprocess, sys
import numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT + "/scripts")
NES_FPS = 39375000 / 11 * 6 / 4 / (341 * 262 - .5)      # NTSC console: 60.0988 frames per second
_hex = "666666 002A88 1412A7 3B00A4 5C007E 6E0040 6C0600 561D00 333500 0B4800 005200 004F08 00404D 0 0 0 ADADAD 155FD9 4240FF 7527FE A01ACC B71E7B B53120 994E00 6B6D00 388700 0C9300 008F32 007C8D 0 0 0 FFFEFF 64B0FF 9290FF C676FF F36AFF FE6ECC FE8170 EA9E22 BCBE00 88D800 5CE430 45E082 48CDDE 4F4F4F 0 0 FFFEFF C0DFFF D3D2FF E8C8FF FBC2FF FEC4EA FECCC5 F7D8A5 E4E594 CFEF96 BDF4AB B3F3CC B5EBF2 B8B8B8 0 0".split()
PAL = np.array([[int(h, 16) >> s & 255 for s in (16, 8, 0)] for h in _hex], np.uint8)      # same table as scripts/cmp.py

def load_rom(path):
    from nes import L
    assert L.L_load(os.path.abspath(path).encode()) == 0, "cannot load " + path

def console(phase=None):
    """A console at the start of a title round. The demo is not quite the same each round: it depends on the game's 21-step timer ($077F) when the round starts,
    and on nothing else (checked over 37 rounds, although the random numbers differ). phase None = from power-on."""
    from nes import Nes
    c = Nes()
    if phase is None: return c
    p = None
    while True:
        c.frame(0, 0); q = (int(c.ram[0x770]), int(c.ram[0x772]))
        if p == (0, 0) and q == (0, 1) and c.ram[9] == 0 and c.ram[0x7a7] != 0x52: c.ram[0x77f] = phase; return c
        p = q

def cartridge_quirk(c):
    """Our cartridge starts the demo at timer value 1 with Mario 16/256 to 40/256 of a pixel further right than the known program does (which has exactly 0).
    Nobody can see that, but 700 frames later he drops off a pipe one frame earlier, hits the second enemy differently and the round is 1,584 frames instead of 1,558.
    Why the cartridge does this is not known. Call before every frame; it only acts while Mario stands on the title screen."""
    r = c.ram
    if r[0x770] == 0 and r[0x717] == 0 and r[0x0e] == 8: r[0x400] = 24

def reference(n, rom=None, visit=None, phase=None):
    """n frames with no buttons pressed: title screen, then the built-in demo, repeating. Palette numbers, n x 240 x 256.
    visit(i, console) is called after every frame. phase 1 = our cartridge (see cartridge_quirk)."""
    if rom: load_rom(rom)
    c = console(phase); out = np.empty((n, 240, 256), np.uint8)
    for i in range(n):
        if phase == 1: cartridge_quirk(c)
        c.frame(0, 0); out[i] = c.img()
        if visit: visit(i, c)
    return out & 63

def probe(path):
    """Timestamp of every stored frame (seconds), width, height."""
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height:packet=pts_time", "-of", "csv=p=0", path], capture_output=True, text=True, check=True).stdout.split()
    w = h = None; t = []
    for l in r:
        f = l.strip(",").split(",")
        if len(f) == 2 and "." not in l: w, h = int(f[0]), int(f[1])
        else: t.append(float(f[0]))
    return np.sort(np.array(t)), w, h

def frames(path, w, h, vf=None, extra=()):
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", path, *extra, *(["-vf", vf] if vf else []), "-fps_mode", "passthrough", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    n = w * h * 3
    while len(b := p.stdout.read(n)) == n: yield np.frombuffer(b, np.uint8).reshape(h, w, 3)
    p.wait()
