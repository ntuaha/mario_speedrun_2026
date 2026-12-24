"""64 格待畫清單的即時影片。make_cells_video.py zh|en 聲音.wav 輸出.mp4 [預覽幀...]
右邊每一格 = 1 個位元組: 會被畫出來的顯示圖塊，其他顯示它原本的用途。"""
from cells_lib import *
WAV, OUT, PREV = sys.argv[2], sys.argv[3], [int(x) for x in sys.argv[4:]]
CAP = [(3937, "2-1 開始。遊戲每一幀先把要更新的畫面寫進清單，再一次畫出來", "World 2-1. Each frame the game queues screen updates in a list, then draws them"), (4150, "正常時清單只用幾格，畫完就清空", "Normally only a few cells are used, and the list is emptied after drawing"), (4560, "把四個敵人引到一起，準備讓四筆分數擠進同一次清單", "Luring four enemies together so four score updates land in one list"),
       (4761, "藤蔓數已經壞了，但遊戲看起來還正常", "The vine count is corrupted, yet the game still looks normal"), (4870, "被打倒的敵人留下得分座標（$0117），之後會用到", "Defeated enemies leave score positions at $0117, needed later"), (5000, "撞金幣磚，把座標留在 $0099 附近", "Hitting coin blocks leaves coordinates around $0099"), (5192, "指令準備好了，接著要讓 CPU 跳過去", "The instruction is ready. Now the CPU has to jump there"),
       (5249, "暫停約 0.7 秒（用途還沒有確認）", "A pause of about 0.7 s (purpose not confirmed)"), (5293, "火球在空中飛，瑪利歐走向藏有藤蔓的磚塊", "The fireball is in the air as Mario heads for the hidden vine block"), (5314, "世界變成 8。地圖資料也壞了，遊戲開始把記憶體當成地圖", "World is now 8. The level pointer is broken too: RAM is read as level data"), (5534, "模式變成勝利，世界是 8，所以播放完整結局", "Mode is victory and world is 8, so the full ending plays")]
