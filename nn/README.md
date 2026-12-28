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
