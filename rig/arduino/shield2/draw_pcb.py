#!/usr/bin/env python3
"""Writes the board of version 2: run by build.sh --redraw with KiCad's own Python. Needs report/netlist.xml.
Coordinates: mm, from the top left corner of the Uno seen from above with USB on the left (x right, y down). Tracks are laid by route.py."""
import json, math, os, sys, uuid, xml.etree.ElementTree as ET
import pcbnew as P
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); from route import route
NAME = "pad_shield2"; BRD = f"{HERE}/{NAME}.kicad_pcb"; LIB = f"{HERE}/{NAME}.pretty"; UNO = f"{HERE}/../shield/pad_shield.pretty"; SHARE = "/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints"
OX, OY = 100, 60; mm = P.FromMM; V = lambda x, y: P.VECTOR2I(mm(x + OX), mm(y + OY)); U = lambda *a: str(uuid.uuid5(uuid.NAMESPACE_URL, "pad_shield2/pcb/" + "/".join(map(str, a)))); g = lambda v: round(round(v / .254) * .254, 3)
L, R, B = 16.0, 103.0, 87.5                                        # left edge behind the Uno's USB, power jack and reset button
EX, EY = g(73.66), g(8.128); AIR = (69.5, 0, R, 6.6)               # ESP32: pin 1; no copper under its antenna
# Uno header holes, pad number as in the KiCad symbol
TOP, BOT = 2.54, 50.8
HOLES = {str(1 + i): (27.94 + 2.54 * i, BOT) for i in range(8)} | {str(9 + i): (50.8 + 2.54 * i, BOT) for i in range(6)} | {str(15 + i): (63.5 - 2.54 * i, TOP) for i in range(8)} | {str(23 + i): (41.656 - 2.54 * i, TOP) for i in range(10)}


def footprint():                                                   # sockets for the 38-pin board: rows 25.4 mm apart, and a second right row 22.86 mm apart for boards that are narrower
    os.makedirs(LIB, exist_ok=True); o = []
    for k, (x, first) in enumerate(((0, 1), (25.4, 20), (22.86, 20))):
        for i in range(19): o.append(f'(pad "{first + i}" thru_hole {"rect" if first + i == 1 else "circle"} (at {x:g} {2.54 * i:g}) (size 1.7 1.7) (drill 1) (layers "*.Cu" "*.Mask") (remove_unused_layers no) (uuid "{U("fp", k, i)}"))')
    def box(a, b, c, d, w, layer, k): o.append(f'(fp_rect (start {a:g} {b:g}) (end {c:g} {d:g}) (stroke (width {w}) (type solid)) (fill no) (layer "{layer}") (uuid "{U("box", k)}"))')
    box(-1.4, -7.4, 26.8, 47.6, .1, "F.Fab", 0); box(-1.52, -1.52, 1.52, 47.24, .05, "F.CrtYd", 1); box(21.34, -1.52, 26.92, 47.24, .05, "F.CrtYd", 2)      # the board sits 8.5 mm up in its sockets, so small parts fit below it
    o.append(f'(fp_line (start -1.4 -1.4) (end -1.4 47.1) (stroke (width 0.15) (type solid)) (layer "F.SilkS") (uuid "{U("sl")}"))'); o.append(f'(fp_line (start 26.8 -1.4) (end 26.8 47.1) (stroke (width 0.15) (type solid)) (layer "F.SilkS") (uuid "{U("sr")}"))')
    for x in (0, 25.4): o.append(f'(model "${{KICAD10_3DMODEL_DIR}}/Connector_PinSocket_2.54mm.3dshapes/PinSocket_1x19_P2.54mm_Vertical.step" (offset (xyz {x:g} 0 0)) (scale (xyz 1 1 1)) (rotate (xyz 0 0 0)))')
    t = lambda k, v, y: f'(property "{k}" "{v}" (at 12.7 {y} 0) (layer "F.Fab") (uuid "{U("prop", k)}") (effects (font (size 1 1) (thickness 0.15))))'
    open(f"{LIB}/ESP32_DevKitC_Sockets.kicad_mod", "w").write('(footprint "ESP32_DevKitC_Sockets" (version 20260206) (generator "draw_pcb") (layer "F.Cu") (descr "Sockets for an ESP32-DevKitC V4 with 38 pins, antenna up. Right row at 25.4 mm or 22.86 mm: fit one of the two.") '
        + t("Reference", "REF**", 20) + t("Value", "ESP32_DevKitC_Sockets", 23) + "(attr through_hole) " + "\n".join(o) + ")\n")
footprint()

