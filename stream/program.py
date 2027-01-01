"""The program that lets the computer draw and play on the console while it runs. It is typed in once with the pads (like music/player.py), stays in the console's memory at $0400, and then keeps reading the pads:
up to 5 readings in every frame, 10 bytes. So everything on the screen comes from the computer, as in a film; the console does the timing, the sound and the scrolling.
A packet (10 bytes; the first of each reading is pad 1, the second pad 2). If bit 7 of the first byte is not set there is no packet: then only one reading is taken, so the two sides can never get out of step.
  0  bit 7 = packet, bit 6 = sound, bit 5 = write downwards, bits 1-3 = Mario's picture, bit 0 = which half of the background
  1  Mario's height    2  scroll
  picture: 3, 4 address in picture memory (0 = nothing), 5-9 five tiles (or colours)
  sound:   3, 4 notes of the two pulse channels (0 = goes on)   5 triangle (0 = goes on, 255 = stop)   6 noise pitch   7, 8 loudness of 3 and 4 as in $4000   9 noise loudness (0 = none)"""
import os, sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "music"))
from asm import assemble
ORG = 0x0400; LOW = 48; HIGH = 96; CPU = 1789773; MARX = 96; DROPS = 20; WAITX, WAITY, IDLE = 8, 60, 172
note = lambda n: n - LOW + 1                                          # 1 = C3
per = [round(CPU / 16 / (440 * 2 ** ((n - 69) / 12))) - 1 for n in range(LOW, HIGH)]; b = lambda v: ".b " + ",".join(map(str, v))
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
      lda #$3f
      sta $2006
      stx $2006
      lda #$0f           ; all colours black: nothing is seen until the computer sends colours
pal:  sta $2007
      inx
      cpx #32
      bne pal
      lda #$20
      sta $2006
      ldx #0
      stx $2006
      ldy #8
      lda #$24
clr:  sta $2007
      inx
      bne clr
      dey
      bne clr
      tya
zer:  sta $10,x          ; our own numbers
      inx
      cpx #$40
      bne zer
      lda #$ff
      sta was
      sta was+4
      ldx #0             ; drops of rain in scattered places
      lda #97
spr:  sta $0200,x        ; height
      asl
      asl
      adc $0200,x
      adc #59
      sta $0203,x
      pha
      lda #$81
      sta $0201,x
      lda #$21
      sta $0202,x
      pla
      inx
      inx
      inx
      inx
      cpx #{(9 + DROPS) * 4}
      bne spr
      lda #$f8
hid:  sta $0200,x
      inx
      bne hid
      ldx #3             ; the mark that tells where the fixed lines at the top end
mk:   lda mark,x
      sta $0200,x
      dex
      bpl mk
      lda #$0f
      sta $4015
      lda #$08
      sta $4001
      sta $4005
      sta $400f

frame: ldy #{WAITY}
      ldx #{WAITX}
wait: bit $2002
      bmi go
      dey
      bne wait
      dex
      bne wait
go:   lda #2
      sta $4014
      bit buf
      bpl nowr
      bvs nowr
      ldy buf+3
      beq nowr
      ldx #$10
      lda buf
      and #$20
      beq acr
      ldx #$14
acr:  stx $2000
      sty $2006
      lda buf+4
      sta $2006
      ldx #0
put:  lda buf+5,x
      sta $2007
      inx
      cpx #5
      bne put
nowr: lda #$10
      sta $2000
      lda #0
      sta $2005
      sta $2005
      lda #$1e
      sta $2001
; ---- sound
      bit buf
      bpl same
      bvc same
      ldx #0
      ldy buf+3
      lda buf+7
      jsr voice
      ldx #4
      ldy buf+4
      lda buf+8
      jsr voice
      ldy buf+5
      beq nois
      lda #$80
      cpy #$ff
      beq tri
      lda plo,y
      sta $400a
      lda phi,y
      sta $400b
      lda #$ff
tri:  sta $4008
nois: lda buf+9
      beq same
      sta nv
      lda buf+6
      sta $400e
same: lda vol
      sta $4000
      lda vol+4
      sta $4004
      lda nv
      ora #$30
      sta $400c
      inc tick           ; every second frame: a little softer
      lda tick
      lsr
      bcs loud
      ldx #4
soft: lda vol,x
      and #15
      cmp #5
      bcc so2
      dec vol,x
so2:  dex
      dex
      dex
      dex
      beq soft
      lda nv
      beq loud
      dec nv
; ---- below the fixed lines the picture moves
loud: ldy #0
w1:   bit $2002
      bvc w2s
      dey
      bne w1
w2s:  ldx #2
w2:   bit $2002
      bvs hit
      dey
      bne w2
      dex
      bne w2
hit:  ldx #30            ; 1.3 lines more: on the real cartridge the coin is found sooner, and the scroll cut off the last line of the digits
h2:   dex
      bne h2
      lda flags
      and #1
      ora #$10
      ldx scroll
      stx $2005
      stx $2005
      sta $2000
; ---- Mario: eight pieces; rain
      lda flags
      and #$0e
      asl
      asl                ; picture * 8
      sta tmp
      ldx #0
      ldy high
mar:  tya
      sta $0204,x
      sta $0208,x
      clc
      adc #8
      tay
      lda tmp
      sta $0205,x
      adc #1
      sta $0209,x
      adc #1
      sta tmp
      lda #0
      sta $0206,x
      sta $020a,x
      lda #{MARX}
      sta $0207,x
      lda #{MARX + 8}
      sta $020b,x
      txa
      adc #8
      tax
      cpx #32
      bne mar
rain: lda $0204,x
      adc #6
      sta $0204,x
      lda $0207,x
      sbc #2
      sta $0207,x
      inx
      inx
      inx
      inx
      cpx #{32 + DROPS * 4}
      bcc rain
; ---- the pads: once, and four times more if a packet has come
      ldx #0
rd:   lda #1
      sta $4016
      lsr
      tay
      sta $4016
      ldy #8
      nop
      nop
      nop
      nop
r1:   lda $4016
      lsr
      rol buf,x
      nop
      nop
      nop
      nop
      nop
      dey
      bne r1
      ldy #8
r2:   lda $4017
      lsr
      rol buf+1,x
      nop
      nop
      nop
      nop
      nop
      dey
      bne r2
      lda buf
      bpl idle
      ldy #9             ; give the other side time
gap:  dey
      bne gap
      inx
      inx
      cpx #10
      bne rd
      sta flags
      lda buf+1
      sta high
      lda buf+2
      sta scroll
      jmp frame
idle: ldx #2             ; no packet: wait just as long, so that the count at "frame" stays right
      ldy #{IDLE}
id:   dey
      bne id
      dex
      bne id
      jmp frame
voice: cpy #0
      beq vo2
      sta vol,x
      lda plo,y
      sta $4002,x
      lda phi,y
      cmp was,x
      beq vo2
      sta was,x
      sta $4003,x
vo2:  rts
mark: .b $18,$ff,$23,$58
plo:  .b 0
      {b(x & 255 for x in per)}
phi:  .b 0
      {b(x >> 8 for x in per)}
"""
ZP = dict(buf=0x10, flags=0x1c, high=0x1d, scroll=0x1e, tick=0x1f, nv=0x20, tmp=0x21, vol=0x28, was=0x30)
def program(): return assemble(ORG, SRC, ZP)
if __name__ == "__main__": c, s = program(); print(len(c), "bytes, ends at", hex(ORG + len(c)), {k: hex(s[k]) for k in ("frame", "wait", "go", "hit", "idle", "nowr")})
