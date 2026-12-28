"""對照: 每個場地把網路換成空的 (只會一直往右)，或把地圖+敵人輸入拿掉，看還過不過。用訓練程式 (和遊戲內逐幀相同)。"""
from play import *
def main():
    J=json.load(open(N+'chain.json')); c=Chain(); wi=lambda o: int(o.split('過關 ')[1][0]) if '過關 ' in o else -1
    for d in J:
        c.wait_load(9000); g=genome(d['net']); fr=[tuple(f) for f in d['free']]; s=snap(c)
        if d['lv']!=99:
            c.load(g,fr); p=H+'/../tmp/c/ab.txt'; open(p,'w').writelines(f'{a:02x} {b:02x}\n' for a,b in c.keys); back(c,s); b=bytes.fromhex(d['net']); R={}
            for nm,ks in dict(完整=[],空網路=range(25),沒有地圖=range(10),沒有敵人=range(10,13),沒有位置=range(13,21)).items():
                q=bytearray(b); ch=0
                for o in range(NO):
                    for k in ks: ch+=q[49+o*NI+k]!=0; q[49+o*NI+k]=0
                o=tool(p,d['lv'],0,1,bytes(q).hex(),'/dev/null',200); R[nm]=('過' if wi(o)==1 else '不過') if ch or not ks else '沒用到'; 
                if nm=='完整': late=o.split('種延遲過關 ')[1].split()[0]
            u=used(g); print(d['name'],'權重',sum(1 for o in g['w'] for v in o if v),'輸入',dict((t,sum(T(k)==t for k in u)) for t in ('map','en','win','low','up','air')),R,'延遲 0–15 幀開始:',late+'/16',flush=True)
        c.load(g,fr)
main()
