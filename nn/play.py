"""從開機一關接一關訓練與驗證。每個場地: 從真實狀態訓練 → 刪減 → 放進遊戲用手把載入 → 確認和訓練時走得一模一樣。
進度存在 nn/nets/chain.json，可以中斷後接著跑。"""
import json, subprocess, time, ctypes as C; from chain import *
PLAN = [(11, "1-1"), (99, "1-2 開頭"), (12, "1-2"), (41, "4-1"), (99, "4-2 開頭"), (42, "4-2 藤蔓"), (43, "4-2 傳送區"), (81, "8-1"), (82, "8-2"), (83, "8-3")] + [(84, f"8-4 房間 {i}") for i in range(1, 9)]
ZERO = bytes(32) + bytes([250] * 8) + bytes([1] * 8) + bytes([255]) + bytes(25) + bytes(24) + b"\1" + bytes(75); N = H + "/nets/"; os.makedirs(H + "/../tmp/c", exist_ok=True)
def tool(prefix, lv, gen, seed, g, out, T): 
    try: return subprocess.run([H + "/final", ROM, prefix, str(lv), str(gen), str(seed), g, out], capture_output=True, text=True, timeout=T).stdout
    except subprocess.TimeoutExpired as e: return (e.stdout or b"").decode()
def train(prefix, lv, name, T):
    out = f"{H}/../tmp/c/out.txt"; seeds = [l.split()[0] for l in open(N + f"seed_{lv}.txt")] if os.path.exists(N + f"seed_{lv}.txt") else ["-"]; t0 = time.time()
    if lv == 99: tool(prefix, 99, 0, 1, ZERO.hex(), out, 60); return open(out).read()
    for r in range(99):
        best = None; left = T - (time.time() - t0)
        if left < 5: return None
        sd = seeds[-1 - r % len(seeds)]; o = tool(prefix, lv, 1000000, r + 1, sd, out, min(left, 600)); win = [l for l in o.split("\n") if l.startswith("網路")]
        print(f"  {name} 第 {r + 1} 次 {time.time() - t0:.0f} 秒 " + ("過關" if win else (o.strip().split("\n") or [""])[-1][:40]), flush=True)
        if win: break
        nw = [l.split()[-1] for l in o.split("\n") if l.startswith("新高")]
        if nw: seeds.append(nw[-1])
    g = win[0].split()[1]; cand = [g]; open(N + f"win_{lv}.txt", "a").write(g + "\n")
    for r in range(8):
        for fm in (0, 64, 72, 8):
            os.environ["FM"] = str(fm); sec = 40 + 30 * r; g = cand[-1]
            if fm: 
                if os.path.exists(out): os.remove(out)
                o = tool(prefix, lv, 100000, r + 5, g, out, 60)
                if not os.path.exists(out): continue
                g = open(out).read().split()[0]
            o = tool(prefix, lv, -sec, r + 1, g, out, sec + 60); t = open(out).read(); print("  縮小", fm, [l for l in o.split("\n") if "估計" in l][-1:], flush=True); q = t.split("\n"); cand.append(q[0]); open(N + f"win_{lv}.txt", "a").write(q[0] + "\n")
            try: block(genome(q[0]), [tuple(int(x, 16) for x in z.split("-")) for z in q[1].split()[1:]], 1); os.environ["FM"] = "0"; open(N + f"seed_{lv}.txt", "a").write(q[0] + "\n"); return t
            except SystemExit as e: print("   ", e, flush=True)
    os.environ["FM"] = "0"; return None
def snap(c): return c.n.b.raw, len(c.keys)
def back(c, s): C.memmove(c.n.b, s[0], len(s[0])); del c.keys[s[1]:]
def main():
    J = N + "chain.json"; done = json.load(open(J)) if os.path.exists(J) else []; c = Chain(); TL = int(sys.argv[1]) if len(sys.argv) > 1 else 3000; t0 = time.time()
    for i, (lv, name) in enumerate(PLAN):
        k = c.wait_load(6000); r = c.n.ram
        if k < 0: print("沒有進入收資料", r[0x770], r[0x772], r[0xe]); return
        s = snap(c); z = genome(ZERO.hex())
        if i >= len(done):
            for a, b in [(0, 0)] * 1: pass
            c.load(z, [(0x4f4, 0x500)]); pre = H + "/../tmp/c/prefix.txt"; open(pre, "w").writelines(f"{a:02x} {b:02x}\n" for a, b in c.keys); print(f"{name}: 世界 {r[0x75f] + 1}-{r[0x75c] + 1} 區域 {r[0x750]:02x} x={int(r[0x6d]) * 256 + int(r[0x86])} 幀 {len(c.keys)}", flush=True); back(c, s)
            o = train(pre, lv, name, TL)
            if not o: print("還沒過，時間到"); return
            o = o.split("\n"); fr = [[int(x, 16) for x in q.split("-")] for q in o[1].split()[1:]]; done.append(dict(lv=lv, name=name, net=o[0], free=fr, win=int(o[1].split()[0])))
        d = done[i]; ok = c.load(genome(d["net"]), [tuple(f) for f in d["free"]], 1); f0 = len(c.keys); bad = 0; wins = r[0x75f], r[0x75c]; mem = c.mem
        while not r[0x776] & 1 and r[0x770] in (0x39, 1) and len(c.keys) - f0 < 9000 and r[0xe] != 11:
            if r[0x772] == 3: bad += any(r[k] != v for k, v in mem.items() if not (k == 0x1a9))
            c.step()
        print(f"{name}: 載入{'正確' if ok else '錯誤'}，玩 {len(c.keys) - f0} 幀，程式被改寫的幀數 {bad} → 世界 {r[0x75f] + 1}-{r[0x75c] + 1} 區域 {r[0x750]:02x} 模式 {r[0x770]:02x} 動作 {r[0xe]}", flush=True)
        json.dump(done[:i + 1] + done[i + 1:], open(J, "w"), ensure_ascii=False)
        if r[0x770] == 2: print("破關！", len(c.keys)); open(H + "/../tmp/nn_full.txt", "w").writelines(f"{a:02x} {b:02x}\n" for a, b in c.keys + [(0, 0)] * 1800); return
        if r[0x770] not in (0x39, 1) or r[0xe] == 11 or len(c.keys) - f0 >= 9000: print("遊戲裡的結果和訓練不同，停"); done.pop(i) if i == len(done) - 1 else 0; json.dump(done, open(J, "w")); return
if __name__ == "__main__": main()
