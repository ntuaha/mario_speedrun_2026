"""給小學生看的講解影片。make_kids_video.py zh|en kids|alt 聲音資料夾 輸出.mp4 [預覽]
kids = 一張圖一張圖看：畫圖 → 看手把 → 做工作 → 再一次，然後看 ACE 怎麼插進來；alt = 1-2 換別的按鍵會看到什麼。
聲音資料夾要有 NesHawk 錄的 run.wav (data/run3416.txt)、demo11.wav 與 alt_*.wav (data/alt12)。數字都是模擬器量到的，用十進位顯示。"""
import sys, os
_a = sys.argv; PART_ = _a[2]; sys.argv = [_a[0], _a[1], _a[3], _a[4], "a"] + _a[5:]
_s = open(os.path.dirname(os.path.abspath(__file__)) + "/make_lesson_video.py").read(); exec(_s[:_s.index("def jmp_slide")])
CH_[:] = ([T("一張圖的四件事", "Four jobs"), T("連續看幾張", "Picture by picture"), T("數字信箱", "Number boxes"), T("東西滿出來", "It overflows"), T("手把變成工作", "Buttons as jobs"), T("換別的按鍵", "Other buttons"), T("想一想", "Think")] if PART_ == "kids" else
          [T("入口都一樣", "Same way in"), T("不存在的世界", "Worlds that aren't"), T("去別的地方", "Other places"), T("改變畫面", "Change the picture"), T("提早結束", "Early exits"), T("失敗的", "What failed"), T("整理", "Summary")])
if PREV:                   # 預覽：遊戲進行中的畫面每 150 格也存一張
    _put = V.put
    def _p(im, n, src=None): _put(im, n, src); V.c_ = getattr(V, "c_", 0) + 1; (im.save(f"{OUT}_{PART}_{V.k:03d}.png"), setattr(V, "k", V.k + 1)) if src and V.c_ % 150 == 75 else None
    V.put = _p
at = lambda q, f: q[f] if f < len(q) else (0, 0)
GRN = (20, 130, 70)
def rec(path, a, b):       # 重播，留下 a..b 幀的畫面與記憶體
    m_ = inp(path); n = Nes(); g, s = {}, {}
    for f in range(2, b + 1):
        n.frame(*at(m_, f))
        if f >= a: g[f] = n.img(); s[f] = n.ram.copy()
    return m_, g, s
gm = lambda i, w, h: Image.fromarray(MES[i]).resize((1280, 1200), 0).resize((w, h), Image.BOX)
def robot(d, x, y, s=1.0, sad=False):       # 小機器人 = CPU
    q = lambda *v: tuple(z * s + (x if i % 2 == 0 else y) for i, z in enumerate(v)); lw = max(2, int(4 * s))
    d.line(q(40, 0, 40, 14), fill=INK, width=lw); d.ellipse(q(33, -10, 47, 4), fill=RED, outline=INK, width=2); d.rounded_rectangle(q(8, 14, 72, 58), int(10 * s), fill=Y, outline=INK, width=lw)
    for e in (26, 54): d.ellipse(q(e - 6, 26, e + 6, 38), fill=INK)
    d.arc(q(28, 44, 52, 60) if sad else q(28, 34, 52, 50), 190 if sad else 10, 350 if sad else 170, fill=INK, width=lw); d.rounded_rectangle(q(16, 62, 64, 92), int(6 * s), fill="#ffffff", outline=INK, width=lw)
    d.line(q(16, 68, 2, 82), fill=INK, width=lw); d.line(q(64, 68, 78, 82), fill=INK, width=lw)
CARD = [T("畫圖", "Draw"), T("看手把", "Read buttons"), T("做工作", "Do the jobs"), T("再來一次", "Do it again")]
def strip(d, k, ace=False):          # 上面四張卡片；k = 現在做到哪 (-1 = 都不亮)
    for i, s in enumerate(CARD):
        x = 40 + i * 470; on = i == k; hot = ace and i == 2; d.rounded_rectangle((x, 168, x + 400, 258), 16, fill=(RED if hot else Y) if on else "#ffffff", outline=RED if hot else INK if on else SLAB, width=6 if on else 3)
        q = f"{i + 1}  " + (T("做手把寫的工作", "Do what buttons say") if hot else s); ft = fit(d, q, 376, 38, True); d.text((x + 200 - d.textlength(q, font=ft) / 2, 212 - ft.size * .72), q, font=ft, fill=("#ffffff" if hot else INK) if on else (RED if hot else MID))
        if i < 3: ar(x + 406, 213, x + 462, 213, INK if on else SLAB, w=8)(d, None)
    c = INK if k == 3 else SLAB; d.line((1650, 260, 1650, 281, 240, 281), fill=c, width=8); ar(240, 285, 240, 259, c, w=8)(d, None)      # 回到第 1 件
    if k >= 0: robot(d, 40 + k * 470 + 160, 92, .8)
def bigpad(d, x, y, v, name, s=1.35, num=True):      # 大手把
    w, h = 325 * s, 118 * s; d.text((x, y), name, font=F(28, True), fill=INK); y += 44; d.rounded_rectangle((x, y, x + w, y + h), 16, fill=INK); on = lambda b: Y if v & b else "#4a4a48"; cx, cy = x + 62 * s, y + h / 2
    d.rectangle((cx - 13 * s, cy - 13 * s, cx + 13 * s, cy + 13 * s), fill="#4a4a48")
    for b, r in ((8, (-13, -44, 13, -14)), (4, (-13, 14, 13, 44)), (2, (-44, -13, -14, 13)), (1, (14, -13, 44, 13))): d.rectangle([c + r_ * s for c, r_ in zip((cx, cy, cx, cy), r)], fill=on(b))
    for b, px, t in ((32, 120, "SELECT"), (16, 173, "START")): d.rounded_rectangle((x + px * s, y + 62 * s, x + (px + 44) * s, y + 80 * s), 9, fill=on(b)); f = F(int(12 * s), True); d.text((x + (px + 22) * s - d.textlength(t, font=f) / 2, y + 36 * s), t, font=f, fill="#ffffff")
    for b, px, t in ((64, 228, "B"), (128, 276, "A")): d.ellipse((x + px * s, y + 40 * s, x + (px + 38) * s, y + 78 * s), fill=on(b)); f = F(int(22 * s), True); d.text((x + (px + 19) * s - d.textlength(t, font=f) / 2, y + 43 * s), t, font=f, fill=INK if v & b else "#ffffff")
    if num: numb(d, x + w + 24, y + h / 2 - 40, v, 130, 80)
