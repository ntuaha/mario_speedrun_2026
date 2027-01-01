"""page.py SITE YOUTUBE_ID : writes SITE/music/ and SITE/zh/music/ in the style of SITE/digital-twin/ (a copy of the gh-pages branch)."""
import sys, os, re; S, ID = sys.argv[1:3]; U = "https://ntuaha.github.io/mario_speedrun_2026"; R = "https://github.com/ntuaha/mario_speedrun_2026"
T = dict(
 zh=dict(lang="zh-Hant", src="zh/digital-twin", up="../../", dirn="zh/music", h="讓真的紅白機<br>自己唱小星星", t="讓真的紅白機自己唱小星星", d="只用手把，把一段 742 bytes 的音樂程式送進超級瑪利歐。送完就放開手把，由主機自己唱。卡帶沒有改。", sw='<a href="../../music/" lang="en">English</a> · <strong>繁體中文</strong>', date="2027 年 1 月 1 日，真機實錄",
  nav=[("#how", "怎麼做到的"), ("#memory", "送進去的程式"), ("#check", "怎麼確認"), ("../digital-twin/", "開發日誌"), (R, "程式碼")], cap="左邊是真機的畫面和聲音，右邊同步顯示按鍵、記憶體和正在唱的音。前 14 秒是 4 倍速，之後都是原速。", how="怎麼做到的",
  steps=[("1. 玩到 1-2，觸發漏洞", "Arduino 代替手把，照清單按鍵。到第 3,450 幀左右，遊戲的漏洞會讓主機把手把的按鍵當成指令來執行。"), ("2. 用按鍵送進程式", "先用 221 幀拼出一個很小的接收程式，再每 1/60 秒送 1 byte。兩支手把的按鍵做 XOR，就是要送的那個數字。遊戲在這時停住，所以畫面不動。"), ("3. 放開手把，主機自己唱", "約 75 秒後程式送完，主機跳去執行它：換掉畫面、發出三個聲部，瑪利歐跟著每個音跳到方塊上。之後不再需要手把。")],
  mem="送進去的程式", th=("位置", "內容", "大小"), rows=["清掉舊畫面，畫上新的字和地面", "每幀畫圖、發聲、讓瑪利歐跳", "換下一個音", "音高、圖案和文字", "小星星樂譜，一拍 1 byte"], note="程式只存在主機的記憶體，關機就消失。", chk="怎麼確認",
  li=["從真機錄到的聲音分析音高：連續兩輪，每輪 42 個音都正確，音高誤差最多 0.8 音分（100 音分是一個半音）。", "右邊的資訊依按鍵清單和程式內容產生，再對齊錄影時間，不是直接讀主機記憶體。", "原始錄影裡，畫面比聲音晚約 324 毫秒，影片已修正；原因還沒查出來。", "只在一台主機（小天才 IQ-2000）和一張 110 合 1 卡上試過。"], cred="致謝", cr="1-2 漏洞和前 3,450 幀按鍵來自 <a href=\"https://github.com/mikolalysenko/ratnes\">Mikola Lysenko 的 ratnes</a>（MIT 授權）。在遊戲裡載入程式的構想來自 Will Echols。《小星星》是 18 世紀的曲子，屬於公有領域。", ai="<strong>有 AI 協助。</strong>由 ntuaha 主導，Claude Code 協助寫程式、測試和剪輯。", alt="真機畫面：瑪利歐在問號方塊上跳，上方寫著 TWINKLE TWINKLE LITTLE STAR"),
 en=dict(lang="en", src="digital-twin", up="../", dirn="music", h="A real Famicom<br>sings by itself", t="A real Famicom sings Twinkle, Twinkle, Little Star", d="Using nothing but the controllers, a 742-byte music program is typed into Super Mario Bros. Then both pads are let go and the console plays on its own. The cartridge is unmodified.", sw='<strong>English</strong> · <a href="../zh/music/" lang="zh-Hant">繁體中文</a>', date="Filmed on a real console, 1 January 2027",
  nav=[("#how", "How it works"), ("#memory", "The program"), ("#check", "How we checked"), ("../digital-twin/", "Development log"), (R, "Code")], cap="Left: picture and sound of the real console. Right, in step with it: the buttons, the memory and the note being sung (labels in Chinese). The first 14 seconds run at 4x speed, the rest at normal speed.", how="How it works",
  steps=[("1. Play to World 1-2 and trigger the glitch", "An Arduino presses the buttons from a list. At about frame 3,450 a glitch in the game makes the console run the button presses as instructions."), ("2. Type in the program", "221 frames spell out a tiny receiver. It then takes one byte every 1/60 second: the buttons of pad 1 XOR the buttons of pad 2. The game is stopped here, so the picture does not move."), ("3. Let go, and the console sings", "After about 75 seconds the program is complete and the console jumps to it. It draws a new screen and plays three voices, while Mario jumps to a block for every note. The pads are no longer needed.")],
  mem="The program", th=("Address", "What it holds", "Size"), rows=["Clear the old screen, draw the new words and ground", "Every frame: draw, play, make Mario jump", "Go to the next note", "Pitches, pictures and words", "The tune, one byte for each beat"], note="The program lives only in the console's memory and is gone when the power is off.", chk="How we checked",
  li=["Pitch analysis of the console's recorded sound: all 42 notes are right, two rounds in a row, at most 0.8 cents off (100 cents are one semitone).", "The panel on the right is made from the button list and the program, lined up with the film. It is not read from the console's memory.", "In the raw film the picture was about 324 ms later than the sound. The video corrects this; we have not found the cause yet.", "Tried on one console (the Famicom clone IQ-2000) with one 110-in-1 cartridge only."], cred="Credits", cr="The World 1-2 glitch and the first 3,450 frames of input are from <a href=\"https://github.com/mikolalysenko/ratnes\">ratnes by Mikola Lysenko</a> (MIT license). The idea of loading a program inside the game is from Will Echols. The tune is from the 18th century and in the public domain.", ai="<strong>Made with AI assistance.</strong> Directed by ntuaha; Claude Code helped with programming, testing and editing.", alt="The real console's picture: Mario jumps on question blocks under the words TWINKLE TWINKLE LITTLE STAR"))
