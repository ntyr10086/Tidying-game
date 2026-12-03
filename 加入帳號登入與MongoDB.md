# 加入帳號登入和 MongoDB 雲端存檔

做完之後：
- 「關卡」選單最上面會有帳號、密碼欄位：第一次按「註冊新帳號」，之後按「登入」。
- 登入後進度存在帳號裡，換手機、換電腦登入同一個帳號都能接著玩。沒登入時玩的進度，登入時會自動併進帳號。
- 帳號和進度存在 MongoDB Atlas（免費雲端資料庫），Render 重新部署或休眠後**不會再消失**。
- 密碼不會存原文，存的是加密過的「雜湊值」（scrypt），連你自己在資料庫裡也看不到別人的密碼。
- 同一個帳號連續打錯 5 次密碼，要等 5 分鐘才能再試。

帳號規則：2～20 個字，可以用中文、英文、數字、底線（不分大小寫，`Ming` 和 `ming` 是同一個帳號）；密碼至少 6 個字。

**不設定 MongoDB 也能註冊登入**，只是帳號和進度存在 Render 伺服器的檔案裡，重新部署或休眠重啟後會清空。所以在 Render 上建議一定要接 MongoDB。

---

## 第 0 步：先把新程式傳到 GitHub

和之前一樣：把 `上傳到GitHub.zip` 解壓，全部拖進 GitHub 的「Add file → Upload files」，再按「Commit changes」。
如果 GitHub 上已經有舊的 `加入Google登入與MongoDB.md`，點進去按右上角「⋯ → Delete file」刪掉就好（不刪也不影響）。

---

## 第 1 步：申請 MongoDB Atlas（免費資料庫）

1. 打開 https://www.mongodb.com/cloud/atlas/register 註冊，可以直接用 Google 帳號註冊。
2. 註冊完會問你要建哪一種方案（Deploy your cluster），選 **Free（M0）**。
   - Provider 選哪個都可以，Region 選離台灣近的，例如 **AWS / Singapore** 或 **Tokyo**。
   - 按 **Create Deployment**。
3. 接著會跳出「Connect to Cluster0」，要你建資料庫使用者：
   - Username 隨便取，例如 `tidy`。
   - Password 按 **Autogenerate** 讓它產生，**複製下來存好**。密碼裡最好只有英文和數字，不然後面要另外轉碼。
   - 按 **Create Database User**。
4. 開放連線：左邊選單 **Security → Network Access**（或「Database & Network Access」裡的 IP Access List）→ **Add IP Address** → 按 **Allow Access from Anywhere**（會填入 `0.0.0.0/0`）→ **Confirm**。
   Render 免費方案的伺服器 IP 會變，所以要開放全部；資料庫還是有帳號密碼保護。
5. 拿連線字串：回到 **Clusters**（或 Database）頁 → 按 Cluster0 旁邊的 **Connect** → **Drivers** → Driver 選 **Python** →
   複製畫面上那一串：
   ```
   mongodb+srv://tidy:<db_password>@cluster0.xxxxx.mongodb.net/?retryWrites=true&w=majority&appName=Cluster0
   ```
   把 `<db_password>`（含左右的 `< >`）換成第 3 步的密碼。**這一串就是 `MONGODB_URI`**，不要貼到 GitHub 上。

資料會存在 `tidy_room` 資料庫的 `progress` 集合裡（第一次存檔時自動建立），在 Atlas 的 **Browse Collections** 可以看到每個玩家的進度。

---

---

## 第 2 步：填進 Render

1. 打開 https://dashboard.render.com/ → 點你的網站（tidying-game）。
2. 左邊選 **Environment** → **Add Environment Variable**，加兩個：

   | Key | Value |
   |---|---|
   | `MONGODB_URI` | 第 1 步的連線字串（密碼已經換好的那串） |
   | `SECRET_KEY` | 按旁邊的 **Generate** 讓它產生一串亂碼（或自己打一長串英文數字） |

   之前如果有加 `GOOGLE_CLIENT_ID`，可以刪掉，已經用不到了。`PYTHON_VERSION` 留著不要動。
3. 按 **Save, rebuild, and deploy**（或 Save Changes），等它重新部署完成，大約 2～5 分鐘。
4. 檢查：左邊 **Logs** 裡看到 `[存檔] 已連上 MongoDB` 就代表資料庫接好了。
5. 打開網站 → 按「關卡」→ 輸入帳號密碼 → 按「註冊新帳號」→ 顯示「已登入：你的帳號」就完成了。
   關卡選單最下面會寫「進度存在雲端資料庫（MongoDB）」。

---

## 在自己電腦上試（可以跳過）

不設 `MONGODB_URI` 直接 `python app.py` 也能註冊登入，帳號存在 `data/users.json`、進度在 `data/progress.json`。
想連 Atlas 的話：

Windows（命令提示字元）：
```
pip install -r requirements.txt
set MONGODB_URI=你的連線字串
python app.py
```
Mac（終端機）：
```
pip3 install -r requirements.txt
export MONGODB_URI="你的連線字串"
python3 app.py
```

---

## 檢查有沒有連上：打開 網址/dbcheck

例如 `https://tidying-game.onrender.com/dbcheck`，會直接寫「已連上 MongoDB ✓」或「連不上 ✗ 原因：……」（不會顯示密碼）。
連不上時伺服器每 60 秒會自動再試一次，所以改好 Atlas 的設定後**不用重新部署**，等 1 分鐘重新整理這頁就好。
（改的是 Render 的 `MONGODB_URI` 的話，Render 會自己重新部署。）

## 常見問題

| 狀況 | 原因／解法 |
|---|---|
| Logs 出現 `SSL handshake failed` 或 `TLSV1_ALERT_INTERNAL_ERROR` | 九成是 Atlas 的 **Network Access** 沒有 `0.0.0.0/0`：到 Atlas 左邊 **Security → Network Access**（新版在 **Database & Network Access → IP Access List**），確認清單裡有一行 `0.0.0.0/0`、狀態是 **Active**（不是 Pending）。如果你有好幾個 Project，要加在 cluster 所在的那個 Project（左上角切換）。另外確認 Atlas 首頁的 cluster 不是 **Paused** |
| Logs 出現「MongoDB 連不上」 | 連線字串的密碼沒換、密碼有特殊符號、或 Network Access 沒加 `0.0.0.0/0`。連不上時遊戲還是能玩，只是帳號和進度存在 Render 上（會被清空） |
| 關卡選單最下面寫「進度存在伺服器的 data/progress.json」 | 同上，代表沒連上 MongoDB |
| 重新部署後大家都要重新登入 | `SECRET_KEY` 沒設，或被改過。設好一次之後不要再改 |
| 忘記密碼 | 目前沒有「忘記密碼」功能。可以到 Atlas → Browse Collections → `tidy_room.users` 刪掉那個帳號再重新註冊（進度在 `tidy_room.progress`，`_id` 是 `user:帳號`，留著的話重新註冊同名帳號會接回來） |
| 想看有哪些玩家 | Atlas → Browse Collections → `tidy_room.users` |

資料存在哪裡：`tidy_room.users`（帳號、加密過的密碼）、`tidy_room.progress`（每個玩家的解鎖、最佳時間、星星）。

連線字串只填在 Render 的 Environment，**不要寫進程式或傳到 GitHub**。
