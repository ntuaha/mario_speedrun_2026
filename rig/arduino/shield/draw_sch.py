#!/usr/bin/env python3
"""Writes the schematic, the project file and the library tables: python3 draw_sch.py   (run by build.sh --redraw)
The wiring below is written out by hand on purpose; check_netlist.py compares it with ../pins.json."""
import json, os, re, uuid
HERE = os.path.dirname(os.path.abspath(__file__)); NAME = "pad_shield"; LIB = "/Applications/KiCad/KiCad.app/Contents/SharedSupport/symbols/"
U = lambda *a: str(uuid.uuid5(uuid.NAMESPACE_URL, "pad_shield/" + "/".join(map(str, a)))); ROOT = U("sheet"); DATE = "2027-01-02"
R_FP = "Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P10.16mm_Horizontal"; J_FP = "Connector_PinHeader_2.54mm:PinHeader_1x05_P2.54mm_Horizontal"; A_FP = "pad_shield:Uno_R3_Shield_Headers"
#      ref   value  console side   Uno side
RES = [("R1", "1k", "1P_Latch", "Uno_D2"), ("R2", "1k", "1P_Clock", "Uno_D3"), ("R3", "1k", "1P_Data", "Uno_D6"), ("R4", "1k", "2P_Data", "Uno_D7"), ("R5", "1k", "2P_Clock", "Uno_D8"), ("R6", "10k", "1P_Latch", "GND")]
#      header: what pin 1..5 joins; None = joins nothing
HEAD = {"J1": ["GND", "1P_Latch", "1P_Clock", "1P_Data", None], "J2": ["GND", None, "2P_Clock", "2P_Data", None]}
UNO = {"17": "Uno_D2", "18": "Uno_D3", "21": "Uno_D6", "22": "Uno_D7", "23": "Uno_D8", "6": "GND", "7": "GND", "29": "GND"}

def block(lib, n):
    t = open(f"{LIB}{lib}.kicad_sym").read(); i = t.index(f'(symbol "{n}"'); d = 0
    for j in range(i, len(t)):
        d += (t[j] == "(") - (t[j] == ")")
        if d == 0: return t[i:j + 1].replace(f'(symbol "{n}"', f'(symbol "{lib}:{n}"', 1)
SYM = {n: block(l, n) for l, n in (("Device", "R"), ("Connector_Generic", "Conn_01x05"), ("MCU_Module", "Arduino_UNO_R3"), ("power", "GND"), ("power", "PWR_FLAG"))}
def pins(n): return {m[2]: tuple(map(float, m[1].split()[:2])) for m in re.finditer(r'\(pin \w+ line\s+\(at ([^)]*)\).*?\(number "([^"]*)"', SYM[n], re.S)}
o = []; n_ = [0]; f = lambda v: f"{round(v, 4):g}"
def uid(k): n_[0] += 1; return U(k, n_[0])
def prop(k, v, x, y, hide=False, just="", a=0): return f'(property "{k}" "{v}" (at {f(x)} {f(y)} {a}) (effects (font (size 1.27 1.27)){" (justify " + just + ")" if just else ""}{" (hide yes)" if hide else ""}))'
def place(lib, n, ref, val, x, y, a=0, mir="", fp="", rt=None, vt=None, hide=False, bom=True):
    rt, vt = rt or (x, y - 4), vt or (x, y + 4); vh = vt == "hide"; vt = (x, y + 3.8) if vh else vt; ps = pins(n); desc = re.search(r'\(property "Description" "((?:[^"\\]|\\.)*)"', SYM[n])[1]; ds = re.search(r'\(property "Datasheet" "((?:[^"\\]|\\.)*)"', SYM[n])[1]
    o.append(f'(symbol (lib_id "{lib}:{n}") (at {f(x)} {f(y)} {a}) {mir} (unit 1) (exclude_from_sim no) (in_bom {"yes" if bom else "no"}) (on_board {"yes" if bom else "no"}) (dnp no) (uuid "{U("sym", ref)}") '
             + prop("Reference", ref, *rt, hide=hide, just="left" if ref[0] in "JA" else "", a=a) + prop("Value", val, *vt, hide=n == "PWR_FLAG" or vh, just="left" if ref[0] in "JA" else "", a=a) + prop("Footprint", fp, x, y, True) + prop("Datasheet", ds, x, y, True) + prop("Description", desc, x, y, True)
             + "".join(f'(pin "{p}" (uuid "{U("pin", ref, p)}"))' for p in ps) + f'(instances (project "{NAME}" (path "/{ROOT}" (reference "{ref}") (unit 1)))))')