A = [0x400, 0x4c9, 0x597, 0x62c, 0x6b6, 0x6e6]
for k, d in T.items():
    old = open(f"{S}/{d['src']}/index.html").read(); style = re.search(r"<link rel=\"preconnect\".*?</style>", old, re.S)[0]; foot = re.search(r"<footer>.*?</footer>", old, re.S)[0]; url = f"{U}/{d['dirn']}/"; pic = "media/music_real_console.jpg"
    rows = "".join(f"<tr><td class=\"n\">${A[i]:04X}–${A[i + 1] - 1:04X}</td><td>{r}</td><td class=\"n\">{A[i + 1] - A[i]} bytes</td></tr>" for i, r in enumerate(d["rows"])); os.makedirs(f"{S}/{d['dirn']}", exist_ok=True)
    open(f"{S}/{d['dirn']}/index.html", "w").write(f"""<!DOCTYPE html>
<html lang="{d['lang']}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{d['t']}</title>
<meta name="description" content="{d['d']}">
<link rel="alternate" hreflang="en" href="{U}/music/"><link rel="alternate" hreflang="zh-Hant" href="{U}/zh/music/">
<link rel="canonical" href="{url}">
<meta property="og:type" content="website"><meta property="og:url" content="{url}"><meta property="og:title" content="{d['t']}"><meta property="og:description" content="{d['d']}"><meta property="og:image" content="{U}/{pic}">
<meta name="twitter:card" content="summary_large_image">
{style.replace("</style>", ".film{position:relative;aspect-ratio:16/9;background:#101418;border-radius:6px;overflow:hidden}.film iframe{position:absolute;inset:0;width:100%;height:100%;border:0}.shot{max-width:560px;margin:0 auto 2rem}.t table{min-width:0}</style>")}
</head>
<body>
<div class="lang"><div class="w">{d['sw']}</div></div>
<header><div class="w"><h1>{d['h']}</h1><p class="sub">{d['d']}</p><p class="sub"><a href="https://ntuaha.github.io/">ntuaha</a> · {d['date']}</p>
<nav class="btns">{"".join(f'<a href="{a}">{b}</a>' for a, b in d['nav'])}</nav></div></header>
<section class="soft"><div class="w"><figure><div class="film"><iframe src="https://www.youtube-nocookie.com/embed/{ID}" title="{d['t']}" allow="fullscreen; picture-in-picture; encrypted-media" allowfullscreen loading="lazy" referrerpolicy="strict-origin-when-cross-origin"></iframe></div><figcaption>{d['cap']} <a href="https://youtu.be/{ID}">YouTube</a></figcaption></figure></div></section>
<section id="how"><div class="w"><h2>{d['how']}</h2><div class="rail">{"".join(f'<div class="step"><h3>{a}</h3><p>{b}</p></div>' for a, b in d['steps'])}</div><img class="shot" src="{d['up']}{pic}" width="1280" height="1200" alt="{d['alt']}"></div></section>
<section class="soft" id="memory"><div class="w"><h2>{d['mem']}</h2><div class="t"><table><thead><tr>{"".join(f"<th>{x}</th>" for x in d['th'])}</tr></thead><tbody>{rows}</tbody></table></div><p>{d['note']}</p></div></section>
<section id="check"><div class="w"><h2>{d['chk']}</h2><ul>{"".join(f"<li>{x}</li>" for x in d['li'])}</ul></div></section>
<section class="soft"><div class="w"><h2>{d['cred']}</h2><p>{d['cr']}</p><p>{d['ai']}</p></div></section>
{foot}
</body></html>
""")
