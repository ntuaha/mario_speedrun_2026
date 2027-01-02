# 手把擴充板：插在 Uno 上，取代麵包板

**這塊板子還沒有做出來，也沒有在真機上試過。** 現在有的是設計檔。電路和已在真機上成功的麵包板相同，韌體不用改、不用重燒。

![擴充板](view.png)

- [電路圖](pad_shield.pdf)、[正面](top.png)、[背面](bottom.png)
- 送廠打板：上傳 [pad_shield-gerber.zip](pad_shield-gerber.zip)，選 2 層、厚 1.6 mm，其他照預設
- 零件：[parts.csv](parts.csv)
- 用 KiCad 10 修改：打開 `pad_shield.kicad_pro`

## 三條規則

1. **主機開著時，Uno 一定要有電。** 先插 Uno 的 USB，再開主機；收的時候先關主機，再拔 USB。板上沒有保護晶片。
2. **主機的 +5V 不接。** 做線時把那條剪短，包好絕緣，不要裝進插頭。板上第 5 針沒有連到任何地方。
3. **插拔線時，主機關掉、USB 拔掉。**

## 線怎麼接

1P、2P 兩條線做法一樣。XH 插頭的第 1 針對到板上標 `GND` 的那一針。

| XH 插頭 | 訊號 | 小天才 15 針 | 超級任天堂 7 針（還沒試過） |
|---|---|---|---|
| 1 | GND | 1 | 7 |
| 2 | Latch | 12 | 3 |
| 3 | Clock | 9 | 2 |
| 4 | Data | 8 | 4 |
| 5 | 空著 | 15（+5V，剪掉） | 1（+5V，剪掉） |

- 2P 的 Latch 在板上沒有接，和麵包板一樣，因為 Uno 只聽 1P 的 Latch。所以 2P 那條線可以不裝第 2 針。
- 和麵包板唯一的不同：2P 的線也接 GND。
- 1P、2P 插反不會短路，只是不會動。
- **不要相信線的顏色。** 每條線都用電表蜂鳴檔，從插頭的孔量到線尾，確認是幾號再裝。
- 針號來源：NESdev 的 [15 針](https://www.nesdev.org/wiki/Controller_port_pinout)、[7 針](https://snes.nesdev.org/wiki/Controller_connector)。15 針的已在這台 IQ-2000 上用麵包板試過。
- 兩台主機不要同時接。

### 主機端插頭

這台主機的插孔很深。有人回報，一般 DA-15 母頭插不到底。下面三種**都還沒在這台 IQ-2000 上試過**，先買一條試插，再做第二條。

| 選擇 | 說明 |
|---|---|
| 剪副廠 15 針手把的線 | 最穩，原本就是插這種孔的 |
| [console5 的 DA-15 母頭線](https://console5.com/store/neo-geo-aes-atari-5200-pc-controller-joystick-repair-project-cables-4-1-2m.html) | 15 條線都拉出來，賣家寫可用在紅白機前方插孔 |
| [FamiCoun 3D 列印插頭](https://www.pcbway.com/project/shareproject/_FamiCoun_Famicom_Front_Expansion_NES_SNES_Controller_Adapter_73b9e884.html) | 自己印外殼、裝母針。授權 CC BY-SA |

## 焊接順序

1. R1–R5（1 kΩ）、R6（10 kΩ）。電阻沒有方向。
2. 排針：短的那端從**背面**往上穿，在正面焊。先把排針插在 Uno 上，再把板子套上去焊，針才會直。焊的時候 Uno 不要接電。
3. J1、J2 插座，開口朝板子外面。
4. 背面的腳剪到 2 mm 以下。下面就是 Uno 的晶片和針腳，太長會碰到。

## 電表檢查

**第一關：只量板子。** 不要插在 Uno 上，線也不要插。

| 量哪裡 | 檔位 | 應該是 |
|---|---|---|
| 1P 的 LATCH → D2 | 2000 | 約 1000 |
| 1P 的 CLOCK → D3 | 2000 | 約 1000 |
| 1P 的 DATA → D6 | 2000 | 約 1000 |
| 2P 的 DATA → D7 | 2000 | 約 1000 |
| 2P 的 CLOCK → D8 | 2000 | 約 1000 |
| 1P 的 LATCH → GND | 20K | 約 10 |
| 1P 的 GND → 2P 的 GND → Uno 那排的 GND | 200 | 約 0–2 |
| 1P 的 +5V → 板上其他任何一針 | 2000 | 1（不通） |
| 2P 的 +5V → 板上其他任何一針 | 2000 | 1（不通） |
| 插座上相鄰兩針，逐對量 | 200 | 1（不通） |

有一項不對就停，先找焊錫橋接或漏焊。

**第二關：只量線。** 15 針插頭的孔到 XH 插頭，照上面的表逐條量會通，相鄰的不通。15 號孔到 XH 的每一針都不通。

**第三關：線插上主機，先不插擴充板。** 主機開著，電表 DCV 20，黑筆碰 1P 線 XH 第 1 針：

- 紅筆碰 2P 線第 1 針：約 0 V。這樣才能確定兩條線的 GND 是同一個。
- 紅筆碰第 3 針 Clock：接近 5 V。有負號，或超過 5.3 V，就關機，不要接。

**第四關：全部接上。** 主機關掉，板子插上 Uno、線插好，接 USB，再依序跑：

```bash
python3 rig/arduino/check_wiring.py board
```
```bash
python3 rig/arduino/check_wiring.py quiet
```

接著開主機，停在瑪利歐標題畫面：

```bash
python3 rig/arduino/check_wiring.py listen
```
```bash
python3 rig/arduino/check_wiring.py press 1P Select
```

## 設計檢查

```bash
rig/arduino/shield/build.sh
```

電路規則、板子規則有任何錯誤或警告就停，不輸出檔案。另外兩項：

- `check_netlist.py` 把電路圖和板子的每條連線和 [pins.json](../pins.json) 比對，多一條、少一條都算錯。
- 鑽孔檔的 32 個 Uno 孔位和 KiCad 內建的 Uno 比對。內建的那個是從背面看的，直接用會左右相反，所以這裡用自己畫的 `pad_shield.pretty`。

2027-01-02 的結果：錯誤 0、警告 0，連線全部相符。報告在 `report/`。這些檢查只證明檔案正確，不能代替做出來以後的電表檢查。

加 `--pictures` 會重畫圖片。加 `--redraw` 會用 `draw_sch.py`、`draw_pcb.py` 重新產生電路圖和板子，**在 KiCad 裡手改的會不見**。

## 之後可以加的保護

Uno 沒電而主機開著時，主機會經過 1 kΩ 電阻把電送進 Uno 的腳，每條最多約 5 mA。超出 Uno 晶片的規格，所以才有第一條規則。

可以加的晶片是 [SN74LV125AN](https://www.ti.com/lit/gpn/sn74lv125a)（直插、2–5.5 V）。規格書的 Ioff：自己沒電、腳上有 0–5.5 V 時，漏電最多 5 µA。第一版沒放，原因是：

- 一顆 4 路，這裡有 5 條訊號，要兩顆。
- 韌體沒連上電腦時會放開 Data，加了晶片就要再補電阻，電路會和測過的麵包板不同。
- 它要 3.5 V 以上才保證算高（5 V 供電時），主機實際送出幾伏特還沒量過。
