"""無剪輯的完整過程: 只有遊戲畫面和聲音。從開機到結局，原速、一次播完，沒有暫停或跳接。make_run_video.py en 聲音.wav 輸出.mp4 [按鍵檔]
聲音是 BizHawk NesHawk 播放同一份按鍵時錄的，從第 1 幀開始。畫面 60.0988 幀/秒，取樣成 30 幀/秒。"""
from cells_lib import *
if len(sys.argv) > 4: m = [tuple(int(x, 16) for x in l.split()) for l in open(sys.argv[4])]
WAV, OUT, HZ = sys.argv[2], sys.argv[3], 60.0988139; w = wave.open(WAV); N = int(w.getnframes() / w.getframerate() * 30); n = Nes(); cur = 1
ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1440x1080", "-r", "30", "-i", "-", "-i", WAV, "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,setsar=1", "-c:v", "libx264", "-profile:v", "high", "-level", "4.0", "-preset", "slow", "-crf", "18", "-g", "60", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv", "-af", "volume=1.8", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", OUT], stdin=subprocess.PIPE)
for k in range(N):
    f = max(2, 1 + round(k / 30 * HZ))
    while cur < f: cur += 1; n.frame(*m[cur])
    ff.stdin.write(Image.fromarray(MES[n.img()]).resize((256 * 9, 240 * 9), 0).resize((1440, 1080), Image.BOX).tobytes())
ff.stdin.close(); assert ff.wait() == 0 and n.ram[0x770] == 2 and n.ram[0x75f] == 7; print(N, "格", N / 30, "秒；最後遊戲幀", cur)