C1 = T("清單裡有什麼", "What is queued"); C2 = T("發生什麼事", "What happens")
def scenes(f, r, S):      # (秒, RAM, 強調, 特殊, 標題, 步驟, 字幕)
    x = lambda s, rr, hot, ov, st, z, e: (s, rr, hot, ov, C2, st, T(z, e)); A = range
    if f == 3962: return [x(7, r, A(0x301, 0x308), None, [T("$0301–$0303：畫在哪裡、畫幾格", "$0301-$0303: where to draw, how many cells"), T("$0304–$0306：要畫的圖，這裡是數字 3 9 9", "$0304-$0306: pictures to draw, here the digits 3 9 9"), T("$0307：00 = 清單結束", "$0307: 00 = end of list")], "正常的例子：更新計時器只用 6 格。沒有圖的格子會寫它的用途", "A normal update: the timer uses 6 cells. Cells without a picture show their purpose")]
    if f == 4751: return [x(5, r, (), None, [T("分數不會馬上寫，幾幀後才一起進清單", "The scores are not queued yet; they arrive together a few frames later")], "兩顆火球在同一幀打倒四個敵人", "Two fireballs defeat four enemies on the same frame")]
    if f == 4756: return [x(9, r, (), None, [T("四次得分，每次 14 格：金幣數 5 格 + 分數 9 格", "Four awards x 14 cells: coins 5 + score 9"), T("計時器：6 格", "Timer: 6 cells"), T("4 × 14 + 6 = 62，只剩 1 格", "4 x 14 + 6 = 62, one cell left")], "清單幾乎全滿：62 格，上限是 63", "The list is almost full: 62 of 63 cells")]
    if f == 4758: return [x(9, r, [0x33f, 0x340], None, [T("磚塊的更新從最後一格 $033F 開始寫", "The brick update starts in the last cell, $033F"), T("下一個位元組 48（位置的低位）落在 $0340", "Its next byte, 48 (address low), lands on $0340"), T("$0340 是清單 2 的用量：遊戲以為已經用了 72 格", "$0340 is list 2's counter: the game thinks 72 cells are used"), T("遊戲寫入時沒有檢查清單是否已滿", "The game never checks whether the list is full")], "頂碎磚塊再寫一筆，清單滿出來，蓋到下一段記憶體", "Breaking a brick adds one more entry, and the list overflows into the next memory")]
    if f == 4760: return [x(9, r, (), "map", [T("地圖的一直欄（26 張圖）要寫進清單 2", "One column of the level (26 pictures) goes into list 2"), T("起點錯了 72 格，所以寫到 $0389 之後", "The start is off by 72 cells, so it lands from $0389 on"), T("這欄圖也沒畫到螢幕上，所以之後的磚塊會少一半", "It never reaches the screen, which is why blocks look half-drawn later")], "下一欄地圖因此寫錯位置，整欄圖蓋在別的資料上", "The next level column is written in the wrong place, over other data"),
                           x(10, r, [0x398], None, [T("落在 $0398 的那張圖是「空白天空」，編號 24", "The picture landing on $0398 is blank sky, number 24"), T("$0398 原本是藤蔓的數量", "$0398 normally holds the number of vines"), T("十六進位 24 = 36，遊戲從此以為有 36 條藤蔓", "Hex 24 = 36, so the game now believes there are 36 vines")], "一張空白天空的圖，變成「36 條藤蔓」", "A picture of blank sky becomes \"36 vines\"")]
    if f == 5191: return [x(9, r, [0x99, 0x9a, 0x9b], None, [T("金幣動畫的 X 座標停在 6C、4A、1F", "The coins' X positions stopped at 6C, 4A, 1F"), T("CPU 若執行到這裡，會看成一條指令：JMP ($1F4A)", "If the CPU ever runs this, it reads as: JMP ($1F4A)"), T("$1F4A 存的是 1P 和 2P 正在按的鍵", "$1F4A holds the buttons pressed on both controllers")], "金幣的座標剛好拼成一條指令：跳到兩支手把組成的位址", "Coin positions spell an instruction: jump to the address made by both controllers")]
    if f == 5312: return [x(9, r, [0x398, 0x3af], None, [T("新藤蔓讓數量變成 37", "The new vine makes the count 37"), T("火球的畫面 X 剛好是 E7", "The fireball's screen X is exactly E7"), T("1P = A0（A + Select），2P = 82（A + 左）", "P1 = A0 (A + Select), P2 = 82 (A + Left)")], "撞出一條真的藤蔓，同時火球飛到 X = E7", "Mario hits out a real vine while the fireball is at X = E7")]
    if f == 5313:
        o = []; log = []
        for k in range(0x24, 0x14, -1): a = 0x39a + k; v = int(S["kill"][a]); log = log + [T(f"第 {k + 1} 條：${a:04X} = {v:02X} → 把 0 寫到 ${0x110 + v:04X} 等處", f"Vine {k + 1}: ${a:04X} = {v:02X} -> write 0 to ${0x110 + v:04X} and others")]; o.append(x(.55 if k > 0x15 else 3, S["kill"], [a], None, log, "清除 37 條藤蔓。表格只有 3 格，遊戲卻往後讀到別的座標", "Erasing 37 vines. The table has 3 entries, so unrelated positions are read"))
        o.append(x(8, S["kill"], [0x3af, 0x1f6, 0x1f7], None, [T("火球 X = E7，被當成藤蔓編號", "Fireball X = E7 is taken as a vine number"), T("$0110 + E7 = $01F7，那是堆疊", "$0110 + E7 = $01F7, which is on the stack"), T("$01F6–$01F7 = 8F B9：做完要回到 $B98F 之後", "$01F6-$01F7 = 8F B9: return to just after $B98F")], "讀到火球座標 E7，下一次寫入會打中「返回位址」", "It reads the fireball's E7: the next write hits the return address"))
        o.append(x(8, S["ret"], [0x1f6, 0x1f7, 0x90, 0x91], None, [T("$01F7：B9 變成 00", "$01F7: B9 becomes 00"), T("返回位址 $B98F 變成 $008F，CPU 回到 $0090", "Return address $B98F becomes $008F, so the CPU returns to $0090"), T("$0090 是磚塊的座標，不是程式：ACE 發生了", "$0090 holds block positions, not code: this is the ACE")], "返回位址被清掉一半，CPU 開始執行記憶體裡的資料", "Half of the return address is erased, and the CPU starts running data"))
        o.append(x(9, S["ret"], [0x90, 0x91, 0x99, 0x9a, 0x9b], None, [T("$0090: 50 07 → 往前跳 7 格，到 $0099", "$0090: 50 07 -> skip ahead 7, to $0099"), T("$0099: 6C 4A 1F → 跳到手把組成的位址", "$0099: 6C 4A 1F -> jump to the controllers' address"), T("2P = 82、1P = A0（上一幀按的）→ $82A0", "P2 = 82, P1 = A0 (pressed one frame earlier) -> $82A0")], "執行到事先擺好的指令，跳去手把指定的位址", "It reaches the prepared instruction and jumps where the controllers say"))
        o.append(x(7, S["world"], (), None, [T("$82A0 是標題畫面的選關程式（遊戲原有的）", "$82A0 is the game's own world-select code"), T("它把世界設成 7，也就是世界 8", "It sets the world to 7, meaning World 8"), T("副作用：地圖資料位置變成 $00CF，指向記憶體", "Side effect: level data now points to $00CF, in RAM")], "第一次跳躍的結果：世界變成 8", "Result of the first jump: World 8")); return o
    if f == 5533: return [x(9, S["obj"], [0x117, 0x118], None, [T("遊戲把 $0117 的 1D DD 當成地圖物件", "The game reads 1D DD at $0117 as a level object"), T("算出編號 3F，超出跳轉表，跳到 $04C9", "It becomes object 3F, past the jump table, and leads to $04C9")], "地圖讀到殘留的得分座標，又跳到錯的地方", "The level reader hits leftover score positions and jumps astray again"),
                           x(9, S["obj"], list(A(0x4c9, 0x4d0)) + [0x99, 0x9a, 0x9b], None, [T("$04C9: 86 08、$04CB: 8E 44 91 → 沒有影響", "$04C9: 86 08, $04CB: 8E 44 91 -> harmless"), T("$04CE: 4C 99 (00) → JMP $0099", "$04CE: 4C 99 (00) -> JMP $0099"), T("4C 和 99 是空中火球碰撞框的右邊和下邊", "4C and 99 are the right and bottom edges of the flying fireball"), T("$0099 又是同一條手把指令", "$0099 is the same controller instruction again")], "火球的碰撞框剛好拼成「跳到 $0099」", "The fireball's hitbox happens to spell \"jump to $0099\""),
                           x(9, S["mode"], (), None, [T("1P = E1（A + B + Select + 右），2P = 82（A + 左）", "P1 = E1 (A + B + Select + Right), P2 = 82 (A + Left)"), T("跳到 $82E1，遊戲原有的程式把模式加 1", "Jump to $82E1, where the game's own code adds 1 to the mode"), T("模式 1（遊戲中）變成 2（勝利）", "Mode 1 (playing) becomes 2 (victory)")], "第二次跳躍的結果：遊戲模式變成勝利", "Result of the second jump: victory mode")]
