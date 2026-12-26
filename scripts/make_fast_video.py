"""1-2 版 (3,416 幀) 的講解影片。make_fast_video.py zh|en 聲音.wav 輸出.mp4 [預覽]
按鍵檔 data/run3416.txt 轉自 mikolalysenko/ratnes 的 runs/mario-3416.fm2 (MIT)。畫面上的數值都是模擬器量到的。"""
import sys, shutil, os
_a = sys.argv; WAV_, OUT_ = _a[2], _a[3]; _d = OUT_ + ".snd"; os.makedirs(_d, exist_ok=True)
if WAV_ != "-": shutil.copy(WAV_, _d + "/run.wav")
sys.argv = [_a[0], _a[1], _d, OUT_, "a"] + _a[4:]
_s = open(os.path.dirname(os.path.abspath(__file__)) + "/make_lesson_video.py").read(); exec(_s[:_s.index("def jmp_slide")])
CH_[:] = [T("更快的版本", "A faster run"), T("清單又滿了", "Overflow again"), T("71 號磚塊", "Brick slot 71"), T("為什麼要暫停", "Why pause"), T("CPU 走錯路", "CPU goes astray"), T("手把打字", "Typing code"), T("還能更快嗎", "Faster still?")]
_box = box
def box(x, y, w, h, title=None, lines=(), fill="#ffffff", out=INK, ts=28, ls=23, lw=3, center=False):     # 有空間就把字放大
    d = ImageDraw.Draw(Image.new("RGB", (8, 8)))
    while lines and ls < 40 and 12 + ts * 1.5 + (ls + 1) * 1.5 * len(lines) < h - 14 and max(d.textlength(q, font=F(ls + 1)) for q in lines) < w - 44: ls += 1
    return _box(x, y, w, h, title, lines, fill, out, ts, ls, lw, center)
M = inp("run3416.txt"); OLD = inp("final.txt"); G_, S_ = {}, {}; at = lambda q, f: q[f] if f < len(q) else (0, 0)
_n = Nes()
for f in range(2, 4400):
    _n.frame(*at(M, f))
    if f >= 3200: G_[f] = _n.img(); S_[f] = _n.ram.copy()
gm = lambda i, w, h: Image.fromarray(MES[i]).resize((1280, 1200), 0).resize((w, h), Image.BOX)
sec = lambda f: f"{max(0, min(f, 3456) - 40) / 60.0988:.2f} " + T("秒", "s")
ROW = [("$0300", 0x300, 1, T("待畫清單用了幾格（只有 63 格）", "draw list: cells used (it has 63)"), lambda r: r[0x300] > 63), ("$03EE", 0x3ee, 1, T("磚塊編號（正常只有 0 或 1）", "brick slot (normally 0 or 1)"), lambda r: r[0x3ee] > 1),
       ("$07BD", 0x7bd, 3, T("音效還要響多久", "how long sound effects last"), lambda r: bytes(r[0x7bd:0x7c0]) == b"\x20\x17\x19"), ("$001D", 0x1d, 1, T("瑪利歐的動作（正常 0 到 3）", "Mario's state (normally 0 to 3)"), lambda r: r[0x1d] > 3),
       ("$0772", 0x772, 1, T("遊戲步驟（正常 0 到 3）", "game step (normally 0 to 3)"), lambda r: r[0x772] > 3 and r[0x770] == 1), ("$075F", 0x75f, 1, T("世界（0 = 世界 1，7 = 世界 8）", "world (0 = World 1, 7 = World 8)"), lambda r: r[0x75f] == 7), ("$0770", 0x770, 1, T("模式（1 = 遊戲中，2 = 結局）", "mode (1 = playing, 2 = ending)"), lambda r: r[0x770] == 2)]
