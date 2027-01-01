# The faster run: World 1-2, 3,416 frames

中文解說：[網頁](https://ntuaha.github.io/mario_speedrun_2026/zh/1-2/)

**The route is not ours.** The inputs in `data/run3416.txt` are converted from [`runs/mario-3416.fm2`](https://github.com/mikolalysenko/ratnes/blob/main/runs/mario-3416.fm2) in [mikolalysenko/ratnes](https://github.com/mikolalysenko/ratnes) (MIT licence, see [LICENSE-ratnes.txt](LICENSE-ratnes.txt)). We replayed it and traced why it works. AIOvernight's 3,523-frame version uses the same trigger; its inputs are in [the author's gist](https://gist.github.com/AIOvernight/9964cb93a5eba256cd2ca57074f64b8b).

Frame numbers below count from power-on. The first Start press is frame 41 and the ending starts on frame 3,456, which gives 3,416 frames.

## Measured chain

| Frame | What happens |
|---|---|
| 3,342-3,343 | Enemy scores, a coin and a brick push the draw list `$0300` to 86 of 63 cells. `$0340` is overwritten (`B9`), so the next level column is queued too far along and brick tile `47` lands on `$03EE`, the brick slot number (normally 0 or 1) |
| 3,378 | First brick, slot `47`. The game switches to slot `46`. Side effect: Mario's position is overwritten and he appears at the left edge |
| 3,385-3,429 | Pause. `$07BD-$07BF` (sound effect counters) stay at `20 17 19`, and remain frozen for about 42 frames after the game resumes |
| 3,448 | Second brick, slot `46`: `$D7 + $46` wraps to `$1D`, Mario's state, which becomes `40` |
| 3,449 | State `40` is out of range in the jump table: CPU goes to `$1804` = `$0004` (`50 B3`, BVC), `$17B9` = `$07B9` (`07 01`, `17 00`), then `20 17 19` = `JSR $1917`. There (`$0117`, score positions) `0F 72 1F` doubles `$0772` from 3 to 6, and `40` is RTI |
| 3,450-3,456 | Game step 6 is out of range and points to `$06FC`: the two controller bytes, followed by `00`. The CPU runs them once per frame |

| Frame | P1 P2 | Instruction | Effect |
|---|---|---|---|
| 3,450 | `0E 8C` | `ASL $008C` | `50` -> `A0` |
| 3,451 | `0E 8D` | `ASL $008D` | `C1` -> `82` |
| 3,452 | `EE 87` | `INC $0087` | `81` -> `82` |
| 3,453 | `0E 1D` | `ASL $001D` | `40` -> `80`; without it the game crashes |
| 3,454 | `6C 8C` | `JMP ($008C)` | `$82A0`: World 8 |
| 3,455 | `0E 86` | `ASL $0086` | `77` -> `EE` |
| 3,456 | `6C 86` | `JMP ($0086)` | `$82EE`: mode 2, the ending |

Checked in our own emulator and in BizHawk's NesHawk (`data/neshawk_verify_1-2.log`). On a real Famicom clone with a 110-in-1 cartridge (2027-01-01) the code ran, but the world became 0-2 and the text was "another castle". With an ending changed for that cartridge (`data/run3416_multicart.txt`, 14 frames longer) the console reached the true ending; see the [log](digital-twin-log.zh-Hant.md).

## Can it be faster?

We looked for improvements to this route and found none. These are search results, not a proof.

- **No pause**: about 2.5 million random attempts, none worked. Breaking the second brick always resets `$07BF` to `1F`.
- **Fewer typed instructions**: seven is the fewest from this state among shifts, INC, DEC and stores. No address sets both the world and the mode, and none of the 65,536 single-frame inputs ends the game.
- **Earlier trigger**: the second brick can break on frame 3,446, but every such state crashed. Two measured conditions explain most of it:
  - The CPU passes `$07BB`, the pause sound countdown, just before `JSR $1917`. Values `18` to `1F` are not safe there, so the second brick must break at least 18 frames after the game resumes (the published run does exactly 18), or within the first 8. The soonest we could break it was 17 frames after, one too early to be safe and far too late for the first window.
  - After the controller bytes the CPU runs `$06FF-$070A`: Mario's movement, friction, speed and gravity. Usable states had `$06FF = 01`, `$0701 = 01`, `$0703 = 1E` and `$070A = 60`.
- The earliest usable states start typing on frame 3,450, the same as the published run. This part took more than 70 million attempts.

Not tried: landing the data on another cell, overflowing the list sooner (even in 1-1), and other kinds of instruction.

## Other inputs, other places

Different controller bytes from frame 3,450 lead elsewhere. Each file in [`data/alt12/`](../data/alt12) is a full input file from power-on, made by `scripts/alt12.py`. [Video](https://ntuaha.github.io/mario_speedrun_2026/1-2/#other).

| File | Result |
|---|---|
| `world0.txt` | World number 255, shown as World 0-1: Mario swims on land |
| `worldF.txt` | World number 14, shown as F-1 |
| `world41.txt` | World number 40: a purple coin room |
| `bonus.txt` | A coin room, 20 to 51 coins |
| `treetop.txt` | The 1-3 map under a 1-2 label |
| `reel.txt` | "Quest is over", the world-select line and a blue sky on one screen |
| `title.txt` | Back to the title screen, four instructions |
| `gameover.txt` | Game over |

Our emulator and NesHawk give the same state log for all eight. Three more scenes were left out because the emulators disagreed. These inputs need Up and Down pressed together and were not tested on a real console.

`emu/alt.c` is the survey behind this: it writes each of the 32,768 program addresses into memory (an edit, not button presses) and sends the CPU there. 7,910 crash, 8,122 stop reading the controllers and 16,736 keep going, with 134 distinct pictures.

[`lang/`](../lang) has a small check of the same kind of bug in Fortran and COBOL.

## Rerun

```sh
export SMB1_ROM=/path/to/smb1.nes
gcc -O3 -march=native -w -shared -fPIC -o emu/libnes.so emu/lib.c
python3 scripts/dump12.py 3335 3460            # the values above, frame by frame (numpy)
gcc -O3 -march=native -fopenmp -w -o emu/tail emu/tail.c && head -3449 data/run3416.txt > prefix.txt && ./emu/tail "$SMB1_ROM" prefix.txt      # shortest typed ending
gcc -O3 -march=native -fopenmp -w -o emu/seek emu/seek.c && mkdir -p out && ./emu/seek "$SMB1_ROM" data/run3416.txt 3305 25 101 3 out 3455
gcc -O3 -march=native -fopenmp -w -o emu/focus emu/focus.c && TY=1 L1=3373 L2=3378 L3=3448 ./emu/focus "$SMB1_ROM" data/run3416.txt 3305 30 1 2 out 3455
```
