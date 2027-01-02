#!/usr/bin/env python3
"""Writes the board: run by build.sh --redraw with KiCad's own Python. Needs report/netlist.xml.
Coordinates: mm, from the top left corner of the Uno seen from above with USB on the left (x right, y down).
KiCad's library footprint Arduino_UNO_R3 shows the Uno from below, so on the front of a shield it would be mirrored. pad_shield.pretty holds our own."""
import os, uuid, xml.etree.ElementTree as ET
import pcbnew as P
HERE = os.path.dirname(os.path.abspath(__file__)); BRD = f"{HERE}/pad_shield.kicad_pcb"; LIB = f"{HERE}/pad_shield.pretty"; SHARE = "/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints"
OX, OY = 100, 60; mm = P.FromMM; V = lambda x, y: P.VECTOR2I(mm(x + OX), mm(y + OY)); U = lambda *a: str(uuid.uuid5(uuid.NAMESPACE_URL, "pad_shield/pcb/" + "/".join(map(str, a))))
L, R, B = 16.0, 68.58, 53.34                                       # left edge behind USB, power jack and reset button; right and bottom edge as the Uno
# Uno header holes, pad number as in the KiCad symbol
TOP, BOT = 2.54, 50.8
HOLES = {str(1 + i): (27.94 + 2.54 * i, BOT) for i in range(8)} | {str(9 + i): (50.8 + 2.54 * i, BOT) for i in range(6)} | {str(15 + i): (63.5 - 2.54 * i, TOP) for i in range(8)} | {str(23 + i): (41.656 - 2.54 * i, TOP) for i in range(10)}

def footprint():
    os.makedirs(LIB, exist_ok=True); o = []
    for n, (x, y) in HOLES.items(): o.append(f'(pad "{n}" thru_hole {"rect" if n == "1" else "circle"} (at {x:g} {y:g}) (size 1.7 1.7) (drill 1) (layers "*.Cu" "*.Mask") (remove_unused_layers no) (uuid "{U("fp", n)}"))')
    for i, (a, b, y) in enumerate(((18.796, 41.656, TOP), (45.72, 63.5, TOP), (27.94, 45.72, BOT), (50.8, 63.5, BOT))):
        o.append(f'(fp_rect (start {a - 1.27:g} {y - 1.27:g}) (end {b + 1.27:g} {y + 1.27:g}) (stroke (width 0.1) (type solid)) (fill no) (layer "B.Fab") (uuid "{U("fab", i)}"))')
        o.append(f'(fp_rect (start {a - 1.52:g} {y - 1.52:g}) (end {b + 1.52:g} {y + 1.52:g}) (stroke (width 0.05) (type solid)) (fill no) (layer "B.CrtYd") (uuid "{U("crt", i)}"))')
    for n, x, y in ((10, 18.796, TOP), (8, 45.72, TOP), (8, 27.94, BOT), (6, 50.8, BOT)): o.append(f'(model "${{KICAD10_3DMODEL_DIR}}/Connector_PinHeader_2.54mm.3dshapes/PinHeader_1x{n:02}_P2.54mm_Vertical.step" (offset (xyz {x:g} {-y:g} -1.6)) (scale (xyz 1 1 1)) (rotate (xyz 180 0 90)))')
    t = lambda k, v, y: f'(property "{k}" "{v}" (at 42 {y} 0) (layer "B.Fab") (uuid "{U("prop", k)}") (effects (font (size 1 1) (thickness 0.15)) (justify mirror)))'
    open(f"{LIB}/Uno_R3_Shield_Headers.kicad_mod", "w").write('(footprint "Uno_R3_Shield_Headers" (version 20260206) (generator "draw_pcb") (layer "F.Cu") (descr "Arduino Uno R3 headers for a shield, seen from above, USB on the left. Origin: top left corner of the Uno. Pins go in from below, soldered on top.") '
        + t("Reference", "REF**", 24) + t("Value", "Uno_R3_Shield_Headers", 27) + "(attr through_hole) " + "\n".join(o) + ")\n")
footprint()

if os.path.exists(BRD): os.remove(BRD)
b = P.NewBoard(BRD); b.SetCopperLayerCount(2); root = ET.parse(f"{HERE}/report/netlist.xml").getroot(); net = {}; pad = {}
for n in root.iter("net"):
    if n.get("name").startswith("unconnected-"): n.set("name", n.get("name").replace("/", "{slash}"))   # as KiCad writes it in a board
    k = P.NETINFO_ITEM(b, n.get("name")); b.Add(k); net[n.get("name")] = k
    for p in n.iter("node"): pad[p.get("ref"), p.get("pin")] = n.get("name")
