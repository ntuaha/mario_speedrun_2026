"""Draws the tracks, red on top and blue below, as layout.svg: KiCad's Python layout_picture.py BOARD   (run by build.sh). The ground pours are left out of the picture, because they would cover everything."""
import os, subprocess, sys, tempfile
import pcbnew as P
src = os.path.abspath(sys.argv[1]); b = P.LoadBoard(src)
for z in list(b.Zones()): b.Delete(z)
with tempfile.TemporaryDirectory() as d:
    P.SaveBoard(f"{d}/layout.kicad_pcb", b)
    subprocess.run(["kicad-cli", "pcb", "export", "svg", "--mode-single", "--page-size-mode", "2", "--exclude-drawing-sheet", "--layers", "B.Cu,F.Cu,F.Silkscreen,Edge.Cuts", "-o", f"{os.path.dirname(src)}/layout.svg", f"{d}/layout.kicad_pcb"], check=True, stdout=subprocess.DEVNULL)
import re
f = f"{os.path.dirname(src)}/layout.svg"; t = open(f).read(); w, h = map(float, re.search(r'viewBox="[\d.-]+ [\d.-]+ ([\d.]+) ([\d.]+)"', t).groups())
t = re.sub(r'width="[\d.]+mm" height="[\d.]+mm"', f'width="1000" height="{1000 * h / w:.0f}"', t, count=1); i = t.index(">", t.index("<svg")) + 1      # dark ground, as in KiCad: the yellow text needs it
open(f, "w").write(t[:i] + f'\n<rect x="-1" y="-1" width="{w + 2}" height="{h + 2}" fill="#001023"/>' + t[i:])