def numb(d, x, y, v, w=130, h=80, col=INK, fill="#ffffff", label=None):      # 信箱：一格一個數字
    d.rounded_rectangle((x, y, x + w, y + h), 8, fill=fill, outline=col, width=5); d.text((x + w / 2, y + h / 2), str(v), font=F(int(h * .56), True), fill=col, anchor="mm")
    if label: ft = fit(d, label, w + 60, 26, True); d.text((x + w / 2, y + h + 20), label, font=ft, fill=INK, anchor="mm")
BTN = [(128, "A"), (64, "B"), (32, "SELECT"), (16, "START"), (8, T("上", "Up")), (4, T("下", "Down")), (2, T("左", "Left")), (1, T("右", "Right"))]
def bsum(v): p = [f"{n}({b})" for b, n in BTN if v & b]; return (" + ".join(p) + f" = {v}") if p else T("沒有按 = 0", "nothing pressed = 0")
GX_, GY_, GW, GH_ = 40, 304, 672, 630; PX = 760
def scene(k, title, text, g, right, kind="look", ch=0, tag="", ace=False, reveal=1.0, sec_=""):
    im = Image.new("RGB", (W, Ht), "#ffffff"); d = ImageDraw.Draw(im); strip(d, k, ace); q = gm(g, GW, GH_)
    if reveal < 1: h = int(GH_ * reveal); im.paste(Image.new("RGB", (GW, GH_), "#2a2a28"), (GX_, GY_)); im.paste(q.crop((0, 0, GW, max(1, h))), (GX_, GY_)); d.rectangle((GX_, GY_ + h - 3, GX_ + GW, GY_ + h + 3), fill=Y)
    else: im.paste(q, (GX_, GY_))
    d.rectangle((GX_ - 3, GY_ - 3, GX_ + GW + 2, GY_ + GH_ + 2), outline=INK, width=3)
    if tag: w = d.textlength(tag, font=F(30, True)); d.rounded_rectangle((GX_ + 10, GY_ + GH_ - 58, GX_ + 34 + w, GY_ + GH_ - 10), 8, fill=INK); d.text((GX_ + 22, GY_ + GH_ - 56), tag, font=F(30, True), fill=Y)
    [f(d, im) for f in right]; head(im, ch, title); foot(im, ch, text, kind, sec_); return im
def show(text, sec, *a, **k): V.put(scene(*a[:2], text, *a[2:], **k), hold(text, sec))
big = lambda x, y, s, size=40, col=INK: (lambda d, im: tx(d, x, y, s, size, col, True, w=1120))
nth = lambda n: T(f"第 {n} 張圖", f"Picture {n}")

