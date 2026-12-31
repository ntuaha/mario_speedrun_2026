# Beating Super Mario Bros. from World 2-1: from how the game works to the ACE

[中文](README_zh.md) | [Frame-by-frame memory notes (Chinese)](docs/notes.zh-Hant.md) | [Famicom digital twin: development log (Chinese)](docs/digital-twin-log.zh-Hant.md)

In December 2026 a video circulated of the NES game being finished in under 90 seconds. This project recovers the button presses from the video, reproduces the run in an emulator from power-on, and traces the cause instruction by instruction. **It uses only button presses on two controllers. No memory is edited.**

> **Source.** The mechanism of the first JMP was described first in [Kan18/smb1, "Memory corruption"](https://github.com/Kan18/smb1/blob/main/docs/memory-corruption.md). We had read it before starting. This project adds the recovered inputs, the exact trigger, and the second JMP, without which this run does not reach the ending. See [the comparison](#compared-with-kan18s-description).

> **New, 29 December 2026: neural networks that play from 1-1 to the ending.** This extends [Will Echols](https://echo.ls/smb1-ace/)'s idea, entered through [Mikola Lysenko](https://github.com/mikolalysenko/ratnes)'s exploit, with 13 small networks along the warp route to 8-4: [page and video](https://ntuaha.github.io/mario_speedrun_2026/neural-net/#full), [code](nn/). Tested in emulators only.

> **New, 28 December 2026: a neural network that plays 1-1 by itself.** The idea and the original work are by [Will Echols](https://echo.ls/smb1-ace/); the way in is [Mikola Lysenko](https://github.com/mikolalysenko/ratnes)'s 1-2 exploit. Ours is a rebuild with our own code and weights: [page and video](https://ntuaha.github.io/mario_speedrun_2026/neural-net/), [code](nn/).

> **Update, 27 December 2026: a faster run exists.** Mikola Lysenko's route in [ratnes](https://github.com/mikolalysenko/ratnes) ends inside World 1-2, in 3,416 frames (56.84 s from the first Start press, against 91.40 s for the 2-1 run here). It is explained in [docs/faster-1-2.md](docs/faster-1-2.md) and on [its own page](https://ntuaha.github.io/mario_speedrun_2026/1-2/). The rest of this article is still about the 2-1 run.

**[Project page: short clips and full videos](https://ntuaha.github.io/mario_speedrun_2026/)** | **[Timeline of human and machine speedruns](https://ntuaha.github.io/mario_speedrun_2026/timeline/)**

Made with AI assistance: Claude Code, directed by ntuaha, helped write the tools, trace the CPU, and make the videos and this article. The key results can be rerun with the programs below.

**Videos**

| Video | Content |
|---|---|
| [The simple one (7:52)](https://ntuaha.github.io/mario_speedrun_2026/media/smb_simple_en.mp4), [Chinese](https://ntuaha.github.io/mario_speedrun_2026/media/smb_simple_zh.mp4) | **Start here if you are new.** Made so that children can follow: draw, read the buttons, do the jobs, repeat, and how ACE breaks into that loop |
| [1-2 with other buttons (2:09)](https://ntuaha.github.io/mario_speedrun_2026/media/smb_1-2_other_inputs_en.mp4), [Chinese](https://ntuaha.github.io/mario_speedrun_2026/media/smb_1-2_other_inputs_zh.mp4) | The same way in, but to World 0-1, World F-1 and other odd places instead of the ending |
| [smb_2-1_ace_uncut.mp4](video/smb_2-1_ace_uncut.mp4) | **Just watch the run** (1:56): uncut, game picture and sound only, from power-on to the ending at normal speed. It is an input file replayed in an emulator, not a person playing |
| [smb_1-2_ace_uncut.mp4](video/smb_1-2_ace_uncut.mp4) | **The faster 1-2 run** (1:23), uncut |
| [smb_1-2_explained_en.mp4](video/smb_1-2_explained_en.mp4), [Chinese](video/smb_1-2_explained_zh.mp4) | How the 1-2 run works (8:26), narrated |
| [smb_ace_lesson_en.mp4](video/smb_ace_lesson_en.mp4) | The full lesson (29:32), narrated by an AI-generated voice, in the same order as this page. No programming background needed. The game pauses at each key moment, and the screen always shows where the CPU is and which step of the plan has been reached |
| [smb_ace_lesson_zh.mp4](video/smb_ace_lesson_zh.mp4) | The same in Chinese |
| [ace_explained_en.mp4](video/ace_explained_en.mp4), [Chinese](video/ace_explained_zh.mp4) | The short explainer (11:01), narrated, covering only how the ACE happens |
| [ace_overview_zh.mp4](video/ace_overview_zh.mp4) | The run from power-on to the ending, with controllers and key memory shown (Chinese captions) |

**Contents**: [1 How the game works](#1-how-the-game-works) | [2 A normal World 1-1](#2-a-normal-world-1-1) | [3 History](#3-history) | [4 The plan](#4-the-ace-plan) | [5 The run](#5-the-run) | [6 What else](#6-what-else-could-ace-do) | [7 Finding the inputs](#7-recovering-the-inputs-from-the-video) | [Evidence and rerun](#how-it-is-played)

**In short**: too many screen updates overflow the draw list, and a picture of blank sky lands on the vine counter. While erasing 37 vines the game damages a return address, so the CPU starts running coordinates stored in memory as if they were instructions. The two controllers then decide where it goes.

## 1. How the game works

![Inside the console](images/console_en.png)

- **The CPU** does one instruction at a time. It does whatever it sees and never checks whether it makes sense.
- **The program area (cartridge ROM)** has 32,768 cells. It holds the instructions and cannot be changed.
- **The data area (RAM)** has only 2,048 cells. It holds the current state: where Mario is, which enemies exist. The CPU reads and writes it constantly.

Instructions and data are both just numbers. The CPU cannot tell them apart; it only follows where it is. **ACE (arbitrary code execution) means making the CPU run data as instructions, with the player choosing what it does.**

### 1.1 Instructions

The first number says what to do. The next one or two say which cell to use. Only a few kinds are common:

| Numbers in the cartridge | Name | In plain words | Part in the ACE |
|---|---|---|---|
| `AD FC 06` | LDA | Pick up the number in `$06FC` | |
| `8D 5F 07` | STA | Write it into `$075F`, the world number | Used by the first JMP |
| `EE 70 07` | INC | Add 1 to `$0770`, the game mode | Used by the second JMP |
| `D0 F1` | BNE | If not zero, go back | |
| `20 5C 8E` | JSR | Leave a bookmark, then do the routine at `$8E5C` | |
| `60` | RTS | Done: follow the bookmark back | A ruined bookmark starts the ACE |
| `4C 57 80` | JMP | Go straight to `$8057` | Used by the second JMP |
| `6C 06 00` | JMP ( ) | Read `$0006` first, then go where it says | Lets the controllers pick the target |

How to read these numbers:

- `$` marks an address, like a house number.
- Numbers are hexadecimal. One digit is 0-15, written 0-9 and A-F. `8E` = 8 × 16 + 14 = 142.
- An address takes two cells, **low byte first, so read it from the right**: `5C 8E` is `$8E5C`.

### What JMP is

Normally the CPU reads instructions in order: finish one, read the next address. **JMP makes the CPU go to a given address at once and carry on reading and running instructions from there.**

![JMP](images/jmp_en.png)

| Numbers | Assembly | Meaning |
|---|---|---|
| `4C 99 00` | `JMP $0099` | Go straight to `$0099` |
| `6C 4A 1F` | `JMP ($1F4A)` | Brackets mean read first: read `$1F4A` and `$1F4B`, then use what is there as the destination |
| `50 07` | `BVC $0099` (when placed at `$0090`) | If a condition holds, move ahead 7 cells |

> JMP is not Mario's jump. On this page "jump" always means Mario, and "JMP" always means the CPU.

### 1.2 Memory layout

![How the 2,048 cells are divided](images/memory_en.png)

Yellow marks the cells where things go wrong later. There are no walls between blocks: writing too far lands on the neighbour.

| Address | Normally holds | What happens to it |
|---|---|---|
| `$0340` | Cells used in list 2 | List 1 overflows onto it |
| `$0398` | Vine count | 0 becomes 36 |
| `$01F6-$01F7` | A return address (bookmark) | Ruined; the CPU goes astray |
| `$00E7-$00E8` | Level pointer: where the level is read from | Ends up pointing into the data area |
| `$0090-$009B` | X positions of blocks and coins | Run as instructions |
| `$04C9-$04D0` | Fireball hitbox | Run as instructions the second time |
| `$074A-$074B` | Buttons of both controllers | Become the JMP target |

### 1.3 Screen and objects

![What the screen is made of](images/screen_en.png)

- **The background** (sky, bricks, the text on top) is a mosaic of small pictures. Changing it means putting new pictures in the draw list. The list holds 63 cells per frame. One score award takes 14; one broken brick takes 10.
- **Objects** (moving things) have a fixed number of slots per kind: 6 for enemies and power-ups, 2 fireballs, 2 bricks, 3 vine numbers, 9 bouncing coins.

This ACE is **not** about too many enemies: World 2-1 uses at most 5 of the 6 slots. What overflows is the list, because the game never checks its limit.

### 1.4 The loop: 60 times a second

![What happens in one frame](images/loop_en.png)

The game repeats the same routine about 60 times a second. One pass is a frame:

1. Send the list queued last frame to the screen (2.6%)
2. Sound (1.5%)
3. Read both controllers (1.8%)
4. Timers and scrolling (14.2%)
5. Game logic: Mario, fireballs, enemies, bricks and vine, coins, once each in order (25.2%)
6. Sit at `$8057` until the next frame (54.8%)

The percentages are average times measured in our 1-1 demo. If one frame has too much to do, it runs into the next, **without reading the controllers again**. Both later JMPs happen on such frames.

### 1.5 How buttons become a number the CPU can read

![Player 1 holds A and Select](images/controller_en.png)

A controller has 8 buttons but sends its data on one wire, so they go one at a time:

1. The CPU writes 1 and then 0 to `$4016`, meaning "take a snapshot of the buttons".
2. It reads `$4016` eight times. Each read gives a 0 or a 1, always in the order **A, B, Select, Start, Up, Down, Left, Right**.
3. Each new digit is added on the right. Holding A and Select gives `1010 0000`, which is 128 + 32 = 160, or `A0` in hexadecimal.
4. The result goes into `$06FC`, with a copy at `$074A`.
5. Player 2 works the same way through `$4017`, stored next door at `$06FD` and `$074B`. It is read even if nobody is playing.

`$074A` and `$074B` are neighbours, so together they can be read as **one address**: P1 is the low half, P2 the high half. P1 = `A0` and P2 = `82` (A + Left) make `$82A0`. No normal code reads them that way, until the CPU goes astray.

## 2. A normal World 1-1

First, how buttons, instructions and data work together when nothing is wrong. We recorded this short 1-1 demo separately (`data/demo11.txt`).

![The moment of the jump](images/demo_jump_en.png)

| Action | Cell that changes | Changed by |
|---|---|---|
| Move | Press Right: `$06FC` = 1. Speed `$0057` rises, and is added to position `$0086` every frame | `$B5ED`, `$BF40` |
| Jump | Press A: vertical speed `$009F` becomes `FC`, meaning -4, four pixels up per frame | `$B4F9` |
| Stomp an enemy | Two hitboxes overlap: enemy state `$001E` becomes 4, flattened | `$D9D6` |
| Mushroom | Item slot `$001B` becomes `2E` (number 46, a power-up). Redrawing the block uses the draw list | `$BC4B` |
| Grow | Touch the mushroom: power `$0756` becomes 1, then size `$0754` goes from 1 to 0 | `$D842`, `$B265` |

Everything in the game is an instruction changing a number in a cell. **Change the cell and you change the game.**

## 3. History

**Human speedruns**: who finishes fastest.

| Date | Record | Why it matters |
|---|---|---|
| 2007 | andrewg 5:00.355 | Uses the 4-2 wrong warp and the 8-4 wall jump |
| 2010-12-24 | andrewg 4:59.690 | First under five minutes |
| 2014-2016 | Bullet Bill and flagpole glitches | Skip end-of-level animations |
| 2021-04-07 | Niftski 4:54.948 | First under 4:55 |
| 2026-10-31 | Niftski 4:54.299 | Current record, about two frames from the best TAS under the same rules (4:54.265) |

**TAS (tool-assisted)**: buttons are arranged frame by frame and replayed by an emulator. These are ranked separately from human runs. The 2-1 video belongs to this kind.

- 2011: [HappyLee, 4:54.032](https://tasvideos.org/1715M), a TAS that follows the game's normal path.
- 2014: Super Mario World was turned into Pong and Snake live at AGDQ, [many people's first sight of ACE](https://en.wikipedia.org/wiki/Arbitrary_code_execution).
- 2024: [OnehundredthCoin, 4:52.651](https://tasvideos.org/6012M), which prepares memory in Super Mario Bros. 3 and then swaps in this cartridge with the power on.

**ACE in the first game**

- March 2025: LuigiSidekick's game crashed in The Lost Levels, 8-4, because a seventh object was written outside its slots. It turned out to allow ACE, and sent people back to the first game ([news](https://gonintendo.com/contents/59557-random-glitch-leads-to-the-discovery-of-arbitrary-code-execution-tricks-in-super), [technical notes](https://3.creep.io/smb1/ace/)).
- 2026-03-31: [ACE in the disk version of the first game](https://tasvideos.org/10297S) was submitted, 5:29.957, by threecreepio, OnehundredthCoin, HappyLee, Simplistic6502 and Kosmic.

![The disk-version route](images/route_fds_en.png)

This is the "World -1, restart, then 3-1" route. It enters World -1 and plays through to -3, which only the disk version allows, unlocking level select. On the way it changes one program instruction. It then presses Reset, picks 3-1, and the first power-up to appear runs the changed instruction. The submission page does not explain how the change survives the reset.

| | Disk version, 3-1 | This video: cartridge, 2-1 |
|---|---|---|
| Method | Change the **program**, then run it | Leave the program alone, make the CPU run **data** |
| Reason | The disk version keeps its program in writable memory | A cartridge's program cannot be changed |

Human records are from [Wikipedia](https://en.wikipedia.org/wiki/Super_Mario_Bros._speedrunning).

## 4. The ACE plan

### 4.1 Why it is possible

![Five weak points line up](images/weak_en.png)

No single weak point gives ACE. All five have to connect.

### 4.2 Key instructions and data

| Where | Numbers | What the CPU sees | What it really is |
|---|---|---|---|
| `$0099` | `6C 4A 1F` | `JMP ($1F4A)`: read `$1F4A` first, go where it says | X positions of three coin blocks: 108, 74, 31 |
| `$0090` | `50 07` | `BVC $0099`: move ahead 7 cells | Block X positions: 80, 7 |
| `$04CE` | `4C 99 00` | `JMP $0099`: go straight to `$0099` | Fireball hitbox: 76, 153, then a 0 |
| `$0117` | `1D DD` | Read as level data: object 63, which does not exist | X positions of two score numbers: 29, 221 |
| `$82A0` | program | Set the world from the number at hand | The game's own world select |
| `$82E1` | program | Add 1 to the mode: playing to victory | The game's own code |

How do you "write" numbers into the data area? By where you stand and when you throw. A coin at screen position 108 makes that cell `6C`.

### 4.3 Which cells the controllers change, and why the JMP reads them

![Which cells the controllers change](images/pads_en.png)

1. **Writing.** Every frame the controller code writes twice. Measured on the frame of the first JMP (5312):

   | Instruction | P1 (A + Select) | P2 (A + Left) |
   |---|---|---|
   | `$8E7B`: `STA $06FC,X` | `$06FC` = `A0` | `$06FD` = `82` |
   | `$8E8E`: `STA $074A,X` | `$074A` = `A0` | `$074B` = `82` |

2. **The same cell.** The data area ends at `$07FF`, and later addresses repeat the same cells. `$1F4A` - 3 × 2,048 = `$074A`, so `$1F4A` is the controller cell.
3. **Why it points there.** The player spells `6C 4A 1F` with the positions of three coin blocks. The third cell may be `07`, `0F`, `17` or `1F`; all of them reach the controllers.
4. **Result.** `JMP ($1F4A)` reads `A0 82`, which makes it the same as `JMP $82A0`.

**The CPU does not run the two controller cells.** It only reads an address from them, then goes to that address. The controllers change the destination, not any program.

### 4.4 Where JMP ($1F4A) can go

Two controllers give 65,536 combinations, each naming one address. We tried them all on the frame of the first JMP:

![Where the JMP can go](images/targets_en.png)

| Does P1 hold B? | Combinations | Result |
|---|---|---|
| Yes | 32,768 | An extra fireball appears, the return address is not damaged, and **the JMP never happens** |
| No | 32,768 | The JMP happens: the game carries on in 9,301 (28%), hangs in 17,246 (53%), and the CPU stops in 6,221 (19%) |

| Destination | P2 range | Game carries on |
|---|---|---|
| Data area and its repeats, `$0000-$1FFF` | `00-1F` | 0 |
| Picture chip, `$2000-$3FFF` | `20-3F` | 0 |
| Almost nothing there, `$4000-$7FFF` | `40-7F` | 5,170 (may differ on a real console) |
| Program area, `$8000-$FFFF` | `80-FF` (P2 holds A) | 4,131 |

- **First JMP, to get World 8:** only `$82A0` and `$829E` work.
- **Second JMP, to get victory:** in a separate test of all 65,536 (`emu/second.c`), only 18 addresses work. They include `$82E1`, used here, and `$DE0E`, the game's own "touched the axe" code.

### 4.5 Eight steps

![Eight steps](images/plan_en.png)

Two JMPs are needed because victory mode plays the ending of the *current* world, and only World 8 has the real one.

### 4.6 Why World 2-1

We let the game decode the maps of all 32 levels (`emu/levels.c`, which selects levels directly for scanning) and checked three conditions:

| Level | 1. Vine block | 2. Enemies near a usable brick (need 4) | 3. Can the second JMP reach the score numbers? |
|---|---|---|---|
| **2-1** | Yes, column 83 | **6** | Yes (offset 72) |
| 3-1 | Yes, column 131 | 3 | No: needs offset 245+, the level has 114 |
| 4-2 | Yes, column 64 | 1 | Yes |
| 5-2 | Yes, column 85 | 1 | No: needs 124+, the level has 112 |
| 6-2 | Yes, column 81 | 3 | Yes |
| Others | None | - | The first JMP cannot begin |

- The brick's position matters too. The number landing on `$0340` must be 58-87 for blank sky to hit the vine count. World 2-1 uses 72.
- 2-1 is also the quickest to reach: the warp zone in 1-2 leads straight to World 2.

**What this shows: with this exact recipe, only 2-1 meets all three conditions.** Another way to fill the list might open other levels; we have not ruled that out. Enemy counts come from the level layouts, not from playing them.

## 5. The run

In this part of the video two things stay on screen: **where the CPU is** (normally the program area, but the data area when things go wrong) and **which of the eight steps has been reached**.

### Steps 1-2: the list is almost full

Mario gets the fire flower. Two fireballs then defeat four enemies on the same frame. Four awards of 14 cells each plus 6 for the timer make 62. List 1 is `$0300-$033F`: one counter and 63 cells of content.

![62 cells used](images/1_en.png)

### Step 3: it overflows

Breaking a brick at that moment adds another entry. Its second byte, `48` (72), lands on `$0340`, so the game thinks 72 cells of list 2 are in use.

![The list overflows](images/2_en.png)

### Step 4: blank sky becomes 36 vines

The next column of the level, 26 pictures, should go into list 2. Its start is off by 72 cells, so it covers other data. The picture landing on `$0398` is blank sky, number `24`, which is 36. The column never reaches the screen, which is why half-drawn blocks appear later.

![A level column over other data](images/3_en.png)

### Steps 5-6: put the numbers in place

Two more defeated enemies leave `1D DD`. Three coin blocks leave `6C 4A 1F`.

### What the pause is

On frame 5,248 the picture stops for 0.75 seconds. **It is the game's own pause, not an edit:**

- Pressing Start makes the code at `$81C2` change `$0776` from `00` to `81`, which means paused.
- The original video holds the same picture for exactly 45 frames here, matching the game's 45, with the game's pause sound before and after.

Does it matter? We removed the pause, or changed its length, and ran everything again (`emu/pause.c`):

| Pause length | Result |
|---|---|
| None | The first JMP still works and gives World 8, but then the game hangs. No ending, in BizHawk NesHawk either |
| 1-44 frames | Not possible: after Start the game counts down before accepting Start again |
| 45-300 frames | 252 of 256 lengths reach the ending |

The reason is two numbers the pause leaves in `$0776` and `$0777`. Setting just those two cells by hand, without a pause, also reaches the ending. Without them the game sits at `$8150`, waiting for a screen signal that never comes. We did not trace, instruction by instruction, why they avoid the hang. Whether the author paused for this reason is a guess; 45 frames is, however, the shortest pause possible.

### Step 7: the first JMP, World 8

Mario throws a fireball and hits out a real vine, making the count 37.

1. The game erases 37 vines, but the table has 3 entries, so the positions stored after it are read as vine numbers.
2. One of them is the fireball's screen X, exactly `E7` (231) at that moment. The game writes 0 to `$0110 + E7 = $01F7`.
3. `$01F7` is part of a bookmark. `$B98F` becomes `$008F`, and the CPU returns to `$0090`, which holds block positions, not code.
4. The CPU runs `50 07` (`BVC $0099`), which moves it to `$0099`, then `6C 4A 1F` (`JMP ($1F4A)`), which sends it where the two controllers say.

![The damaged return address](images/4_en.png)

Erasing 37 vines takes so long that the frame does not finish. It runs into the next one without reading the controllers again, so the buttons held on frame 5312 are the ones used.

Why World 8? The CPU is still holding the fireball's 231. The world select keeps only the remainder after dividing by 8, which is 7. Worlds are numbered from 0, so 7 is World 8.

### Step 8: the second JMP, victory

The first erasing also damaged the level pointer, so the game now reads the data area as level data. `1D DD` decodes to an object number that does not exist, which sends the CPU into the fireball's hitbox. Those values happen to be `JMP $0099`, leading back to the same `JMP ($1F4A)`.

![The fireball hitbox run as instructions](images/5_en.png)

| | Controller 1 | Controller 2 | JMP to | Result |
|---|---|---|---|---|
| First (TIME 350) | A + Select = `A0` | A + Left = `82` | `$82A0`, the title screen's world select | World 8 |
| Second (TIME 346) | A + B + Select + Right = `E1` | A + Left = `82` | `$82E1`, which adds 1 to the game mode | Victory mode |

With World 8 and victory mode set, the game plays its full ending.

### Challenge: impossible scenes instead of the ending

The controllers pick the destination, so it need not be the ending. We stopped at the first JMP and tried all 256 × 256 = **65,536** button combinations, running each for 4 seconds (see [4.4](#44-where-jmp-1f4a-can-go)):

- The JMP happens in 32,768 of them. In 9,301 of those (28%) the game carries on.
- They give 126 different screens, 69 of which can be pressed on an ordinary D-pad.

![Five impossible scenes](images/impossible_en.png)

| Scene | Controller 1 | Controller 2 | JMP to | What happens | Ordinary pad |
|---|---|---|---|---|---|
| World 129 | A + Select + Down | A + Left | `$82A4` | Skips the start of the world select, leaving 128 as the world | Yes |
| 2-1 at night | A + Start + Right | A + Down + Right | `$8591` | Loads the underground colours | Yes |
| Into the clouds | Start + Left | A + Select + Start + Left | `$B212` | Reloads the area: the bonus sky the vine leads to | Yes |
| 2-1 in ice | A + Start + all four directions | A + Down + Left | `$869F` | Rewrites the text on top and sets the cloud colours with it | No: Left + Right |
| Bowser's flames | Select + Up | A + B + Down + Left + Right | `$C728` | Places a group of enemies, but with number 21 | No: Left + Right |

These five look the same in our emulator and in BizHawk NesHawk (compared by eye). A sixth candidate differed between the two, so we left it out. "Yes" means only that the combination can be pressed; it must still land on the exact frame. The inputs are in `data/weird/`.

## 6. What else could ACE do?

| Status | What |
|---|---|
| **Already done** (other games, other bugs) | Super Mario World turned into Pong and Snake; [Super Mario Bros. 3 reaching its ending about 0.2 seconds after power-on](https://tasvideos.org/4567M) |
| **Measured here** | Play the ending, change the world number, change colours, switch areas, place enemies. Each JMP only goes to code the game already has |
| **Prediction, not tested** | Keep the CPU reading the controllers and use them as a typewriter: two numbers per frame, about 120 per second, enough to enter a small program. That could change gravity, build new levels, allow two players at once, or make a small game |
| **Not possible** (cartridge) | Drawing pictures that are not in the cartridge (they can only be rearranged and recoloured), using more than 2,048 cells of data, or keeping changes after power-off |

### Could a person press this?

With these exact inputs, almost certainly not. From entering 2-1 to the ending is 26.6 seconds with 324 presses and releases. `emu/jitter.c` shifts their timing in the emulator:

| Test | Result |
|---|---|
| Move one press or release by 1 frame (1/60 s) | 195 fail both early and late; 91 fail in one direction; 38 tolerate both |
| Random error on all of them, standard deviation 0.2 frames (3.3 ms) | 95 of 2,000 tries succeed |
| Standard deviation 0.3 frames (5.0 ms) or more | 0 of 2,000 |

This only measures copying these exact inputs. A more forgiving route designed for people may exist; we have not looked for one.

## 7. Recovering the inputs from the video

The author published no input file; we only had the video. So each picture of the video is the answer key, and a computer tries buttons in an emulator to find the closest match (`emu/match.c`).

![The search](images/search_en.png)

Every frame repeats four steps:

1. **Try**: from each state kept so far, try 24 button choices (directions combined with A and B).
2. **Merge**: keep only one of identical results.
3. **Compare**: count the pixels that differ from that picture of the video.
4. **Keep the best**: 400 to 50,000 of them, then go on to the next frame.

This is called beam search. Many must be kept because Mario's position has a part finer than one pixel, which the screen does not show. Two choices that look the same now may differ dozens of frames later.

| Problem | What we did |
|---|---|
| The video runs at 30 or 60 fps, the game at 60.0988 | Line them up first: frame = 33 + 1.00165 × video picture (60 fps copy) |
| Slower than the video from the start | Allow Left + Right together, which only tools can press |
| All look alike and the right one drops out | A small penalty per button change, and keep more |
| Stuck where four enemies fall at once | Switch to a clearer 60 fps copy and continue from the previous part |
| Controller 2 is invisible on screen | **Not found by comparing pictures.** We worked back from the result: only 2 addresses give World 8 |

- Worlds 1-1 and 1-2 match the public [TASVideos #1715](https://tasvideos.org/1715M) and were reused; the search starts just before 2-1.
- Replayed from power-on, 7,055 of 7,134 pictures match the video.
- These inputs give the same pictures; they are not the original file. Presses that do not show may differ from the author's.

## How it is played

Seconds are counted from the moment Mario can first be controlled.

| Seconds | TIME | Frame | Action | Why |
|---|---|---|---|---|
| 0-58.7 | | 195-3725 | Play 1-1 and 1-2, take the warp zone pipe to World 2 | |
| 65.6, 71.0 | 392, 381 | 4139, 4461 | Take the mushroom, then the fire flower | Fireballs are needed |
| 75.7 | 372 | 4745, 4747 | Throw two fireballs to the left; four enemies fall on frame 4751 | Four score updates land in one list |
| 75.8 | 372 | 4753 | Jump and break the brick overhead (hit on frame 4758) | The list overflows; 36 vines |
| 78.0, 79.9 | 366, 361 | 4883, 4997 | Defeat two more enemies at exact screen positions | Leaves `1D DD` for the second JMP |
| 81.3-82.2 | 358-356 | 5084-5134 | Hit three coin blocks | Leaves `6C 4A 1F` |
| 83.7 | 352 | 5228 | Throw a fireball to the right | It must be at X = `E7` later |
| 84.1-84.8 | 351 | 5248-5293 | Pause with Start | [Without it the game hangs before the second JMP](#what-the-pause-is) |
| 85.1 | 350 | 5307 | Jump into the vine block (hit on frame 5312) | 37 vines are erased |
| **85.1** | 350 | **5312** | **P1: A + Select. P2: A + Left** | **First JMP: World 8** |
| 85.2-88.7 | 350-346 | 5314-5529 | Walk right, throw fireballs, jump | A fireball's hitbox must spell `JMP $0099` |
| **88.8** | 346 | **5530-5533** | **P1: A + B + Select + Right. P2: A + Left** | **Second JMP: victory mode** |

These presses must land on exact frames, so this is a tool-assisted run. We have not tried it by hand; see [Could a person press this?](#could-a-person-press-this) for a simulation.

## Compared with Kan18's description

[The document](https://github.com/Kan18/smb1/blob/main/docs/memory-corruption.md) explains the overflow, the 36 vines, the return to `$0090` and the first controller JMP to World 8. Our trace agrees with all of that. It includes no input file, and it describes the ending of its run differently from what we find in this video:

| | Kan18's document | This video, as reproduced here |
|---|---|---|
| Erased return address | "One of them erases the high byte" | The one that does it is the fireball's screen X, `E7` |
| Coin instruction | `6C 4A 17` | `6C 4A 1F` (same effect: both read the controllers) |
| Controller 2 | "using one frame of controller 2" | Needed twice: frame 5312 and again at 5530-5533 |
| Reaching the ending | Score numbers are read "as an axe, he touches it in 2-1" | The score numbers `1D DD` cause a second JMP, which sets victory mode |
| Frame of the ending | 5,797 | 5,533 |

The document says two such runs exist, so it may describe a different version. We have not seen that run's inputs.

**The first JMP alone is not enough here.** With the second set of presses removed from our inputs, the game stays in World 8 and never enters the ending.

### Check it in the FM2

The presses are in [`data/reconstructed.fm2`](data/reconstructed.fm2). Rows count from 0, and row *n* is on line *n* + 13 of the file. The columns are `RLDUTSBA` (T = Start, S = Select) for controller 1, then controller 2.

| Row | Line | FM2 | What it does |
|---|---|---|---|
| 4745, 4747 | 4758, 4760 | `\|0\|RL....B.\|........\|\|`, `\|0\|.L....B.\|........\|\|` | Two fireballs that defeat four enemies together |
| 4753 | 4766 | `\|0\|.......A\|........\|\|` | Jump that breaks the brick and overflows the list |
| 5307 | 5320 | `\|0\|.......A\|........\|\|` | Jump into the vine block |
| **5312** | 5325 | `\|0\|.....S.A\|.L.....A\|\|` | First JMP: `$82A0`, World 8 |
| **5530-5533** | 5543-5546 | `\|0\|R....SBA\|.L.....A\|\|` | Second JMP: `$82E1`, victory mode |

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

So this run ends through a second JMP, not by touching an axe. BizHawk NesHawk hits the same addresses on the same frames ([log](data/neshawk_verify.log)).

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
- Not confirmed: who made the original run, whether an AI found it, and what the author meant by the pause.

## Run it yourself

You need your own ROM (World version, PRG+CHR MD5 `8e3630186e35d477231bf8fd50e54cdd`). It is not included.

```sh
export SMB1_ROM=/path/to/smb1.nes
gcc -O3 -march=native -w -shared -fPIC -o emu/libnes.so emu/lib.c
python3 scripts/control.py                      # the run and control experiments (numpy, pillow)
gcc -O2 -w -o emu/trace emu/trace.c
./emu/trace "$SMB1_ROM" data/final.txt 5312 5313   # the first JMP; use 5533 for the second
```

Other measurements:

```sh
# what one frame does, controller reads
gcc -O2 -w -o emu/frame emu/frame.c -lm && ./emu/frame "$SMB1_ROM" data/demo11.txt 300
# which instruction changed a cell
gcc -O2 -w -o emu/writers emu/writers.c && ./emu/writers "$SMB1_ROM" data/demo11.txt 217 957 9f 1e 756
# why 2-1
gcc -O3 -w -o emu/levels emu/levels.c && ./emu/levels "$SMB1_ROM" > levels.txt && python3 scripts/why21.py levels.txt
# all 65,536 button pairs
gcc -O3 -march=native -fopenmp -w -o emu/weird emu/weird.c && ./emu/weird "$SMB1_ROM" data/final.txt 5312 240 > weird.tsv && python3 scripts/targets.py weird.tsv
# narration (needs qwen-tts, faster-whisper, pypinyin, opencc-python-reimplemented and a GPU): list the captions with NARRATION_LIST=file,
# turn them into speech with scripts/spoken.py and scripts/tts.py, then render with NARRATION=folder
# which addresses work for the second JMP
gcc -O3 -march=native -fopenmp -w -o emu/second emu/second.c && ./emu/second "$SMB1_ROM" data/final.txt
# what the pause does
gcc -O3 -march=native -fopenmp -w -o emu/pause emu/pause.c && ./emu/pause "$SMB1_ROM" data/final.txt
# could a person press this
gcc -O3 -march=native -fopenmp -w -o emu/jitter emu/jitter.c -lm && ./emu/jitter "$SMB1_ROM" data/final.txt 3934 2000
```

`data/reconstructed.fm2` holds the same inputs. It has not been opened in FCEUX.

Super Mario Bros. is a work of Nintendo. This project is not affiliated with Nintendo.
