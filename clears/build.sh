#!/bin/sh
# Builds the programs of this folder into out/clears. The emulator is emu/nes.h; the copy only turns one number of its interrupt timing into a setting.
set -e; cd "$(dirname "$0")/.."; mkdir -p out/clears
sed 's/n->dot < 3 ? 2 : 1/n->dot < nmi_late ? 2 : 1/; s/^static __thread u16 cur_pc;/static __thread u16 cur_pc; static __thread int nmi_late = 3;/' emu/nes.h > out/clears/nes.h
test "$(grep -c nmi_late out/clears/nes.h)" = 2 || { echo "emu/nes.h has changed: look at its interrupt timing"; exit 1; }
cc -O3 -w -DNES_H='"../out/clears/nes.h"' -o out/clears/play clears/play.c
if [ "$(uname)" = Darwin ]; then cc -O3 -w -fblocks -DNES_H='"../out/clears/nes.h"' -o out/clears/solve_66 clears/66_king_kong_1/solve.c; fi
