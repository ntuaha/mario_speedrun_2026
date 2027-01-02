#!/usr/bin/env python3
"""Checks version 2 of the shield: python3 rig/arduino/shield2/check_netlist.py
1. The console side must be the tested circuit: everything new is taken away, and the rest goes through the check of version 1 against ../pins.json.
2. Nothing new may touch a console wire, except the common ground.
3. The new part (ESP32, lights, serial link) must hold exactly the nets written below and in pins.json.
Both the schematic (report/netlist.xml) and the board file are checked. --holes: Uno and ESP32 holes in the drill file. --selftest: breaks a copy in several ways and expects each fault to be caught."""
import importlib.util, json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); s = importlib.util.spec_from_file_location("v1", f"{HERE}/../shield/check_netlist.py"); v1 = importlib.util.module_from_spec(s); s.loader.exec_module(v1)
MAP = json.load(open(f"{HERE}/pins.json")); NET, PCB = f"{HERE}/report/netlist.xml", f"{HERE}/pad_shield2.kicad_pcb"
J2 = "3V3 EN 36 39 34 35 32 33 25 26 27 14 12 GND 13 9 10 11 5V".split(); J3 = "GND 23 22 TX RX 21 GND 19 18 5 17 16 4 0 2 15 8 7 6".split()      # Espressif's user guide, antenna up
GPIO = {n: ("U1", str(i + 1)) for i, n in enumerate(J2 + J3) if n != "GND"}; EGND = {("U1", str(i + 1)) for i, n in enumerate(J2 + J3) if n == "GND"}
OLD = {"A1", "J1", "J2"} | {f"R{i}" for i in range(1, 7)}
def compare(nets, val, uno):
    pin = lambda n: next(("A1", k) for k, f in uno.items() if f and re.split(r"[/_]", f)[0] in (n, "+" + n)); new = {pin("D0"), pin("D1"), pin("5V")}; old = lambda p: p[0] in OLD and p not in new; gnd = ("J1", "1")
    bad, lines = v1.compare([{p for p in n if old(p)} for n in nets if any(map(old, n))], {r: v for r, v in val.items() if r in OLD}, uno)
    for n in nets:
        if gnd not in n and any(map(old, n)) and not all(map(old, n)): bad.append(f"new part on a console wire: {sorted(n)}")
    of = {p: frozenset(n) for n in nets for p in n}; seen = set(); ohm = lambda r, v: v1.ohm(val.get(r, "0")) == v
    def need(what, want):
        got = of.get(next(iter(want)), frozenset()); seen.add(got)
        if got != want: bad.append(f"{what}: missing {sorted(want - got)}, extra {sorted(got - want)}")
        lines.append(("ok  " if got == want else "BAD ") + what)
    ground = {p for p in of.get(gnd, ()) if old(p)} | EGND | {("C1", "2"), ("R26", "2")}; lamps = 0
    for name, g in [(f"{p} {k}", g) for p, d in MAP["lights"].items() for k, g in d.items()] + [("Ready", MAP["ready"])]:
        r = [p for p in of.get(GPIO[str(g)], ()) if p[0][0] == "R"]; d = [p for p in of.get((r[0][0], "21"[int(r[0][1]) - 1]), ()) if p[0][0] == "D"] if len(r) == 1 else []
        if len(d) != 1 or val[d[0][0]] != name or not ohm(r[0][0], 1000) or d[0][1] != "2": bad.append(f"light {name}: GPIO {g} must go through 1 k to the long leg of its own LED, got {r} {d}"); continue
        need(f"GPIO {g:>2} - {r[0][0]} 1k", {GPIO[str(g)], r[0]}); need(f"     {r[0][0]} - {d[0][0]} {name}", {(r[0][0], "21"[int(r[0][1]) - 1]), d[0]}); ground.add((d[0][0], "1")); lamps += 1
    need("5 V from the Uno to the ESP32", {pin("5V"), GPIO["5V"], ("C1", "1"), ("R24", "1")}); need("Uno RX: pulled up by R24, pulled down through D18", {pin("D0"), ("R24", "2"), ("D18", "2")}); need("ESP32 TX on the cathode of D18", {GPIO[str(MAP["to_uno"])], ("D18", "1")})
    need("Uno TX into R25", {pin("D1"), ("R25", "1")}); need("ESP32 RX between R25 and R26", {GPIO[str(MAP["from_uno"])], ("R25", "2"), ("R26", "1")}); need("ground", frozenset(ground))
    for r, v in (("R24", 10000), ("R25", 10000), ("R26", 20000)):
        if not ohm(r, v): bad.append(f"{r} must be {v} ohm, is {val.get(r)}")
    if lamps != 17: bad.append(f"{lamps} lights, wanted 17")
    for n in nets:
        if len(n) > 1 and frozenset(n) not in seen and not any(map(old, n)): bad.append(f"unknown net: {sorted(n)}")
    return bad, lines
