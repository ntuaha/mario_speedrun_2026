# A neural network inside Super Mario Bros., rebuilt

**The idea and the original work are by [Will Echols](https://echo.ls/smb1-ace/)** ([post and video](https://x.com/will_echols/status/2137054072922345874)). The World 1-2 exploit and the first 3,450 frames of input are by **[Mikola Lysenko](https://github.com/mikolalysenko/ratnes)** (MIT, see `docs/LICENSE-ratnes.txt`). We found no published code or input file from Will Echols, so the loader, network code and weights here are our own and differ from his. We did not attempt his Transformer.

構想與原作：Will Echols。1-2 漏洞與前 3,450 幀按鍵：Mikola Lysenko。這裡是看了影片後的重現。

Page: [English](https://ntuaha.github.io/mario_speedrun_2026/neural-net/) | [繁體中文](https://ntuaha.github.io/mario_speedrun_2026/zh/neural-net/)

| File | Purpose |
|---|---|
| `build.py NET.json OUT.txt` | Assembles the network and loaders, encodes them as controller input, simulates the result |
| `net_b.json` | The network used in the video. `net_a.json` also clears 1-1 but ignores enemies |
| `train.c` | Evolutionary search for the weights |
| `control.py NET.json` | Ablations and 20 start timings |
| `cmp.py`, `check.lua` | Comparison with BizHawk's NesHawk |
| `video.py` | Makes the video |
| `../data/neural_net_1-1.txt` | Full input, one frame per line: pad 1, pad 2 (hex) |

Supply your own ROM through `SMB1_ROM` (MD5 of the data after the 16-byte header: `8e3630186e35d477231bf8fd50e54cdd`). Build the emulator first, as described in the main README.

Results: all input ends at frame 3,885; the flagpole is reached at frame 5,739. Our emulator and NesHawk agree at all 153 sampled moments. Not tested on a real console. Trained on World 1-1 only.

## Extension: 13 small networks that finish the game (29 December 2026)

Will Echols showed World 1-1. This part extends the same idea along the warp route 1-1, 1-2, 4-1, 4-2, 8-1, 8-2, 8-3, 8-4. The way in is still Mikola Lysenko's exploit and first 3,450 frames.

- **Result:** the axe in 8-4 is reached on frame 35,834 after power-on (about 9 min 56 s), without losing a life. Both controllers are released whenever a network plays.
- **Not one big network.** Free memory is too small, so each area has its own network: 13 networks, 176 non-zero weights in total. The two automatic walks (1-2 and 4-2 intro) load an empty network.
- **How they load.** On entering an area, resident code pauses the game and receives 560 bytes, one per frame, as pad 1 XOR pad 2. That happens 15 times, 8,400 frames in all (about 2 min 20 s).
- **It partly memorises the route.** 10 of the 13 networks use Mario's position and fail without it. All 13 fail without the map inputs. We do not expect it to play levels it was not trained on.
- **Timing.** Starting 0 to 15 frames late, 10 networks clear all 16 timings; 8-1 clears 9, 8-2 clears 3, 8-3 clears 3. These figures come from the trainer, not from full replays.
- **Checks.** Our emulator and BizHawk's NesHawk show the same sequence of game states from power-on to the ending, apart from uninitialised memory in the first 4 frames. On all 17,590 frames where a network has control, the button value recomputed for the video equals the one in the game. Not tested on a real console.

| File | Purpose |
|---|---|
| `rt.py` | Resident code, network code, and the packer that fits both into scattered free memory |
| `chain.py`, `play.py SECONDS` | From power-on: train an area, shrink, load, verify, go on to the next. Finished areas are kept in `nets/chain.json` |
| `final.c`, `nes_r.h` | Trainer and shrinker. It also measures which memory is idle in each area |
| `ablate.py` | Removes inputs and shifts the start time |
| `div.py`, `cyc2.py` | Find the first frame where trainer and game differ; measure the network's CPU time |
| `video_full.py` | Makes the video |
| `nets/full_run.txt` | Full input, one frame per line: pad 1, pad 2 (hex) |
| `../data/neshawk_verify_neural_net_full.log` | BizHawk log |

```
gcc -O3 -march=native -fopenmp -w -o nn/final nn/final.c -lm
python nn/play.py 6000        # replays the finished areas; delete nets/chain.json to train from scratch
```

中文：這是延伸部分。構想出自 Will Echols（他示範 1-1），入口是 Mikola Lysenko 的漏洞與按鍵。這裡用 13 個小網路、176 個權重，沿傳送路線從 1-1 玩到 8-4 破關。有一部分是背路線，沒有在真的主機測過。
