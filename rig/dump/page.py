"""page.py SITE : writes SITE/read-cartridge/ and SITE/zh/read-cartridge/ (SITE: a copy of the gh-pages branch): how to read a cartridge's ROM with nothing but the controller port."""
import os, re, sys; from PIL import Image
S = sys.argv[1]; H = os.path.dirname(os.path.abspath(__file__)); I = f"{H}/../../images"; M = f"{S}/media/read-cartridge"; os.makedirs(M, exist_ok=True); U = "https://ntuaha.github.io/mario_speedrun_2026"; N = "read-cartridge"
a = Image.open(f"{I}/cartridge_dump_real_console_2027-01-01.png").convert("RGB"); a.resize((960, 900), Image.LANCZOS).save(f"{M}/screen.jpg", quality=85); b = Image.open(f"{I}/cartridge_1-4_three_way_2027-01-01.png").convert("RGB"); b.save(f"{M}/three.jpg", quality=88)
c = Image.new("RGB", (1200, 630), "#101418"); t = a.resize((640, 600), Image.LANCZOS); c.paste(t, (280, 15)); c.save(f"{M}/social.png", optimize=True)
CODE = """by:   ldy #0
      lda (lo),y      ; {0}
      pha
      clc
      adc suml        ; {1}
      sta suml
      lda sumh
      adc #0
      sta sumh
      pla
      jsr two         ; {2}"""
