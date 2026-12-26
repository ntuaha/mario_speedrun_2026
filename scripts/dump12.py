"""1-2 版的逐幀數值。dump12.py 起 迄"""
import sys; from nes import *
m=[tuple(int(x,16) for x in l.split()) for l in open(H+"data/run3416.txt")]; n=Nes(); a,b=int(sys.argv[1]),int(sys.argv[2])
print("幀 P1 P2 | 300 340 3EE | 7BB 7BD 7BE 7BF | 1D 772 770 75F | X | 0..0A | 117..11A | 6FC..70A | 86-8D")
for f in range(2,b+1):
    n.frame(*m[f]); r=n.ram; h=lambda x,y:" ".join(f"{v:02X}" for v in r[x:y])
    if f>=a: print(f,"%02X %02X"%m[f],"|",h(0x300,0x301),h(0x340,0x341),h(0x3ee,0x3ef),"|",h(0x7bb,0x7bc),h(0x7bd,0x7c0),"|",h(0x1d,0x1e),h(0x772,0x773),h(0x770,0x771),h(0x75f,0x760),"|",int(r[0x6d])*256+int(r[0x86]),"|",h(4,10),"|",h(0x117,0x11b),"|",h(0x6fc,0x70b),"|",h(0x86,0x8e),"776",h(0x776,0x777))