#        place   x      y      turn
PLACE = {"A1": (0, 0, 0), "J1": (58, 14, 0), "J2": (58, 34, 0), "R1": (49, 20.66, 90), "R2": (44, 20.66, 90), "R3": (39, 20.66, 90), "R4": (34, 20.66, 90), "R5": (29, 20.66, 90), "R6": (49, 27, 180)}
SILK = {"J1": ("1P", 63, 10.3), "J2": ("2P", 63, 30.3)}; fps = {}
def text(t, x, y, z=1.0, a=0, just=0, layer=P.F_SilkS, bold=False):
    k = P.PCB_TEXT(b); k.SetText(t); k.SetPosition(V(x, y)); k.SetTextSize(P.VECTOR2I(mm(z), mm(z))); k.SetTextThickness(mm(z * (0.2 if bold else 0.15))); k.SetTextAngleDegrees(a); k.SetLayer(layer)
    k.SetHorizJustify((P.GR_TEXT_H_ALIGN_CENTER, P.GR_TEXT_H_ALIGN_LEFT, P.GR_TEXT_H_ALIGN_RIGHT)[just]); k.SetMirrored(layer == P.B_SilkS); b.Add(k)
for c in root.iter("comp"):
    ref = c.get("ref"); lib, name = c.findtext("footprint").split(":"); f = P.FootprintLoad(LIB if lib == "pad_shield" else f"{SHARE}/{lib}.pretty", name); x, y, a = PLACE[ref]; fps[ref] = f
    f.SetFPID(P.LIB_ID(lib, name)); f.SetReference(ref); f.SetValue(c.findtext("value")); f.SetPath(P.KIID_PATH("/" + c.findtext("tstamps"))); b.Add(f); f.SetPosition(V(x, y)); f.SetOrientationDegrees(a)
    for fl in c.iter("field"):
        if fl.get("name") in ("Datasheet", "Description"): f.SetField(fl.get("name"), fl.text or ""); f.GetField(fl.get("name")).SetVisible(False)
    for p in f.Pads():
        if (ref, p.GetNumber()) in pad: p.SetNet(net[pad[ref, p.GetNumber()]])
    r, v = f.Reference(), f.Value()
    if ref[0] == "R":
        v.SetLayer(P.F_SilkS)
        for k, (dx, dy) in ((r, (-2.25, 2.6)), (v, (-2.25, -1.6))) if a == 90 else ((r, (-3.1, 2.2)), (v, (1.4, 2.2))): cx, cy = (x, y - 5.08) if a == 90 else (x - 5.08, y); k.SetPosition(V(cx + dx, cy + dy)); k.SetTextAngleDegrees(90 if a == 90 else 0); k.SetTextSize(P.VECTOR2I(mm(1), mm(1))); k.SetTextThickness(mm(0.15))
    else: r.SetLayer(P.F_Fab if ref[0] == "J" else P.B_Fab); v.SetLayer(P.F_Fab if ref[0] == "J" else P.B_Fab)

def track(name, *pts, w=0.4, layer=P.F_Cu):
    for a, z in zip(pts, pts[1:]): t = P.PCB_TRACK(b); t.SetStart(V(*a)); t.SetEnd(V(*z)); t.SetWidth(mm(w)); t.SetLayer(layer); t.SetNet(net[name]); b.Add(t)
def down(name, pin, rx, lv): x = HOLES[pin][0]; track(name, (x, TOP), (x, lv - .8), (x - .8, lv), (rx + .8, lv), (rx, lv + .8), (rx, 10.5))    # Uno pin -> resistor
N = {k.split("/")[-1]: k for k in net}                             # KiCad puts "/" in front of label names
for name, pin, rx, lv in (("Uno_D8", "23", 29, 5), ("Uno_D7", "22", 34, 5.9), ("Uno_D6", "21", 39, 6.8), ("Uno_D3", "18", 44, 7.7), ("Uno_D2", "17", 49, 8.6)): down(N[name], pin, rx, lv)
JX = 58
track(N["1P_Latch"], (49, 20.66), (53.12, 16.54), (JX, 16.54)); track(N["1P_Latch"], (49, 20.66), (49, 27), layer=P.B_Cu)
track(N["1P_Clock"], (44, 20.66), (46, 22.66), (50.5, 22.66), (54.08, 19.08), (JX, 19.08)); track(N["1P_Data"], (39, 20.66), (42, 23.66), (53.5, 23.66), (55.54, 21.62), (JX, 21.62))
track(N["2P_Data"], (34, 20.66), (34, 40.62), (35, 41.62), (JX, 41.62), layer=P.B_Cu); track(N["2P_Clock"], (29, 20.66), (29, 38.08), (30, 39.08), (JX, 39.08))
for p in ("6", "7"): track("GND", HOLES[p], (HOLES[p][0], 48.8), w=0.8)
for layer in (P.F_Cu, P.B_Cu):                                     # ground on both sides
    z = P.ZONE(b); z.SetLayer(layer); z.SetNet(net["GND"]); q = z.Outline(); q.NewOutline()
    for x, y in ((L + 2, .6), (R - 2, .6), (R - .6, 2), (R - .6, B - 2), (R - 2, B - .6), (L + 2, B - .6), (L + .6, B - 2), (L + .6, 2)): q.Append(V(x, y))
    z.SetLocalClearance(mm(0.35)); z.SetMinThickness(mm(0.25)); z.SetPadConnection(P.ZONE_CONNECTION_THERMAL); z.SetThermalReliefGap(mm(0.4)); z.SetThermalReliefSpokeWidth(mm(0.6)); z.SetIslandRemovalMode(P.ISLAND_REMOVAL_MODE_ALWAYS); b.Add(z)
