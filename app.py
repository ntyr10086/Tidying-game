"""《整理出租屋》Flask + Socket.IO 版

啟動：python app.py   然後打開 http://127.0.0.1:5000

環境變數（都可以不設，不設就是本機單機版）：
  MONGODB_URI       MongoDB 連線字串（例如 Atlas 的 mongodb+srv://...），帳號和存檔改存雲端
  SECRET_KEY        登入狀態加密用的一串亂碼（在 Render 按 Generate 產生）
"""
import os

from flask import Flask, jsonify, render_template, request, session
from flask_socketio import SocketIO, emit

from game import accounts, progress, sprites
from game.engine import Game
from game.levels import CATEGORIES, ROOMS, LEVELS, SLOT_CAPACITY, ACTIVE_BINS

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY") or "tidy-room-local"
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
app.config["SESSION_COOKIE_SECURE"] = bool(os.environ.get("RENDER"))      # Render 上是 https
app.config["PERMANENT_SESSION_LIFETIME"] = 60 * 60 * 24 * 30               # 登入記住 30 天
socketio = SocketIO(app)

# 每類有幾種造型（有像素圖就看圖的張數，沒有就看 emoji 數）。整理時同款要排在一起。
_sp = sprites.item_sprites(CATEGORIES)
VARIANTS = {c: len(_sp.get(c) or CATEGORIES[c]["emoji"]) for c in CATEGORIES}

games = {}     # 每個連線（分頁）一局：{socket id: Game}
players = {}   # {socket id: 玩家代號}（瀏覽器第一次開時自動產生，存在 localStorage）


@app.route("/")
def index():
    config = {
        "categories": CATEGORIES,
        "rooms": {k: {"name": r["name"], "wall": r["wall"], "floor": r["floor"]} for k, r in ROOMS.items()},
        "levels": [{"id": lv["id"], "name": lv["name"], "room": lv["room"], "time": lv.get("time", 0),
                    "cats": list(dict.fromkeys(c for c, _ in lv["tasks"])),
                    "total": sum(n for _, n in lv["tasks"])} for lv in LEVELS],
        "sprites": sprites.item_sprites(CATEGORIES),
        "roomImages": sprites.room_backgrounds(ROOMS),
        "cap": SLOT_CAPACITY, "bins": ACTIVE_BINS,
        "user": current_user(),
        "cloudSave": progress.backend() == "mongodb",
    }
    return render_template("index.html", config=config)


# ---------------- 帳號登入（自己設定帳號密碼） ----------------
# 登入後把帳號記在 Flask session（加密的 cookie，30 天），Socket 連線時用它找存檔。
def current_user():
    if session.get("uid"):
        return {"name": session.get("name", "")}
    return None


def _sign_in(uid, name, guest):
    session.permanent = True
    session["uid"], session["name"] = uid, name
    progress.adopt_guest(uid, str(guest or "")[:64], {"name": name})   # 沒登入時玩的進度併進帳號
    return jsonify(ok=True, user=current_user())


@app.post("/auth/register")
def auth_register():
    d = request.get_json(silent=True) or {}
    try:
        uid, name = accounts.register(str(d.get("name", "")), str(d.get("password", "")))
    except ValueError as e:
        return jsonify(ok=False, error=str(e)), 400
    return _sign_in(uid, name, d.get("guest"))


@app.post("/auth/login")
def auth_login():
    d = request.get_json(silent=True) or {}
    try:
        uid, name = accounts.login(str(d.get("name", "")), str(d.get("password", "")))
    except ValueError as e:
        return jsonify(ok=False, error=str(e)), 401
    return _sign_in(uid, name, d.get("guest"))


