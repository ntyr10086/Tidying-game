# 整理出租屋（Flask 版）

斜俯視偽 3D 的找物分類＋整理小遊戲：限時把房間裡堆成小山的東西收進指定類別的箱子，再打開房間裡的書櫃、衣櫃、冰箱、抽屜、玩具箱，把大小不一的東西照原本比例一件件放上層板（一層放不下就換一層，可以拿下來重排）。
Python Flask ＋ Flask-SocketIO（規則在伺服器）、前端自寫 2.5D 物理；房間是像素背景，物品是可愛手繪貼紙圖。

完整設計說明見 [整理出租屋_專案說明_Flask版.md](整理出租屋_專案說明_Flask版.md)。

**想要一個網址就能玩？** 照 [部署到Render.md](部署到Render.md) 免費部署到 Render。

**帳號登入、MongoDB 雲端存檔：** 照 [加入帳號登入與MongoDB.md](加入帳號登入與MongoDB.md) 設定兩個環境變數（不設也能玩）。

---

## 執行步驟

## 第一次：安裝

1. 先確認電腦有 Python 3.9 以上。打開「命令提示字元」（Windows）或「終端機」（Mac），輸入：
   ```
   python --version
   ```
   看到 `Python 3.x.x` 就可以。沒有的話到 https://www.python.org/downloads/ 下載安裝，**Windows 安裝時記得勾選「Add Python to PATH」**。
   （Mac 如果 `python` 找不到，下面的指令都改用 `python3`、`pip3`。）

2. 下載這個專案：GitHub 頁面右上角綠色 **Code → Download ZIP**，解壓縮（或用 `git clone`）。

3. 在命令提示字元／終端機切換到那個資料夾：
   ```
   cd 桌面路徑/tidy-room-flask
   ```
   小技巧：輸入 `cd ` （後面有空格）再把資料夾直接拖進視窗，路徑會自動填好。

4. 安裝需要的套件（只要做一次）：
   ```
   pip install -r requirements.txt
   ```

## 每次玩：啟動

```
python app.py
```

看到「整理出租屋 啟動了！」之後，用瀏覽器打開 **http://127.0.0.1:5000** 就能玩。
要關掉時，回到那個黑色視窗按 `Ctrl + C`。

> 想用同一個 Wi-Fi 的手機玩：把 `app.py` 最後一行的 `host="127.0.0.1"` 改成 `host="0.0.0.0"`，重開後手機打開 `http://你電腦的IP:5000`（電腦 IP 在 Windows 用 `ipconfig` 查）。防火牆跳出詢問時選允許。

## 素材包（臥室、廚房、書房）

- 臥室、廚房、書房、浴室的物品是素材包 Room_Assets_Classified 的圖（`static/sprites/<類別>/rm_*.png`，依素材包的分類：上衣外套、褲裙洋裝、鞋襪、配件、個人小物、鍋具、碗盤餐具、飲料、調味料、冷藏食品、蔬果、餐桌器皿、廚房工具）。
- 房間背景是素材包的橫式房間圖，用 `python tools/make_bg_from_assets.py <素材包的 Assets/Sprites/Rooms>` 轉成背景（整張完整顯示，畫面跟著變成橫的；東西散落的位置寫在 levels.py 的 `zones`），存成 `static/rooms/bed.webp`、`kitchen.webp`、`study.webp`、`bath.webp`。`.webp` 會優先於舊的像素 `.png`。
- 書房 4-1：書本閱讀、文具、3C用品、擺飾；浴室 5-1：沐浴用品、口腔清潔、毛巾浴巾。客廳（3-1）還是像素背景＋貼紙圖。
- 收納櫃素材：`static/furniture/*.png`（兩張綠幕櫃子圖去背，16 款）。`tools/make_bg_from_assets.py` 的 `PLACE` 決定哪個櫃子擺在哪個房間、哪個位置，`levels.py` 的 storage 框要跟著對齊（工具會印出框的數字）。
- 同一個資料夾裡，`rm_` 開頭的圖優先，其次 `st_`，舊圖不用刪。

## 像素圖

物品圖是從使用者提供的可愛貼紙圖切下來、去背的（`static/sprites/<類別>/st_*.png`，13 類、每類 2～6 種），房間是臥室、廚房、客廳三張像素背景。每張圖在收納層板上佔多寬，寫在 `game/levels.py` 的 `SIZES`（順序跟檔名排序一樣）。

- 想改造型或顏色：打開 `tools/make_sprites.py`（物品）或 `tools/make_rooms.py`（房間），改完執行
  ```
  python tools/make_sprites.py
  python tools/make_rooms.py
  ```
  需要 Pillow：`pip install pillow`（只有要重畫圖才需要，玩遊戲不用）。
- 想換成素材包的圖：不用改程式，放圖片就好：

| 放到哪裡 | 會變成什麼 |
|---|---|
| `static/sprites/book/` 裡放幾張 PNG | 「書本」類物品改用這些圖（多張就隨機挑） |
| `static/sprites/fruit/` …… | 其他類別同理，資料夾名稱見下表 |
| `static/rooms/bed.png` | 臥室背景（`kitchen.png` 廚房、`living.png` 客廳） |

類別資料夾：`book` 書本、`plush` 玩偶、`bag` 包包、`toy` 玩具、`fruit` 水果、`bread` 麵包、`drink` 飲料、`dessert` 甜點、`dairy` 蛋奶、`snack` 零食、`gadget` 3C、`cushion` 抱枕、`plant` 植物。

- 素材包常把很多物品拼在一張大圖（sprite sheet），要先切成一件一張的 PNG（可用免費的 https://www.piskelapp.com 或 Aseprite）。
- 16×16 的小圖直接放就好，畫面會自動放大並保持像素清晰。
- 放好後**重新整理網頁**就生效，不用重開 app.py。
- 資料夾裡所有 PNG 都會被隨機使用；不想要內建圖就刪掉 `st_` 開頭的檔案。
- 某個資料夾完全沒圖，那一類就用表情符號。

## 改關卡

打開 `game/levels.py`，最下面的 `LEVELS` 就是關卡表，例如：

```python
{"id": "1-1", "name": "臥室 1-1", "room": "bed",
 "tasks": _x2(("book", 6), ("plush", 6), ("bag", 6))},
```

`("book", 6)` 代表一個要裝 6 本書的箱子，`_x2(...)` 代表每個都出兩箱（共 36 件）。想更滿就把 6 改大，或寫 `[("book", 6)] * 3` 這種出三箱；想少一點就拿掉 `_x2`。改完存檔，重開 `python app.py`。

## 常見問題

| 狀況 | 解法 |
|---|---|
| `pip` 不是內部或外部命令 | 改用 `python -m pip install -r requirements.txt` |
| 畫面上方出現紅字「和伺服器斷線了」 | 黑色視窗被關掉了，重新 `python app.py` |
| `Address already in use` | 已經有一個 app.py 在跑，先關掉舊的視窗 |
| 想清空進度 | 刪掉 `data/progress.json` |
| 剛開始點不動 | 東西還在掉，等全部掉完、停穩（約 2～3 秒）就能點 |
| 想改家具位置或大小 | 改 `game/levels.py` 每個房間的 `furniture`，再執行 `python tools/make_rooms.py` 重畫背景 |