def live(f, ch, title, text, kind, focus=(), p=None, marks=()):      # 左: 遊戲；右: 手把與關鍵的格子 (量到的值)
    r = S_[f]; im = Image.new("RGB", (W, Ht), "#ffffff"); im.paste(gm(G_[f], 1140, 864), (16, 87)); d = ImageDraw.Draw(im); p = p or at(M, f); pad(d, 1185, 90, p[0], T("1P 手把", "Player 1")); pad(d, 1560, 90, p[1], T("2P 手把", "Player 2"))
    for k, (a, ad, c, t, hot) in enumerate(ROW):
        y = 262 + k * 98; h = hot(r); foc = a in focus; d.rounded_rectangle((1180, y, 1900, y + 90), 8, fill=Y if h else SOFT, outline=RED if foc else SLAB, width=6 if foc else 2); tx(d, 1194, y + 6, a, 24, INK, True, True); tx(d, 1290, y + 6, t, 22, INK, w=600)
        s = " ".join(f"{v:02X}" for v in r[ad:ad + c]); tx(d, 1290, y + 40, s, 34, RED if h else INK, True, True)
        if c == 1 and r[ad] > 9: tx(d, 1370, y + 44, f"= {r[ad]}", 28, INK)
    for (x, y, w, h, s) in marks:                    # 遊戲座標的方框
        X, Y0 = 16 + x * 1140 / 256, 87 + y * 3.6; q = (X, Y0, X + w * 1140 / 256, Y0 + h * 3.6); d.rounded_rectangle((q[0] - 4, q[1] - 4, q[2] + 4, q[3] + 4), 8, outline="#ffffff", width=9); d.rounded_rectangle((q[0] - 2, q[1] - 2, q[2] + 2, q[3] + 2), 8, outline=RED, width=5)
        if s: w_ = d.textlength(s, font=F(25, True)); xx = min(max(20, q[0]), 1140 - w_); d.rounded_rectangle((xx - 8, q[3] + 10, xx + w_ + 8, q[3] + 48), 6, fill=RED); tx(d, xx, q[3] + 11, s, 25, "#ffffff", True)
    head(im, ch, title); foot(im, ch, text, kind, sec(f)); return im
def play(a, b, ch, title, text, slow=1, focus=(), kind="play"):     # slow = 每個遊戲幀放幾格；1 = 原速 (兩幀一格，有聲音)
    N_.say(text, V.n)
    if slow == 1:
        for f in range(a, b, 2): V.put(live(f, ch, title, text, kind, focus), 1, ("run", f, 2) if WAV_ != "-" else None)
    else:
        for f in range(a, b): V.put(live(f, ch, title, text, kind, focus), slow)
    if (k := N_.left(V.n)): V.put(live(b - 1, ch, title, text, kind, focus), k)
def stop(f, ch, title, text, s, kind="look", focus=(), marks=(), p=None): V.put(live(f, ch, title, text, kind, focus, p, marks), hold(text, s))
CLIP = []; clip = lambda n: CLIP.append((n, V.n))

def race():             # 兩個版本從開機同時起跑
    a, b = Nes(), Nes(); ia = ib = 1; t1 = T("從開機同時起跑，4 倍速", "Both from power-on, at 4x speed"); clip("race"); done = 0
    def fr(tt):
        im = Image.new("RGB", (W, Ht), "#ffffff"); d = ImageDraw.Draw(im)
        for x, n, i, end, nm, c in ((16, a, ia, 5533, T("之前那支：在 2-1", "The earlier run: in 2-1"), INK), (968, b, ib, 3456, T("新的：在 1-2", "The new run: in 1-2"), RED)):
            im.paste(gm(n.img(), 936, 740), (x, 140)); tx(d, x + 4, 90, nm, 32, c, True); s = f"{(min(i, end) - 40) / 60.0988 if i > 40 else 0:.1f} " + T("秒", "s"); s += T("　進結局", "  ending") if i >= end else ""; tx(d, x + 930 - d.textlength(s, font=F(36, True)), 86, s, 36, RED if i >= end else INK, True)
        for x, i, end in ((16, ia, 5533), (968, ib, 3456)): d.rectangle((x, 894, x + 936, 930), fill=SOFT); d.rectangle((x, 894, x + 936 * min(i, 5533) / 5533, 930), fill=RED if i >= end else INK)
        head(im, 0, t1); foot(im, 0, tt, "play"); return im
    c1 = T("兩份按鍵從開機同時播放。前面 1-1 幾乎一樣，差別在 1-2 之後", "Both sets of inputs start from power-on. World 1-1 is nearly the same; the difference comes in 1-2"); c2 = T("新的在 1-2 就進結局，56.84 秒。之前那支要到 2-1，91.40 秒", "The new one reaches the ending inside 1-2, at 56.84 seconds. The earlier one needs World 2-1, 91.40 seconds"); N_.say(c1, V.n)
    while ib < 3464: [a.frame(*at(OLD, ia + 1 + k)) for k in range(16)]; [b.frame(*at(M, ib + 1 + k)) for k in range(16)]; ia += 16; ib += 16; V.put(fr(c1), 2)
    N_.say(c2, V.n); e = ib
    while ia < 5545: [a.frame(*at(OLD, ia + 1 + k)) for k in range(16)]; ia += 16; [b.frame(*at(M, ib + 1 + k)) for k in range(4)]; ib += 4; V.put(fr(c2), 2)
    V.put(fr(c2), max(45, N_.left(V.n))); clip(None)
