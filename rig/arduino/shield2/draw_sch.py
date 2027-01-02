#!/usr/bin/env python3
"""Writes the schematic, the symbol library, the project file and the library tables of version 2: python3 draw_sch.py   (run by build.sh --redraw)
The console side is the circuit of ../shield, part for part. check_netlist.py compares everything with ../pins.json and pins.json."""
import json, os, re, uuid
HERE = os.path.dirname(os.path.abspath(__file__)); NAME = "pad_shield2"; LIB = "/Applications/KiCad/KiCad.app/Contents/SharedSupport/symbols/"; MAP = json.load(open(f"{HERE}/pins.json"))
U = lambda *a: str(uuid.uuid5(uuid.NAMESPACE_URL, "pad_shield2/" + "/".join(map(str, a)))); ROOT = U("sheet"); DATE = "2027-01-02"
R_FP = "Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P10.16mm_Horizontal"; J_FP = "Connector_PinHeader_2.54mm:PinHeader_1x05_P2.54mm_Horizontal"; A_FP = "pad_shield:Uno_R3_Shield_Headers"; L_FP = "LED_THT:LED_D3.0mm"; D_FP = "Diode_THT:D_DO-35_SOD27_P7.62mm_Horizontal"; C_FP = "Capacitor_THT:CP_Radial_D6.3mm_P2.50mm"; E_FP = "pad_shield2:ESP32_DevKitC_Sockets"; H_FP = "MountingHole:MountingHole_3.2mm_M3"
J2 = "3V3 EN IO36 IO39 IO34 IO35 IO32 IO33 IO25 IO26 IO27 IO14 IO12 GND IO13 IO9 IO10 IO11 5V".split(); J3 = "GND IO23 IO22 TX RX IO21 GND IO19 IO18 IO5 IO17 IO16 IO4 IO0 IO2 IO15 IO8 IO7 IO6".split()
#      ref   value  pin 1        pin 2
RES = [("R1", "1k", "1P_Latch", "Uno_D2"), ("R2", "1k", "1P_Clock", "Uno_D3"), ("R3", "1k", "1P_Data", "Uno_D6"), ("R4", "1k", "2P_Data", "Uno_D7"), ("R5", "1k", "2P_Clock", "Uno_D8"), ("R6", "10k", "1P_Latch", "GND")]
LINK = [("R24", "10k", "+5V_Uno", "Uno_D0"), ("R25", "10k", "Uno_D1", "ESP_RX"), ("R26", "20k", "ESP_RX", "GND")]
HEAD = {"J1": ["GND", "1P_Latch", "1P_Clock", "1P_Data", None], "J2": ["GND", None, "2P_Clock", "2P_Data", None]}      # pin 1..5; None = joins nothing
UNO = {"5": "+5V_Uno", "15": "Uno_D0", "16": "Uno_D1", "17": "Uno_D2", "18": "Uno_D3", "21": "Uno_D6", "22": "Uno_D7", "23": "Uno_D8", "6": "GND", "7": "GND", "29": "GND"}
LIGHTS = [(f"{p}_{k}", MAP["lights"][p][k]) for p in ("1P", "2P") for k in ("Left", "Up", "Down", "Right", "Select", "Start", "B", "A")] + [("Ready", MAP["ready"])]      # D1.. with R7..
ESP = {"5V": "+5V_Uno", "GND": "GND", f"IO{MAP['to_uno']}": "ESP_TX", f"IO{MAP['from_uno']}": "ESP_RX"} | {f"IO{g}": f"Pin_{n}" for n, g in LIGHTS}

def block(lib, n):
    t = open(f"{LIB}{lib}.kicad_sym").read(); i = t.index(f'(symbol "{n}"'); d = 0
    for j in range(i, len(t)):
        d += (t[j] == "(") - (t[j] == ")")
        if d == 0: return t[i:j + 1].replace(f'(symbol "{n}"', f'(symbol "{lib}:{n}"', 1)
