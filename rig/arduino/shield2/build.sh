#!/bin/bash
# Checks version 2 of the shield and writes everything a board maker needs. Needs KiCad 10.
#   ./build.sh            check and export the files as they are
#   ./build.sh --pictures draw top.png, bottom.png, view.png too (slow)
#   ./build.sh --redraw   first write schematic and board again from draw_sch.py and draw_pcb.py (loses changes made in KiCad)
set -euo pipefail; cd "$(dirname "$0")"; mkdir -p report gerber
KPY=/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3; N=pad_shield2
[[ " $* " = *" --redraw "* ]] && python3 draw_sch.py
kicad-cli sch export netlist --format kicadxml -o report/netlist.xml $N.kicad_sch >/dev/null
sed -i '' 's#<source>[^<]*/#<source>#' report/netlist.xml                # no folder names of this computer
[[ " $* " = *" --redraw "* ]] && { "$KPY" draw_pcb.py; rm -f $N.kicad_prl; }
kicad-cli sch erc --severity-all --exit-code-violations -o report/erc.rpt $N.kicad_sch & E=$!
kicad-cli pcb drc --severity-all --schematic-parity --exit-code-violations -o report/drc.rpt $N.kicad_pcb & D=$!
bad=0; wait $E || bad=1; wait $D || bad=1
python3 check_netlist.py --selftest || bad=1
python3 check_netlist.py || bad=1
[ $bad = 0 ] || { echo "STOP: a check failed, nothing exported. See report/erc.rpt and report/drc.rpt"; exit 1; }
rm -f gerber/*
kicad-cli pcb export gerbers --layers F.Cu,B.Cu,F.Mask,B.Mask,F.Silkscreen,B.Silkscreen,Edge.Cuts --subtract-soldermask -o gerber/ $N.kicad_pcb >/dev/null & G=$!
kicad-cli pcb export drill --format excellon -o gerber/ $N.kicad_pcb >/dev/null & H=$!
kicad-cli sch export pdf -o $N.pdf $N.kicad_sch >/dev/null & I=$!
wait $G; wait $H; wait $I; python3 check_netlist.py --holes
rm -f $N-gerber.zip; (cd gerber && zip -qX ../$N-gerber.zip *); echo "exported: gerber/, $N-gerber.zip, $N.pdf"
python3 ../shield/check_picture.py . "第二版的檢查結果"
"$KPY" ../shield/layout_picture.py $N.kicad_pcb 2>&1 | grep -v traits || true      # red: top copper, blue: bottom copper
sips -s format png --resampleWidth 2400 $N.pdf --out schematic.png >/dev/null
rm -f $N.kicad_prl
if [[ " $* " = *" --pictures "* ]]; then                            # slow: one after the other
  kicad-cli pcb render --quality basic --background opaque --width 1400 --height 1330 --side top -o top.png $N.kicad_pcb >/dev/null
  kicad-cli pcb render --quality basic --background opaque --width 1400 --height 1330 --side bottom -o bottom.png $N.kicad_pcb >/dev/null
  kicad-cli pcb render --quality basic --background opaque --perspective --width 1600 --height 1200 --zoom 0.72 --rotate "-45,0,30" -o view.png $N.kicad_pcb >/dev/null
  echo "pictures: top.png, bottom.png, view.png"
fi
rm -f $N.kicad_prl