race()
h, r = table(50, 104, (470, 260, 300, 790), [(T("之前那支", "The earlier run"), T("5,493 幀", "5,493 frames"), T("91.40 秒", "91.40 s"), T("2-1：重現自瘋傳的影片", "World 2-1; reproduced from the viral video")), (T("Lysenko 的「1 分鐘以內」", "Lysenko, \"sub 1 minute\""), T("約 3,589 幀", "about 3,589"), T("約 59.7 秒", "about 59.7 s"), T("12 月 24 日；1-2", "24 December; World 1-2")), ("AIOvernight", T("3,523 幀", "3,523 frames"), T("58.62 秒", "58.62 s"), T("12 月 24 日；快了 66 幀，公開按鍵檔", "24 December; 66 frames faster, inputs published")), ("Lysenko (ratnes)", T("3,416 幀", "3,416 frames"), T("56.84 秒", "56.84 s"), T("12 月 25 日；公開按鍵檔，這支影片講的版本", "25 December; inputs published. This video explains it"))], (T("版本", "Run"), T("長度", "Length"), T("時間", "Time"), T("在哪裡、什麼時候", "Where and when")), 27, 74, {3: Y})
slide(0, T("幾天之內，又快了約 35 秒", "About 35 seconds faster, within days"), [
    (9, "info", "時間都從第一次按 Start 算到進入結局。這些路線都不是我們找到的，我們做的是重播和解釋", "Times run from the first press of Start to the ending. None of these routes is ours: we replay and explain them", h + r[:1]),
    (11, "info", "Mikola Lysenko 先做出一分鐘以內，AIOvernight 再快 66 幀，隔天 Lysenko 又做到 3,416 幀", "Mikola Lysenko first got under one minute, AIOvernight cut 66 frames, and a day later Lysenko reached 3,416", r[1:]),
    (11, "info", "我們從開機重播公開的按鍵檔，自己寫的模擬器和 NesHawk 都在同一幀進入結局。真正的主機沒有測過", "We replayed the published inputs from power-on. Our own emulator and NesHawk both reach the ending on the same frame. It has not been tested on a real console", [box(50, 510, 900, 240, T("我們重播的結果", "Our replay"), T(["第 41 幀第一次按 Start，第 3,456 幀進入結局", "自己寫的模擬器 ✓　BizHawk 的 NesHawk ✓", "真正的紅白機：沒有測"], ["First Start on frame 41, ending on frame 3,456", "Our own emulator: yes.  NesHawk in BizHawk: yes.", "Real console: not tested"]), fill=SKY_, out=BLUE, ts=31, ls=27)]),
    (12, "info", "和之前相同的是：清單滿出來，資料寫錯地方。不同的是：這次手把打進去的數字，會直接被 CPU 當成程式執行", "The same as before: a list overflows and data lands in the wrong place. What is new: this time the CPU runs the controllers' numbers directly as a program", [box(980, 510, 890, 240, T("和之前差在哪裡", "What is different"), T(["之前：手把決定「目的地」，CPU 只是讀它", "這次：手把就是「程式」，CPU 執行它", "每一幀打一條指令，一共七條"], ["Before: the controllers gave a destination to read", "Now: the controllers are the program itself", "One instruction per frame, seven in total"]), fill=PINK, out=RED, ts=31, ls=27)])])