def wire(x1, y1, x2, y2): o.append(f'(wire (pts (xy {f(x1)} {f(y1)}) (xy {f(x2)} {f(y2)})) (stroke (width 0) (type default)) (uuid "{uid("w")}"))')
def label(t, x, y, a): o.append(f'(label "{t}" (at {f(x)} {f(y)} {a}) (effects (font (size 1.27 1.27)) (justify {"right" if a == 180 else "left"} bottom)) (uuid "{uid("l")}"))')
def nc(x, y): o.append(f'(no_connect (at {f(x)} {f(y)}) (uuid "{uid("nc")}"))')
def text(t, x, y, z=1.27, b=False): o.append(f'(text "{t}" (exclude_from_sim no) (at {f(x)} {f(y)} 0) (effects (font (size {z} {z}){" (bold yes)" if b else ""}) (justify left top)) (uuid "{uid("t")}"))')
g_ = [0]
def gnd(x, y, name=True): g_[0] += 1; place("power", "GND", f"#PWR0{g_[0]}", "GND", x, y, rt=(x, y + 6), vt=(x, y + 3.8) if name else "hide", hide=True, bom=False)
def end(net, x, y, side):                                          # a short wire with its label, away from the part; None: a no-connect cross
    if net is None: nc(x, y); return
    k = (17.78 if net == "GND" and side > 0 and x < 90 else 2.54) * side; wire(x, y, x + k, y)     # GND of the headers: clear of the labels
    if net == "GND": gnd(x + k, y)
    else: label(net, x + k, y, 0 if side > 0 else 180)

for ref, (title, yy) in {"J1": ("1P", 60.96), "J2": ("2P", 106.68)}.items():
    x = 63.5; place("Connector_Generic", "Conn_01x05", ref, f"{title} cable", x, yy, mir="(mirror y)", fp=J_FP, rt=(x + 1, yy - 10.5), vt=(x + 1, yy - 8))
    for i, net in enumerate(HEAD[ref]): end(net, x + 5.08, yy - 5.08 + 2.54 * i, 1)
    for i, s in enumerate(("1  GND", "2  Latch" if ref == "J1" else "2  Latch (not used)", "3  Clock", "4  Data", "5  console +5V: DO NOT CONNECT")): text(s, x - 40, yy - 5.9 + 2.54 * i, 1.1)
for i, (ref, val, a, b) in enumerate(RES):
    x, y = 114.3, 45.72 + 12.7 * i; place("Device", "R", ref, val, x, y, 90, fp=R_FP, rt=(x - 2.2, y - 2.6), vt=(x + 2.2, y - 2.6)); end(a, x - 3.81, y, -1); end(b, x + 3.81, y, 1)   # rotated: pin 1 on the left = console side
X, Y = 177.8, 81.28; place("MCU_Module", "Arduino_UNO_R3", "A1", "Arduino Uno R3", X, Y, fp=A_FP, rt=(X + 8, Y + 27), vt=(X + 8, Y + 29.5))
for p, (px, py) in pins("Arduino_UNO_R3").items():
    x, y = X + px, Y - py; net = UNO.get(p)
    if net == "GND": gnd(x, y, p == "6")
    elif net: end(net, x, y, -1)
    elif p != "1": nc(x, y)                                        # pin 1 is NC inside the symbol already
