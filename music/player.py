"""The program that plays the tune. It runs in the console's own memory ($0400) and needs nothing from the cartridge but the pictures.
Tune: "Twinkle, Twinkle, Little Star" ("Ah ! vous dirai-je, maman", 18th century, public domain). 48 beats, C major."""
from asm import assemble
CPU = 1789773; ORG = 0x0400; BEAT = 26                                # frames in a beat: 139 beats a minute
hz = lambda n: 440 * 2 ** ((n - 69) / 12); pulse = lambda n: round(CPU / 16 / hz(n)) - 1; tri = lambda n: round(CPU / 32 / hz(n)) - 1
NOTES = [72, 74, 76, 77, 79, 81]                                       # C5 D5 E5 F5 G5 A5
A = "CCGGAAG-FFEEDDC-"; B = "GGFFEED-GGFFEED-"; TUNE = A + B + A
CHORDS = "CCFCFCGC" + "CFCGCFCG" + "CCFCFCGC"                          # one for two beats
TONES = dict(C=(48, 60, 64, 67), F=(53, 65, 69, 72), G=(43, 67, 71, 74))   # bass, then three notes of the chord
text = lambda s: [ord(c) - 48 if c.isdigit() else ord(c) - 55 if c.isalpha() else 0x24 for c in s]
T1, T2 = "TWINKLE TWINKLE LITTLE STAR", "A REAL CONSOLE SINGS"
b = lambda v: ".b " + ",".join(map(str, v)); w = lambda v, s: [x >> s & 255 for x in v]
ch = [x for c in "CFG" for x in (tri(TONES[c][0]), *(pulse(n) for n in TONES[c][1:]))]
# degree of each beat (0-5, 8 = the note before goes on) in the low four bits, chord * 4 in bits 4-7
beats = [("CDEFGA".index(n) if n != "-" else 8) | "CFG".index(CHORDS[i // 2]) * 4 << 4 for i, n in enumerate(TUNE)]
WAITX, WAITY = 11, 95       # a normal wait is 28,482 to 29,131 cycles (check.c); this gives up after about 29,260
SRC = f"""
      sei
      cld
      ldx #0
      stx $2000          ; no more interrupts: the game stops here
      stx $2001
      stx $4015          ; silence
      stx beat
      lda #$40
      sta $4017
v1:   bit $2002
      bpl v1
      ldx #$3f           ; colours
      stx $2006
      lda #0
      sta $2006
      tax
pal:  lda colours,x
      sta $2007
      inx
      cpx #20
      bne pal
      ldy #$20           ; empty screen
      sty $2006
      lda #0
      sta $2006
      tax
      ldy #3
      lda #$24
clr:  sta $2007
      inx
      bne clr
      dey
      bne clr            ; 768 places; 192 + 64 are left
gnd:  txa                ; ground
      lsr
      lsr
      lsr
      lsr
      and #2
      sta tmp
      txa
      and #1
      clc
      adc tmp
      adc #$b4
      sta $2007
      inx
      cpx #192
      bne gnd
att:  ldy #$55           ; colour group: text, blocks, ground
      cpx #208
      bcc at2
      ldy #0
      cpx #240
      bcc at2
      ldy #$aa
at2:  sty $2007
      inx
      bne att
      lda #$20           ; words
      sta $2006
      lda #$62
      sta $2006
tx1:  lda words,x
      sta $2007
      inx
      cpx #{len(T1)}
      bne tx1
      lda #$20
      sta $2006
      lda #$a6
      sta $2006
tx2:  lda words,x
      sta $2007
      inx
      cpx #{len(T1) + len(T2)}
      bne tx2
      ldx #0             ; hide all figures
      lda #$f8
hid:  sta $0200,x
      inx
      bne hid
      ldx #15
mar:  lda mario,x
      sta $0200,x
      dex
      bpl mar
      lda #$0f           ; sound on
      sta $4015
      lda #$08
      sta $4001
      sta $4005
      lda #0
      sta tick
      sta age
      jmp note

; ---- once in every frame
frame: ldy #{WAITY}
      ldx #{WAITX}           ; wait for the next picture; go on by ourselves if the signal is missed
wait: bit $2002
      bmi go
      dey
      bne wait
      dex
      bne wait
go:   lda #2
      sta $4014          ; figures
      lda draw           ; a new column of blocks?
      beq nodr
      lda #$04           ; write downwards
      sta $2000
      ldx #0
      ldy left
col:  lda #$21
      sta $2006
      sty $2006
      iny
row:  lda $0300,x
      sta $2007
      inx
      cpx #14
      beq col
      cpx #28
      bne row
      lda #0
      sta draw
nodr: lda #$10
      sta $2000
      lda #0
      sta $2005
      sta $2005
      lda #$1e
      sta $2001
; ---- sound that changes inside a beat
      lda age
      lsr
      lsr
      tax
      lda fade,x         ; melody gets softer
      ora #$b0
      sta $4000
      lda tick           ; chord notes, one after another
      and #7
      bne noar
      lda tick
      lsr
      lsr
      lsr
      cmp #3
      bcc ar
      lda #1
ar:   sec
      adc chord
      tax
      lda plo,x
      sta $4006
      lda phi,x
      sta $4007
noar: lda #$73
      sta $4004
; ---- Mario jumps
      lda age
      lsr
      cmp #10
      bcc ju
      lda #10
ju:   tax
      lda ground
      sec
      sbc hop,x
      sta $0200
      sta $0204
      clc
      adc #8
      sta $0208
      sta $020c
      lda beat           ; stop the bass before its next note
      lsr
      bcc nost
      lda tick
      cmp #20
      bne nost
      lda #$80
      sta $4008
nost: inc age
      inc tick
      lda tick
      cmp #{BEAT}
      beq nb
      jmp frame
nb:
      lda #0
      sta tick
      inc beat
      lda beat
      cmp #{len(TUNE)}
      bne note
      lda #0
      sta beat
; ---- a new beat
note: ldx beat
      lda tune,x
      pha
      lsr
      lsr
      lsr
      lsr
      sta chord
      tay
      txa                ; bass: every two beats
      lsr
      bcs nobs
      lda #$ff
      sta $4008
      lda plo,y
      sta $400a
      lda phi,y
      sta $400b
nobs: txa                ; column: two places for each beat
      and #15
      asl
      sta left
      inc draw
      pla
      and #15
      tay
      cmp #8
      bne real
      lda #14            ; the note goes on: no block, no jump
      sta top
      bne fill
real: lda mel,y
      sta $4002
      lda #0
      sta $4003
      tya
      asl
      sta tmp
      lda #0
      sta age
      lda #12
      sec
      sbc tmp
      sta top
      asl
      asl
      asl
      clc
      adc #47
      sta ground
      lda left
      asl
      asl
      asl
      sta $0203
      sta $020b
      clc
      adc #8
      sta $0207
      sta $020f
fill: lda #$24           ; the new column: empty, then a block
      ldx #27
fi1:  sta $0300,x
      dex
      bpl fi1
      ldx top
      cpx #14
      beq fi2
      lda #$53
      sta $0300,x
      lda #$55
      sta $0301,x
      lda #$54
      sta $030e,x
      lda #$56
      sta $030f,x
fi2:  jmp frame

{"mel: " + b(pulse(n) for n in NOTES)}
plo:  {b(w(ch, 0))}
phi:  {b(w(ch, 8))}
fade: .b 11,10,9,8,7,6,5,4,4,3,3,2,2,1
hop:  .b 5,9,12,14,15,15,14,12,9,5,0
mario: .b 0,$32,0,0, 0,$41,0,0, 0,$42,0,0, 0,$43,0,0
colours: .b $0f,$27,$17,$07, $0f,$30,$30,$30, $0f,$36,$17,$0f, $0f,$30,$30,$30, $0f,$16,$27,$18
words: {b(text(T1 + T2))}
tune: {b(beats)}
"""
ZP = dict(beat=0x10, tick=0x11, draw=0x12, left=0x13, top=0x14, age=0x15, chord=0x16, ground=0x17, tmp=0x18)
def program(): return assemble(ORG, SRC, ZP)
if __name__ == "__main__":
    c, s = program(); print(len(c), "bytes, ends at", hex(ORG + len(c)), "| pulse", [pulse(n) for n in NOTES], "chords", ch)
