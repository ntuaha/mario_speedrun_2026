#!/usr/bin/env python3
"""Compares the shield with pins.json, the list of the tested breadboard: python3 rig/arduino/shield/check_netlist.py
Reads two things that KiCad wrote, and expects the same result from both:
  the netlist of the schematic   (report/netlist.xml, made by build.sh)
  the pads in the board file     (pad_shield.kicad_pcb)
Every net must hold exactly the expected pins: a missing wire, an extra wire and a short all fail.
--holes compares the hole positions in the drill file with the Uno's.
--selftest breaks a copy of the netlist in several ways and expects each one to be caught."""
import json, os, re, sys, xml.etree.ElementTree as ET
HERE = os.path.dirname(os.path.abspath(__file__)); PINS = json.load(open(f"{HERE}/../pins.json"))
HEADER = {"1P": "J1", "2P": "J2"}                                  # cable header for each console port
CABLE = {"GND": "1", "Latch": "2", "Clock": "3", "Data": "4", "+5V": "5"}  # the same order on both headers
EXTRA = [("J2", "GND")]                                            # not on the breadboard: GND of the 2P cable joins the common GND

def parse(text):                                                   # s-expression -> nested lists
    st = [[]]
    for m in re.finditer(r'"((?:[^"\\]|\\.)*)"|([()])|([^\s()"]+)', text):
        if m[2] == "(": st.append([])
        elif m[2] == ")": x = st.pop(); st[-1].append(x)
        else: st[-1].append(m[1] if m[1] is not None else m[3])
    return st[0][0]
sub = lambda x, k: [i for i in x if isinstance(i, list) and i and i[0] == k]

def from_schematic(path):
    r = ET.parse(path).getroot(); val = {c.get("ref"): c.findtext("value") for c in r.iter("comp")}; nets = {}; uno = {}
    for n in r.iter("net"):
        for p in n.iter("node"):
            nets.setdefault(n.get("name"), set()).add((p.get("ref"), p.get("pin")))
            if p.get("ref") == "A1": uno[p.get("pin")] = p.get("pinfunction")
    return [v for v in nets.values()], val, uno
def from_board(path):
    nets, val = {}, {}
    for f in sub(parse(open(path).read()), "footprint"):
        ref = next(p[2] for p in sub(f, "property") if p[1] == "Reference"); v = next(p[2] for p in sub(f, "property") if p[1] == "Value"); val[ref] = v
        for p in sub(f, "pad"):
            if not p[1]: continue                                  # holes without a number
            n = sub(p, "net"); nets.setdefault(n[0][-1] if n else f"{ref}.{p[1]} no net", set()).add((ref, p[1]))
    return [v for v in nets.values()], val

def ohm(s): s = s.replace(" ", "").replace("Ω", "").lower(); return float(s[:-1]) * 1000 if s.endswith("k") else float(s)
def compare(nets, val, uno):
    """returns a list of faults; an empty list means the circuit equals pins.json"""
    bad = []; of = {p: frozenset(n) for n in nets for p in n}; seen = set(); lines = []
    ref = lambda p: p[0][0]; pin = lambda name: {k for k, f in uno.items() if f and re.split(r"[/_]", f)[0] == name}
    def need(what, got, want):
        seen.add(frozenset(got)); ok = set(got) == set(want); lines.append(("ok  " if ok else "BAD ") + what)
        if not ok: bad.append(f"{what}: missing {sorted(set(want) - set(got))}, extra {sorted(set(got) - set(want))}")
    gnd = {("A1", p) for p in pin("GND")} | {(h, CABLE[s]) for h, s in EXTRA}; used = set(); pull = None
    for w in PINS["wires"]:
        h = HEADER[w["port"]]; sig = w["name"].split()[-1]; a = (h, CABLE[sig])
        if w["uno"] == "GND": gnd.add(a); continue
        d = pin("D" + w["uno"]); net = of.get(a, frozenset())
        series = [p for p in net if ref(p) == "R" and ohm(val[p[0]]) == 1000]
        if len(series) != 1 or len(d) != 1: bad.append(f"{w['name']}: expected one 1 k resistor on {a} and one Uno pin D{w['uno']}, got {series} {d}"); continue
        r, side = series[0]; used.add(r); want = {a, (r, side)}
        if w["name"] == "Latch":
            p = [q for q in net if ref(q) == "R" and q[0] != r]
            if len(p) != 1 or ohm(val[p[0][0]]) != ohm(PINS["pulldown"]["ohm"]): bad.append(f"Latch pull-down: {p}"); continue
            pull = p[0]; used.add(pull[0]); want.add(pull); gnd.add((pull[0], "21"[int(pull[1]) - 1]))
        need(f"{w['port']} pin {w['pin']:>2} {sig:5} {h}.{a[1]} - {r} 1k", net, want)
        far = (r, "21"[int(side) - 1]); need(f"{'':12} {r} - D{w['uno']}", of.get(far, frozenset()), {far, ("A1", next(iter(d)))})
    need("common GND" + (f", with {pull[0]} {PINS['pulldown']['ohm']} from Latch" if pull else ""), of.get(("J1", "1"), frozenset()), gnd)
    for h in HEADER.values(): need(f"{h}.5 console +5V joins nothing", of.get((h, CABLE["+5V"]), frozenset()), {(h, CABLE["+5V"])})
    need("J2.2 Latch of the 2P cable joins nothing (as on the breadboard)", of.get(("J2", "2"), frozenset()), {("J2", "2")})
    for n in nets:
        if len(n) > 1 and frozenset(n) not in seen: bad.append(f"net that pins.json does not know: {sorted(n)}")
    for r in val:
        if r[0] == "R" and r not in used: bad.append(f"resistor without a job: {r}")
    return bad, lines