SYM = {n: block(l, n) for l, n in (("Device", "R"), ("Device", "LED"), ("Device", "D"), ("Device", "C_Polarized"), ("Connector_Generic", "Conn_01x05"), ("MCU_Module", "Arduino_UNO_R3"), ("Mechanical", "MountingHole"), ("power", "GND"), ("power", "PWR_FLAG"))}
# our own symbol for the ESP32 board: pins 1-19 = J2 (left, antenna up), 20-38 = J3 (right)
def esp():
    e = '(effects (font (size 1.27 1.27)))'; p = lambda n, name, x, y, a: f'(pin passive line (at {x} {y} {a}) (length 2.54) (name "{name}" {e}) (number "{n}" {e}))'; q = lambda k, v, y, h="": f'(property "{k}" "{v}" (at 0 {y} 0) (effects (font (size 1.27 1.27)){h}))'
    return ('(symbol "pad_shield2:ESP32_DevKitC" (exclude_from_sim no) (in_bom yes) (on_board yes) ' + q("Reference", "U", 27) + q("Value", "ESP32_DevKitC", -27) + q("Footprint", "", 0, " (hide yes)") + q("Datasheet", "https://docs.espressif.com/projects/esp-dev-kits/en/latest/esp32/esp32-devkitc/user_guide.html", 0, " (hide yes)") + q("Description", "ESP32-DevKitC V4, 38 pins", 0, " (hide yes)")
            + '(symbol "ESP32_DevKitC_0_1" (rectangle (start -12.7 25.4) (end 12.7 -25.4) (stroke (width 0.254) (type default)) (fill (type background)))) (symbol "ESP32_DevKitC_1_1" ' + "".join(p(i + 1, n, -15.24, round(22.86 - 2.54 * i, 2), 0) for i, n in enumerate(J2)) + "".join(p(i + 20, n, 15.24, round(22.86 - 2.54 * i, 2), 180) for i, n in enumerate(J3)) + ") (embedded_fonts no))")
SYM["ESP32_DevKitC"] = esp(); open(f"{HERE}/{NAME}.kicad_sym", "w").write('(kicad_symbol_lib (version 20241209) (generator "draw_sch") (generator_version "10.0") ' + SYM["ESP32_DevKitC"].replace("pad_shield2:", "", 1) + ")\n")
def pins(n): return {m[2]: tuple(map(float, m[1].split()[:2])) for m in re.finditer(r'\(pin \w+ line\s+\(at ([^)]*)\).*?\(number "([^"]*)"', SYM[n], re.S)}
o = []; n_ = [0]; f = lambda v: f"{round(v, 4):g}"
def uid(k): n_[0] += 1; return U(k, n_[0])
def prop(k, v, x, y, hide=False, just="", a=0): return f'(property "{k}" "{v}" (at {f(x)} {f(y)} {a}) (effects (font (size 1.27 1.27)){" (justify " + just + ")" if just else ""}{" (hide yes)" if hide else ""}))'
def place(lib, n, ref, val, x, y, a=0, mir="", fp="", rt=None, vt=None, hide=False, bom=True):
    rt, vt = rt or (x, y - 4), vt or (x, y + 4); vh = vt == "hide"; vt = (x, y + 3.8) if vh else vt; ps = pins(n); desc = re.search(r'\(property "Description" "((?:[^"\\]|\\.)*)"', SYM[n])[1]; ds = re.search(r'\(property "Datasheet" "((?:[^"\\]|\\.)*)"', SYM[n])[1]
    o.append(f'(symbol (lib_id "{lib}:{n}") (at {f(x)} {f(y)} {a}) {mir} (unit 1) (exclude_from_sim no) (in_bom {"yes" if bom and ref[0] != "H" else "no"}) (on_board {"yes" if bom else "no"}) (dnp no) (uuid "{U("sym", ref)}") '
             + prop("Reference", ref, *rt, hide=hide, just="left" if ref[0] in "JAUC" else "", a=a % 180) + prop("Value", val, *vt, hide=n in ("PWR_FLAG", "MountingHole") or vh, just="left" if ref[0] in "JAUC" else "", a=a % 180) + prop("Footprint", fp, x, y, True) + prop("Datasheet", ds, x, y, True) + prop("Description", desc, x, y, True)
             + "".join(f'(pin "{p}" (uuid "{U("pin", ref, p)}"))' for p in ps) + f'(instances (project "{NAME}" (path "/{ROOT}" (reference "{ref}") (unit 1)))))')
def wire(x1, y1, x2, y2): o.append(f'(wire (pts (xy {f(x1)} {f(y1)}) (xy {f(x2)} {f(y2)})) (stroke (width 0) (type default)) (uuid "{uid("w")}"))')
def label(t, x, y, a): o.append(f'(label "{t}" (at {f(x)} {f(y)} {a}) (effects (font (size 1.27 1.27)) (justify {"right" if a == 180 else "left"} bottom)) (uuid "{uid("l")}"))')
def nc(x, y): o.append(f'(no_connect (at {f(x)} {f(y)}) (uuid "{uid("nc")}"))')
def text(t, x, y, z=1.27, b=False): o.append(f'(text "{t}" (exclude_from_sim no) (at {f(x)} {f(y)} 0) (effects (font (size {z} {z}){" (bold yes)" if b else ""}) (justify left top)) (uuid "{uid("t")}"))')
g_ = [0]
def gnd(x, y, name=True): g_[0] += 1; place("power", "GND", f"#PWR0{g_[0]}", "GND", x, y, rt=(x, y + 6), vt=(x, y + 3.8) if name else "hide", hide=True, bom=False)
def end(net, x, y, side, far=2.54):                                          # a short wire with its label, away from the part; None: a no-connect cross
    if net is None: nc(x, y); return
    if net == "": return
    k = far * side if net == "GND" else 2.54 * side; wire(x, y, x + k, y)      # GND can stand further out, clear of the labels
    if net == "GND": gnd(x + k, y, False)
    else: label(net, x + 2.54 * side, y, 0 if side > 0 else 180)