place("power", "GND", "#PWR090", "GND", 101.6, 129.54, hide=True, vt=(101.6, 133.4), bom=False); place("power", "PWR_FLAG", "#FLG01", "PWR_FLAG", 101.6, 129.54, hide=True, bom=False)
text("Famicom pad shield for Arduino Uno R3", 12.7, 12.7, 3, True); text("Same circuit as the tested breadboard (rig/arduino/pins.json). This board itself has not been built yet.", 12.7, 19, 1.6)
text("Latch and Clock: console -> Uno.   Data: Uno -> console.   R6 keeps Latch low when no console is connected.\\nThe Uno must have power whenever the console is on.\\nConsole +5V (pin 5 of each header) ends at the header: cut that header pin off, it is the key. It must never reach the Uno's 5V.", 12.7, 140, 1.6)
text("Cable              15-pin Famicom clone     7-pin Super Famicom (not tested yet)\\n1  GND             1                        7\\n2  Latch           12                       3\\n3  Clock           9                        2\\n4  Data            8                        4\\n5  +5V (cut off)   15                       1", 12.7, 158, 1.6)
open(f"{HERE}/{NAME}.kicad_sch", "w").write(f'(kicad_sch (version 20250114) (generator "eeschema") (generator_version "10.0") (uuid "{ROOT}") (paper "A4") (title_block (title "Famicom pad shield for Arduino Uno R3") (date "{DATE}") (rev "1") (comment 1 "Not built yet"))\n(lib_symbols {"".join(SYM.values())})\n' + "\n".join(o) + f'\n(sheet_instances (path "/" (page "1")))\n(embedded_fonts no))\n')
json.dump({"meta": {"filename": f"{NAME}.kicad_pro", "version": 3}, "board": {"design_settings": {"rules": {"min_clearance": 0.2, "min_track_width": 0.25, "min_copper_edge_clearance": 0.4, "min_through_hole_diameter": 0.3, "min_hole_to_hole": 0.25, "min_hole_clearance": 0.25, "min_text_height": 0.8, "min_text_thickness": 0.08, "min_silk_clearance": 0.0}, "rule_severities": {"silk_over_copper": "error", "silk_overlap": "error", "silk_edge_clearance": "error", "courtyards_overlap": "error", "unconnected_items": "error", "lib_footprint_issues": "error", "lib_footprint_mismatch": "error"}}}, "net_settings": {"classes": [{"name": "Default", "wire_width": 6, "bus_width": 12, "line_style": 0, "priority": 2147483647, "pcb_color": "rgba(0, 0, 0, 0.000)", "schematic_color": "rgba(0, 0, 0, 0.000)", "microvia_diameter": 0.3, "microvia_drill": 0.1, "diff_pair_gap": 0.25, "diff_pair_width": 0.2, "clearance": 0.25, "track_width": 0.4, "via_diameter": 0.8, "via_drill": 0.4}], "meta": {"version": 4}}, "sheets": [[ROOT, "Root"]]}, open(f"{HERE}/{NAME}.kicad_pro", "w"), indent=2)
tab = lambda kind, var, ext, names, own="": f"({kind}\n  (version 7)\n" + "".join(f'  (lib (name "{n}")(type "KiCad")(uri "${{{var}}}/{n}{ext}")(options "")(descr ""))\n' for n in names) + own + ")\n"
open(f"{HERE}/sym-lib-table", "w").write(tab("sym_lib_table", "KICAD10_SYMBOL_DIR", ".kicad_sym", ("Device", "Connector_Generic", "MCU_Module", "power")))
open(f"{HERE}/fp-lib-table", "w").write(tab("fp_lib_table", "KICAD10_FOOTPRINT_DIR", ".pretty", ("Resistor_THT", "Connector_PinHeader_2.54mm"), '  (lib (name "pad_shield")(type "KiCad")(uri "${KIPRJMOD}/pad_shield.pretty")(options "")(descr "Uno R3 headers seen from above"))\n'))