@app.get("/dbcheck")
def dbcheck():
    """打開 網址/dbcheck 看 MongoDB 有沒有連上、連不上的原因（不會顯示密碼）。"""
    st = progress.status()
    if not st["configured"]:
        msg = "還沒設定 MONGODB_URI（Render → Environment）。現在存檔放在伺服器檔案裡。"
    elif st["connected"]:
        msg = "已連上 MongoDB ✓ 帳號和進度都存在雲端。"
    else:
        msg = "連不上 MongoDB ✗ 原因：" + st["hint"] + "。修好後等 1 分鐘重新整理這頁就會再試，不用重新部署。"
    rows = "".join(f"<tr><th>{k}</th><td>{str(v).replace('<', '&lt;')}</td></tr>" for k, v in st.items())
    return (f"<!doctype html><meta charset=utf-8><meta name=viewport content='width=device-width'>"
            f"<title>資料庫狀態</title><body style='font:16px/1.6 sans-serif;padding:16px;max-width:640px'>"
            f"<h2>資料庫狀態</h2><p>{msg}</p><table border=1 cellpadding=6 style='border-collapse:collapse;font-size:14px'>{rows}</table>"
            f"<p><a href='/'>回遊戲</a></p></body>")


@app.post("/auth/logout")
def auth_logout():
    session.clear()
    return jsonify(ok=True)


# ---------------- Socket 事件 ----------------
# 前端 → 伺服器：hello、start_level、pick、time_up、place / lift（整理階段）
# 伺服器 → 前端：progress、level；pick 的結果用回呼（ack）直接回傳事件清單

@socketio.on("hello")
def on_hello(data):
    # 有登入就用帳號存檔，沒登入用瀏覽器的訪客代號
    player = session.get("uid") or str((data or {}).get("player") or "guest")[:64]
    players[request.sid] = player
    emit("progress", progress.get(player))


@socketio.on("start_level")
def on_start(data):
    idx = int(data.get("idx", 0))
    unlocked = progress.get(players.get(request.sid, "guest"))["unlocked"]
    idx = max(0, min(idx, unlocked - 1, len(LEVELS) - 1))      # 沒解鎖的關卡不給玩
    g = Game(idx, variants=VARIANTS)
    games[request.sid] = g
    emit("level", g.view())


@socketio.on("pick")
def on_pick(data):
    """玩家拿起某件物品（前端物理引擎判斷點到最前面的哪件）。回傳值會直接交給前端的 callback。"""
    g = games.get(request.sid)
    if not g:
        return {"events": []}
    snap = {}
    for k, v in (data.get("snap") or {}).items():          # 瀏覽器送來的目前位置，用來檢查有沒有被壓住
        try:
            if 0 <= int(k) < len(g.items):
                snap[int(k)] = tuple(float(n) for n in v[:3])
        except (TypeError, ValueError):
            pass
    events = g.pick(int(data["id"]), snap)
    _record(g, events)
    return {"events": events}


@socketio.on("time_up")
def on_time_up(*_):
    """瀏覽器倒數到 0：伺服器自己算時間，真的到了才判輸。"""
    g = games.get(request.sid)
    return {"events": g.check_time() if g else []}


@socketio.on("place")
def on_place(data):
    """整理階段：把托盤上的一件放到收納家具（第 c 個）的第 shelf 層，插在第 index 件前面。"""
    g = games.get(request.sid)
    if not g:
        return {"events": []}
    try:
        idx = data.get("index")
        events = g.place(int(data["id"]), int(data["c"]), int(data["shelf"]), None if idx is None else int(idx))
    except (KeyError, TypeError, ValueError):
        return {"events": []}
    _record(g, events)
    return {"events": events}


@socketio.on("lift")
def on_lift(data):
    """整理階段：把收好的一件拿出來重排。"""
    g = games.get(request.sid)
    try:
        return {"events": g.lift(int(data["id"])) if g else []}
    except (KeyError, TypeError, ValueError):
        return {"events": []}


def _record(g, events):
    for e in events:
        if e["t"] == "win":
            prog, record = progress.record_win(players.get(request.sid, "guest"), g.idx, g.level["id"], e["seconds"], len(LEVELS), e.get("stars", 0))
            e["record"] = record
            e["progress"] = prog


@socketio.on("disconnect")
def on_disconnect(*_):
    games.pop(request.sid, None)
    players.pop(request.sid, None)


if __name__ == "__main__":
    print("\n  整理出租屋 啟動了！用瀏覽器打開  http://127.0.0.1:5000\n  （要關掉就在這個視窗按 Ctrl + C）\n")
    socketio.run(app, host="127.0.0.1", port=5000, debug=False, allow_unsafe_werkzeug=True)