T = dict(
zh=dict(lang="zh-Hant", src="zh/digital-twin", up="../../", dirn=f"zh/{N}", sw=f'<a href="../../{N}/" lang="en">English</a> · <strong>繁體中文</strong>', t="不拆卡帶，用手把讀出紅白機 ROM", h="不拆卡帶<br>用手把讀出 ROM", d="把小程式從手把孔打進主機，讓主機自己把卡帶內容印在螢幕上，再從錄影讀回數字。", date="2027 年 1 月 1 日，在真機上做成",
 nav=[("#result", "結果"), ("#need", "需要什麼"), ("#how", "步驟"), ("#found", "發現什麼"), ("#limit", "限制"), ("../wiring/", "接線教學"), ("../digital-twin/", "開發日誌")],
 s1="真機正在印出卡帶內容。第一行是位址，中間每行 12 個位元組，最後一行是檢查用的總和。", res="結果", rh=("項目", "數字"), rr=[("讀到的範圍", "$8000–$FFFF，32 KB 程式，全部讀到"), ("畫面", "114 頁，每頁 288 個位元組"), ("總和正確的影格", "2,106 張；另有 45 張不正確，丟掉"), ("互相矛盾的位元組", "0"), ("和標準版不同", "<strong>30 個位元組</strong>")],
 need="需要什麼", nl=["一片能用手把執行自訂程式的遊戲。這裡用《超級瑪利歐兄弟》1-2 的漏洞。", 'Arduino Uno 接在手把孔上，代替手把送按鍵。見<a href="../wiring/">接線教學</a>。', "擷取卡和電腦。", "一份自己合法取得的標準版 ROM，用來比對，也用來取得數字的字形。"],
 how="步驟", st=[("讓遊戲改跑我們的程式", "Arduino 從標題畫面開始照清單按鍵，走到 1-2 觸發漏洞。之後遊戲把手把的按鍵當成資料，一個一個寫進記憶體 $0400，寫完就跳過去執行。清單共 3,981 格，約 66 秒。"), ("主機把自己的卡帶印出來", "程式讀 288 個位元組、換成 16 進位數字、寫到畫面上、停 20 幀，再換下一頁。一輪約 40 秒，之後從頭再印。核心是這幾行："), ("錄影，再讀回來", "電腦把每個字和 0–F 的字形比對。位址要合理，288 個位元組的總和也要等於畫面上印的數字，不對就整張丟掉。同一個位元組會讀很多次，結果必須一致。75 秒的錄影約 8 秒讀完。"), ("上真機之前，先在模擬器試", "原版 ROM 要全部讀對、差異 0。故意改掉一個位元組，也要剛好只找到那一個。兩項都通過。")], code=("從卡帶讀一個位元組", "加進 16 位元總和", "印成兩個 16 進位數字"),
 found="發現什麼", fp="這台的「110 合 1」卡，瑪利歐有 30 個位元組和標準版不同：", fh=("位址", "標準版", "這張卡", "作用"), fr=[("$8000–$8003", "<code>78 d8 a9 10</code>", "<code>8d 4f 98 ea</code>", "開頭改成寫入 $984F。推測是給合卡電路用的"), ("$826C–$826E", "<code>ae fc 07</code>", "<code>a2 01 3c</code>", "標題畫面的選關功能一直開著"), ("$82A2–$82A5、$FFEA–$FFF6", "", "", "選關的數字改用另一段程式處理"), ("$90D9", "<code>60</code>", "<code>30</code>", "清記憶體時少清一段，留下 $0140"), ("$B53A–$B53D", "<code>a5 0a 29 40</code>", "<code>ea 20 40 01</code>", "檢查 B 鍵，改成呼叫 $0140 的小程式"), ("$B55A", "<code>0a</code>", "<code>01</code>", "放開 B 之後，能維持跑速的時間從 10 幀變成 1 幀")],
 f2="最後一項解開了一個謎：同一份 32 關的按鍵，在模擬器能破關，在真機卻死在 1-4。把讀出來的內容放進模擬器，失敗就完全重現。", s2="同一份按鍵。上：真機。中：標準版卡帶在模擬器。下：讀出來的卡帶在模擬器，連死掉的位置都和真機相同。",
 limit="限制", ll=["只讀了 32 KB 程式。8 KB 圖案還沒讀，合卡的選單和其他遊戲也沒讀。", "$0140 的小程式在記憶體裡，不在這 32 KB 裡，所以沒讀到。模擬器裡用效果相同的寫法代替。", "更大的卡帶要先會切換記憶體分頁。", "遊戲沒有這種漏洞，就不能用這個方法。", "<strong>請只讀自己擁有的卡帶，讀出來的內容不要散布。</strong>本專案不提供 ROM。"], ai="<strong>有 AI 協助。</strong>由 ntuaha 主導、接線和操作主機，Claude Code 協助寫程式和整理。"),
en=dict(lang="en", src="digital-twin", up="../", dirn=N, sw=f'<strong>English</strong> · <a href="../zh/{N}/" lang="zh-Hant">繁體中文</a>', t="Reading a Famicom cartridge's ROM through the controller port", h="Reading a cartridge's ROM<br>through the controller port", d="Type a small program in through the controller port, let the console print its own cartridge on the screen, and read the digits back from the recording.", date="Done on a real console, 1 January 2027",
 nav=[("#result", "Result"), ("#need", "What you need"), ("#how", "Steps"), ("#found", "What we found"), ("#limit", "Limits"), ("../wiring/", "Wiring lesson"), ("../digital-twin/", "Development log")],
 s1="The real console printing its cartridge. First row: the address. Then twelve bytes a row. Last row: a sum for checking.", res="Result", rh=("Item", "Number"), rr=[("Range read", "$8000–$FFFF, all 32 KB of program"), ("Screens", "114, with 288 bytes each"), ("Pictures with the right sum", "2,106; another 45 were wrong and thrown away"), ("Bytes that disagreed between readings", "0"), ("Bytes that differ from the standard game", "<strong>30</strong>")],
 need="What you need", nl=["A game that can be made to run your own program with the controller. Here: the 1-2 glitch of Super Mario Bros.", 'An Arduino Uno on the controller ports, in place of the pads. See the <a href="../wiring/">wiring lesson</a>.', "A capture card and a computer.", "A legally obtained ROM of the standard game, for comparison and for the shapes of the digits."],
 how="Steps", st=[("Make the game run our program", "From the title screen the Arduino presses buttons from a list, up to the glitch in 1-2. From then on the game treats the buttons as data, writes them to memory at $0400 one by one, and jumps there at the end. The list has 3,981 entries, about 66 seconds."), ("The console prints its own cartridge", "The program reads 288 bytes, turns them into hex digits, writes them on the screen, waits 20 frames and goes on. One pass takes about 40 seconds; then it starts again. The core:"), ("Record and read back", "The computer compares each character with the shapes of 0–F. The address must make sense and the 288 bytes must add up to the printed sum, or the whole picture is thrown away. Every byte is read many times and must always be the same. A 75-second recording takes about 8 seconds to read."), ("Before the real console: try it in an emulator", "The standard ROM must be read with no difference. With one byte changed on purpose, exactly that byte must be found. Both tests passed.")], code=("read one byte from the cartridge", "add it to a 16-bit sum", "print two hex digits"),
 found="What we found", fp="On this 110-in-1 cartridge, 30 bytes of Mario differ from the standard game:", fh=("Address", "Standard", "This cartridge", "Effect"), fr=[("$8000–$8003", "<code>78 d8 a9 10</code>", "<code>8d 4f 98 ea</code>", "Starts by writing to $984F, probably for the multi-cart's own circuit"), ("$826C–$826E", "<code>ae fc 07</code>", "<code>a2 01 3c</code>", "World select on the title screen is always on"), ("$82A2–$82A5, $FFEA–$FFF6", "", "", "The selected world is handled by other code"), ("$90D9", "<code>60</code>", "<code>30</code>", "Clears less memory, so $0140 survives"), ("$B53A–$B53D", "<code>a5 0a 29 40</code>", "<code>ea 20 40 01</code>", "Asks a routine at $0140 about the B button"), ("$B55A", "<code>0a</code>", "<code>01</code>", "After B is released, running speed lasts 1 frame instead of 10")],
 f2="The last one solved a riddle. The same buttons for all 32 levels finished the game in the emulator but died in 1-4 on the console. With the bytes we read, the emulator fails in exactly the same way.", s2="The same buttons. Top: the console. Middle: the standard game in the emulator. Bottom: the cartridge we read, in the emulator. Mario even dies in the same place.",
 limit="Limits", ll=["Only the 32 KB of program were read. The 8 KB of graphics, the menu and the other games were not.", "The routine at $0140 is in RAM, not in these 32 KB, so it was not read. The emulator uses code with the same effect.", "Bigger cartridges need bank switching first.", "A game without such a glitch cannot be read this way.", "<strong>Read only cartridges you own, and do not share what you read.</strong> This project distributes no ROM."], ai="<strong>Made with AI assistance.</strong> Directed, wired and operated by ntuaha; Claude Code helped with programming and text."))
