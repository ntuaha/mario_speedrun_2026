"""A small monitor for the whole multicart. Super Mario Bros. 1-2 types it in once (make.py OUT.txt scan); after that it waits for orders from the two pads, so nothing has to be switched off between two jobs.
One pad reading in every picture carries two bytes (pad 1, pad 2). An order:  5A A5 | address low, high | pairs, 0 | start low, high | the bytes | two check sums.  The bytes go to the address; if the sums are right and start is not 0, it is called.
SHOW is the built-in job: for `cnt` settings of the cartridge (the ADDRESS of a write to $8000-$FFFF chooses the banks) it shows `pages` screens of 416 bytes, from program (typ 0) or picture memory (typ 1). It always goes back to
Super Mario Bros. to draw, because the digits are in that game's pattern table. First row of a screen: tag, setting, address, pages left, settings left, two sums, a sum of the row; then 26 rows of 16 bytes.
  python rig/dump/scan.py            the program's size and addresses
In Python: show(...), load(...), call(...) give the bytes of an order as hex for run.py's `send`."""
import os, sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "music"))
from asm import assemble
ORG = 0x0400; HOME = 0x8014;                                          # picture bank 20 = the pictures of Super Mario Bros. (found with a dump; the program itself writes to $984F, which is the menu)
SIZE = 416; PAYLOAD = 0x0600
Z = dict(sl=0x0d, sh2=0x0e, typ=0x10, al=0x11, ah=0x12, pages=0x13, stl=0x14, sth=0x15, hold=0x16, tag=0x18, rl=0x19, rh=0x1a, lo=0x1b, hi=0x1c, pg=0x1d, cnt=0x1e, c1=0x1f, c2=0x20, hs=0x21, p1=0x24, p2=0x25, ql=0x26, qh=0x27, n=0x28, gl=0x29, gh=0x2a)
SRC = f"""
      sei
      cld
      ldx #$ff
      txs
      inx
      stx $2000
      stx $2001
      stx $4015
      lda #$40
      sta $4017
      jsr vb
      ldx #$3f
      stx $2006
      lda #0
      sta $2006
      ldx #16
pal:  lda #$0f
      sta $2007
      lda #$10
      sta $2007
      sta $2007
      sta $2007
      dex
      bne pal
      lda #$20
      sta $2006
      stx $2006
      lda #$24
      ldy #4
cl:   cpy #1
      bne c0
      cpx #$c0
      bne c0
      lda #0
c0:   sta $2007
      inx
      bne cl
      dey
      bne cl
idle: jsr nx
      lda p1
      cmp #$5a
      bne idle
      lda p2
      cmp #$a5
      bne idle
      jsr nx
      lda p1
      sta ql
      lda p2
      sta qh
      jsr nx
      lda p1
      sta n
      jsr nx
      lda p1
      sta gl
      lda p2
      sta gh
      ldy #0
      sty c1
      sty c2
get:  jsr nx
      lda p1
      jsr keep
      lda p2
      jsr keep
      dec n
      bne get
      jsr nx
      lda p1
      cmp c1
      bne idle
      lda p2
      cmp c2
      bne idle
      lda gl
      ora gh
      beq idle
      jsr go
      jmp idle
go:   .b $6c, gl, 0
keep: ldy #0
      sta (ql),y
      jsr fl
      inc ql
      bne k1
      inc qh
k1:   rts
fl:   clc
      adc c1
      sta c1
      clc
      adc c2
      sta c2
      rts
nx:   jsr vb
      lda #1
      sta $4016
      lda #0
      sta $4016
      ldx #8
bit1: lda $4016
      lsr
      rol p1
      lda $4017
      lsr
      rol p2
      dex
      bne bit1
      rts
vb:   bit $2002
v1:   bit $2002
      bpl v1
      rts
show: lda sl
      sta rl
      lda sh2
      sta rh
s1:   lda al
      sta lo
      lda ah
      sta hi
      lda pages
      sta pg
s2:   jsr page
      lda lo
      clc
      adc #<{SIZE}
      sta lo
      lda hi
      adc #>{SIZE}
      sta hi
      dec pg
      bne s2
      lda rl
      clc
      adc stl
      sta rl
      lda rh
      adc sth
      ora #$80
      sta rh
      dec cnt
      bne s1
      rts
page: jsr vb
      ldy #0
      sty $2001
      lda typ
      bne chr
      sta (rl),y        ; the other game comes into view
g1:   lda (lo),y
      sta $0200,y
      iny
      bne g1
      inc hi
g2:   lda (lo),y
      sta $0300,y
      iny
      cpy #<{SIZE}
      bne g2
      dec hi
      bne draw
chr:  sta (rl),y
      lda hi
      sta $2006
      lda lo
      sta $2006
      lda $2007
g3:   lda $2007
      sta $0200,y
      iny
      bne g3
g4:   lda $2007
      sta $0300,y
      iny
      cpy #<{SIZE}
      bne g4
draw: sta ${HOME:04x}
      lda #0
      sta c1
      sta c2
      bit $2002
      lda #$20
      sta $2006
      lda #$40
      sta $2006
      ldx #0
d1:   lda $0200,x
      jsr by
      inx
      bne d1
d2:   lda $0300,x
      jsr by
      inx
      cpx #<{SIZE}
      bne d2
      ldx #0
      stx hs
      lda #$20
      sta $2006
      sta $2006
h1:   lda tag,x
      pha
      clc
      adc hs
      sta hs
      pla
      jsr two
      inx
      cpx #9
      bne h1
      lda hs
      jsr two
      ldx hold
f1:   jsr vb
      lda #$10
      sta $2000
      lda #0
      sta $2005
      sta $2005
      lda #$0a
      sta $2001
      dex
      bne f1
      rts
by:   tay
      clc
      adc c1
      sta c1
      clc
      adc c2
      sta c2
      tya
two:  pha
      lsr
      lsr
      lsr
      lsr
      sta $2007
      pla
      and #15
      sta $2007
      rts
"""
def program(): return assemble(ORG, SRC, Z)
def order(at, data, start=0):
    data = bytes(data) + bytes(len(data) % 2); assert 0 < len(data) <= 510; a = b = 0
    for x in data: a = a + x & 255; b = b + a & 255
    return (bytes([0x5A, 0xA5, at & 255, at >> 8, len(data) // 2, 0, start & 255, start >> 8]) + data + bytes([a, b])).hex()
def show(tag, setting, step, settings, start, pages, chr_=0, hold=6):
    """settings, pages: at most 256"""
    v = dict(typ=chr_, al=start & 255, ah=start >> 8, pages=pages & 255, stl=step & 255, sth=step >> 8, hold=hold, tag=tag, cnt=settings & 255, sl=setting & 255, sh2=setting >> 8); m = bytearray(Z["cnt"] + 1 - Z["sl"])
    for k, x in v.items(): m[Z[k] - Z["sl"]] = x
    return order(Z["sl"], m, program()[1]["show"])
def payload(src, names={}):
    """More code for $0600, started at once. It may use `page`, `vb`, `show` and the names in Z."""
    return order(PAYLOAD, assemble(PAYLOAD, src, {**program()[1], **names})[0], PAYLOAD)
SIGN = """
      lda sl
      sta rl
      lda sh2
      sta rh
p0:   lda rl
      sta ql
      lda rh
      sta qh
      lda #2
      sta gh
      lda #0
      sta gl
      jsr vb
      ldy #0
      sty $2001
      lda #104
      sta n
e0:   ldy #0
      sta (ql),y
      lda typ
      bne e1
      lda #$80
      jsr half
      lda #$c0
      jsr half
      jmp e2
e1:   lda #0
      jsr half
      lda #$10
      jsr half
e2:   lda ql
      clc
      adc stl
      sta ql
      lda qh
      adc sth
      ora #$80
      sta qh
      dec n
      bne e0
      jsr draw
      lda ql
      sta rl
      lda qh
      sta rh
      dec cnt
      bne p0
      rts
half: sta hi
      ldy #0
      sty lo
      sty c1
      sty c2
      lda pages
      sta pg
a1:   ldx #3
a2:   ldy offs,x
      lda typ
      bne a3
      lda (lo),y
      jmp a4
a3:   lda hi
      sta $2006
      sty $2006
      lda $2007
      lda $2007
a4:   jsr fl
      dex
      bpl a2
      inc hi
      dec pg
      bne a1
      ldy #0
      lda c1
      sta (gl),y
      iny
      lda c2
      sta (gl),y
      lda gl
      clc
      adc #2
      sta gl
      bcc a5
      inc gh
a5:   rts
offs: .b $07, $5b, $a3, $f0
"""
def menu():
    """Ends the monitor and goes back to the cartridge's menu, without switching off: the same two steps with which every game of the cartridge begins (bank of the menu, its start)."""
    return payload("""
      sei
      lda #0
      sta $2000
      sta $2001
      sta $984f
      jmp $8003
""")
def sign(tag, setting, step, screens, chr_=0, hold=12):
    """Signatures: for 104 settings on a screen, two sums for each half (16 KB of program or 4 KB of pictures), taken from 4 bytes of every 256. Two orders: the settings of the job, then the program."""
    o = bytearray.fromhex(show(tag, setting, step, screens, 0, 16 if chr_ else 64, chr_, hold)); n = o[4] * 2; return [order(Z["sl"], o[8:8 + n]), payload(SIGN)]
if __name__ == "__main__": c, s = program(); print(len(c), "bytes; show at", hex(s["show"]))
