"""《整理出租屋》Flask + Socket.IO 版

啟動：python app.py   然後打開 http://127.0.0.1:5000
"""
from flask import Flask, render_template, request
from flask_socketio import SocketIO, emit

from game import progress, sprites
from game.engine import Game
from game.levels import CATEGORIES, ROOMS, LEVELS, SLOT_CAPACITY, ACTIVE_BINS

app = Flask(__name__)
app.config["SECRET_KEY"] = "tidy-room-local"
socketio = SocketIO(app)

games = {}     # 每個連線（分頁）一局：{socket id: Game}
players = {}   # {socket id: 玩家代號}（瀏覽器第一次開時自動產生，存在 localStorage）


@app.route("/")
def index():
    config = {
        "categories": CATEGORIES,
        "rooms": {k: {"name": r["name"], "wall": r["wall"], "floor": r["floor"]} for k, r in ROOMS.items()},
        "levels": [{"id": lv["id"], "name": lv["name"], "room": lv["room"],
                    "cats": list(dict.fromkeys(c for c, _ in lv["tasks"])),
                    "total": sum(n for _, n in lv["tasks"])} for lv in LEVELS],
        "sprites": sprites.item_sprites(CATEGORIES),
        "roomImages": sprites.room_backgrounds(ROOMS),
        "cap": SLOT_CAPACITY, "bins": ACTIVE_BINS,
    }
    return render_template("index.html", config=config)


# ---------------- Socket 事件 ----------------
# 前端 → 伺服器：hello、start_level、pick
# 伺服器 → 前端：progress、level；pick 的結果用回呼（ack）直接回傳事件清單

@socketio.on("hello")
def on_hello(data):
    player = str((data or {}).get("player") or "guest")[:64]
    players[request.sid] = player
    emit("progress", progress.get(player))


@socketio.on("start_level")
def on_start(data):
    idx = int(data.get("idx", 0))
    unlocked = progress.get(players.get(request.sid, "guest"))["unlocked"]
    idx = max(0, min(idx, unlocked - 1, len(LEVELS) - 1))      # 沒解鎖的關卡不給玩
    g = Game(idx)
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
    for e in events:
        if e["t"] == "win":
            prog, record = progress.record_win(players.get(request.sid, "guest"), g.idx, g.level["id"], e["seconds"], len(LEVELS))
            e["record"] = record
            e["progress"] = prog
    return {"events": events}


@socketio.on("disconnect")
def on_disconnect(*_):
    games.pop(request.sid, None)
    players.pop(request.sid, None)


if __name__ == "__main__":
    print("\n  整理出租屋 啟動了！用瀏覽器打開  http://127.0.0.1:5000\n  （要關掉就在這個視窗按 Ctrl + C）\n")
    socketio.run(app, host="127.0.0.1", port=5000, debug=False, allow_unsafe_werkzeug=True)
