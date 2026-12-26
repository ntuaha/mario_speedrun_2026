"""畫面字幕 -> 念的文字。十六進位逐字念 (48 = 四八)，2-1 = 二之一，JMP = J M P。"""
import re
D = "零一二三四五六七八九"; EW = "zero one two three four five six seven eight nine".split()
def cn(n):                              # 整數 -> 中文
    n = int(n)
    if n == 0: return "零"
    def sec(v):
        s, z = "", False
        for u, w in ((1000, "千"), (100, "百"), (10, "十"), (1, "")):
            q = v // u; v %= u
            if q: s += ("零" if z else "") + D[q] + w; z = False
            elif s: z = True
        return s
    a, b = divmod(n, 10000); s = (sec(a) + "萬" if a else "") + (("零" if a and b < 1000 else "") + sec(b) if b else "")
    return s[1:] if s.startswith("一十") else s
hz = lambda h: "".join(D[int(c)] if c.isdigit() else " " + c + " " for c in h).replace("  ", " ").strip()
he = lambda h: " ".join(EW[int(c)] if c.isdigit() else c for c in h)
HEXD = r"(?<![0-9A-Za-z,.$-])(?:[0-9A-F]{2})(?![0-9A-Za-z,.%-])"
ZH = {   # 全是數字的十六進位，靠字幕前後文才分得出來
 "第 1 個敵人的得分，占 14 格": "第一個，14 格", "第 2 個敵人的得分，占 14 格": "第二個，14 格", "第 3 個敵人的得分，占 14 格": "第三個，14 格", "第 4 個敵人的得分，占 14 格": "第四個，也是 14 格",
 "例如 48 不是四十八": "例如四八，不是四十八", "讀到 00 就停": "讀到零零就停", "位置的高位 22": "位置的高位，二二", "位置的低位 48": "位置的低位，四八", "同一個 48": "同一個四八", "（十六進位 24）": "，十六進位寫成二四", "改成 00": "改成零零", "50 07": "五零、零七", "20 7A": "二零、七 A ", "4C 99 00": "四 C 、九九、零零", "C9 04": " C 九、零四", "1010 0000": "一零一零、零零零零", "目前是 101": "目前是一零一", "A0 和 82": " A 零和八二", "寫入 82": "寫入八二", "2P 是 82": "2P 是八二",
 "4C 直接去": "四 C 直接去", "= 231（E7）": "等於 231", "221（DD）": "221", "29（1D）": "29", "2E（46 號，道具）": "二 E ，也就是 46 號，道具", "一律寫 JMP": "一律說 JMP", "先 1 再寫 0": "先一再寫零", "CPU 移到": "CPU 移到"}
EN = {"Enemy 1's award takes 14 cells": "The first one takes 14 cells", "Enemy 2's award takes 14 cells": "The second, 14 more", "Enemy 3's award takes 14 cells": "The third", "Enemy 4's award takes 14 cells": "And the fourth", "example 48 is": "example, four eight is", "20 7A": "two zero, seven A", "stops at 00": "stops at zero zero", "position, 22.": "position, two two.", "low byte 48": "low byte, four eight,", "The same 48": "The same four eight", "(hex 24)": ", or two four in hexadecimal", "becomes 00": "becomes zero zero", "50 07": "five zero, zero seven,", "4C 99 00": "four C, nine nine, zero zero", "C9 04": "C nine, zero four", "1010 0000: 160,": "one zero one zero, zero zero zero zero. That is 160,", "so 82 is written": "so eight two is written", "and 82": "and eight two", "X = 231 (E7)": "X 231", "221 (DD)": "221", "29 (1D)": "29", "1D DD": "one D, D D,", "gives 1:": "gives one:", "1st read": "The first read", "2nd read": "The second read", "3rd read": "The third read"}
# 1-2 版影片 (make_fast_video.py) 的十六進位
ZH2 = {"F-1": " F 之一", "0-1": "零之一", "GAME OVER": "Game Over", "$03EE 從 1": "磚塊編號從 1", "落在 $03EE": "落在記磚塊編號的那一格", "想要的 $1D": "想要的那一格，瑪利歐的動作", "得到 EE。$86": "得到第二個位址的右半邊。$86", "JMP 到 $82EE，": "JMP 到結局那段程式，", "20 17 19": "二零、一七、一九", "從 1 變成 47，": "從 1 變成四七，", "編號 47，": "編號四七，", "從 47 變成 46": "從四七變成四六", "變成 40。": "變成四零。", "得到 82。": "得到八二。", "變成 82，": "變成八二，", "改成 80，": "改成八零，", "91.40": "91.4", "EE。": "E、E。", "NesHawk": "Nes Hawk", "ratnes": "rat nes", "AIOvernight": "A I Overnight"}
EN2 = {"Double 208 is 416": "Double two hundred and eight is four hundred and sixteen", "32,768 cartridge": "thirty two thousand, seven hundred and sixty eight cartridge", "shows as F-1": "shows as F one", "becomes 82 too": "becomes eight two as well", "to get EE. $86 is": "to get E E. Cell $86 is", "20 17 19": "two zero, one seven, one nine", "from 1 to 47,": "from 1 to four seven,", "number 47,": "number four seven,", "from 47 to 46": "from four seven to four six", "becomes 40.": "becomes four zero.", "get 82.": "get eight two.", "becomes 82 ": "becomes eight two ", "state to 80,": "state to eight zero,", "91.40": "91.4", "World 1-1": "World 1-1", "NesHawk": "Nes Hawk", "AIOvernight": "A I Overnight"}
def zh(t):
    for a, b in ZH2.items(): t = t.replace(a, b)
    t = re.sub(r"\$([0-9A-F]{2})(?![0-9A-F])", lambda m: " " + hz(m[1]) + " ", t)
    t = t.replace("Kan18", "Kan eighteen")
    for a, b in ZH.items(): t = t.replace(a, b)
    t = re.sub(r"\(?\$([0-9A-F]{4})\)?", lambda m: " " + hz(m[1]) + " ", t).replace("$ 開頭", "錢號開頭")
    t = re.sub(r"(?<![0-9A-Za-z])((?:[0-9A-F]{2} )+[0-9A-F]{2})(?![0-9A-Za-z])", lambda m: "、".join(hz(x) for x in m[1].split()) if re.search("[A-F]", m[1]) else m[0], t)
    t = re.sub(r"(?<![0-9A-Za-z])(?=[0-9A-F]*[A-F])(?=[A-F]*[0-9]|CA\b|FC\b|DD\b)([0-9A-F]{2})(?![0-9A-Za-z])", lambda m: hz(m[1]), t)
    t = re.sub(r"[−-]1 關", "負一關", t).replace("−4", "負四"); t = re.sub(r"(?<!\d)(\d)-(\d)(?!\d)", lambda m: D[int(m[1])] + "之" + D[int(m[2])], t)
    t = re.sub(r"([12])P", lambda m: D[int(m[1])] + " P ", t); t = re.sub(r"(20[12]\d) 年", lambda m: hz(m[1]) + "年", t)
    t = re.sub(r"(\d+)%", lambda m: "百分之" + cn(m[1]), t); t = re.sub(r"(\d+)\.(\d+)", lambda m: cn(m[1]) + "點" + hz(m[2]), t)
    t = re.sub(r"(\d),(\d{3})", r"\1\2", t); t = re.sub(r"(?<!第 )(?<!\d)2 (?=[個幀顆格支次])", "兩", t); t = re.sub(r"\d+", lambda m: cn(m[0]), t)
    for w in ("JMP", "BVC", "RTS", "JSR", "TAS", "ACE"): t = t.replace(w, " " + " ".join(w) + " ")
    for a, b in zip("①②③④⑤", "一二三四五"): t = t.replace(a, "第" + b + "，")
    t = t.replace(" + ", " 加 ").replace(" = ", "等於").replace("Pong", "Pong").replace("GitHub", "GitHub").replace("（", "，").replace("）", "").replace("「", "").replace("」", "").replace("《", "").replace("》", "")
    t = re.sub(r"(?<=[一-鿿，。、：；]) +(?=[一-鿿，。、：；])", "", t); t = re.sub(r" +", " ", t); t = re.sub(r"，+([。：，；])", r"\1", t).strip()
    return t if t[-1] in "。？！" else t + "。"