T1 = T("第一步：把待畫清單塞爆", "Step 1: overfill the draw list"); clip("overflow")
play(3230, 3336, 1, T1, T("1-2 的前段。瑪利歐先把三個敵人引到一起，再丟火球", "Early in 1-2. Mario gathers three enemies, then throws a fireball"), 1, ("$0300",))
play(3336, 3344, 1, T1, T("得分、金幣、磚塊擠在同一幀要畫。清單只有 63 格，卻寫到 86 格", "Scores, a coin and a brick all need drawing at once. The list has 63 cells, but 86 get written"), 12, ("$0300", "$03EE"))
stop(3343, 1, T1, T("這一幀，$03EE 從 1 變成 47，也就是 71。它本來只能是 0 或 1", "On this frame $03EE goes from 1 to 47, which is 71. It should only ever be 0 or 1"), 8, "write", ("$0300", "$03EE")); clip(None)
slide(1, T("為什麼會寫到 $03EE", "Why the data lands on $03EE"), [
    (10, "write", "清單滿出來，蓋掉後面 $0340 這一格。它記的是「第二份清單用了幾格」，變成 185", "The overflow covers the next cell, $0340, which says how much of a second list is used. It becomes 185", [box(60, 110, 860, 250, T("清單 1：$0300 起，63 格", "List 1: from $0300, 63 cells"), T(["已用 86 格 → 多出來的寫到 $0340 之後", "遊戲沒有檢查放不放得下"], ["86 used -> the rest runs over $0340 and beyond", "the game never checks whether it fits"]), fill=Y, ts=34, ls=28), ar(925, 235, 995, 235, RED), box(1000, 110, 860, 250, "$0340 = B9", T(["B9 是 185：遊戲以為清單 2 已經用了 185 格", "所以下一筆要接在很後面"], ["B9 is 185: the game thinks list 2 holds 185 cells", "so the next entry goes far past the end"]), fill=PINK, out=RED, ts=36, ls=28)]),
    (11, "write", "接著要畫關卡的下一欄，資料就寫到很後面。其中一塊磚的圖，編號 47，剛好落在 $03EE", "Then the next column of the level is queued much too far along. One brick tile, number 47, lands exactly on $03EE", [ar(1430, 365, 1430, 425, RED), box(1000, 430, 860, 220, "$88FD: $03EE = 47", T(["47 本來是「磚塊的圖」的編號", "寫到這裡，就被當成「磚塊編號」71"], ["47 was meant as the number of a brick picture", "here it is taken as brick slot 71"]), fill="#ffffff", out=BLUE, ts=36, ls=28)]),
    (10, "info", "2-1 那次也是同一個錯誤，只是當時落在藤蔓的數量上。同一個漏洞，寫到不同的格子，就有不同的走法", "The 2-1 run used the same bug, but there the tile landed on the vine counter. One bug, a different cell, a different route", [box(60, 430, 860, 220, T("比較", "Compare"), T(["2-1 版：天空的圖 → 藤蔓數量變成 36", "1-2 版：磚塊的圖 → 磚塊編號變成 71"], ["2-1 run: a sky tile -> 36 vines", "1-2 run: a brick tile -> brick slot 71"]), fill=SOFT, ts=34, ls=29)])])

