"""Where JMP ($1F4A) can go: counts and the 256x256 map from emu/weird. targets.py weird.tsv [map.txt]
Row = P2 (high byte), column = P1 (low byte). 0 carries on, 1 CPU stops, 2 hangs, 3 = P1 holds B, so the JMP never happens."""
import sys
g = [[3] * 256 for _ in range(256)]; seen, pad = set(), set()
ok = lambda b: b & 3 != 3 and b & 12 != 12          # an ordinary D-pad cannot press opposite directions
for l in list(open(sys.argv[1]))[1:]:
    c = l.split("\t"); p1, p2, r = int(c[0], 16), int(c[1], 16), int(c[2])
    if p1 & 0x40: continue
    g[p2][p1] = r
    if r == 0:
        seen.add(c[3])
        if ok(p1) and ok(p2): pad.add(c[3])
n = [sum(x.count(k) for x in g) for k in range(4)]
print(f"no JMP (P1 holds B) {n[3]}; JMP happens {sum(n[:3])}: carries on {n[0]}, hangs {n[2]}, CPU stops {n[1]}")
print(f"different screens {len(seen)}, on an ordinary D-pad {len(pad)}")
for a, b, t in ((0, 0x20, "$0000-$1FFF"), (0x20, 0x40, "$2000-$3FFF"), (0x40, 0x80, "$4000-$7FFF"), (0x80, 0x100, "$8000-$FFFF")): print(t, "carries on", sum(x.count(0) for x in g[a:b]))
if len(sys.argv) > 2: open(sys.argv[2], "w").write("\n".join("".join(map(str, x)) for x in g) + "\n")
