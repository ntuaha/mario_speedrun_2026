# 電腦邊送，紅白機邊播

`music/` 是把整首曲子打進主機，再放開手把。這裡反過來：只打進一支 689 bytes 的小程式，之後電腦每格送 10 bytes，告訴主機要畫什麼、發什麼聲音。曲子和畫面多長都可以，卡帶內容沒有改。

小程式每格讀手把 5 次（1P、2P 各 1 byte）。沒有資料時只讀一次，所以兩邊不會錯開。封包格式寫在 `program.py` 開頭。

| 檔案 | 用途 |
|---|---|
| `program.py`、`make.py` | 主機裡的小程式；產生把它打進去的按鍵 |
| `vivaldi.py`、`score.py` | 韋瓦第《四季・夏》第三樂章：讀樂譜，編成三個聲部加雷聲，再排出畫面 |
| `text.py`、`zh.py` | 把文字變成畫面；中文用卡帶現有的圖塊拼 |
| `play.c`、`test.sh` | 在模擬器播放並檢查時間，也試故意漏掉畫面訊號的情形 |
| `live.py` | 小程式已經在跑時，接著播下一段用的清單 |
| `video.py` | 做影片：左邊實機，右邊說明，中文或英文 |
| `page.py` | 產生網站的中英文介紹頁和首頁按鈕 |
| `render.py` | 把模擬器的紀錄做成影片 |
| `listen.py` | 拿實機錄音和模擬器的聲音比，找出有沒有走位、少了哪些音 |
| `pads.py`、`list.c` | 產生給 Uno 的清單；從頭播一次清單來核對 |

```bash
SMB1_ROM=你的.nes uv run --with numpy python stream/make.py out/run/stream.txt
python3 stream/vivaldi.py 樂譜資料夾 out/run/vivaldi.pk
pbpaste | uv run --with numpy --with pillow python stream/text.py 你的.nes out/run/text.pk
zsh stream/test.sh out/run/vivaldi.pk
```

## 結果（2027-01-02）

- 實機播放韋瓦第：一次成功，從頭到尾沒有斷，和模擬器的聲音最多差 5 毫秒。第一次小節數字的最下緣歪掉，調整捲動切換的時間、把雲下移一格後就乾淨了。
- 播完不用重開主機：`live.py` 產生的清單會先清畫面，再接著播。實機上接著播了第二次韋瓦第，和一段中英文字。
- 以下是模擬器的結果。
- 韋瓦第：9,799 格，沒有一格來不及。一般卡帶和實機卡帶都一樣，漏掉 5% 畫面訊號也正常；漏掉 30% 時有 1 格來不及、5 次寫入超出安全時間，可能閃一下。
- 送資料：用假的 Uno 測，每個封包要 11–16 ms 時，Uno 裡最少還存著 167 筆，沒有斷過。`rig/arduino/test_stream.py`
- 英文和數字：一字一格，每行 28 字。
- 中文：卡帶沒有中文字形，也不能新增。一個字用 8×8 格的現有圖塊拼，看得懂；6×6 勉強，4×4 不行。一頁 8 個字，每個字最多 19 格，約 0.3 秒。

## 來源

《夏》op. 8 no. 2 是韋瓦第的作品，屬公有領域。樂譜檔來自 [Mutopia](https://www.mutopiaproject.org/)（CC BY-SA 4.0），改編後的檔案依同樣條款分享。沒有使用任何錄音。漏洞和載入方式的來源見 [music/](../music/README.md)。
