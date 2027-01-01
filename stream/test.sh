# stream/test.sh PACKETS [OUT] : types the program in and plays PACKETS on both cartridges, with the chip's missed picture signals too. Needs out/cart_sim.nes (standard), out/cart_real.nes (the real cartridge), out/run/stream.txt (make.py)
cd "$(dirname "$0")/.."; cc -O2 -w -o out/run/splay stream/play.c || exit 1
export $(python3 -c "
import sys; sys.path[:0] = ['stream']; import program as p; s = p.program()[1]; print('GO=%x WAIT=%x HIT=%x' % (s['go'], s['wait'], s['hit']))"); T=$(mktemp -d)
for r in cart_sim cart_real; do for m in 0 5 30; do (MISS=$m out/run/splay out/$r.nes out/run/stream.txt "$1" $T/$r$m.log - $T/$r$m.rd > $T/$r$m.txt; echo "$r, $m % hidden: $(cat $T/$r$m.txt)") & done; done; wait
EACH=1 out/run/splay out/cart_real.nes out/run/stream.txt "$1" $T/l - $T/r 2>&1 >/dev/null | awk '{k=$1; if(NR>60&&$3){n[k]++; if(!(k in a)||$2<a[k])a[k]=$2; if($2>b[k])b[k]=$2}} END{for(k in n)print (k?"frames with a packet":"frames without one"),n[k],"wait",a[k],"to",b[k]}'