tb = lambda th, rows: '<div class="t"><table><thead><tr>' + "".join(f"<th>{x}</th>" for x in th) + "</tr></thead><tbody>" + "".join("<tr>" + "".join(f"<td>{x}</td>" for x in r) + "</tr>" for r in rows) + "</tbody></table></div>"
for d in T.values():
    old = open(f"{S}/{d['src']}/index.html").read(); style = re.search(r"<link rel=\"preconnect\".*?</style>", old, re.S)[0]; foot = re.search(r"<footer>.*?</footer>", old, re.S)[0]; url = f"{U}/{d['dirn']}/"; m = f"{d['up']}media/{N}"; os.makedirs(f"{S}/{d['dirn']}", exist_ok=True)
    fig = lambda n, w, h, cap: f'<figure><a href="{m}/{n}"><img src="{m}/{n}" width="{w}" height="{h}" alt="{cap}" loading="lazy"></a><figcaption>{cap}</figcaption></figure>'
    css = ".one{max-width:640px;margin:1.4rem auto}.t{margin:1rem 0}.t table{min-width:0}@media(max-width:600px){.t table{font-size:.86rem}.t th,.t td{padding:.5rem .35rem}}code{overflow-wrap:anywhere}pre{background:#101418;color:#e8edf2;border-radius:8px;padding:1rem;overflow-x:auto;font-size:.86rem;line-height:1.5}pre code{background:none;color:inherit;padding:0}h3{margin-top:1.6rem}</style>"
    steps = "".join(f"<h3>{i}. {h}</h3><p>{p}</p>" + (f"<pre><code>{CODE.format(*d['code'])}</code></pre>" if i == 2 else "") for i, (h, p) in enumerate(d["st"], 1)); li = lambda x: "<ul>" + "".join(f"<li>{y}</li>" for y in x) + "</ul>"
    open(f"{S}/{d['dirn']}/index.html", "w").write(f"""<!DOCTYPE html>
<html lang="{d['lang']}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{d['t']}</title>
<meta name="description" content="{d['d']}">
<link rel="alternate" hreflang="en" href="{U}/{N}/"><link rel="alternate" hreflang="zh-Hant" href="{U}/zh/{N}/">
<link rel="canonical" href="{url}">
<meta property="og:type" content="website"><meta property="og:url" content="{url}"><meta property="og:title" content="{d['t']}"><meta property="og:description" content="{d['d']}"><meta property="og:image" content="{U}/media/{N}/social.png">
<meta name="twitter:card" content="summary_large_image">
{style.replace("</style>", css)}
</head>
<body>
<div class="lang"><div class="w">{d['sw']}</div></div>
<header><div class="w"><h1>{d['h']}</h1><p class="sub">{d['d']}</p><p class="sub"><a href="https://ntuaha.github.io/">ntuaha</a> · {d['date']}</p>
<nav class="btns">{"".join(f'<a href="{a}">{b}</a>' for a, b in d['nav'])}</nav></div></header>
<section class="soft" id="result"><div class="w"><h2>{d['res']}</h2><div class="one">{fig("screen.jpg", 960, 900, d['s1'])}</div>{tb(d['rh'], d['rr'])}</div></section>
<section id="need"><div class="w"><h2>{d['need']}</h2>{li(d['nl'])}</div></section>
<section class="soft" id="how"><div class="w"><h2>{d['how']}</h2>{steps}</div></section>
<section id="found"><div class="w"><h2>{d['found']}</h2><p>{d['fp']}</p>{tb(d['fh'], d['fr'])}<p>{d['f2']}</p>{fig("three.jpg", *b.size, d['s2'])}</div></section>
<section class="soft" id="limit"><div class="w"><h2>{d['limit']}</h2>{li(d['ll'])}<p>{d['ai']}</p></div></section>
{foot}
</body></html>
""")