def edge(kind, *p):
    s = P.PCB_SHAPE(b); s.SetLayer(P.Edge_Cuts); s.SetWidth(mm(0.1))
    if kind == "line": s.SetShape(P.SHAPE_T_SEGMENT); s.SetStart(V(*p[0])); s.SetEnd(V(*p[1]))
    else: s.SetShape(P.SHAPE_T_ARC); s.SetArcGeometry(*(V(*q) for q in p))
    b.Add(s)
r = 2; k = r * (1 - 2 ** -.5)
edge("line", (L + r, 0), (R - r, 0)); edge("arc", (R - r, 0), (R - k, k), (R, r)); edge("line", (R, r), (R, B - r)); edge("arc", (R, B - r), (R - k, B - k), (R - r, B)); edge("line", (R - r, B), (L + r, B)); edge("arc", (L + r, B), (L + k, B - k), (L, B - r)); edge("line", (L, B - r), (L, r)); edge("arc", (L, r), (L + k, k), (L + r, 0))

for ref, (t, x, y) in SILK.items(): text(t, x, y, 2.2, bold=True)
for y0, names in ((14, ("GND", "LATCH", "CLOCK", "DATA", "+5V key")), (34, ("GND", "LATCH n/c", "CLOCK", "DATA", "+5V key"))):
    for i, t in enumerate(names): text(t, 55.7, y0 + 2.54 * i, 0.95, just=2)
for pin, t in (("17", "D2"), ("18", "D3"), ("21", "D6"), ("22", "D7"), ("23", "D8")): text(t, HOLES[pin][0], 0.95, 0.8)
text("GND", 41.91, 48.1, 0.9)
text("console +5V (pin 5):", 36.5, 31.3, 1.1, just=1, bold=True); text("DO NOT CONNECT", 36.5, 33.1, 1.1, just=1, bold=True)
text("PAD SHIELD", 17.5, 24.5, 1.25, just=1, bold=True); text("rev 1", 17.5, 26.8, 1, just=1); text("for Uno R3", 17.5, 28.6, 1, just=1); text("< USB side", 17.5, 9.5, 1, just=1)
text("Keep the Uno powered", 17.5, 42.3, 1.1, just=1, bold=True); text("while the console is on.", 17.5, 44.2, 1.1, just=1, bold=True)
text("key: cut this pin off.  n/c: joins nothing", 17.5, 46.1, 0.9, just=1)
for i, row in enumerate((("PAD SHIELD rev 1, Arduino Uno R3",), ("Header pin", "15-pin", "7-pin SFC"), ("1 GND", "1", "7"), ("2 Latch (1P)", "12", "3"), ("3 Clock", "9", "2"), ("4 Data", "8", "4"), ("5 key, no pin", "15", "1"), ("SFC: not tested yet",))):
    for x, t in zip((55.5, 40, 31), row): text(t, x, 28.92 + 2.54 * i, 1.1, just=1, layer=P.B_SilkS, bold=i == 0)
b.BuildConnectivity(); P.ZONE_FILLER(b).Fill(b.Zones())
tb = b.GetTitleBlock(); tb.SetTitle("Famicom pad shield for Arduino Uno R3"); tb.SetRevision("1"); tb.SetDate("2027-01-02"); tb.SetComment(0, "Not built yet"); b.SetTitleBlock(tb)
pro = open(f"{HERE}/pad_shield.kicad_pro").read(); P.SaveBoard(BRD, b); open(f"{HERE}/pad_shield.kicad_pro", "w").write(pro); print("board written")
