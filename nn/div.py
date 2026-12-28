"""比對訓練程式和遊戲內實際跑的差異，找第一個分岔。 div.py 場地代號  (網路取自 tmp/c/out.txt)"""
import json; from play import *
J=json.load(open(N+'chain.json')); c=Chain(); r=c.n.ram; lv=sys.argv[1]
for d in J: c.wait_load(9000); c.load(genome(d['net']),[tuple(f) for f in d['free']])
c.wait_load(9000); t=open(H+'/../tmp/c/out.txt').read().split('\n'); s=snap(c); c.load(genome(ZERO.hex()),[(0x4f4,0x500)]); pre=H+'/../tmp/c/prefix.txt'; print('起點相同', [tuple(int(x,16) for x in l.split()) for l in open(pre)]==c.keys); back(c,s)
g=genome(t[0]); c.load(g,[tuple(int(x,16) for x in z.split('-')) for z in t[1].split()[1:]],1); mem=c.mem; os.environ['TRF']='/tmp/trf.txt'
o=tool(pre,lv,0,1,t[0],H+'/../tmp/c/zz.txt',100); T_=[l.split() for l in open('/tmp/trf.txt')]
for k,q in enumerate(T_):
    b=r[:0x800].copy(); c.step(); a=[int(r[0x6d])*256+int(r[0x86]),int(r[0xce]),int(r[0x6fc]),int(r[0xe]),int(r[9]),int(r[0x7a7]),int(r[0x57])]
    if a!=[int(x) for x in q]: print('分岔',k,'遊戲',a,'訓練',q); print('S',b[:8].tolist(),'改寫',[hex(z) for z,v in mem.items() if b[z]!=v][:9]); print('Mario',b[0x86],b[0xce],b[0x1d],b[0x9f],'敵',b[0xf:0x15].tolist(),b[0x87:0x8d].tolist(),b[0x6e:0x74].tolist()); break
else: print('全部相同',len(T_))