def two(lib, n, ref, val, x, y, a, left, right, fp, r=0):          # a part with two pins lying on its side
    place(lib, n, ref, val, x, y, a, fp=fp, rt=(x - 2.2, y - 2.6) if n == "R" else (x - 4, y - 2.6), vt=(x + 2.2, y - 2.6) if n == "R" else (x, y + 3.6)); end(left, x - 3.81, y, -1); end(right, x + 3.81, y, 1)

for ref, (title, yy) in {"J1": ("1P", 50.8), "J2": ("2P", 83.82)}.items():
    x = 63.5; place("Connector_Generic", "Conn_01x05", ref, f"{title} cable", x, yy, mir="(mirror y)", fp=J_FP, rt=(x + 1, yy - 10.5), vt=(x + 1, yy - 8))
    for i, net in enumerate(HEAD[ref]): end(net, x + 5.08, yy - 5.08 + 2.54 * i, 1, 17.78)
    for i, s in enumerate(("1  GND", "2  Latch" if ref == "J1" else "2  Latch (not used)", "3  Clock", "4  Data", "5  console +5V: DO NOT CONNECT")): text(s, x - 40, yy - 5.9 + 2.54 * i, 1.1)
for i, (ref, val, a, b) in enumerate(RES): two("Device", "R", ref, val, 116.84, 40.64 + 10.16 * i, 90, a, b, R_FP)      # turned: pin 1 on the left
for i, (ref, val, a, b) in enumerate(LINK): two("Device", "R", ref, val, 254, 53.34 + 12.7 * i, 90, a, b, R_FP)
two("Device", "D", "D18", "1N4148", 254, 40.64, 0, "ESP_TX", "Uno_D0", D_FP)      # pin 1 = cathode, at the ESP32: it can only pull the line down
X, Y = 177.8, 73.66; place("MCU_Module", "Arduino_UNO_R3", "A1", "Arduino Uno R3", X, Y, fp=A_FP, rt=(X + 8, Y + 27), vt=(X + 8, Y + 29.5))
for p, (px, py) in pins("Arduino_UNO_R3").items():
    x, y = X + px, Y - py; net = UNO.get(p)
    if net == "GND": gnd(x, y, p == "6")
    elif p == "5": wire(x, y, x, y - 5.08); label(net, x, y - 5.08, 90)
    elif net: end(net, x, y, -1)
    elif p != "1": nc(x, y)                                        # pin 1 is NC inside the symbol already