T2 = T("第二步：打破磚塊，等於改記憶體", "Step 2: breaking a brick rewrites memory")
slide(2, T("磚塊編號是做什麼的", "What the brick slot is for"), [
    (10, "info", "撞磚塊時，遊戲要記住磚塊的位置和高度。它準備了兩個位子，0 號和 1 號輪流用", "When a brick is hit, the game stores where it is and how high. There are two places, slot 0 and slot 1, used in turn", [box(60, 110, 560, 300, T("正常", "Normal"), T(["寫到「$D7 + 編號」", "0 號：$D7 + 0 = $D7", "1 號：$D7 + 1 = $D8"], ["Write to $D7 + slot", "slot 0: $D7 + 0 = $D7", "slot 1: $D7 + 1 = $D8"]), fill=SKY_, out=BLUE, ts=34, ls=31)]),
    (10, "write", "編號變成 71 或 70，位置就跑很遠。每打破一塊磚，就會改到別的格子，像一枝可以亂寫的筆", "With slot 71 or 70, the writes go far away. Every broken brick now changes some other cell, like a pen writing in the wrong place", [ar(625, 260, 685, 260, RED), box(690, 110, 1170, 300, T("現在", "Now"), T(["70 號（46）：$D7 + $46 = $11D，超過 $FF 就從頭算 → $1D", "$1D 是「瑪利歐的動作」", "寫進去的值是磚塊的高度：40"], ["slot 70 (hex 46): $D7 + $46 = $11D; past $FF it wraps -> $1D", "$1D is Mario's state", "the value written is the brick's height: 40"]), fill=PINK, out=RED, ts=34, ls=31)]),
    (11, "info", "所以要打破兩塊磚。第一塊用 71 號，用完編號會自動換成 70；第二塊才會寫到想要的 $1D", "So two bricks are needed. The first uses slot 71, and the game then switches to 70. Only the second one hits the cell we want, $1D", [box(60, 460, 880, 230, T("第一塊磚（第 3,378 幀）", "Brick 1 (frame 3,378)"), T(["71 號 → 換成 70 號", "副作用：瑪利歐的位置也被改到"], ["slot 71 -> switches to 70", "side effect: Mario's position is overwritten too"]), ts=34, ls=30), ar(945, 575, 985, 575, RED), box(990, 460, 870, 230, T("第二塊磚（第 3,448 幀）", "Brick 2 (frame 3,448)"), T(["70 號 → $1D = 40", "瑪利歐的動作變成 64，遊戲沒有這種動作"], ["slot 70 -> $1D = 40", "Mario's state becomes 64: no such state exists"]), fill=Y, ts=34, ls=30)])])
clip("brick"); play(3344, 3372, 2, T2, T("畫面中間的亂碼，就是寫錯地方的資料被畫出來。看瑪利歐撞第一塊磚", "The garbage in the middle is misplaced data being drawn. Watch Mario hit the first brick"), 1, ("$03EE",))
play(3372, 3384, 2, T2, T("打破了。編號從 47 變成 46，瑪利歐瞬間被移到畫面左邊", "It breaks. The slot goes from 47 to 46, and Mario is suddenly at the left edge"), 12, ("$03EE",)); clip(None)

