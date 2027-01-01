"""The program that shows the cartridge's 32 KB ($8000-$FFFF) as hex digits on the screen, 288 bytes at a time, again and again. It is typed in with the pads like music/player.py and runs at $0400.
One screen: row 3 the address; rows 4-27 twelve bytes each; row 28 the 16-bit sum of the 288 bytes."""
import os, sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "music"))
from asm import assemble
ORG = 0x0400; SCREENS = 114; HOLD = 20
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
again: lda #0
      sta lo
      sta page
      lda #$80
      sta hi
show: lda #0            ; picture off, write the whole screen
      sta $2001
      sta suml
      sta sumh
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
      ldy #28
      jsr blank
      lda #24
      sta rows
row:  ldx #12
by:   ldy #0
      lda (lo),y
      pha
      clc
      adc suml
      sta suml
      lda sumh
      adc #0
      sta sumh
      pla
      jsr two
      inc lo
      bne nc
      inc hi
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
      cmp #{SCREENS}
      bne sh
      jmp again
sh:   jmp show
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
def program(): return assemble(ORG, SRC, dict(lo=0x10, hi=0x11, page=0x12, rows=0x13, suml=0x14, sumh=0x15))
