#!/usr/bin/env python3
"""pad_v1.hex (built from the first pad.c) -> pad.hex, without a compiler. The first 1P Clock comes about 5 us after Latch, but the old program cleared the Clock flag about 7 us after Latch,
so that Clock was lost and every 1P button came one place late. Now the flag is cleared in the first instructions after Latch. The limit for a second Clock edge goes from 4 us to 1 us, because the first edge is handled late.
  patch_pad.py            writes pad.hex; pad.c has the same changes"""
import os
from flash import load
HERE = os.path.dirname(os.path.abspath(__file__))
OLD_NEW = [(0x188, 0x940c, 0x9ae1),                  # jmp latch_isr (two words) -> sbi EIFR,1
           (0x189, 0x018a, 0xc000),                  #                           -> rjmp latch_isr, which is the next word
           (0x1ae, 0xe0b3, 0xe0b1),                  # EIFR = 3 -> EIFR = 1
           (0x202, 0x3018, 0x3012), (0x227, 0x3018, 0x3012)]      # >= 8 -> >= 2, half microseconds, 2P and 1P
def main():
    m = bytearray(load(f"{HERE}/pad_v1.hex"))
    for a, old, new in OLD_NEW: assert m[2*a] | m[2*a+1] << 8 == old, f"unexpected word at {a:#x}"; m[2*a:2*a+2] = bytes([new & 255, new >> 8])
    line = lambda b: ":" + (b + bytes([-sum(b) & 255])).hex().upper() + "\n"
    with open(f"{HERE}/pad.hex", "w") as f: f.write("".join(line(bytes([len(m[i:i+16]), i >> 8, i & 255, 0]) + m[i:i+16]) for i in range(0, len(m), 16)) + line(bytes([0, 0, 0, 1])))
    print(f"pad.hex: {len(m)} bytes, {len(OLD_NEW)} words changed")
if __name__ == "__main__": main()