T3 = T("第三步：暫停 45 幀", "Step 3: pause for 45 frames")
stop(3385, 3, T3, T("第 3,385 幀按下暫停。看 $07BD 開始的三格：20 17 19", "Pause is pressed on frame 3,385. Look at the three cells from $07BD: 20 17 19"), 7, "read", ("$07BD",))
slide(3, T("暫停是為了停住三個數字", "The pause freezes three numbers"), [
    (11, "read", "這三格是音效的倒數。撞到金幣、打破磚塊都會有聲音，每一幀各減 1", "These cells count down sound effects. A coin and a broken brick make sounds, and each count drops by one every frame", [box(60, 110, 580, 230, "$07BD = 20", T(["金幣的聲音還剩幾幀", "由「撞金幣的時間」決定"], ["frames left of the coin sound", "set by when the coin was hit"]), out=BLUE, ts=38, ls=28), box(670, 110, 580, 230, "$07BE = 17", T(["另一個聲音用的數字", "剛好一直是 17"], ["a value used by another sound", "it simply stays at 17"]), out=BLUE, ts=38, ls=28), box(1280, 110, 580, 230, "$07BF = 19", T(["打破磚塊的聲音還剩幾幀", "由「打破磚塊的時間」決定"], ["frames left of the brick sound", "set by when the brick broke"]), out=BLUE, ts=38, ls=28)]),
    (11, "exec", "拼起來是 20 17 19。如果 CPU 走到這裡，就會讀成一條指令：JSR $1917，去 $1917 執行", "Together they read 20 17 19. If the CPU ever gets here, that is an instruction: JSR $1917, go and run what is at $1917", [ar(960, 345, 960, 395, RED), box(360, 400, 1200, 170, "20 17 19  =  JSR $1917", T(["位址從右邊讀：19 17 → $1917"], ["read the address from the right: 19 17 -> $1917"]), fill=PINK, out=RED, ts=44, ls=30)]),
    (13, "info", "問題是還沒打到第二塊磚，數字就會變。暫停時音效停住，解除後還會再停約 42 幀，剛好夠用", "But the numbers would change before Mario reaches the second brick. Pausing freezes the sound counts, and they stay frozen for about 42 frames after the game resumes: just enough", [box(60, 620, 880, 280, T("不暫停", "Without the pause"), T(["20 17 19 → 1F 17 18 → 1E 17 17 → …", "而且第二塊磚一破，第三格就會重設成 1F", "CPU 走到這裡就會當掉"], ["20 17 19 -> 1F 17 18 -> 1E 17 17 -> ...", "and breaking brick 2 resets the third cell to 1F", "the CPU would crash here"]), fill=SOFT, ts=34, ls=29), box(980, 620, 880, 280, T("暫停", "With the pause"), T(["暫停 45 幀 + 之後約 42 幀：數字不動", "這 45 幀看起來浪費，其實是必要的"], ["45 paused frames + about 42 after: no change", "It looks wasted, but this route needs it"]), fill=Y, ts=34, ls=29)])])
play(3429, 3446, 3, T3, T("解除暫停，瑪利歐回頭跳向第二塊磚。三個數字還是 20 17 19", "The game resumes and Mario jumps for the second brick. The three numbers are still 20 17 19"), 6, ("$07BD",))

