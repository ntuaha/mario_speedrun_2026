"""Types the music program into Super Mario Bros. with the two pads.  SMB1_ROM=your.nes python music/make.py OUT.txt
Frames 2-3449 are Mikola Lysenko's input (ratnes, MIT). Then, with the same way in as nn/build.py:
  A one instruction a frame spells a 25-byte loader in the zero page   B it takes one byte a frame, pad 1 XOR pad 2: a second loader
  C that one takes the music program into $0400 and starts it. After that both pads are let go for good."""
import os, sys; H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [H, H + "/../nn"]
from build import *; import importlib.util
import player
def loaders(n):
    base, s1, old = stages(); G = base + 8; end = player.ORG + n      # keep the length, so the loader stays at the same, tested place
    s2 = asm(base + 25, [h("a960 85") + s8(base + 19), ("L", "a"), h("20") + lo(G), ("L", "sa"), b"\x8d" + lo(player.ORG), ("z", 0xe6, "sa", 1), ("b", 0xd0, "c"), ("z", 0xe6, "sa", 2), ("L", "c"),
        ("z", 0xa5, "sa", 1), b"\xc9" + lo(end)[:1], ("b", 0xd0, "a"), ("z", 0xa5, "sa", 2), b"\xc9" + lo(end)[1:], ("b", 0xd0, "a"), h("4c") + lo(player.ORG)])[0]
    assert len(s2) <= len(old); return base, s1, s2 + b"\xea" * (len(old) - len(s2))
def make():
    code, sym = player.program(); P = [tuple(int(x, 16) for x in l.split()) for l in open(H + "/../data/run3416.txt")][:3450]; n = Nes()
    for a, b in P[2:]: n.frame(a, b)
    L, s1, s2 = loaders(len(code)); z = n.ram[:256].copy(); jobs = [[(o, L + i) for o in min(bfs(int(z[L + i]))[v], key=lambda k: sum(x & 0x20 > 0 for x in k))] for i, v in enumerate(s1)]
    A = schedule(jobs, P[-1]); j = (0x4c, L); A += [(0x0c, 0)] * bool((A[-1][0] & 0x4c | A[-1][1] & L) & 0x30) + [j]
    out = P + A + encode(s2 + bytes(16) + code, j)
    print(f"loader at ${L:02X}: {len(A)} frames of typing, {len(s2) + 16 + len(code)} bytes; program {len(code)} bytes; last input on frame {len(out) - 1}"); return out, code
if __name__ == "__main__":
    out, code = make(); n = Nes()
    for a, b in out[2:] + [(0, 0)] * 30: n.frame(a, b)
    ok = n.ram[player.ORG:player.ORG + len(code)].tobytes() == code; print("program in memory:", "right" if ok else "WRONG", "| PC", n.b.raw[:2][::-1].hex()); open(sys.argv[1], "w").writelines(f"{a:02x} {b:02x}\n" for a, b in out + [(0, 0)] * 60); sys.exit(not ok)
