"""旁白: 把字幕換成念的聲音，並混進影片的聲音。環境變數 NARRATION=資料夾 (tts.py 產生的 wav)；沒設就沒有旁白。
畫面停格的段落會等旁白念完；遊戲進行中的旁白放在字幕出現時。NARRATION_LIST=檔案: 只列出要念的字幕。"""
import os, hashlib, json, wave, numpy as np
DIR, LIST = os.environ.get("NARRATION"), os.environ.get("NARRATION_LIST")
key = lambda lang, t: lang + "_" + hashlib.md5(t.encode()).hexdigest()[:12]
class Narrator:
    def __init__(s, lang, fps): s.lang, s.fps, s.end, s.ev, s.done = lang, fps, 0.0, [], set()
    def say(s, text, frame):            # 回傳: 從 frame 起，要幾格才念得完 (含前一句沒念完的)
        if not text or not (DIR or LIST) or text in s.done: return 0
        s.done.add(text); now = frame / s.fps
        if LIST: open(LIST, "a").write(json.dumps([key(s.lang, text), s.lang, text], ensure_ascii=False) + "\n"); return 0
        p = f"{DIR}/{key(s.lang, text)}.wav"; w = wave.open(p); d = w.getnframes() / w.getframerate()
        t = max(now + .15, s.end + .3); s.ev.append((t, p, text)); s.end = t + d; return int(np.ceil((s.end + .45 - now) * s.fps))
    def left(s, frame): return max(0, int(np.ceil((s.end + .45 - frame / s.fps) * s.fps))) if s.ev else 0
    def mix(s, x, sr):                  # x: 遊戲聲音 int16 (n, 2)
        if not s.ev: return x
        x = x.astype(np.float32); v = np.zeros(len(x), np.float32); duck = np.zeros(len(x), np.float32)
        for t, p, _ in s.ev:
            w = wave.open(p); a = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32); assert w.getnchannels() == 1
            n = int(len(a) * sr / w.getframerate()); a = np.interp(np.arange(n) * w.getframerate() / sr, np.arange(len(a)), a); i = int(t * sr); a = a[:max(0, len(x) - i)]; v[i:i + len(a)] += a; duck[max(0, i - sr // 5):i + len(a) + sr // 5] = 1
        k = sr // 8; c = np.cumsum(np.concatenate([np.zeros(k), duck])); duck = (c[k:] - c[:-k]) / k
        return np.clip(x * (1 - .72 * duck)[:, None] + v[:, None], -32000, 32000).astype(np.int16)
    def save(s, path): json.dump([(round(t, 2), x) for t, _, x in s.ev], open(path, "w"), ensure_ascii=False)