if os.path.exists(BRD): os.remove(BRD)
b = P.NewBoard(BRD); b.SetCopperLayerCount(2); b.GetDesignSettings().m_HoleClearance = mm(.3); root = ET.parse(f"{HERE}/report/netlist.xml").getroot(); net = {}; pad = {}
for n in root.iter("net"):
    if n.get("name").startswith("unconnected-"): n.set("name", n.get("name").replace("/", "{slash}"))   # as KiCad writes it in a board
    k = P.NETINFO_ITEM(b, n.get("name")); b.Add(k); net[n.get("name")] = k
    for p in n.iter("node"): pad[p.get("ref"), p.get("pin")] = n.get("name")
#        place   x      y      turn
PLACE = {"A1": (0, 0, 0), "U1": (EX, EY, 0), "J1": (g(60.7), g(76.2), 270), "J2": (g(100.1), g(76.2), 270), "R6": (g(49), g(26.9), 180), "C1": (g(66.5), g(54.4), 0), "H1": (19.6, 83.3, 0), "H2": (99.2, 59.2, 0),
         "D18": (g(79), g(12.2), 0), "R24": (g(79), g(17), 0), "R25": (g(79), g(21.8), 0), "R26": (g(79), g(26.6), 0), "R23": (g(79), g(31.4), 0)} | {f"R{i + 1}": (g(49 - 5 * i), g(20.66), 90) for i in range(5)}