SC = {3962, 4751, 4756, 4758, 4760, 5191, 5312, 5313, 5533}; SLOW = lambda f: 10 if 4752 <= f <= 4762 else 6 if 4744 <= f <= 4751 or 5306 <= f <= 5312 or 5526 <= f <= 5533 else 1
RANGE = lambda f: 3937 <= f <= 5640 or 6880 <= f <= 6985
n = Nes(); cur = ""; tl = []; last = [None, None]
if not PREV: ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{Ht}", "-r", "60", "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p", OUT + ".v.mp4"], stdin=subprocess.PIPE)
def comp(L_, G_, c): im = Image.new("RGB", (W, Ht), "#ffffff"); im.paste(L_, (0, 0)); im.paste(G_, (856, 0)); im.paste(c, (0, PH)); return im
gk = None
for f in range(2, 6986):
    S = {}
    if f == 5313: S = {"kill": n.snap(*m[f], 0xc998, 0xe7), "ret": n.snap(*m[f], 0x90), "world": n.snap(*m[f], 0x82a9)}
    if f == 5533: S = {"obj": n.snap(*m[f], 0x4c9), "mode": n.snap(*m[f], 0x82f5)}
    n.frame(*m[f])
    for s, z, e in CAP: cur = T(z, e) if s == f else cur
    if not RANGE(f) or (PREV and f not in PREV): continue
    r = n.ram.copy(); pp = n.ppu().copy(); g = Image.fromarray(MES[n.img()]).resize((1280, 960), 0).resize((640, 525), Image.BOX); p = m[f]
    if f in SC:
        for j, (sec, rr, hot, ov, ti, st, cap) in enumerate(scenes(f, r, S)):
            q = m[5312] if f == 5313 else p; b = comp(left(g, rr, q, f, ti, st), grid(rr, pp, f, hot, ov)[0], capbar(cap, f))
            if PREV: b.save(f"{OUT}_{f}_{j}.png"); continue
            raw = b.tobytes(); N = round(sec * 60)
            for z in range(N): ff.stdin.write(raw)
            tl.append((f, N, True))
        gk = None; continue
    k = (r[0x300:0x3c0].tobytes(), r[0x90:0xa0].tobytes(), r[0x110:0x120].tobytes(), r[0x1f0:0x200].tobytes(), r[0x4c0:0x4d0].tobytes(), pp[0x800:0x810].tobytes(), int(r[0x773]), f >= 4760, f >= 4997, f >= 5191, f >= 5600)
    if k != gk: gk = k; G, names = grid(r, pp, f)
    st = [" · ".join(x[0] for x in names)] if names else [T("（空的）", "(empty)")]; b = comp(left(g, r, p, f, C1, st), G, capbar(cur, f)); k2 = SLOW(f) if f < 6985 else 240
    if PREV: b.save(f"{OUT}_{f}.png"); continue
    raw = b.tobytes()
    for z in range(k2): ff.stdin.write(raw)
    tl.append((f, k2, k2 > 1))