X, Y = 335.28, 71.12; place("pad_shield2", "ESP32_DevKitC", "U1", "ESP32-DevKitC (38 pins)", X, Y, fp=E_FP, rt=(X - 12.7, Y - 29), vt=(X - 12.7, Y - 26.6))
for i, n in enumerate(J2 + J3): end(ESP.get(n), X + (-15.24 if i < 19 else 15.24), round(Y - 22.86 + 2.54 * (i % 19), 2), -1 if i < 19 else 1, 22.86)
place("Device", "C_Polarized", "C1", "100uF", 254, 99.06, fp=C_FP, rt=(257, 97.8), vt=(257, 100.4)); wire(254, 95.25, 254, 92.71); label("+5V_Uno", 254, 92.71, 0); gnd(254, 102.87, False)
for i, (n, g) in enumerate(LIGHTS):
    x, y = 50.8 + 91.44 * (i // 6), 134.62 + 12.7 * (i % 6); two("Device", "R", f"R{7 + i}", "1k", x, y, 90, f"Pin_{n}", "", R_FP); two("Device", "LED", f"D{1 + i}", n.replace("_", " "), x + 30.48, y, 180, "", "GND", L_FP); wire(x + 3.81, y, x + 26.67, y); label(f"Lamp_{n}", x + 7.62, y, 0)
for i in (1, 2): place("Mechanical", "MountingHole", f"H{i}", "M3", 375 + 12.7 * (i - 1), 254, fp=H_FP, bom=True, rt=(375 + 12.7 * (i - 1), 249))
place("power", "GND", "#PWR090", "GND", 101.6, 109.22, hide=True, vt=(101.6, 113.1), bom=False); place("power", "PWR_FLAG", "#FLG01", "PWR_FLAG", 101.6, 109.22, hide=True, bom=False)
text("Famicom pad shield, version 2: PS5 pad by Bluetooth, lights for every button", 12.7, 12.7, 3, True); text("Plugs into an Arduino Uno R3 with the same program as before. The console side is the tested breadboard circuit (rig/arduino/pins.json). This board itself has not been built yet.", 12.7, 19, 1.6)
text("Console side, as in version 1", 22.86, 30.48, 1.8, True); text("ESP32 <-> Uno (serial, 115200)", 236.22, 30.48, 1.8, True); text("Lights: one 1k resistor each", 22.86, 121.92, 1.8, True)
text("D18 and R24: the ESP32 (3.3 V) only pulls the line down, R24 lifts it to 5 V. The Mac can still talk to the Uno when no pad is connected to the ESP32.\\nR25 and R26 bring the Uno's 5 V answer down to 3.3 V.\\nThe Uno must have power whenever the console is on. Console +5V (pin 5 of each header) ends at the header: cut that pin off.\\nOne USB cable at a time: the Uno's or the ESP32's, never both.", 12.7, 215.9, 1.6)
open(f"{HERE}/{NAME}.kicad_sch", "w").write(f'(kicad_sch (version 20250114) (generator "eeschema") (generator_version "10.0") (uuid "{ROOT}") (paper "A3") (title_block (title "Famicom pad shield 2: Bluetooth and lights") (date "{DATE}") (rev "2") (comment 1 "Not built yet"))\n(lib_symbols {"".join(SYM.values())})\n' + "\n".join(o) + f'\n(sheet_instances (path "/" (page "1")))\n(embedded_fonts no))\n')
json.dump({"meta": {"filename": f"{NAME}.kicad_pro", "version": 3}, "board": {"design_settings": {"rules": {"min_clearance": 0.2, "min_track_width": 0.25, "min_copper_edge_clearance": 0.4, "min_through_hole_diameter": 0.3, "min_hole_to_hole": 0.25, "min_hole_clearance": 0.25, "min_text_height": 0.8, "min_text_thickness": 0.08, "min_silk_clearance": 0.0, "min_resolved_spokes": 1}, "rule_severities": {"silk_over_copper": "error", "silk_overlap": "error", "silk_edge_clearance": "error", "courtyards_overlap": "error", "unconnected_items": "error", "lib_footprint_issues": "error", "lib_footprint_mismatch": "error"}}}, "net_settings": {"classes": [{"name": "Default", "wire_width": 6, "bus_width": 12, "line_style": 0, "priority": 2147483647, "pcb_color": "rgba(0, 0, 0, 0.000)", "schematic_color": "rgba(0, 0, 0, 0.000)", "microvia_diameter": 0.3, "microvia_drill": 0.1, "diff_pair_gap": 0.25, "diff_pair_width": 0.2, "clearance": 0.25, "track_width": 0.3, "via_diameter": 0.8, "via_drill": 0.4}], "meta": {"version": 4}}, "sheets": [[ROOT, "Root"]]}, open(f"{HERE}/{NAME}.kicad_pro", "w"), indent=2)
tab = lambda kind, var, ext, names, own="": f"({kind}\n  (version 7)\n" + "".join(f'  (lib (name "{n}")(type "KiCad")(uri "${{{var}}}/{n}{ext}")(options "")(descr ""))\n' for n in names) + own + ")\n"
own = lambda n, ext, d, at="": f'  (lib (name "{n}")(type "KiCad")(uri "${{KIPRJMOD}}{at}/{n}{ext}")(options "")(descr "{d}"))\n'
open(f"{HERE}/sym-lib-table", "w").write(tab("sym_lib_table", "KICAD10_SYMBOL_DIR", ".kicad_sym", ("Device", "Connector_Generic", "MCU_Module", "Mechanical", "power"), own(NAME, ".kicad_sym", "ESP32-DevKitC")))
open(f"{HERE}/fp-lib-table", "w").write(tab("fp_lib_table", "KICAD10_FOOTPRINT_DIR", ".pretty", ("Resistor_THT", "LED_THT", "Diode_THT", "Capacitor_THT", "MountingHole", "Connector_PinHeader_2.54mm"), own("pad_shield", ".pretty", "Uno R3 headers seen from above", "/../shield") + own(NAME, ".pretty", "sockets for the ESP32-DevKitC")))