def holes():
    """Uno header holes in the finished drill file against KiCad's own Uno footprint. That one shows the Uno from below, so it is turned over first."""
    lib = "/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints/Module.pretty/Arduino_UNO_R3.kicad_mod"; grab = lambda f: {p[1]: tuple(map(float, sub(p, "at")[0][1:3])) for p in sub(f, "pad") if p[1]}
    b = next(f for f in sub(parse(open(f"{HERE}/pad_shield.kicad_pcb").read()), "footprint") if f[1].endswith("Uno_R3_Shield_Headers")); ox, oy = map(float, sub(b, "at")[0][1:3]); ours = grab(b); want = {n: (27.94 + x, 50.8 - y) for n, (x, y) in grab(parse(open(lib).read())).items()}
    tool, drill = None, {}
    for l in open(f"{HERE}/gerber/pad_shield.drl"):
        if re.fullmatch(r"T\d+\n", l): tool = l.strip()
        m = re.match(r"X(-?[\d.]+)Y(-?[\d.]+)", l)
        if m: drill.setdefault(tool, []).append((float(m[1]) - ox, -float(m[2]) - oy))
    allh = [h for v in drill.values() for h in v]; near = lambda p, q: abs(p[0] - q[0]) < .02 and abs(p[1] - q[1]) < .02
    bad = [n for n, p in want.items() if not near(p, ours.get(n, (99, 99))) or not any(near(p, h) for h in allh)]
    print(f"Uno holes, board and drill file: {len(want) - len(bad)} of {len(want)} in place; {len(allh)} holes in all" + (f"; BAD {bad}" if bad else "")); return bool(bad) or len(allh) != 32 + 10 + 12

def selftest(nets, val, uno):
    import copy
    idx = lambda ns, p: next(i for i, n in enumerate(ns) if p in n)
    def join(a, b):
        ns = copy.deepcopy(nets); i, j = idx(ns, a), idx(ns, b); ns[i] |= ns[j]; del ns[j]; return ns, val
    def cut(a): ns = copy.deepcopy(nets); ns[idx(ns, a)].discard(a); ns.append({a}); return ns, val
    def swap(a, b): ns = copy.deepcopy(nets); i, j = idx(ns, a), idx(ns, b); ns[i].discard(a); ns[j].discard(b); ns[i].add(b); ns[j].add(a); return ns, val
    v5 = next(k for k, f in uno.items() if f and re.split(r"[/_]", f)[0] in ("5V", "+5V")); d = lambda n: ("A1", next(k for k, f in uno.items() if f and re.split(r"[/_]", f)[0] == n))
    cases = {"console +5V to Uno 5V": join(("J1", "5"), ("A1", v5)), "console +5V to GND": join(("J2", "5"), ("J2", "1")), "1P Latch and Clock swapped": swap(("J1", "2"), ("J1", "3")), "1P and 2P Data swapped at the Uno": swap(d("D6"), d("D7")),
             "2P Clock open": cut(("J2", "3")), "GND open": cut(("J1", "1")), "10 k changed to 1 k": (nets, {**val, **{r: "1k" for r in val if r[0] == "R"}}), "1 k changed to 10 k": (nets, {**val, "R1": "10k"}), "2P Latch wired": join(("J2", "2"), ("J1", "2"))}
    miss = [k for k, (n, v) in cases.items() if not compare(n, v, uno)[0]]; print(f"self-test: {len(cases) - len(miss)} of {len(cases)} faults caught" + (f"; MISSED {miss}" if miss else "")); return miss

if __name__ == "__main__":
    nets, val, uno = from_schematic(f"{HERE}/report/netlist.xml"); fail = 0
    if "--holes" in sys.argv: sys.exit(holes())
    if "--selftest" in sys.argv: sys.exit(bool(selftest(nets, val, uno)))
    for name, (n, v) in (("schematic", (nets, val)), ("board", from_board(f"{HERE}/pad_shield.kicad_pcb"))):
        bad, lines = compare(n, v, uno); fail |= bool(bad); print(f"{name} against pins.json"); print("\n".join("  " + x for x in lines + ["FAULT " + b for b in bad]))
    print("FAILED" if fail else "PASS: schematic and board equal pins.json"); sys.exit(fail)
