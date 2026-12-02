"""存檔：解鎖到第幾關、每關最佳時間、最多幾顆星。

有設定環境變數 MONGODB_URI（例如 MongoDB Atlas 的連線字串）→ 存在 MongoDB 的 tidy_room.progress。
沒有設定 → 存在這台電腦的 data/progress.json（本機玩就夠了）。
MongoDB 連不上時會自動改存檔案，遊戲照常可以玩（看黑色視窗的訊息找原因）。

玩家代號：沒登入是瀏覽器自動產生的訪客代號；登入後是 "user:<帳號（小寫）>"。
"""
import json
import os
import threading

_lock = threading.Lock()
PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "progress.json")
EMPTY = {"unlocked": 1, "best": {}, "stars": {}}

_col = None          # MongoDB 的 collection（沒設定或連不上就是 None）
_mongo_error = None


def _mongo():
    """第一次用到時才連線。回傳 collection 或 None。"""
    global _col, _mongo_error
    uri = os.environ.get("MONGODB_URI", "").strip()
    if not uri or _mongo_error:
        return None
    if _col is None:
        try:
            from pymongo import MongoClient
            client = MongoClient(uri, serverSelectionTimeoutMS=6000, connectTimeoutMS=6000)
            client.admin.command("ping")
            _col = client[os.environ.get("MONGODB_DB", "tidy_room")]["progress"]
            print("  [存檔] 已連上 MongoDB")
        except Exception as e:                      # 連不上：記下來，改用檔案
            _mongo_error = str(e)
            print("  [存檔] MongoDB 連不上，改存 data/progress.json：", e)
            return None
    return _col


def backend():
    return "mongodb" if _mongo() is not None else "file"


# ---------- 檔案版 ----------
def _load_all():
    try:
        with open(PATH, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def _save_all(data):
    os.makedirs(os.path.dirname(PATH), exist_ok=True)
    tmp = PATH + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    os.replace(tmp, PATH)


# ---------- 共用 ----------
def _clean(p):
    p = p or {}
    return {"unlocked": p.get("unlocked", 1), "best": dict(p.get("best", {})), "stars": dict(p.get("stars", {}))}


def _read(player):
    col = _mongo()
    if col is not None:
        try:
            return _clean(col.find_one({"_id": player}))
        except Exception as e:
            print("  [存檔] 讀取 MongoDB 失敗：", e)
    return _clean(_load_all().get(player))


def _write(player, p, extra=None):
    col = _mongo()
    if col is not None:
        try:
            col.update_one({"_id": player}, {"$set": {**p, **(extra or {})}}, upsert=True)
            return
        except Exception as e:
            print("  [存檔] 寫入 MongoDB 失敗，先存檔案：", e)
    data = _load_all()
    data[player] = {**data.get(player, {}), **p, **(extra or {})}
    _save_all(data)


def get(player):
    return _read(player)


def merge(a, b):
    """兩份進度合併：解鎖取多的、時間取快的、星星取多的。"""
    out = _clean(a)
    b = _clean(b)
    out["unlocked"] = max(out["unlocked"], b["unlocked"])
    for k, v in b["best"].items():
        out["best"][k] = min(v, out["best"].get(k, v))
    for k, v in b["stars"].items():
        out["stars"][k] = max(v, out["stars"].get(k, 0))
    return out


def adopt_guest(account, guest, profile=None):
    """登入時：把這台瀏覽器的訪客進度併進帳號，順便記下名字。"""
    with _lock:
        merged = merge(_read(account), _read(guest)) if guest and guest != account else _read(account)
        _write(account, merged, {"name": (profile or {}).get("name", "")})
        return merged


def record_win(player, level_index, level_id, seconds, level_count, stars=0):
    """過關：解鎖下一關、更新最佳時間和最多星星。回傳 (新進度, 是否新紀錄)。"""
    with _lock:
        p = _read(player)
        p["unlocked"] = max(p["unlocked"], min(level_count, level_index + 2))
        is_record = level_id not in p["best"] or seconds < p["best"][level_id]
        if is_record:
            p["best"][level_id] = seconds
        p["stars"][level_id] = max(p["stars"].get(level_id, 0), stars)
        _write(player, p)
    return p, is_record