LED = {"Left": (0, 5), "Up": (5, 0), "Down": (5, 10), "Right": (10, 5), "Select": (16.2, 8), "Start": (22.4, 8), "B": (27.2, 3.6), "A": (32.6, 3.6)}; names = [f"{p}_{k}" for p in ("1P", "2P") for k in LED]; SPOT = {}
for i, n in enumerate(names): x, y = LED[n[3:]]; SPOT[n] = (25 + 39.4 * (n[0] == "2") + x, 62 + y); PLACE[f"R{7 + i}"] = (g(24.9 + 39.4 * (i // 8) + 3.1 * (i % 8)), g(85.6), 90)
SPOT["Ready"] = (61.6, 60.9)
for i, n in enumerate(names + ["Ready"]): PLACE[f"D{1 + i}"] = (g(SPOT[n][0] - 1.27), g(SPOT[n][1]), 0)
fps = {}
def text(t, x, y, z=1.0, a=0, just=0, layer=P.F_SilkS, bold=False):
    k = P.PCB_TEXT(b); k.SetText(t); k.SetPosition(V(x, y)); k.SetTextSize(P.VECTOR2I(mm(z), mm(z))); k.SetTextThickness(mm(z * (0.2 if bold else 0.15))); k.SetTextAngleDegrees(a); k.SetLayer(layer)
    k.SetHorizJustify((P.GR_TEXT_H_ALIGN_CENTER, P.GR_TEXT_H_ALIGN_LEFT, P.GR_TEXT_H_ALIGN_RIGHT)[just]); k.SetMirrored(layer == P.B_SilkS); b.Add(k)
for c in root.iter("comp"):
    ref = c.get("ref"); lib, name = c.findtext("footprint").split(":"); f = P.FootprintLoad(UNO if lib == "pad_shield" else LIB if lib == NAME else f"{SHARE}/{lib}.pretty", name); x, y, a = PLACE[ref]; fps[ref] = f
    f.SetFPID(P.LIB_ID(lib, name)); f.SetReference(ref); f.SetValue(c.findtext("value")); f.SetPath(P.KIID_PATH("/" + c.findtext("tstamps"))); b.Add(f); f.SetPosition(V(x, y)); f.SetOrientationDegrees(a)
    for fl in c.iter("field"):
        if fl.get("name") in ("Datasheet", "Description"): f.SetField(fl.get("name"), fl.text or ""); f.GetField(fl.get("name")).SetVisible(False)
    for p in f.Pads():
        if (ref, p.GetNumber()) in pad: p.SetNet(net[pad[ref, p.GetNumber()]])
    if c.findtext("footprint") == "LED_THT:LED_D3.0mm": next(p for p in f.Pads() if p.GetNumber() == "1").SetLocalZoneConnection(P.ZONE_CONNECTION_NONE)      # has its own ground track
    r, v = f.Reference(), f.Value(); size = lambda k, z: (k.SetTextSize(P.VECTOR2I(mm(z), mm(z))), k.SetTextThickness(mm(z * .15))); num = int(ref[1:])
    def put(k, dx, dy, turn=0, z=1): k.SetLayer(P.F_SilkS); k.SetPosition(V(dx, dy)); k.SetTextAngleDegrees(turn); size(k, z)
    fab = P.B_Fab if ref == "A1" else P.F_Fab; r.SetLayer(fab); v.SetLayer(fab)
    if ref[0] == "R" and num <= 5: put(r, x - 2.25, y - 2.48, 90); put(v, x - 2.25, y - 6.68, 90)
    elif ref == "R6": put(r, x - 8.18, y + 2.2); put(v, x - 3.68, y + 2.2)
    elif ref[0] == "R" and 7 <= num <= 22: put(r, x, y - 5.08, 90, .9)
    elif ref[0] == "R" or ref == "D18": put(r, x + (1.7 if ref != "D18" else 3), y - 2.1); put(v, x + (6.8 if ref != "D18" else 7.7), y - 2.1)
    elif ref == "C1": put(r, x - 5.2, y - .4, 0, .9); put(v, x - 5.2, y + 1.1, 0, .9)

CU = []                                                            # every hole with copper, for the router
for f in fps.values():
    for p in f.Pads():
        q = p.GetPosition(); x, y = P.ToMM(q.x) - OX, P.ToMM(q.y) - OY; CU.append((x, y, (P.ToMM(p.GetSize().x) / 2) * (1 if p.GetShape() == P.PAD_SHAPE_CIRCLE or p.GetShape() == P.PAD_SHAPE_OVAL else 1.42), p.GetNetname() or None, 0) if p.GetNumber() else (x, y, 3.2, None, 0))      # square pads: out to the corner; M3 screw heads stay clear of tracks
count = {}
for c in CU: count[c[3]] = count.get(c[3], 0) + 1
short = lambda n: n.split("/")[-1]; lay = [n for n in count if n and count[n] > 1]; span = lambda n: max(abs(a[0] - b[0]) + abs(a[1] - b[1]) for a in CU for b in CU if a[3] == b[3] == n)
lay.sort(key=lambda n: (n == "GND", short(n) != "+5V_Uno", span(n), n)); wide = {n: 0.8 for n in lay if short(n) == "+5V_Uno"}      # GND gets tracks too: the pours alone are cut into islands by the other tracks
segs, vias, rounds = route((L, 0, R, B), CU, lay, [AIR], wide=wide); print(f"router: {len(lay)} nets, {rounds} paths laid, {sum(map(len, vias.values()))} vias")
def via(name, x, y): t = P.PCB_VIA(b); t.SetPosition(V(x, y)); t.SetWidth(mm(.8)); t.SetDrill(mm(.4)); t.SetNet(net[name]); b.Add(t)
for n, s in segs.items():
    for a, z, l, w in s: t = P.PCB_TRACK(b); t.SetStart(V(*a)); t.SetEnd(V(*z)); t.SetWidth(mm(w)); t.SetLayer((P.F_Cu, P.B_Cu)[l]); t.SetNet(net[n]); b.Add(t)
    for x, y in vias[n]: via(n, x, y)
for layer in (P.F_Cu, P.B_Cu):                                     # ground on both sides, except under the antenna
    z = P.ZONE(b); z.SetLayer(layer); z.SetNet(net["GND"]); q = z.Outline(); q.NewOutline()
    for x, y in ((L + 2, .6), (AIR[0], .6), (AIR[0], AIR[3]), (R - .6, AIR[3]), (R - .6, B - 2), (R - 2, B - .6), (L + 2, B - .6), (L + .6, B - 2), (L + .6, 2)): q.Append(V(x, y))
    z.SetLocalClearance(mm(0.3)); z.SetMinThickness(mm(0.25)); z.SetPadConnection(P.ZONE_CONNECTION_THERMAL); z.SetThermalReliefGap(mm(0.35)); z.SetThermalReliefSpokeWidth(mm(0.5)); z.SetIslandRemovalMode(P.ISLAND_REMOVAL_MODE_ALWAYS); b.Add(z)
for h in ("H1", "H2"):                                            # no copper under the screw heads
    z = P.ZONE(b); z.SetIsRuleArea(True); z.SetDoNotAllowZoneFills(True); z.SetDoNotAllowTracks(True); z.SetDoNotAllowVias(True); z.SetDoNotAllowPads(False); z.SetDoNotAllowFootprints(False); s = P.LSET(); s.AddLayer(P.F_Cu); s.AddLayer(P.B_Cu); z.SetLayerSet(s); q = z.Outline(); q.NewOutline()
    for k in range(24): q.Append(V(PLACE[h][0] + 3.2 * math.cos(k * math.pi / 12), PLACE[h][1] + 3.2 * math.sin(k * math.pi / 12)))
    b.Add(z)
def edge(kind, *p):
    s = P.PCB_SHAPE(b); s.SetLayer(P.Edge_Cuts); s.SetWidth(mm(0.1))
    if kind == "line": s.SetShape(P.SHAPE_T_SEGMENT); s.SetStart(V(*p[0])); s.SetEnd(V(*p[1]))
    else: s.SetShape(P.SHAPE_T_ARC); s.SetArcGeometry(*(V(*q) for q in p))
    b.Add(s)
r = 2; k = r * (1 - 2 ** -.5)
edge("line", (L + r, 0), (R - r, 0)); edge("arc", (R - r, 0), (R - k, k), (R, r)); edge("line", (R, r), (R, B - r)); edge("arc", (R, B - r), (R - k, B - k), (R - r, B)); edge("line", (R - r, B), (L + r, B)); edge("arc", (L + r, B), (L + k, B - k), (L, B - r)); edge("line", (L, B - r), (L, r)); edge("arc", (L, r), (L + k, k), (L + r, 0))


for p, x in (("1P", 44.2), ("2P", 83.6)): text(p, x, 62.6, 2.6, bold=True)
for n, (x, y) in SPOT.items(): text(n[3:].upper() if n != "Ready" else "READY", x, y - 2.9, .9)
for x0, t in ((g(60.7), ("GND", "LATCH", "CLOCK", "DATA", "+5V key")), (g(100.1), ("GND", "n/c", "CLOCK", "DATA", "+5V key"))):
    for i, s in enumerate(t): text(s, x0 - 2.54 * i, 74.9, 0.9, 90, just=1)
for pin, t in (("15", "RX"), ("16", "TX"), ("17", "D2"), ("18", "D3"), ("21", "D6"), ("22", "D7"), ("23", "D8")): text(t, HOLES[pin][0], 0.95, 0.8)
text("5V", HOLES["5"][0], 48.9, 0.8); text("GND", 41.91, 48.9, 0.8)
text("PAD SHIELD 2", 17.5, 29.5, 1.4, just=1, bold=True); text("rev 2, for Uno R3", 17.5, 31.8, 1, just=1); text("< USB side", 17.5, 9.5, 1, just=1)
text("Keep the Uno powered while the console is on.", 17.5, 35.2, 1, just=1, bold=True); text("Console +5V: DO NOT CONNECT. Cut the key pins off.", 17.5, 37.2, 1, just=1, bold=True); text("One USB cable at a time: Uno or ESP32, not both.", 17.5, 39.2, 1, just=1, bold=True); text("R7-R23: 1k", 17.5, 41.4, 1, just=1); text("LED: short leg = square pad", 17.5, 43.2, 1, just=1)
text("ESP32-DevKitC", 87, 38.5, 1.2, bold=True); text("antenna up, USB down", 87, 40.6, .9); text("right row: use the one", 87, 43, .9); text("that fits your board", 87, 44.6, .9); text("antenna: no copper here", 86.5, 3.3, .9)
for i, row in enumerate((("PAD SHIELD 2, for Arduino Uno R3",), ("Header pin", "15-pin", "7-pin SFC"), ("1 GND", "1", "7"), ("2 Latch (1P)", "12", "3"), ("3 Clock", "9", "2"), ("4 Data", "8", "4"), ("5 key, no pin", "15", "1"), ("SFC: not tested yet",))):
    for x, t in zip((62, 46.5, 37.5), row): text(t, x, 29.5 + 2.3 * i, 1.1, just=1, layer=P.B_SilkS, bold=i == 0)
b.BuildConnectivity(); P.ZONE_FILLER(b).Fill(b.Zones())
fill = [z.GetFilledPolysList(z.GetLayer()) for z in b.Zones() if not z.GetIsRuleArea()]; n = 0; up = {}      # join the two pours with vias: wherever that connects separate pieces of ground, and every 10 mm
def piece(l, x, y):                                                # which piece of the pour has room for a via here
    ring = [(x, y)] + [(x + .45 * math.cos(k * math.pi / 4), y + .45 * math.sin(k * math.pi / 4)) for k in range(8)]
    return next(((l, i) for i in range(fill[l].OutlineCount()) if all(fill[l].Contains(V(*q), i) for q in ring)), None)
def top(q):
    while up.get(q, q) != q: q = up[q]
    return q
for coarse in (True, False):
    for i in range(1, int((R - L) / 1.27)):
        for j in range(1, int(B / 1.27)):
            x, y = L + .5 + 1.27 * i, .5 + 1.27 * j
            if coarse and (i % 8 != 4 or j % 8 != 4) or any(math.dist((x, y), c[:2]) < c[2] + .9 for c in CU): continue
            p, q = piece(0, x, y), piece(1, x, y)
            if p and q and (coarse or top(p) != top(q)): up[top(p)] = top(q); via("GND", x, y); n += 1
print(f"{n} ground vias"); b.BuildConnectivity(); P.ZONE_FILLER(b).Fill(b.Zones())
tb = b.GetTitleBlock(); tb.SetTitle("Famicom pad shield 2: Bluetooth and lights"); tb.SetRevision("2"); tb.SetDate("2027-01-02"); tb.SetComment(0, "Not built yet"); b.SetTitleBlock(tb)
pro = open(f"{HERE}/pad_shield2.kicad_pro").read(); P.SaveBoard(BRD, b); open(f"{HERE}/pad_shield2.kicad_pro", "w").write(pro); print("board written")