def kids():
    DM, DG, DS = rec("demo11.txt", 470, 956); M, G, S = rec("run3416.txt", 3300, 4300); xm = lambda s: int(s[0x6d]) * 256 + int(s[0x86]); xe = lambda s: int(s[0x6e]) * 256 + int(s[0x87]); clock = lambda s: int("".join(str(int(v)) for v in s[0x7f8:0x7fb]))
    def film(fs, cur):
        def f(d, im):
            for i, q in enumerate(fs): x = PX + i * 226; im.paste(gm(DG[q], 208, 195), (x, 430)); d.rectangle((x - 3, 427, x + 210, 627), outline=RED if q == cur else SLAB, width=6 if q == cur else 3); d.text((x + 104, 650), str(q - F0 + 1), font=F(30, True), fill=RED if q == cur else INK, anchor="mm")
        return f
    def jobs(f, n):                    # 做工作：前後的數字
        a, b = DS[f - 1], DS[f]; J = [(T("移動瑪利歐", "Move Mario"), xm(a), xm(b)), (T("移動敵人", "Move the enemy"), xe(a), xe(b)), (T("時鐘倒數", "Count the clock"), clock(a), clock(b)), (T("看有沒有撞到", "Check for bumps"), None, None), (T("寫下一張圖要改什麼", "List what to redraw next"), None, None)]
        def fn(d, im):
            d.text((PX, 296), T("工作單", "Job list"), font=F(36, True), fill=INK); d.text((PX + 640, 300), T("做之前", "before"), font=F(28, True), fill=MID); d.text((PX + 900, 300), T("做之後", "after"), font=F(28, True), fill=MID)
            for i, (s, u, v) in enumerate(J):
                y = 350 + i * 116; on = i < n; d.rounded_rectangle((PX, y, PX + 1110, y + 102), 10, fill=(Y if i == n - 1 else SOFT) if on else "#ffffff", outline=INK if on else SLAB, width=3); d.rounded_rectangle((PX + 18, y + 28, PX + 64, y + 74), 6, fill="#ffffff", outline=INK, width=4)
                if on: d.line((PX + 26, y + 50, PX + 38, y + 64, PX + 60, y + 30), fill=GRN, width=8)
                tx(d, PX + 86, y + 24, s, 36, INK, True, w=530)
                if u is not None: numb(d, PX + 640, y + 12, u, 150, 78); (ar(PX + 800, y + 51, PX + 890, y + 51, INK)(d, im), numb(d, PX + 900, y + 12, v, 150, 78, RED if u != v else INK)) if on else None
                elif on: tx(d, PX + 640, y + 24, T("做好了", "done"), 36, GRN, True)
        return fn
    F0 = 500; T0 = T("遊戲其實是一張一張的圖", "A game is really lots of still pictures"); fs = [F0 + i for i in range(5)]
    # 開場：先看正常玩
    N_.say(T("這是一般的瑪利歐。看起來一直在動，對吧？", "This is a normal game of Mario. It looks like it moves all the time, right?"), V.n)
    for f in range(472, 560, 2): V.put(scene(-1, T0, T("這是一般的瑪利歐。看起來一直在動，對吧？", "This is a normal game of Mario. It looks like it moves all the time, right?"), DG[f], [big(PX, 420, T("看起來一直在動……", "It looks like it is moving..."), 52)], "play"), 1, ("demo11", f, 2))
    if (k := N_.left(V.n)): V.put(scene(-1, T0, T("這是一般的瑪利歐。看起來一直在動，對吧？", "This is a normal game of Mario. It looks like it moves all the time, right?"), DG[558], [big(PX, 420, T("看起來一直在動……", "It looks like it is moving..."), 52)], "play"), k)
    show(T("其實，它是一張一張不會動的圖，像翻頁動畫。一秒鐘要換 60 張", "Really it is one still picture after another, like a flip book. There are 60 of them every second"), 9, -1, T0, DG[F0], [big(PX, 320, T("像翻頁動畫：1 秒 60 張", "Like a flip book: 60 pictures a second"), 46), film(fs, None)])
    show(T("遊戲機裡有一個很聽話的小機器人。它的名字叫 CPU", "Inside the game console there is a very obedient little robot. Its name is the CPU"), 8, -1, T0, DG[F0], [lambda d, im: robot(d, 1140, 390, 3.6), big(PX, 800, T("它只會照著工作單做，從來不會問為什麼", "It just follows its job list. It never asks why"), 42)])
    show(T("每一張圖，小機器人都做一樣的四件事。我們把時間變慢，一件一件看", "For every picture, the robot does the same four things. Let's slow down time and look at them one by one"), 9, -1, T0, DG[F0], [big(PX, 340 + 110 * i, f"{i + 1}  {s}", 50) for i, s in enumerate([T("畫圖", "Draw the picture"), T("看手把按了什麼", "See which buttons are pressed"), T("做工作單上的工作", "Do every job on the list"), T("回到第 1 件，再來一次", "Go back to number 1 and repeat")])])
    def draw(f, tag, text, right, n, ch=0, title=None):
        N_.say(text, V.n); [V.put(scene(0, title or T0, text, DG[f], right, "look", ch, tag, reveal=(i + 1) / n), 2) for i in range(n)]; 
        if (k := N_.left(V.n)): V.put(scene(0, title or T0, text, DG[f], right, "look", ch, tag), k)
    draw(F0, nth(1), T("第 1 件：畫圖。電視從最上面開始，一條線一條線往下畫，直到整張畫完", "Number 1: draw. The TV starts at the top and paints line after line until the picture is full"), [big(PX, 330, T("從上往下，一條一條畫", "From top to bottom, line by line"), 46), big(PX, 420, T("畫好以後，這張圖就不會動了", "Once painted, this picture does not move"), 38)], 90)
    p = DM[F0 + 1]
    R2 = lambda p: [lambda d, im: bigpad(d, PX, 310, p[0], T("1 號手把", "Controller 1"), 1.8), big(PX, 640, bsum(p[0]), 44)]
    show(T("第 2 件：看手把。小機器人只看一眼：現在有哪些按鍵被按住？", "Number 2: read the buttons. The robot takes one quick look: which buttons are held down right now?"), 8, 1, T0, DG[F0], R2(p), "read", tag=nth(1))
    show(T("它把答案變成一個數字，放進一個小信箱。每個按鍵有自己的數字，按住右是 1", "It turns the answer into one number and puts it in a little box. Each button has its own number. Holding Right is 1"), 10, 1, T0, DG[F0], R2(p) + [lambda d, im: [(d.rounded_rectangle((PX + i * 139, 740, PX + i * 139 + 130, 850), 8, fill=Y if p[0] & b else SOFT, outline=INK, width=3), d.text((PX + i * 139 + 65, 772), n, font=fit(d, n, 118, 28, True), fill=INK, anchor="mm"), d.text((PX + i * 139 + 65, 818), str(b), font=F(34, True), fill=RED, anchor="mm")) for i, (b, n) in enumerate(BTN)]], "read", tag=nth(1))
    J_ = [(T("第 3 件：做工作。按住右，所以瑪利歐的位置往右加一點點", "Number 3: do the jobs. Right is held, so Mario's position goes up a tiny bit"), 7), (T("敵人的位置也要更新。走得慢的，有時候這一張圖不用動", "The enemy's position gets updated too. A slow walker sometimes stays put for a picture"), 6), (T("時鐘要不要少 1？還沒到，所以不變", "Should the clock lose 1? Not yet, so it stays the same"), 5), (T("瑪利歐有沒有撞到什麼？有沒有踩到地板？", "Did Mario bump into anything? Is he standing on the floor?"), 5), (T("最後寫一張清單：下一張圖有哪些地方要改", "Last, write a list of what must change in the next picture"), 6)]
    for i, (s, t) in enumerate(J_): show(s, t, 2, T0, DG[F0], [jobs(F0 + 1, i + 1)], "exec", tag=nth(1))
    show(T("第 4 件：全部做完，就回到第 1 件，畫下一張圖。這樣一直重複，直到你關機", "Number 4: all done, so go back to number 1 and draw the next picture. Again and again, until you switch it off"), 9, 3, T0, DG[F0], [big(PX, 360, T("畫圖 → 看手把 → 做工作", "Draw -> buttons -> jobs"), 50), big(PX, 450, T("→ 畫圖 → 看手把 → 做工作 → ……", "-> draw -> buttons -> jobs -> ..."), 50), big(PX, 620, T("這種一直繞圈，叫做「迴圈」", "Going round like this is called a loop"), 46, RED)], "info", tag=nth(1))
    # 連續看
    T1 = T("一張接一張，瑪利歐就動起來了", "Picture after picture, Mario starts to move")
    for j, (f, n) in enumerate(((F0 + 1, 40), (F0 + 2, 24))):
        p = DM[f + 1]; draw(f, nth(j + 2), T(f"{nth(j + 2)}：先畫圖。看起來和上一張幾乎一樣", f"{nth(j + 2)}: draw first. It looks almost the same as the last one"), [big(PX, 330, T("和上一張差一點點", "Just a tiny bit different"), 46), film(fs, f)], n, 1, T1)
        show(T(f"{nth(j + 2)}：看手把，還是按著右", f"{nth(j + 2)}: read the buttons. Still holding Right"), 4, 1, T1, DG[f], R2(p), "read", 1, nth(j + 2)); show(T(f"{nth(j + 2)}：做工作，瑪利歐又往右一點點", f"{nth(j + 2)}: do the jobs. Mario goes a little further right"), 5, 2, T1, DG[f], [jobs(f + 1, 5)], "exec", 1, nth(j + 2))
    s = T("現在快一點。注意上面的小機器人，一圈就是一張圖", "Now a bit faster. Watch the robot at the top: one lap is one picture"); N_.say(s, V.n); f = F0 + 3; n = 0
    while n < 12 or N_.left(V.n) > 0:
        q = 12 if n < 5 else 6
        V.put(scene(0, T1, s, DG[f], [film([f - 2, f - 1, f, f + 1, f + 2], f)], "look", 1, nth(f - F0 + 1)), q); V.put(scene(1, T1, s, DG[f], R2(DM[f + 1]), "look", 1, nth(f - F0 + 1)), q); V.put(scene(2, T1, s, DG[f], [jobs(f + 1, 5)], "look", 1, nth(f - F0 + 1)), q); f += 1; n += 1
    s = T("這是真正的速度：一秒繞 60 圈。所以我們只看到瑪利歐在跑", "And this is the real speed: 60 laps a second. All we see is Mario running"); N_.say(s, V.n); f0 = f
    while f < 950 and (f - f0 < 200 or N_.left(V.n) > 0): V.put(scene(f // 2 % 4, T1, s, DG[f], [big(PX, 330, T("1 秒 60 圈", "60 laps a second"), 60), big(PX, 450, nth(f - F0 + 1), 60, RED)], "play", 1), 1, ("demo11", f, 2)); f += 2
    show(T("說明一下：真的機器會同時做，電視在畫圖的時候，機器人已經在做工作了。分開講比較好懂", "One note: the real machine does these at the same time. While the TV paints, the robot is already working. We split them up to make it easier"), 9, 3, T1, DG[f - 2], [big(PX, 360, T("真的機器：一邊畫，一邊做", "Real machine: painting and working together"), 42), big(PX, 450, T("這支影片：一件一件講", "This video: one thing at a time"), 42)], "info", 1)
    # 信箱
    T2 = T("機器人的記憶，是一排數字信箱", "The robot's memory is a row of number boxes")
    LB = [T("瑪利歐位置", "Mario's spot"), T("金幣", "coins"), T("世界（0＝第 1）", "world (0 = first)"), T("磚塊號碼", "brick number"), T("工作號碼", "job number"), T("手把 1", "controller 1"), T("手把 2", "controller 2")]
    def R3(hot=(), f=3300):
        q = S[f]; v_ = [int(q[0x86]), int(q[0x75e]), int(q[0x75f]), int(q[0x3ee]), int(q[0x772]), int(q[0x6fc]), int(q[0x6fd])]
        return lambda d, im: [numb(d, PX + (i % 4) * 280, 340 + (i // 4) * 170, v, 180, 96, RED if i in hot else INK, Y if i in hot else "#ffffff", LB[i]) for i, v in enumerate(v_)]
    show(T("機器人記事情，靠很多小信箱。每個信箱只能放一個數字，從 0 到 255", "The robot remembers things with lots of little boxes. Each box holds just one number, from 0 to 255"), 9, -1, T2, G[3300], [R3()], "read", 2)
    show(T("金幣有幾個、瑪利歐在哪裡、你按了什麼，全部都是信箱裡的數字", "How many coins, where Mario is, what you pressed: all of it is numbers in boxes"), 8, -1, T2, G[3300], [R3((0, 1, 5, 6))], "read", 2)
    show(T("有一個很重要的信箱，叫工作號碼。平常是 3，意思是：去做第 3 張工作單，玩關卡", "One box is very important: the job number. It is normally 3, which means: go and do job list 3, play the level"), 10, -1, T2, G[3300], [R3((4,)), big(PX, 730, T("工作號碼只有 0、1、2、3", "Job numbers are only 0, 1, 2 and 3"), 44, RED)], "read", 2)
    show(T("還有一個祕密：工作單也是用數字寫的！14 可以是 14 個金幣，也可以是一個命令", "And here is a secret: the job lists are written in numbers too! 14 can mean 14 coins, or it can be an order"), 10, -1, T2, G[3300], [lambda d, im: numb(d, 1200, 330, 14, 220, 130, RED, Y), box(PX, 520, 530, 210, T("放在金幣信箱", "In the coin box"), [T("「有 14 個金幣」", "\"14 coins\"")], fill=SOFT, ts=38, ls=38), box(PX + 570, 520, 530, 210, T("放在工作單", "On a job list"), [T("「把那個信箱變成兩倍」", "\"double that box\"")], fill=PINK, out=RED, ts=38, ls=38), big(PX, 780, T("機器人分不出來。它走到哪裡，就把那裡當工作單", "The robot cannot tell. Wherever it stands, it reads orders"), 38)], "exec", 2)
    # 滿出來
    T3 = T("清單滿出來，弄髒了別的信箱", "The list overflows into other boxes")
    def cells(n):
        def f(d, im):
            for i in range(90):
                x, y = PX + i % 18 * 61, 400 + i // 18 * 66; over = i >= 63; d.rectangle((x, y, x + 56, y + 60), fill=(RED if over else Y) if i < n else "#ffffff", outline=RED if over else INK, width=3)
            d.text((PX, 330), T("清單：只有 63 格", "The list: only 63 spaces"), font=F(38, True), fill=INK); d.text((PX, 750), T("紅色：不是清單，是別人的信箱", "Red: not the list, but someone else's boxes"), font=F(36, True), fill=RED); d.text((PX, 820), T(f"寫了 {n} 格", f"{n} spaces written"), font=F(44, True), fill=RED if n > 63 else INK)
        return f
    show(T("還記得嗎？機器人每次都會寫一張清單，記下一張圖要改哪裡。它只有 63 格", "Remember the list of things to redraw next? It has only 63 spaces"), 8, 2, T3, G[3336], [cells(20)], "write", 3)
    s = T("玩家讓分數、金幣、磚塊擠在同一張圖。要寫 86 格！放不下，就寫到別人的信箱裡", "The player makes scores, a coin and a brick all happen in one picture. That needs 86 spaces! It does not fit, so it spills into other boxes"); N_.say(s, V.n)
    for n in range(20, 87, 2): V.put(scene(2, T3, s, G[3343], [cells(n)], "write", 3), 4)
    V.put(scene(2, T3, s, G[3343], [cells(86)], "write", 3), max(60, N_.left(V.n)))
    show(T("機器人為什麼不停下來？因為工作單上沒有寫「先看看還有沒有空格」。這就是漏洞", "Why doesn't the robot stop? Because nobody wrote \"check for space first\" on its list. That is the bug"), 9, 2, T3, G[3343], [cells(86)], "info", 3)
    show(T("有個信箱被弄髒了：磚塊號碼變成 71。之後打破磚塊，就會改到不該改的信箱", "One box got messed up: the brick number is now 71. Now breaking a brick changes a box it should never touch"), 10, 2, T3, G[3366], [R3((3,), 3366)], "write", 3)
    s = T("看，他在準確的時間暫停、打破磚塊。這裡省略了幾步，完整版在另一支影片", "Watch: he pauses and breaks a brick at exactly the right moment. We skip a few steps here; the full version is in the other video"); N_.say(s, V.n)
    for f in range(3366, 3450, 2): V.put(scene(f // 2 % 4, T3, s, G[f], [R3((3, 4), f)], "play", 3), 2, None)
    V.put(scene(2, T3, s, G[3448], [R3((3, 4), 3448)], "play", 3), max(15, N_.left(V.n)))
    show(T("結果，工作號碼從 3 變成 6。可是根本沒有第 6 張工作單！", "The result: the job number goes from 3 to 6. But there is no job list 6!"), 9, 2, T3, G[3449], [R3((4,), 3449), big(PX, 740, T("0、1、2、3 …… 6？沒有這一張", "0, 1, 2, 3 ... 6? No such list"), 46, RED)], "write", 3, ace=True)
    show(T("人會說：找不到。機器人不會。它拿旁邊的數字當地址就走過去，結果走到手把的信箱前面", "A person would say: I can't find it. The robot doesn't. It takes some nearby numbers as an address, and ends up at the controller boxes"), 11, 2, T3, G[3449], [R3((5, 6), 3449), lambda d, im: robot(d, 1690, 520, 1.6, True), big(PX, 740, T("現在，手把的數字＝工作單！", "Now the controller numbers ARE the job list!"), 46, RED)], "exec", 3, ace=True)
    # ACE 迴圈
    T4 = T("同一個迴圈，但第 3 件事變了", "The same loop, but job 3 has changed")
    def order(f, what, cells_, go=None):
        p = M[f]
        def fn(d, im):
            bigpad(d, PX, 292, p[0], T("手把 1 ＝ 做什麼", "Controller 1 = what to do"), 1.0); bigpad(d, PX + 570, 292, p[1], T("手把 2 ＝ 哪個信箱", "Controller 2 = which box"), 1.0)
            d.rounded_rectangle((PX, 480, PX + 1110, 570), 12, fill=PINK, outline=RED, width=5); tx(d, PX + 24, 498, what, 40, RED, True, w=1060)
            for i, (ad, u, v) in enumerate(cells_):
                y = 620 + i * 140; tx(d, PX, y + 18, T(f"{ad} 號信箱", f"Box {ad}"), 36, INK, True); numb(d, PX + 280, y, u, 160, 90)
                if v is not None: ar(PX + 460, y + 45, PX + 560, y + 45, RED)(d, im); numb(d, PX + 580, y, v, 160, 90, RED, Y)
            if go: tx(d, PX, 800, go, 42, RED, True, w=1100)
        return fn
    v0 = lambda f, c: int(S[f - 1][c]); v1 = lambda f, c: int(S[f][c])
    show(T("第 1 件：還是畫圖。第 2 件：還是看手把。這些都沒有變", "Number 1 is still drawing. Number 2 is still reading the buttons. Nothing new there"), 7, 1, T4, G[3449], [lambda d, im: bigpad(d, PX, 330, 0x0e, T("1 號手把", "Controller 1"), 1.35), big(PX, 560, bsum(0x0e), 38), lambda d, im: bigpad(d, PX, 630, 0x8c, T("2 號手把", "Controller 2"), 1.35), big(PX, 870, bsum(0x8c), 38)], "read", 4, ace=True)
    show(T("第 3 件變了。手把 1 是 14，意思是「變成兩倍」。手把 2 是 140，意思是 140 號信箱", "Number 3 is different. Controller 1 says 14, which means \"double it\". Controller 2 says 140, which means box 140"), 11, 2, T4, G[3450], [order(3450, T("14 ＝ 把 140 號信箱變成兩倍", "14 = double box 140"), [(140, v0(3450, 140), None)])], "exec", 4, nth(1), ace=True)
    show(T("208 的兩倍是 416，信箱放不下，只剩 160。就像時鐘走過 12 又從頭開始", "Double 208 is 416. That is too big for a box, so 160 is left. Like a clock that passes 12 and starts over"), 10, 2, T4, G[3450], [order(3450, T("14 ＝ 把 140 號信箱變成兩倍", "14 = double box 140"), [(140, v0(3450, 140), v1(3450, 140))], "416 − 256 = 160")], "exec", 4, nth(1), ace=True)
    show(T("然後照樣回到第 1 件，畫下一張圖。所以一張圖，可以打進一個命令", "Then it goes back to number 1 as always and draws the next picture. So each picture lets you type one order"), 8, 3, T4, G[3450], [big(PX, 400, T("1 張圖 ＝ 1 個命令", "1 picture = 1 order"), 60, RED), big(PX, 520, T("1 秒最多 60 個命令", "Up to 60 orders a second"), 46)], "info", 4, nth(1), ace=True)
    O = [(3451, T("14 ＝ 把 141 號信箱變成兩倍", "14 = double box 141"), 141, T("第 2 張圖：把 141 號信箱也變成兩倍，得到 130", "Picture 2: double box 141 as well, which gives 130")), (3452, T("238 ＝ 把 135 號信箱加 1", "238 = add 1 to box 135"), 135, T("第 3 張圖：換一個命令，把 135 號信箱加 1", "Picture 3: a different order. Add 1 to box 135")), (3453, T("14 ＝ 把 29 號信箱變成兩倍", "14 = double box 29"), 29, T("第 4 張圖：把 29 號信箱變成兩倍，讓機器人等一下不會走錯", "Picture 4: double box 29, so the robot does not go astray later"))]
    for j, (f, w, c, s) in enumerate(O): V.put(scene(0, T4, s, G[f - 1], [big(PX, 420, nth(j + 2), 60)], "look", 4, nth(j + 2), True), 12); V.put(scene(1, T4, s, G[f - 1], [order(f, "……", [])], "read", 4, nth(j + 2), True), 20); show(s, 6, 2, T4, G[f], [order(f, w, [(c, v0(f, c), v1(f, c))])], "exec", 4, nth(j + 2), ace=True)
    def addr(lo, hi, say_, col=RED): return lambda d, im: (numb(d, PX + 60, 640, lo, 170, 96, RED, Y), numb(d, PX + 270, 640, hi, 170, 96, RED, Y), ar(PX + 470, 688, PX + 570, 688, RED)(d, im), numb(d, PX + 590, 640, f"{hi * 256 + lo:,}", 300, 96, RED), tx(d, PX + 60, 770, T("兩個信箱合起來 ＝ 一個地址", "Two boxes together = one address"), 36, INK, True), tx(d, PX, 840, say_, 40, RED, True, w=1110))
    show(T("第 5 張圖：108 的意思是「照信箱裡的地址走過去」。160 和 130 合起來，是遊戲裡設定世界的地方", "Picture 5: 108 means \"go to the address in these boxes\". 160 and 130 together point at the part of the game that sets the world"), 12, 2, T4, G[3454], [order(3454, T("108 ＝ 走到 140、141 號信箱寫的地址", "108 = go to the address in boxes 140 and 141"), []), addr(v1(3454, 140), v1(3454, 141), T("世界變成 8！", "The world becomes 8!"))], "exec", 4, nth(5), ace=True)
    f = 3455; show(T("第 6 張圖：再把 134 號信箱變成兩倍，準備下一個地址", "Picture 6: double box 134 to get the next address ready"), 7, 2, T4, G[f], [order(f, T("14 ＝ 把 134 號信箱變成兩倍", "14 = double box 134"), [(134, v0(f, 134), v1(f, 134))])], "exec", 4, nth(6), ace=True)
    show(T("第 7 張圖：再走一次。這次走到「遊戲結束，救到公主」的地方", "Picture 7: go to an address once more. This time it is the place that starts the ending"), 10, 2, T4, G[3456], [order(3456, T("108 ＝ 走到 134、135 號信箱寫的地址", "108 = go to the address in boxes 134 and 135"), []), addr(238, 130, T("開始播放結局！", "The ending starts!"))], "exec", 4, nth(7), ace=True)
    s = T("只用了 7 張圖，大約 0.1 秒，就從 1-2 到了結局", "Just 7 pictures, about a tenth of a second, and we go from World 1-2 to the ending"); N_.say(s, V.n)
    for f in range(3440, 4290, 2): V.put(scene(f // 2 % 4 if f < 3450 else -1, T4, s, G[f], [big(PX, 380, T("7 個命令 → 結局", "7 orders -> the ending"), 60, RED), big(PX, 500, T("遊戲卡帶完全沒有改過", "The cartridge is not changed at all"), 40), big(PX, 580, T("「上」和「下」要一起按，手指按不出來，", "Up and Down at the same time: fingers cannot do it,"), 34, MID), big(PX, 630, T("所以按鍵是用電腦送進去的", "so a computer sends the button presses"), 34, MID)], "play", 4), 1, ("run", f, 2))
    show(T("用手把讓機器人做任何事，這個技巧叫做 ACE，意思是「執行任意的程式」", "Using the buttons to make the robot do anything at all is called ACE. It stands for arbitrary code execution"), 9, -1, T4, G[4200], [big(PX, 380, "ACE", 110, RED), big(PX, 560, T("執行任意的程式", "arbitrary code execution"), 54)], "info", 4)
    # 換別的按鍵
    T5 = T("換別的按鍵，就去別的地方", "Other buttons lead to other places"); SC = [("bonus", 3462, T("換別的數字，機器人就走到別的地方。這次到了金幣房間", "Type other numbers and the robot goes somewhere else. This time, a room full of coins")), ("treetop", 3462, T("這次還寫著 1-2，地圖卻變成 1-3 的大樹", "This one still says 1-2, but the map is the treetops of 1-3")), ("world0", 3640, T("還可以去遊戲裡沒有的世界：0-1。沒有水，瑪利歐卻在游泳！", "You can even visit a world that is not in the game: 0-1. There is no water, yet Mario swims!")), ("title", 3452, T("也可以馬上回到標題畫面", "Or go straight back to the title screen"))]
    for nm, a, s in SC:
        _, g, _s2 = rec(f"alt12/{nm}.txt", a, a + 620); N_.say(s, V.n); f = a
        while f < a + 616 and (f < a + (180 if nm == "title" else 420) or N_.left(V.n) > 0): V.put(scene(-1, T5, s, g[f], [big(PX, 400, s2, 50) for s2 in [T("同一個漏洞，不同的按鍵", "Same bug, different buttons")]], "play", 5), 1, ("alt_" + nm, f, 2)); f += 2
    # 整理
    T6 = T("今天學到什麼", "What did we learn?")
    show(T("第一，遊戲就是一個迴圈：畫圖、看手把、做工作，再來一次", "One: a game is a loop. Draw, read the buttons, do the jobs, repeat"), 7, 3, T6, G[4200], [big(PX, 330, T("1  遊戲是一個迴圈", "1  A game is a loop"), 50)], "info", 6)
    show(T("第二，沒有檢查「放不放得下」，資料就會滿出來，弄髒別的信箱", "Two: if you do not check that things fit, they spill over into other boxes"), 7, 3, T6, G[4200], [big(PX, 330, T("1  遊戲是一個迴圈", "1  A game is a loop"), 50), big(PX, 440, T("2  沒檢查，就會滿出來", "2  No check means a spill"), 50)], "info", 6)
    L3 = [big(PX, 330, T("1  遊戲是一個迴圈", "1  A game is a loop"), 50), big(PX, 440, T("2  沒檢查，就會滿出來", "2  No check means a spill"), 50), big(PX, 550, T("3  數字可以是資料，也可以是命令", "3  Numbers can be data or orders"), 50)]
    show(T("第三，數字可以是資料，也可以是命令。機器人自己分不出來", "Three: numbers can be data or orders, and the robot cannot tell them apart"), 7, 3, T6, G[4200], L3, "info", 6)
    show(T("現在的電腦會多一層保護：放資料的信箱，不准拿來當工作單。所以寫程式的人，一定要記得檢查", "Modern computers add protection: boxes that hold data may not be used as job lists. And programmers must always remember to check"), 11, 3, T6, G[4200], L3 + [big(PX, 690, T("現在：資料信箱不准當工作單", "Today: data boxes may not be job lists"), 44, GRN)], "info", 6)
    q = T("想一想：如果一張圖可以打進一個命令，10 個命令要幾秒？", "Think: if each picture takes one order, how long do 10 orders take?"); show(q, 9, -1, T6, G[4200], [big(PX, 420, T("1 秒有 60 張圖", "60 pictures in one second"), 50), big(PX, 520, T("10 個命令要多久？", "How long for 10 orders?"), 50)], "info", 6)
    show(T("答案：六分之一秒，大約眨一次眼睛。路線是 Mikola Lysenko 找到的，我們負責重播和解釋", "Answer: one sixth of a second, about one blink. The route was found by Mikola Lysenko; we replay and explain it"), 10, -1, T6, G[4200], [big(PX, 420, T("10 ÷ 60 ＝ 六分之一秒", "10 / 60 = one sixth of a second"), 54, RED), big(PX, 560, T("路線：Mikola Lysenko（ratnes）", "Route: Mikola Lysenko (ratnes)"), 36), big(PX, 620, T("沒有在真正的主機上測過", "Not tested on a real console"), 32, MID)], "info", 6)

def alt():
    M = inp("run3416.txt"); T0 = T("入口一樣，只換最後的按鍵", "The same way in, only the last buttons change")
    def fr(ch, title, text, g, right, tag="", kind="play"):
        im = Image.new("RGB", (W, Ht), "#ffffff"); d = ImageDraw.Draw(im); im.paste(gm(g, 912, 855), (24, 92)); d.rectangle((21, 89, 938, 949), outline=INK, width=3); [f(d, im) for f in right]; head(im, ch, title); foot(im, ch, text, kind, tag); return im
    def typed(nm):      # 打進去的指令 (3450 起到第一次離開手把階段)
        m_ = inp(f"alt12/{nm}.txt"); out = []; n = Nes()
        for f in range(2, 3730 if nm == "reel" else 3470):
            if f >= 3450 and n.ram[0x770] == 1 and n.ram[0x772] == 6: out.append(m_[f])
            n.frame(*at(m_, f))
        out = [x for x in out if x[0] != 0x0c] if nm == "reel" else out; return out[:max(i for i, x in enumerate(out) if x[0] == 0x6c) + 1]
    def lst(nm, k=None):
        t = typed(nm); t = t[:k] if k else t
        def f(d, im):
            tx(d, 980, 96, T(f"打進去的指令：{len(t)} 幀", f"Typed instructions: {len(t)} frames"), 36, INK, True); tx(d, 980, 146, T("每格 = 一幀（手把 1、手把 2）；紅色 = JMP", "Each cell = one frame (controller 1, controller 2); red = JMP"), 26, MID)
            for i, (a, b) in enumerate(t): x, y = 980 + i % 4 * 226, 196 + i // 4 * 74; j = a == 0x6c; d.rectangle((x, y, x + 214, y + 64), fill=PINK if j else SOFT if a == 0x0c else "#ffffff", outline=RED if j else INK, width=4); d.text((x + 107, y + 32), f"{a:02X} {b:02X}", font=F(34, True, True), fill=RED if j else INK, anchor="mm")
        return f
    note = lambda y, *ls: [t_(980, y + i * 54, s, 34, INK if i else RED, True, w=900) for i, s in enumerate(ls)]
    _, G, S = rec("run3416.txt", 3300, 3460); s1 = T("前面 57 秒完全照 Lysenko 的路線。到這裡，手把的數字就是 CPU 要執行的指令", "The first 57 seconds follow Lysenko's route exactly. From here the CPU runs the controllers' numbers as instructions"); N_.say(s1, V.n)
    for f in range(3360, 3450, 2): V.put(fr(0, T0, s1, G[f], note(300, T("前面都一樣", "Same up to here"), T("換掉第 3,450 幀以後的按鍵", "Change what is pressed after frame 3,450"))), 1, ("run", f, 2))
    if (k := N_.left(V.n)): V.put(fr(0, T0, s1, G[3449], note(300, T("前面都一樣", "Same up to here"), T("換掉第 3,450 幀以後的按鍵", "Change what is pressed after frame 3,450"))), k)
    s2 = T("我們把卡帶裡 32,768 個位址全部當成目的地試一次，看到 134 種不同的畫面。挑幾個做成真正的按鍵", "We tried all 32,768 cartridge addresses as destinations and saw 134 different pictures. We turned a few into real button presses"); V.put(fr(0, T0, s2, G[3449], [box(980, 110, 890, 380, T("普查結果（自己寫的模擬器）", "The survey (our own emulator)"), T(["32,768 個目的地", "約一半：當機，或畫面不再更新", "其餘：134 種不同畫面，多數變化很小", "普查直接改記憶體；下面的場景只用手把"], ["32,768 destinations", "about half: crash, or the game stops updating", "the rest: 134 different pictures, most nearly alike", "the survey edits memory; the scenes use buttons only"]), fill=SOFT, ts=34, ls=30)], "", "info"), hold(s2, 11))
    X = [("world0", 1, 3620, 760, T("0-1：陸地上游泳", "World 0-1: swimming on land"), T("世界號碼寫成 255，畫面顯示 0-1。瑪利歐在沒有水的地方游泳", "The world number becomes 255 and the screen says 0-1. Mario swims where there is no water"), (T("世界號碼 = 255", "world number = 255"), T("遊戲顯示「號碼 + 1」，255 + 1 繞回 0", "the game shows number + 1; 255 + 1 wraps to 0"), T("地圖讀到表格外面的資料", "the map comes from data outside the table"))),
         ("worldF", 1, 3700, 760, T("F-1：雲做的地板", "World F-1: a floor of clouds"), T("世界號碼寫成 14，顯示成 F-1。黑色的天空、雲的地板、一排一排的金幣", "World number 14 shows as F-1: a black sky, a floor of clouds and rows of coins"), (T("世界號碼 = 14", "world number = 14"), T("14 + 1 = 15，第 15 張圖是字母 F", "14 + 1 = 15, and picture 15 is the letter F"))),
         ("world41", 1, 3600, 420, T("世界號碼 40：紫色的金幣房間", "World number 40: a purple coin room"), T("世界號碼寫成 40，連數字都顯示不出來。水中配色的金幣房間，還有會游的敵人", "World number 40 has no digit to show. A coin room in underwater colours, with a swimming enemy"), (T("世界號碼 = 40", "world number = 40"), T("第 41 張圖不是數字，是一個「×」", "picture 41 is not a digit but a small cross"))),
         ("bonus", 2, 3462, 740, T("直接進金幣房間", "Straight into the coin room"), T("沒有走水管，就到了 1-2 的金幣房間。吃完還能從水管出去，繼續玩", "Into the 1-2 coin room without a pipe. After collecting coins he leaves by the pipe and plays on"), (T("遊戲恢復正常，可以繼續玩", "the game is back to normal and playable"), T("金幣 20 → 51", "coins 20 -> 51"))),
         ("treetop", 2, 3462, 760, T("名字是 1-2，地圖是 1-3", "Called 1-2, but the map is 1-3"), T("畫面上方還是寫 1-2，地圖卻換成 1-3 的樹頂", "The top of the screen still says 1-2, but the map is the treetops of 1-3"), (T("只換了地圖，關卡名稱沒有變", "only the map changed, not the level name"),)),
         ("reel", 3, 3470, 366, T("寫字、換顏色", "Write text, change colours"), T("一次執行裡做三件事：寫出結局的「任務完成」、寫出「選擇世界」，再把天空變成藍色", "Three effects in one run: write QUEST IS OVER from the ending, write SELECT A WORLD, then turn the sky blue"), (T("都是遊戲裡本來就有的文字和顏色", "all text and colours already in the game"), T("遊戲停在這裡，等下一條指令", "the game waits here for the next instruction"))),
         ("title", 4, 3444, 200, T("4 條指令回到標題", "Four instructions to the title screen"), T("最短的只要 4 條指令：從頭執行整個遊戲。最高分還留著", "The shortest needs just four instructions: restart the whole game. The top score is still there"), (T("JMP $8000 = 卡帶的第一條指令", "JMP $8000 = the cartridge's first instruction"), T("TOP 026150 沒有消失", "TOP 026150 survives"))),
         ("gameover", 4, 3455, 380, T("還有命，卻 GAME OVER", "Lives left, but GAME OVER"), T("瑪利歐還有命，CPU 卻直接 JMP 到 GAME OVER 的程式", "Mario still has lives, but the CPU goes straight to the GAME OVER code"), (T("沒有死，也沒有掉命", "he never died"),))]
    for nm, ch, a, ln, title, s, ns in X:
        m_, g, S2 = rec(f"alt12/{nm}.txt", a, a + ln + 2); R = [lst(nm)] + note(700, *ns); N_.say(s, V.n); f = a
        while f < a + ln: V.put(fr(ch, title, s, g[f], R), 1, ("alt_" + nm, f, 2)); f += 2
        if (k := N_.left(V.n)): V.put(fr(ch, title, s, g[f - 2], R), k)
    s = T("也有不能用的。兩個畫面特效和一個怪世界，在兩個模擬器裡結果不同，所以沒有放進來", "Some did not make it. Two picture effects and one strange world behaved differently in two emulators, so we left them out"); _, g, _q = rec("alt12/title.txt", 3448, 3452)
    V.put(fr(5, T("沒有採用的", "What we left out"), s, G[3449], [box(980, 110, 890, 470, T("兩個模擬器結果不同", "The two emulators disagree"), T(["在關卡裡貼上遊戲標題的招牌", "整個畫面換成彩色圖案", "世界號碼 35（36-2）", "", "自己寫的模擬器和 NesHawk 不一樣，", "真正的主機會怎樣，我們不知道"], ["pasting the title sign into the level", "filling the screen with a coloured pattern", "world number 35 (36-2)", "", "our emulator and NesHawk differ, and we do", "not know what a real console would do"]), fill=PINK, out=RED, ts=34, ls=30)], "", "info"), hold(s, 11))
    s = T("上面每個場景都用同一份按鍵，在兩個模擬器裡走到一樣的狀態。真正的主機沒有測過", "Every scene shown reached the same state in both emulators from the same inputs. None of it has been tested on a real console"); V.put(fr(6, T("整理", "Summary"), s, G[3449], [box(980, 110, 890, 420, T("同一個漏洞，結果由按鍵決定", "One bug, and the buttons decide the result"), T(["路線：Mikola Lysenko（ratnes）", "換按鍵的場景：我們用程式搜尋", "核對：自己寫的模擬器 + BizHawk NesHawk", "要同時按上和下，一般手把按不出來", "真正的主機：沒有測"], ["route: Mikola Lysenko (ratnes)", "these variations: found by our search program", "checked in our emulator and BizHawk NesHawk", "they need Up + Down together: no human pad", "real console: not tested"]), fill=Y, ts=34, ls=30)], "", "info"), hold(s, 11))
{"kids": kids, "alt": alt}[PART_](); V.close()