T4 = T("第四步：CPU 走進資料區", "Step 4: the CPU walks into the data area"); clip("typed")
play(3444, 3448, 4, T4, T("第二塊磚快碰到了，注意 $001D", "Almost at the second brick. Watch $001D"), 15, ("$001D",))
stop(3448, 4, T4, T("第二塊磚破了，$001D 變成 40。下一幀，CPU 就會走錯路", "The second brick breaks and $001D becomes 40. On the next frame the CPU goes astray"), 6, "write", ("$001D",)); clip(None)
STEP = [("1", T("查動作表", "look up the state"), T("沒有 64 號動作，讀到表格外面", "no state 64: reads past the table"), "→ $1804"), ("2", "$1804 = $0004", T("50 B3：BVC，往回移", "50 B3: BVC, move back"), "→ $17B9"), ("3", "$17B9 = $07B9", T("07 01、17 00：做兩件無關的事", "07 01, 17 00: two harmless steps"), T("↓ 繼續往下", "↓ carry on")), ("4", "$07BD", "20 17 19：JSR $1917".replace("：", T("：", ": ")), "→ $1917"), ("5", "$1917 = $0117", T("0F 72 1F：把 $0772 變成 2 倍", "0F 72 1F: double $0772"), "3 → 6"), ("6", "$011B", T("40：RTI，結束這一段", "40: RTI, end of this part"), T("回到遊戲", "back to the game"))]
bx = [f for k, (n_, a, b, c) in enumerate(STEP) for f in [box(60 + k % 3 * 620, 110 + k // 3 * 250, 560, 210, f"{n_}. {a}", [b, c], fill=PINK if k in (3, 4) else "#ffffff", out=RED, ts=34, ls=29)] + ([ar(622 + k % 3 * 620, 215 + k // 3 * 250, 676 + k % 3 * 620, 215 + k // 3 * 250, RED)] if k % 3 < 2 else [])]
slide(4, T("第 3,449 幀，CPU 走過的地方", "Frame 3,449: where the CPU goes"), [
    (10, "exec", "遊戲用動作的編號查表，決定執行哪段程式。64 號不存在，讀到表格外面，CPU 就去了 $1804", "The game uses Mario's state to look up which code to run. State 64 does not exist, so it reads past the table and the CPU goes to $1804", bx[:1]),
    (10, "exec", "$1804 和 $0004 是同一格，那裡是資料，不是程式。CPU 照樣執行，走到剛才的 20 17 19", "$1804 is the same cell as $0004. It holds data, not a program, but the CPU runs it anyway and arrives at our 20 17 19", bx[1:6]),
    (12, "exec", "JSR 讓 CPU 去 $1917，也就是得分數字的座標。這些座標剛好是一條指令，把 $0772 從 3 變成 6", "JSR sends it to $1917: the screen positions of the score numbers. They happen to form an instruction that doubles $0772, from 3 to 6", bx[6:]),
    (13, "read", "$0772 是「遊戲步驟」。第 6 步也不存在，再次讀到表格外面。這次讀出來的位址是 $06FC：兩支手把的按鍵", "$0772 is the game step. Step 6 does not exist either, so again it reads past a table. This time the address found there is $06FC: the buttons of the two controllers", [box(60, 640, 1800, 270, "$0772 = 6  →  $06FC", T(["$06FC：1P 的按鍵　$06FD：2P 的按鍵　$06FE：00", "從下一幀起，每一幀 CPU 都會來執行這三格"], ["$06FC: player 1's buttons   $06FD: player 2's buttons   $06FE: 00", "from the next frame on, the CPU runs these three cells every frame"]), fill=Y, ts=44, ls=33)])])

T5 = T("第五步：用手把打程式", "Step 5: typing a program with the controllers")
slide(5, T("手把怎麼變成指令", "How buttons become an instruction"), [
    (12, "exec", "每顆按鍵是一個開關，八顆合起來是一個數字。1P 的數字當指令，2P 的數字當位址", "Each button is a switch, and eight of them make one number. Player 1's number is the instruction; player 2's is the address", [lambda d, im: (pad(d, 70, 120, 0x0e, "1P"), pad(d, 70, 320, 0x8c, "2P")), ar(410, 210, 500, 210, RED), ar(410, 410, 500, 410, BLUE), box(510, 125, 600, 160, "0E", T(["上 + 下 + 左 → 指令 ASL：乘以 2"], ["Up + Down + Left -> ASL: multiply by 2"]), out=RED, ts=42, ls=27), box(510, 325, 600, 160, "8C", T(["A + 上 + 下 → 位址 $008C"], ["A + Up + Down -> address $008C"]), out=BLUE, ts=42, ls=27), ar(1115, 305, 1195, 305, RED), box(1200, 195, 660, 220, "ASL $008C", T(["把 $008C 裡的數字乘以 2", "50 → A0"], ["double the number in $008C", "50 -> A0"]), fill=PINK, out=RED, ts=48, ls=31)]),
    (11, "info", "要同時按上和下，所以一般的十字鍵按不出來，需要電腦輸入。同一支手把的 Start 和 Select，也不能連續兩幀都有效", "Up and Down must be pressed together, which a normal D-pad cannot do, so this needs computer input. Start and Select on one controller also cannot count on two frames in a row", [box(70, 560, 1790, 170, T("限制", "Limits"), T(["上＋下同時按：只有工具辦得到；Start／Select 連按兩幀，遊戲只認第一幀，所以指令的順序要排過"], ["Up + Down together needs a tool; Start or Select held for two frames counts only once, so the order of instructions matters"]), fill=SOFT, ts=32, ls=27)]),
    (12, "info", "目標有兩個：讓世界變成 8，再讓模式變成 2，也就是結局。卡帶裡本來就有做這兩件事的程式，只要拼出位址，再 JMP 過去", "Two goals: set the world to 8, then the mode to 2, the ending. The cartridge already has code for both. We only have to build each address and JMP to it", [box(70, 760, 880, 170, "$82A0", T(["把世界設成 8 的程式"], ["code that sets World 8"]), fill=Y, ts=38, ls=30), box(980, 760, 880, 170, "$82EE", T(["把模式加 1 的程式：遊戲中 → 結局"], ["code that adds 1 to the mode: playing -> ending"]), fill=Y, ts=38, ls=30)])])
TYP = [(3450, "0E 8C", "ASL $8C", T("$8C：50 → A0", "$8C: 50 -> A0"), T("第一條：把 $8C 乘以 2，得到 A0。這是位址的右半邊", "First: double $8C to get A0, the right half of an address")),
       (3451, "0E 8D", "ASL $8D", T("$8D：C1 → 82", "$8D: C1 -> 82"), T("第二條：把 $8D 乘以 2，得到 82。合起來就是 $82A0", "Second: double $8D to get 82. Together they make $82A0")),
       (3452, "EE 87", "INC $87", T("$87：81 → 82", "$87: 81 -> 82"), T("第三條：$87 加 1，也變成 82，留給第二個位址用", "Third: add 1 to $87. It becomes 82 too, saved for the second address")),
       (3453, "0E 1D", "ASL $1D", T("$1D：40 → 80", "$1D: 40 -> 80"), T("第四條：把瑪利歐的動作改成 80，不然下一步遊戲會當掉", "Fourth: change Mario's state to 80, or the game would crash on the next step")),
       (3454, "6C 8C", "JMP ($008C)", T("→ $82A0：世界變成 8", "-> $82A0: World 8"), T("第五條：JMP 到 $82A0。世界從 1-2 變成 8-2", "Fifth: JMP to $82A0. The world changes from 1-2 to 8-2")),
       (3455, "0E 86", "ASL $86", T("$86：77 → EE", "$86: 77 -> EE"), T("第六條：把 $86 乘以 2，得到 EE。$86 是瑪利歐的水平位置", "Sixth: double $86 to get EE. $86 is Mario's horizontal position")),
       (3456, "6C 86", "JMP ($0086)", T("→ $82EE：模式變成 2", "-> $82EE: mode 2"), T("第七條：JMP 到 $82EE，模式變成 2。遊戲進入結局，56.84 秒", "Seventh: JMP to $82EE. The mode becomes 2 and the ending begins, at 56.84 seconds"))]
clip("code")
for k, (f, hx, mn, ef, cap) in enumerate(TYP):
    im = Image.new("RGB", (W, Ht), "#ffffff"); im.paste(gm(G_[f], 820, 622), (16, 92)); d = ImageDraw.Draw(im); pad(d, 40, 745, M[f][0], T("1P：指令", "P1: instruction")); pad(d, 450, 745, M[f][1], T("2P：位址", "P2: address"))
    for i, (f2, h2, m2, e2, _) in enumerate(TYP):
        y = 92 + i * 120; on = i == k
        if i > k: d.rounded_rectangle((860, y, 1900, y + 108), 8, outline=SLAB, width=2); tx(d, 880, y + 32, str(i + 1), 30, SLAB, True); continue
        d.rounded_rectangle((860, y, 1900, y + 108), 8, fill=Y if on else SOFT, outline=RED if on else SLAB, width=5 if on else 2); tx(d, 880, y + 32, str(i + 1), 30, INK, True); tx(d, 930, y + 26, h2, 40, RED, True, True); tx(d, 1080, y + 28, m2, 36, INK, True, True); tx(d, 1370, y + 30, e2, 32, INK, on, w=515)
    head(im, 5, T5); foot(im, 5, cap, "exec", sec(f)); V.put(im, hold(cap, 5))
clip(None)
play(3456, 4390, 5, T5, T("結局開始。整個過程沒有改過卡帶，也沒有用工具改記憶體，只有兩支手把的按鍵", "The ending starts. The cartridge was never changed and no memory was edited: only buttons on two controllers"), 1, ("$075F", "$0770"))
exec(open(H + "scripts/fast_part7.py").read())
if not PREV: json_ = __import__("json"); json_.dump(CLIP, open(OUT + ".clips.json", "w"))
V.close()
