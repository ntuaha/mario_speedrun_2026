"""A very small 6502 assembler: one instruction per line, `name:` labels, `;` comments, `.b` bytes, `<x` / `>x` low and high byte."""
import re
OP = {}
def _t(s):
    for l in s.strip().splitlines():
        m, *r = l.split()
        for x in r: k, v = x.split("="); OP[m, k] = int(v, 16)
_t("""lda imm=a9 zp=a5 zpx=b5 abs=ad abx=bd aby=b9 izy=b1
sta zp=85 zpx=95 abs=8d abx=9d aby=99 izy=91
ldx imm=a2 zp=a6 abs=ae aby=be
ldy imm=a0 zp=a4 abs=ac abx=bc
stx zp=86 abs=8e
sty zp=84 abs=8c
adc imm=69 zp=65 abs=6d abx=7d aby=79
sbc imm=e9 zp=e5 abs=ed abx=fd
and imm=29 zp=25
ora imm=09 zp=05 abx=1d
eor imm=49 zp=45
cmp imm=c9 zp=c5 zpx=d5 abs=cd abx=dd
cpx imm=e0 zp=e4
cpy imm=c0 zp=c4
inc zp=e6 abs=ee
dec zp=c6 zpx=d6 abs=ce
asl acc=0a zp=06
rol acc=2a zp=26 zpx=36
lsr acc=4a zp=46
bit zp=24 abs=2c
jmp abs=4c
jsr abs=20
bvc rel=50
bvs rel=70
bpl rel=10
bmi rel=30
bne rel=d0
beq rel=f0
bcc rel=90
bcs rel=b0
rts imp=60
sei imp=78
cld imp=d8
clc imp=18
sec imp=38
tax imp=aa
tay imp=a8
txa imp=8a
tya imp=98
txs imp=9a
inx imp=e8
iny imp=c8
dex imp=ca
dey imp=88
pha imp=48
pla imp=68
nop imp=ea""")
N = dict(imp=1, acc=1, imm=2, zp=2, zpx=2, izy=2, rel=2, abs=3, abx=3, aby=3)
def assemble(org, text, names={}):
    sym = dict(names); L = []; pc = org
    def val(e):
        e = e.strip(); f = {"<": lambda v: v & 255, ">": lambda v: v >> 8}.get(e[0]); e = e[1:] if f else e
        v = eval(e.replace("$", "0x"), {}, sym); return f(v) if f else v
    for raw in text.splitlines():
        l = raw.split(";")[0].strip()
        m = re.match(r"(\w+):\s*(.*)", l)
        if m: sym[m[1]] = pc; l = m[2]
        if not l: continue
        if l.startswith(".b"): a = l[2:].split(","); L.append((pc, "b", a, raw)); pc += len(a); continue
        m, _, a = l.partition(" "); m = m.lower(); a = a.strip()
        if (m, "rel") in OP: k = "rel"
        elif not a: k = "imp" if (m, "imp") in OP else "acc"
        elif a[0] == "#": k, a = "imm", a[1:]
        elif a[0] == "(": k, a = "izy", a[1:a.index(")")]
        else:
            x = re.match(r"(.*),\s*([xy])$", a); a, i = (x[1], x[2]) if x else (a, "")
            try: small = val(a) < 256
            except NameError: small = False
            k = ("zp" if small and (m, "zp" + i) in OP else {"": "abs", "x": "abx", "y": "aby"}[i]) + (i if small and (m, "zp" + i) in OP else "")
        assert (m, k) in OP, raw; L.append((pc, (m, k), a, raw)); pc += N[k]
    out = b""
    for p, k, a, raw in L:
        if k == "b": out += bytes(val(x) & 255 for x in a); continue
        n = N[k[1]]; q = [OP[k]]
        if n > 1:
            v = val(a)
            if k[1] == "rel": v -= p + 2; assert -128 <= v < 128, raw; v &= 255
            assert 0 <= v < (256 if n == 2 else 65536), raw; q += [v] if n == 2 else [v & 255, v >> 8]
        out += bytes(q)
    return out, sym
