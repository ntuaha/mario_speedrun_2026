# Beating Super Mario Bros. from World 2-1: how the ACE happens

[中文](README_zh.md) | [Frame-by-frame memory notes (Chinese)](docs/notes.zh-Hant.md)

In December 2026 a video circulated of the NES game being finished in under 90 seconds. This project recovers the button presses from the video, reproduces the run in an emulator from power-on, and traces the cause instruction by instruction. **It uses only button presses on two controllers. No memory is edited.**

| Video | Content |
|---|---|
| [ace_memory_en.mp4](video/ace_memory_en.mp4) | Live view of the 64-cell list: cells holding a picture show it, the others show their purpose |
| [ace_memory_zh.mp4](video/ace_memory_zh.mp4) | The same with Chinese captions |
| [ace_overview_zh.mp4](video/ace_overview_zh.mp4) | The whole run with controllers, key memory and Chinese captions |

## In short

Too many screen updates overflow the draw list, and a picture of blank sky lands on the vine counter. While erasing 37 vines the game damages a return address, so the CPU starts running coordinates stored in memory. The two controllers then decide where it goes.

What overflows is **not** the enemy slots: there are 6, and at most 5 are used in 2-1.

## 1. The list is almost full

Each frame the game queues screen updates in the 64 cells at `$0300-$033F`: one counter and 63 cells of content. It never checks whether the list is full.

Two fireballs defeat four enemies on the same frame. Four awards of 14 cells each plus 6 for the timer make 62.

![62 cells used](images/1_en.png)

## 2. It overflows

Breaking a brick at that moment adds another entry. Its second byte, `48`, lands on `$0340`, the counter of list 2, so the game thinks 72 cells of list 2 are in use.

![The list overflows](images/2_en.png)

## 3. Blank sky becomes 36 vines

The next column of the level, 26 pictures, should go into list 2. Its start is off by 72 cells, so it covers other data. The picture landing on `$0398` is blank sky, number `24`. `$0398` is the number of vines, and hex `24` is 36.

The column never reaches the screen, which is why half-drawn blocks appear later.

![A level column over other data](images/3_en.png)

## 4. Erasing 37 vines: the ACE

Coin blocks hit at the right times leave the coins' positions at `6C 4A 1F`. Mario then throws a fireball and hits out a real vine, making the count 37.

1. The game erases 37 vines, but the table has 3 entries, so the positions stored after it are read as vine numbers.
2. One of them is the fireball's screen X, exactly `E7` at that moment. The game writes 0 to `$0110 + E7 = $01F7`.
3. `$01F7` is part of a return address on the stack. `$B98F` becomes `$008F`, and the CPU returns to `$0090`, which holds block positions, not code.

![The damaged return address](images/4_en.png)

## 5. The controllers choose the destination

```
$0090: 50 07      BVC $0099
$0099: 6C 4A 1F   JMP ($1F4A)   ; $1F4A mirrors $074A/$074B: the buttons held on both controllers
```

| | Controller 1 | Controller 2 | Jumps to | Result |
|---|---|---|---|---|
| First (TIME 350) | A + Select = `A0` | A + Left = `82` | `$82A0`, the title screen's world select | World 8 |
| Second (TIME 346) | A + B + Select + Right = `E1` | A + Left = `82` | `$82E1`, which adds 1 to the game mode | Victory mode |

The second jump has a different cause. The first erasing also damaged the pointer to the level data, so the game reads RAM as level data. Leftover score positions, `1D DD`, decode to an object number that does not exist, which sends the CPU into the fireball's hitbox. Those values happen to be `JMP $0099`, leading back to the same controller instruction.

With World 8 and victory mode set, the game plays its full ending.

## Verification

| Check | Result |
|---|---|
| Frame-by-frame comparison with the 60 fps video | 7,055 of 7,134 frames identical (pixels within a summed RGB difference of 150 count as equal; bottom 8 lines ignored, ±1 frame allowed) |
| Own emulator core, BizHawk NesHawk, BizHawk QuickerNES | All reach World 8 on frame 5313 and victory mode on frame 5533 |
| Controller 2 not pressed, or one extra fireball thrown | The trick fails |
| Real console | Not tested |

- The ending starts 88.8 seconds after Mario can first be controlled, or 92.1 seconds after power-on.
- The inputs are recovered, not the original author's file. Worlds 1-1 and 1-2 match [TASVideos #1715](https://tasvideos.org/1715M) up to the warp zone.
- Not confirmed: who made the original run, whether an AI found it, and why it pauses for about 0.7 seconds.
- Related public analysis: [Kan18/smb1](https://github.com/Kan18/smb1/blob/main/docs/memory-corruption.md).

## Run it yourself

You need your own ROM (World version, PRG+CHR MD5 `8e3630186e35d477231bf8fd50e54cdd`). It is not included.

```sh
export SMB1_ROM=/path/to/smb1.nes
gcc -O3 -march=native -w -shared -fPIC -o emu/libnes.so emu/lib.c
python3 scripts/control.py                      # the run and control experiments (numpy, pillow)
gcc -O2 -w -o emu/trace emu/trace.c
./emu/trace "$SMB1_ROM" data/final.txt 5312 5313   # the first jump; use 5533 for the second
```

`data/reconstructed.fm2` holds the same inputs. It has not been opened in FCEUX.

Super Mario Bros. is a work of Nintendo. This project is not affiliated with Nintendo.
