# Beating Super Mario Bros. from World 2-1: how the ACE happens

[中文](README_zh.md) | [Frame-by-frame memory notes (Chinese)](docs/notes.zh-Hant.md)

In December 2026 a video circulated of the NES game being finished in under 90 seconds. This project recovers the button presses from the video, reproduces the run in an emulator from power-on, and traces the cause instruction by instruction. **It uses only button presses on two controllers. No memory is edited.**

> **Source.** The mechanism of the first jump was described first in [Kan18/smb1, "Memory corruption"](https://github.com/Kan18/smb1/blob/main/docs/memory-corruption.md). We had read it before starting. This project adds the recovered inputs, the exact trigger, and the second jump, without which this run does not reach the ending. See [the comparison](#compared-with-kan18s-description).

| Video | Content |
|---|---|
| [ace_explained_en.mp4](video/ace_explained_en.mp4) | Start here (7:30). No programming background needed: it first explains addresses, pointers and instructions, then pauses the game at each key moment. Blue shows data being read or written, red shows where the CPU runs |
| [ace_explained_zh.mp4](video/ace_explained_zh.mp4) | The same with Chinese captions |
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

## How it is played

Seconds are counted from the moment Mario can first be controlled.

| Seconds | TIME | Frame | Action | Why |
|---|---|---|---|---|
| 0-58.7 | | 195-3725 | Play 1-1 and 1-2, take the warp zone pipe to World 2 | |
| 65.6, 71.0 | 392, 381 | 4139, 4461 | Take the mushroom, then the fire flower | Fireballs are needed |
| 75.7 | 372 | 4745, 4747 | Throw two fireballs to the left; four enemies fall on frame 4751 | Four score updates land in one list |
| 75.8 | 372 | 4753 | Jump and break the brick overhead (hit on frame 4758) | The list overflows; 36 vines |
| 78.0, 79.9 | 366, 361 | 4883, 4997 | Defeat two more enemies at exact screen positions | Leaves `1D DD` for the second jump |
| 81.3-82.2 | 358-356 | 5084-5134 | Hit three coin blocks | Leaves `6C 4A 1F` |
| 83.7 | 352 | 5228 | Throw a fireball to the right | It must be at X = `E7` later |
| 84.1-84.8 | 351 | 5248-5293 | Pause with Start | Purpose not confirmed |
| 85.1 | 350 | 5307 | Jump into the vine block (hit on frame 5312) | 37 vines are erased |
| **85.1** | 350 | **5312** | **P1: A + Select. P2: A + Left** | **First jump: World 8** |
| 85.2-88.7 | 350-346 | 5314-5529 | Walk right, throw fireballs, jump | A fireball's hitbox must spell `JMP $0099` |
| **88.8** | 346 | **5530-5533** | **P1: A + B + Select + Right. P2: A + Left** | **Second jump: victory mode** |

These presses must land on exact frames, so this is a tool-assisted run. We have not tried it by hand.

## Compared with Kan18's description

[The document](https://github.com/Kan18/smb1/blob/main/docs/memory-corruption.md) explains the overflow, the 36 vines, the return to `$0090` and the first controller jump to World 8. Our trace agrees with all of that. It includes no input file, and it describes the ending of its run differently from what we find in this video:

| | Kan18's document | This video, as reproduced here |
|---|---|---|
| Erased return address | "One of them erases the high byte" | The one that does it is the fireball's screen X, `E7` |
| Coin instruction | `6C 4A 17` | `6C 4A 1F` (same effect: both read the controllers) |
| Controller 2 | "using one frame of controller 2" | Needed twice: frame 5312 and again at 5530-5533 |
| Reaching the ending | Score numbers are read "as an axe, he touches it in 2-1" | The score numbers `1D DD` cause a second controller jump, which sets victory mode |
| Frame of the ending | 5,797 | 5,533 |

The document says two such runs exist, so it may describe a different version. We have not seen that run's inputs.

**The first jump alone is not enough here.** With the second set of presses removed from our inputs, the game stays in World 8 and never enters the ending.

### Check it in the FM2

The presses are in [`data/reconstructed.fm2`](data/reconstructed.fm2). Rows count from 0, and row *n* is on line *n* + 13 of the file. The columns are `RLDUTSBA` (T = Start, S = Select) for controller 1, then controller 2.

| Row | Line | FM2 | What it does |
|---|---|---|---|
| 4745, 4747 | 4758, 4760 | `\|0\|RL....B.\|........\|\|`, `\|0\|.L....B.\|........\|\|` | Two fireballs that defeat four enemies together |
| 4753 | 4766 | `\|0\|.......A\|........\|\|` | Jump that breaks the brick and overflows the list |
| 5307 | 5320 | `\|0\|.......A\|........\|\|` | Jump into the vine block |
| **5312** | 5325 | `\|0\|.....S.A\|.L.....A\|\|` | First jump: `$82A0`, World 8 |
| **5530-5533** | 5543-5546 | `\|0\|R....SBA\|.L.....A\|\|` | Second jump: `$82E1`, victory mode |

| Change to the FM2 | Result |
|---|---|
| None | World 8 on frame 5313, victory mode on 5533 |
| Row 5312 without controller 2 | Stays in World 2 |
| Rows 5530-5533 without controller 2 | Stays in World 8, no ending |
| Rows 5530-5533 with no buttons | World 8, then the CPU crashes |

```sh
gcc -O3 -march=native -w -o emu/play emu/play.c
./emu/play "$SMB1_ROM" data/reconstructed.fm2 2   # set SMB1_ROM first, see below
```

## Proof that these inputs reach the ending

![The ending in BizHawk NesHawk](images/ending_neshawk.png)

*BizHawk NesHawk playing the same inputs: the ending over World 2-1 terrain.*

`emu/proof.c` records every write to the world and mode, every instruction run from RAM, and every use of the game's own axe routine:

```
frame 5313: CPU runs RAM at $0090: 50 07 E2
frame 5313: CPU runs RAM at $0099: 6C 4A 1F
frame 5313: $075F 01 -> 07, written by $830E      World 8
frame 5533: CPU runs RAM at $04C9: 86 08 8E
frame 5533: CPU runs RAM at $04CB: 8E 44 91
frame 5533: CPU runs RAM at $04CE: 4C 99 00
frame 5533: CPU runs RAM at $0099: 6C 4A 1F
frame 5533: $0770 01 -> 02, written by $82F2      victory
axe routine executions in the whole run: 0
```

| | Axe routine `$DE0E` | Victory mode written by |
|---|---|---|
| These inputs | 0 times | `$82F2`, reached through the controllers |
| Normal finish, [TASVideos #1715](https://tasvideos.org/1715M) (control) | once, on frame 17,866 | `$DE15`, the axe routine |

So this run ends through a second controller jump, not by touching an axe. BizHawk NesHawk hits the same addresses on the same frames ([log](data/neshawk_verify.log)).

**What this does not show:** that the run described by Kan18 fails. Its inputs are not public, so we cannot test it. What we can offer is a complete input file that anyone can replay.

```sh
gcc -O2 -w -o emu/proof emu/proof.c
./emu/proof "$SMB1_ROM" data/final.txt
```

## Verification

| Check | Result |
|---|---|
| Frame-by-frame comparison with the 60 fps video | 7,055 of 7,134 frames identical (pixels within a summed RGB difference of 150 count as equal; bottom 8 lines ignored, ±1 frame allowed) |
| Own emulator core, BizHawk NesHawk, BizHawk QuickerNES | All reach World 8 on frame 5313 and victory mode on frame 5533 |
| Controller 2 not pressed, or one extra fireball thrown | The trick fails |
| Real NES console | Not tested yet. Verified only in emulators |

- The ending starts 88.8 seconds after Mario can first be controlled, or 92.1 seconds after power-on.
- The inputs are recovered, not the original author's file. Worlds 1-1 and 1-2 match [TASVideos #1715](https://tasvideos.org/1715M) up to the warp zone.
- Not confirmed: who made the original run, whether an AI found it, and why it pauses for about 0.7 seconds.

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