if PREV: sys.exit()
ff.stdin.close(); ff.wait(); w = wave.open(WAV); sr = w.getframerate(); A = np.frombuffer(w.readframes(w.getnframes()), np.int16).reshape(-1, w.getnchannels()).astype(np.float32); spf, o = sr / 60.0988139, sr // 60; buf = []; i = 0
while i < len(tl):
    if tl[i][2]: buf.append(np.zeros((tl[i][1] * o, A.shape[1]), np.float32)); i += 1; continue
    j = i + 1
    while j < len(tl) and not tl[j][2] and tl[j][0] == tl[j - 1][0] + 1: j += 1
    t = np.clip(np.arange((j - i) * o) / o * spf + (tl[i][0] - 1) * spf, 0, len(A) - 2); b = t.astype(int); q = (t - b)[:, None]; seg = A[b] * (1 - q) + A[b + 1] * q; e = min(400, len(seg) // 2); ramp = np.linspace(0, 1, e)[:, None]; seg[:e] *= ramp; seg[-e:] *= ramp[::-1]; buf.append(seg); i = j
x = np.clip(np.concatenate(buf) * 2.2, -32000, 32000).astype(np.int16); z = wave.open(OUT + ".wav", "wb"); z.setnchannels(A.shape[1]); z.setsampwidth(2); z.setframerate(sr); z.writeframes(x.tobytes()); z.close()
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", OUT + ".v.mp4", "-i", OUT + ".wav", "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", OUT], check=True); print("秒", sum(t[1] for t in tl) / 60)
