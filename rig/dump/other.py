"""Like program.py, but for another game on the same multicart. The cartridge chooses a game by the ADDRESS of a write to $8000-$FFFF (Super Mario Bros. begins with STA $984F). This program tries all 512 settings of address bits 6-14
until the 32 KB in view are the wanted game: four bytes at known places (default: Milon's Secret Castle / Meikyuu Kumikyoku). Then it shows them like program.py, 288 bytes at a time, with the setting in the first row.
It copies 288 bytes to $0600 while the other game is in view and goes back to Super Mario Bros. to draw, because the digits are in that game's pattern table.
If no setting fits, the address row shows FFFF and the screens list the six bytes at $FFFA-$FFFF of all 512 settings, 48 on a screen (the setting of the first one is in the first row)."""
import os, sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "music"))
from asm import assemble
ORG = 0x0400; SCREENS = 114; HOLD = 20; HOME = 0x984F
WANT = [(0xFFFA, 0x9F), (0xFFFB, 0x81), (0x819F, 0x48), (0x81A0, 0x8A)]
check = "".join(f"      lda ${a:04x}\n      cmp #${v:02x}\n      bne no\n" for a, v in WANT)
SRC = f"""
      sei
      cld
      ldx #0
      stx $2000
      stx $2001
      stx $4015
      lda #$40
      sta $4017
v1:   bit $2002
      bpl v1
      ldx #$3f
      stx $2006
      lda #0
      sta $2006
      ldx #16
pal:  lda #$0f
      sta $2007
      lda #$30
      sta $2007
      sta $2007
      sta $2007
      dex
      bne pal
      lda #${HOME & 63:02x}
      sta rl
      lda #$80
      sta rh
      ldy #0
tr:   sta (rl),y
{check}      jmp yes
no:   jsr step
      bne tr
      sty found         ; 0: nothing fits
      jmp again
yes:  lda #1
      sta found
again: ldy #0
      sty lo
      sty page
      lda #$80
      sta hi
      lda found
      bne show
      sta hi            ; settings again from $8000
      lda #$80
      sta rh
      lda #${HOME & 63:02x}
      sta rl
show: lda #0            ; picture off
      sta $2001
      sta suml
      sta sumh
      lda rl
      sta sl
      lda rh
      sta sh2
      lda #0
      sta bl2
      lda #6
      sta bh
      ldy #0
      lda found
      beq lst
      sta (rl),y        ; the other game comes into view
      ldx #2
cp:   lda (lo),y
      sta (bl2),y
      iny
      bne cp
      inc hi
      inc bh
cp2:  lda (lo),y
      sta (bl2),y
      iny
      cpy #32
      bne cp2
      tya
      clc
      adc lo
      sta nl
      lda hi
      adc #0
      sta nh
      dec hi
      jmp home
lst:  ldx #48
li:   ldy #0
      sta (rl),y
      ldy #5
lj:   lda $fffa,y
      sta (bl2),y
      dey
      bpl lj
      lda bl2
      clc
      adc #6
      sta bl2
      bcc lk
      inc bh
lk:   jsr step
      lda rh
      ora #$80          ; after the last setting begin again, never write below $8000
      sta rh
      dex
      bne li
      lda #$ff
      sta hi
      sta lo
      sta nl
      sta nh
home: sta ${HOME:04x}         ; back to Super Mario Bros. and its digits
      bit $2002
      lda #$20
      sta $2006
      lda #0
      sta $2006
      ldy #100
      jsr blank
      lda hi
      jsr two
      lda lo
      jsr two
      ldy #4
      jsr blank
      lda sh2
      jsr two
      lda sl
      jsr two
      ldy #20
      jsr blank
      lda nl
      sta lo
      lda nh
      sta hi
      lda #0
      sta bl2
      lda #6
      sta bh
      lda #24
      sta rows
row:  ldx #12
by:   ldy #0
      lda (bl2),y
      pha
      clc
      adc suml
      sta suml
      lda sumh
      adc #0
      sta sumh
      pla
      jsr two
      inc bl2
      bne nc
      inc bh
nc:   dex
      bne by
      ldy #8
      jsr blank
      dec rows
      bne row
      lda sumh
      jsr two
      lda suml
      jsr two
      ldy #56
      jsr blank
      lda #0
      ldy #64
at:   sta $2007
      dey
      bne at
      ldx #{HOLD}
fr:   bit $2002
      bpl fr
      lda #$10
      sta $2000
      lda #0
      sta $2005
      sta $2005
      lda #$0a
      sta $2001
      dex
      bne fr
      inc page
      lda page
      ldx found
      bne many
      cmp #11
      beq over
      jmp show
many: cmp #{SCREENS}
      beq over
      jmp show
over: jmp again
step: lda rl
      clc
      adc #$40
      sta rl
      bcc nx
      inc rh
nx:   lda rh            ; 0 when all settings have been tried
      rts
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
blank: lda #$24
bl:   sta $2007
      dey
      bne bl
      rts
"""
def program(): return assemble(ORG, SRC, dict(lo=0x10, hi=0x11, page=0x12, rows=0x13, suml=0x14, sumh=0x15, rl=0x16, rh=0x17, bl2=0x18, bh=0x19, nl=0x1a, nh=0x1b, sl=0x1c, sh2=0x1d, found=0x1e))
if __name__ == "__main__": print(len(program()[0]), "bytes")
