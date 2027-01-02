# Arduino 接小天才：針腳、麵包板、電壓、檢測

**狀態（2027-01-01）：六條線都接上真機，1P、2P 的按鍵都送得進去。** 1P 在選單和瑪利歐都試過；2P 靠速通最後幾幀確認：那裡的指令有一半由 2P 送，實機的結果和模擬器一致。選單每秒讀手把約 120 次，遊戲約 60 次，每次 8 下 Clock（所以在選單用 `listen`，50–70 那項會說不對）。

| 圖 | 內容 |
|---|---|
| [uno](svg/uno_zh.svg) | Uno 用到哪幾支腳 |
| [port](svg/port_zh.svg) | 主機 15 根針，哪些量過 |
| [ports](svg/ports_zh.svg) | 1P、2P 插孔分開畫：每條線插哪一根針，怎麼確認左右沒反 |
| [breadboard](svg/breadboard_zh.svg) | 麵包板孔位與接線順序 |
| [voltage](svg/voltage_zh.svg) | 哪裡是幾伏特 |
| [measure](svg/measure_zh.svg) | 用電表確認 1 號針是 GND |
| [four](svg/four_zh.svg) | 第一次接主機的 4 條線，照實際麵包板的顏色和排號 |
| [six](svg/six_zh.svg) | 6 條線全部接上主機，照實際麵包板的顏色和排號 |
| [check](svg/check_zh.svg) | 接線檢查四關 |
| [sfc](svg/sfc_zh.svg) | 超級任天堂 7 針插座的接法。還沒在真機試過 |

接線教學網頁由 `page.py` 產生：https://ntuaha.github.io/mario_speedrun_2026/zh/wiring/

英文版把 `_zh` 換成 `_en`。針腳只寫在 [pins.json](pins.json)，圖和檢測程式都讀它。改了之後重畫：

```bash
python3 rig/arduino/draw.py
```

- 網站用 `svg/`。
- 影片用 `out/wiring/`（3840×2160，不進 git）：`*_clear.png` 背景透明、文字有白邊；`breadboard_step0`–`6` 每張多一條線。

## 量過的和還沒量的

- 量過：15 號針對 1 號針 4.85 V。
- 還沒確認：1 號針是不是 GND（導通檔沒嗶聲，讀值約 200）；變壓器的電壓與極性。
- 照片確認：Uno 是 Genuino UNO（可拆的 ATmega328P、16 MHz，等於 R3）；麵包板 830 孔；機身印 JOYSTICK-2 的是 2P 孔。
- 先前討論裡的 D2＝CLOCK、D3＝LATCH、D4＝DATA **不要用**。韌體 [pad.c](pad.c) 是 D2＝Latch、D3＝1P Clock、D6＝1P Data、D8＝2P Clock、D7＝2P Data。
- Uno 和擷取卡都插在同一台 Mac 時，主機的 GND 經過 AV 線已經和 Uno 的 GND 相通。所以 1 號針沒確認是 GND 之前不要接 ①，接錯等於短路。

## 用鍵盤玩真機

```bash
rig/native/target/release/mario-view --pad
```

左邊是實機畫面，鍵盤的按鍵經過 `keys.py` 和 Uno 進主機；按鍵表在視窗下方。任何卡帶都能用。主機有在讀手把才會送；視窗關掉、切到別的視窗，或主機關機時，按鍵都會放開。沒有硬體時用 `python3 rig/arduino/test_keys.py` 測試。

### 用 PS5 手把

同一個指令，手把連上 Mac 就能用，鍵盤照樣有效。**程式用假手把和假 Uno 測過，還沒用真的 PS5 手把和真機試過。**

1. 手把關著，同時按住 Create 和 PS 鍵，直到燈條快速閃。
2. 在 Mac 的「系統設定 → 藍牙」連接 DualSense。也可以用 USB 線接。
3. 執行上面的指令。視窗裡「1P 手把」右邊會出現「鍵盤＋PS5 手把」。

| 遊戲 | PS5 手把 |
|---|---|
| 方向 | 十字鍵或左搖桿 |
| A（跳） | ✕ 或 ○ |
| B（跑） | □ 或 △ |
| Select | Create |
| Start | Options |

- 第一支手把是 1P，第二支是 2P。macOS 認得的其他手把也可以。
- 手把斷線，或切到別的視窗，按鍵會全部放開。
- 先在 `--play`（下一節）按按看，不用主機。測試：在 `rig/native` 執行 `cargo test --release`。

## 接線前先用模擬器看

```bash
rig/native/target/release/mario-view --play
```

不用主機和擷取卡。鍵盤的按鍵經過畫面上的六條線進到模擬器；按 1–6 拔掉或插回那條線，7 把 1P、2P 對調，0 重新開機。缺線的結果是照 `pad.c` 推出來的，不是實機量到的。

- `--wires 1234`：一開始只插這幾條；加 `7` 表示對調。`--script data/final.txt`：照檔案自動玩。
- 另開 `check_wiring.py watch`，右下角會顯示真的 Uno 的狀態。

## 檢測

插拔線時主機關掉、USB 拔掉。前兩關用電表，照 check 圖。後兩關：

```bash
python3 rig/arduino/check_wiring.py board
```
```bash
python3 rig/arduino/check_wiring.py quiet
```
```bash
python3 rig/arduino/check_wiring.py listen
```
```bash
python3 rig/arduino/check_wiring.py press 1P Select
```

- `board`：Uno 有回應、韌體正確。`quiet`：主機關著，不該有訊號。`listen`：主機開著、停在瑪利歐標題畫面。`press`：⑤⑥ 接好後按一下；「聽」沒過就不會按。
- 前三個不會對主機送電。狀態同時送到[對照視窗](../README.md)（UDP 8766）。
- 韌體要先燒進 Uno，不需要 avrdude：`python3 rig/arduino/flash.py write`（會讀回來核對）。原本的內容先用 `flash.py read 檔名.hex` 備份。測試：`test_flash.py`。
- 這台 MacBook 經過 AMACHINE Hub 看不到 Uno，直接插 Mac 就可以（2027-01-01）。
- 測試檢測程式本身：`python3 rig/arduino/test_check.py`

## 播放按鍵清單

```bash
python3 rig/arduino/run.py 清單.pads
```

輸入 `tap Start`、`hold Right+B 60`、`wait 30`、`run 15`（在讀取次數除以 21 餘 15 時開始播清單）、`stop`、`quit`。

從標題起跑前，主機要先關過電源：破關一次後會進第二輪，敵人不同，清單就不能用。

## 韌體改過的地方

`pad.c` 和 `rig.py` 來自遠端的 `console_rig`。`pad.c` 修了一個錯：1P 的第一下 Clock 會被漏掉，按鍵全部晚一格（經過見[開發日誌](../../docs/digital-twin-log.zh-Hant.md)）。

- `pad_v1.hex`：原本的韌體。
- `patch_pad.py`：改 5 個字，產生 `pad.hex`。`pad.hex` 是現在燒在 Uno 裡的版本。

### 從遊戲開機的第一次讀取開始播

有些清單（例如 32 關全破的紀錄）從遊戲開機算起，差一次讀取就會失敗。先在 `--commands` 檔寫 `boot`，再於選單按 Start。`run.py` 認得遊戲啟動的樣子（讀 1 次、停約 50 毫秒、再每幀 1 次），把清單第 0 筆對到遊戲的第一次讀取。測試：`python3 rig/arduino/test_boot.py`。實機 2027-01-01 第一次就成功；2027-01-02 用 `data/full_32_levels_multicart.txt` 從 1-1 走到公主，32 關全破。
