"""產生旁白: tts.py say.json 輸出資料夾。Qwen3-TTS 念，Whisper 聽寫後比對讀音，差太多就換種子重念，留下最像的。"""
import sys, json, os, re, difflib, torch, numpy as np, soundfile as sf
from qwen_tts import Qwen3TTSModel; from faster_whisper import WhisperModel; from pypinyin import lazy_pinyin; from opencc import OpenCC
T2S = OpenCC("t2s").convert      # 模型不熟繁體字 (「資料」會念成「食料」)，念之前先轉簡體
S, O = json.load(open(sys.argv[1])), sys.argv[2]; os.makedirs(O, exist_ok=True); SPK = {"zh": ("Chinese", "serena"), "en": ("English", "ryan")}; B = 12
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from spoken import cn, hz, EW
m = Qwen3TTSModel.from_pretrained("Qwen/Qwen3-TTS-12Hz-0.6B-CustomVoice", device_map="cuda:0", dtype=torch.bfloat16, attn_implementation="sdpa"); a = WhisperModel("large-v3", device="cuda", compute_type="float16")
def norm(l, t):                         # 變成音: 數字逐字念，量詞位 (十百千萬) 不計
    t = t.upper()
    if l == "zh": t = re.sub(r"\d+", lambda x: hz(x[0]), t.replace(",", "")); t = re.sub("[十百千萬万點点零]", "", t).replace("兩", "二").replace("两", "二"); return [x for y in lazy_pinyin(re.sub(r"[^\w]", "", t)) for x in ([y] if re.match("[a-z]+$", y) else list(y.lower()))]
    t = re.sub(r"\d", lambda x: " " + EW[int(x[0])] + " ", t.lower().replace(",", "")); return list(re.sub(r"[^a-z]", "", t))
def score(l, say, w, sr):
    x = np.interp(np.arange(int(len(w) * 16000 / sr)) * sr / 16000, np.arange(len(w)), w).astype(np.float32); s, _ = a.transcribe(x, language=l, beam_size=5, condition_on_previous_text=False); h = "".join(z.text for z in s); return difflib.SequenceMatcher(None, norm(l, T2S(say) if l == "zh" else say), norm(l, T2S(h) if l == "zh" else h), autojunk=False).ratio(), h
def trim(w, sr):
    e = np.convolve(np.abs(w), np.ones(480) / 480, "same") > .006; i = np.where(e)[0]; return w[max(0, i[0] - sr // 20):i[-1] + sr // 8] if len(i) else w
best = {}; todo = [k for k in S if not os.path.exists(f"{O}/{k}.wav")]
for seed in range(1, 6):
    for l in ("zh", "en"):
        q = sorted((k for k in todo if S[k]["lang"] == l and best.get(k, (0,))[0] < (.96 if l == "zh" else .975)), key=lambda k: len(S[k]["say"]))
        for i in range(0, len(q), B):
            ks = q[i:i + B]; torch.manual_seed(seed); W, sr = m.generate_custom_voice(text=[T2S(S[k]["say"]) if l == "zh" else S[k]["say"] for k in ks], language=[SPK[l][0]] * len(ks), speaker=[SPK[l][1]] * len(ks))
            for k, w in zip(ks, W):
                w = trim(np.asarray(w, np.float32), sr); r, h = score(l, S[k]["say"], w, sr); rate = len(S[k]["say"]) / (len(w) / sr); r -= .3 if len(w) / sr > 2 + len(S[k]["say"]) / (2 if l == "zh" else 7) else 0
                if re.match(r"\s*(嗯|呃|啊|hmm|eh|um|uh|mm)\b", re.sub(r"^\s*(嗯|呃|啊)", r"\1 ", h.lower())): r -= .2      # 多出來的語助詞
                if r > best.get(k, (0,))[0]: w = w / max(1e-6, np.sqrt(np.mean(w ** 2))) * .11; w = np.clip(w, -.95, .95); sf.write(f"{O}/{k}.wav", w, sr, subtype="PCM_16"); best[k] = (r, len(w) / sr, h)
            print(seed, l, i, flush=True)
json.dump({k: dict(S[k], score=round(v[0], 3), sec=round(v[1], 2), heard=v[2]) for k, v in best.items()}, open(O + "/report.json", "w"), ensure_ascii=False, indent=0)
L = sorted(best.items(), key=lambda x: x[1][0]); print("最低分"); [print(round(v[0], 3), round(v[1], 1), S[k]["say"], "|", v[2]) for k, v in L[:45]]
for l in ("zh", "en"): print(l, sum(v[1] for k, v in best.items() if S[k]["lang"] == l), "秒")