def en(t):
    for a, b in EN2.items(): t = t.replace(a, b)
    t = re.sub(r"\$([0-9A-F]{2})(?![0-9A-F])", lambda m: he(m[1]), t)
    t = t.replace("Kan18", "Kan eighteen").replace("World -1", "World minus one").replace("In 2010 ", "In twenty ten, ").replace("By 2026 ", "By twenty twenty-six, ").replace("in 2024 ", "in twenty twenty-four ").replace("In 2025", "In twenty twenty-five").replace("In 2026", "In twenty twenty-six").replace("in 2014 ", "in twenty fourteen ").replace("In 2014", "In twenty fourteen").replace("So far 101,", "So far one zero one,")
    for a, b in EN.items(): t = t.replace(a, b)
    t = re.sub(r" \(\$([0-9A-F]{4})\)", lambda m: ", " + he(m[1]) + ",", t); t = re.sub(r"\$([0-9A-F]{4})", lambda m: he(m[1]), t).replace("starting with $", "starting with a dollar sign")
    t = re.sub(r"(?<![0-9A-Za-z])((?:[0-9A-F]{2} )+[0-9A-F]{2})(?![0-9A-Za-z])", lambda m: ", ".join(he(x) for x in m[1].split()) if re.search("[A-F]", m[1]) else m[0], t)
    t = re.sub(r"(?<![0-9A-Za-z])(?=[0-9A-F]*[A-F])([0-9A-F]{2})(?![0-9A-Za-z])", lambda m: he(m[1]), t)
    t = t.replace("World -1", "World minus one").replace("-1 ", "minus one ") if "-1 " in t and not re.search(r"\d-1 ", t) else t; t = t.replace("-4", "minus four")
    t = re.sub(r"(?<!\d)(\d)-(\d)(?!\d)", lambda m: EW[int(m[1])] + " " + EW[int(m[2])], t); t = re.sub(r"\bP([12])\b", lambda m: "player " + EW[int(m[1])], t)
    for w in ("JMP", "BVC", "RTS", "JSR", "TAS", "ACE"): t = re.sub(rf"\b{w}\b", " ".join(w), t)
    t = t.replace(" + ", " plus ").replace(" = ", " equals ").replace("\"", "").replace(",,", ",").replace(", .", ".").replace(",.", ".").replace(" ,", ",").replace(",:", ":"); t = re.sub(r" +", " ", t).strip()
    t = re.sub(r"(^|[.:] )player", lambda m: m[1] + "Player", t)
    t = t.rstrip(","); t = t[0].upper() + t[1:]; return t if t[-1] in ".?!" else t + "."
spoken = lambda lang, t: (zh if lang == "zh" else en)(t)
