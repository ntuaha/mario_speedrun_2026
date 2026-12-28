import sys; sys.path.insert(0,'scripts'); from nes import *
L=[tuple(int(x,16) for x in l.split()) for l in open(sys.argv[1])]; t=[l for l in open(sys.argv[2]) if l.startswith('軌跡')][0].split()[1:]; W={int(q.split(':')[0]):tuple(map(int,q.split(':')[1].split(','))) for q in t}; n=Nes(); ok=bad=0
for k,(a,b) in enumerate(L[2:],2):
    n.frame(a,b); f=k
    if f in W:
        v=(int(n.ram[0x6d])*256+int(n.ram[0x86]),int(n.ram[0xce]),int(n.ram[0x6fc])); ok+=v==W[f]; bad+=v!=W[f]
print('位置與按鍵取樣相同',ok,'不同',bad)
