"""用隨機網路量遊戲內網路花的 CPU 週期，迴歸出 final.c 用的公式。"""
import json, random; from play import *
from concurrent.futures import ThreadPoolExecutor
J=json.load(open(N+'chain.json')); c=Chain(); jobs=[]; rng=random.Random(5)
for d in J:
    c.wait_load(9000); fr=[tuple(f) for f in d['free']]; s=snap(c)
    if d['lv'] in (12,41,42):
        base=bytes.fromhex(d['net']); k=0
        while k<24:
            b=bytearray(base); u=rng.uniform(.05,.35); eh=rng.random()<.4; fl=rng.random()<.4
            for q in range(32,40): b[q]=rng.randrange(0,120)
            for q in range(40,48): b[q]=rng.randrange(2,60)|(rng.randrange(3)<<6 if fl else 0)
            for q in range(29,32): b[q]=rng.randrange(20,120) if eh else 255
            for q in range(26,29): b[q]=rng.randrange(80,180)
            for q in range(23,26): b[q]=rng.randrange(10,90)
            for f in range(NI-1):
                on=rng.random()<.5
                for o in range(NO): b[49+o*NI+f]=rng.randrange(-15,16)&255 if on and rng.random()<u*2 else 0
            g=genome(bytes(b).hex())
            try: block(g,fr)
            except BaseException: continue
            if [o for o in range(NO) if any(g['w'][o])]==[0]: continue
            c.load(g,fr); p=f"{H}/../tmp/c/pc_{len(jobs)}.txt"; open(p,'w').writelines(f'{x:02x} {y:02x}\n' for x,y in c.keys); jobs.append((p,d['lv'],bytes(b).hex(),g)); back(c,s); k+=1
    c.load(genome(d['net']),fr)
def go(j): return subprocess.run([H+'/final',ROM,j[0],str(j[1]),'0','1',j[2],'/dev/null'],capture_output=True,text=True,env={**os.environ,'CYC':'1'}).stdout
X=[];Y=[];K=[]
for i,(j,o) in enumerate(zip(jobs,ThreadPoolExecutor(16).map(go,jobs))):
    g=j[3]; us=used(g); ey=any(g['eh'][k-NP]!=255 for k in us if T(k)=='en'); fl=any(g['xw'][k-NP-NE]>>6 for k in us if T(k)=='win')
    for l in o.split('\n')[::3]:
        if l[:2]!='C ': continue
        q=[int(v) for v in l.split()[1:]]; f=q[2:]; en=q[1]; t=lambda a,b:sum(v>0 for v in f[a:b]); n=lambda a,b:sum(v<0 for v in f[a:b])
        X.append([1,t(0,10),n(0,10),t(10,13),n(10,13),n(10,13)*en,n(10,13)*en*ey,(t(10,13)+n(10,13))*ey,t(13,21),n(13,21),t(13,21)*fl,n(13,21)*fl,f[21]!=0,f[22]!=0,f[23]!=0,sum(v for v in f if v>0),sum(-v for v in f if v<0)]); Y.append(q[0]); K.append(i)
X=np.array(X,float);Y=np.array(Y,float);w,*_=np.linalg.lstsq(X,Y,rcond=None);e=Y-X@w
nm='固定 地圖成立 地圖否 敵成立 敵否 敵否×隻 敵否×隻×高低 敵×高低 位置成立 位置否 位置成立×旗 位置否×旗 低 升 空 權重成立 權重否'.split()
print(len(Y),dict(zip(nm,w.round(1).tolist())),'標準差',e.std().round(1),'最大',abs(e).max().round(1),'平均',Y.mean())
