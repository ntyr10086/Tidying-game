# 免費部署到 Render（得到一個網址就能玩）

Render 的免費方案可以跑 Flask＋Socket.IO（支援 WebSocket），不用信用卡。

## 步驟

1. 到 https://render.com ，按 **Get Started**，選 **GitHub** 登入（用 ntyr10086 這個帳號）。
2. 登入後右上角按 **New ＋** → **Blueprint**。
3. 在清單裡找到 **Tidying-game**，按 **Connect**。
   - 沒看到的話，點 **Configure account**，在 GitHub 頁面把 Tidying-game 勾進去再回來。
4. Render 會讀到專案裡的 `render.yaml`，畫面上出現一個叫 **tidying-game** 的 Web Service（Free）。按 **Apply**（或 Deploy Blueprint）。
5. 等 2～5 分鐘，看到 **Live** 就好了。網址在服務頁面最上面，長得像：
   `https://tidying-game.onrender.com`
   （名字被用過的話，後面會多幾個字，以畫面上顯示的為準。）
6. 用手機或電腦打開那個網址就能玩。

之後只要把新程式推到 GitHub 的 main，Render 會自動重新部署。

## 免費方案要知道的事

| 狀況 | 說明 |
|---|---|
| 一陣子沒人玩，第一次打開很慢 | 免費方案 15 分鐘沒人用會睡著，下一次打開要等大約 1 分鐘叫醒，之後就正常 |
| 存檔（解鎖關卡、最佳時間）會不見 | 免費方案的硬碟不會保存，伺服器睡著或重新部署後 `data/progress.json` 會清空。只是自己玩的話影響不大 |
| 每個月免費時數 | 750 小時，一個服務一直開也用不完 |

## 如果不用 Blueprint，手動建立

New ＋ → **Web Service** → 選 Tidying-game，然後填：

| 欄位 | 填什麼 |
|---|---|
| Runtime / Language | Python 3 |
| Build Command | `pip install -r requirements.txt` |
| Start Command | `gunicorn -w 1 --threads 100 -b 0.0.0.0:$PORT app:app` |
| Instance Type | Free |

**`-w 1` 一定要是 1**：每一局遊戲存在伺服器記憶體裡，開多個 worker 會找不到自己那局。