def holes():
    f = {x[1].split(":")[-1]: x for x in v1.sub(v1.parse(open(PCB).read()), "footprint")}; d = [(float(m[1]), -float(m[2])) for m in re.finditer(r"^X(-?[\d.]+)Y(-?[\d.]+)", open(f"{HERE}/gerber/pad_shield2.drl").read(), re.M)]; bad = 0
    lib = v1.parse(open("/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints/Module.pretty/Arduino_UNO_R3.kicad_mod").read()); uno = [(27.94 + float(a[1]), 50.8 - float(a[2])) for p in v1.sub(lib, "pad") if p[1] for a in v1.sub(p, "at")]      # KiCad's Uno is seen from below: turn it over
    for name, want in (("Uno_R3_Shield_Headers", uno), ("ESP32_DevKitC_Sockets", [(x, 2.54 * i) for x in (0, 25.4, 22.86) for i in range(19)])):
        ox, oy = map(float, v1.sub(f[name], "at")[0][1:3]); ok = sum(any(abs(x + ox - a) < .02 and abs(y + oy - b) < .02 for a, b in d) for x, y in want); bad |= ok != len(want); print(f"{name}: {ok} of {len(want)} holes in the drill file")
    return bad
def selftest(nets, val, uno):
    import copy
    idx = lambda ns, p: next(i for i, n in enumerate(ns) if p in n); a = lambda n: next(("A1", k) for k, f in uno.items() if f and re.split(r"[/_]", f)[0] in (n, "+" + n))
    def join(p, q): ns = copy.deepcopy(nets); i, j = idx(ns, p), idx(ns, q); ns[i] |= ns[j]; del ns[j]; return ns, val
    def cut(p): ns = copy.deepcopy(nets); ns[idx(ns, p)].discard(p); ns.append({p}); return ns, val
    def swap(p, q): ns = copy.deepcopy(nets); i, j = idx(ns, p), idx(ns, q); ns[i].discard(p); ns[j].discard(q); ns[i].add(q); ns[j].add(p); return ns, val
    g = lambda p, k: GPIO[str(MAP["lights"][p][k])]
    cases = {"console +5V to Uno 5V": join(("J1", "5"), a("5V")), "console +5V to GND": join(("J2", "5"), ("J2", "1")), "1P Latch and Clock swapped": swap(("J1", "2"), ("J1", "3")), "1P and 2P Data swapped": swap(a("D6"), a("D7")), "2P Clock open": cut(("J2", "3")), "console wire on an ESP32 pin": join(("J1", "4"), GPIO["15"]),
             "5 V on the 3.3 V pin": swap(GPIO["5V"], GPIO["3V3"]), "two lights swapped": swap(g("1P", "A"), g("1P", "B")), "LED the wrong way round": swap(("D1", "1"), ("D1", "2")), "diode the wrong way round": swap(("D18", "1"), ("D18", "2")), "divider upside down": (nets, {**val, "R25": "20k", "R26": "10k"}), "Uno TX straight into the ESP32": join(("R25", "1"), ("R25", "2")), "ESP32 ground open": cut(("U1", "14")), "two GPIO shorted": join(g("2P", "Up"), g("2P", "Down")), "LED resistor 10 k": (nets, {**val, "R7": "10k"})}
    miss = [k for k, (n, v) in cases.items() if not compare(n, v, uno)[0]]; print(f"self-test: {len(cases) - len(miss)} of {len(cases)} faults caught" + (f"; MISSED {miss}" if miss else "")); return bool(miss)
if __name__ == "__main__":
    nets, val, uno = v1.from_schematic(NET); fail = 0
    if "--holes" in sys.argv: sys.exit(holes())
    if "--selftest" in sys.argv: sys.exit(selftest(nets, val, uno))
    for name, (n, v) in (("schematic", (nets, val)), ("board", v1.from_board(PCB))):
        bad, lines = compare(n, v, uno); fail |= bool(bad); print(f"{name}: {len(lines)} connections"); print("\n".join("  " + x for x in lines + ["FAULT " + b for b in bad]))
    print("FAILED" if fail else "PASS: the console side equals ../pins.json, the new part equals pins.json"); sys.exit(fail)
