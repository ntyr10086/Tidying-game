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
_mongo_error = None  # 最近一次連不上的原因
_mongo_hint = ""     # 給人看的白話原因
_next_try = 0        # 連不上時，隔一段時間再試（修好 Atlas 設定後不用重新部署）
RETRY_SEC = 60


def _clean_uri(raw):
    """常見的貼上錯誤：前後多了引號、空白，或 MONGODB_URI= 也一起貼進去。"""
    uri = (raw or "").strip().strip('"').strip("'").strip()
    if uri.upper().startswith("MONGODB_URI="):
        uri = uri.split("=", 1)[1].strip().strip('"').strip("'")
    return uri


def explain(err, uri=""):
    """把 pymongo 的錯誤翻成白話，告訴使用者要去哪裡改。"""
    e = str(err)
    low = e.lower()
    if "<db_password>" in uri or "<password>" in uri:
        return "連線字串裡的 <db_password> 還沒換成真的密碼（左右的 < > 也要刪掉）"
    if not uri.startswith(("mongodb://", "mongodb+srv://")):
        return "MONGODB_URI 不是 mongodb+srv:// 開頭，可能貼錯了（要貼 Atlas 的 Connect → Drivers 那串）"
    if "tlsv1_alert_internal_error" in low or "ssl handshake failed" in low or "tlsv1 alert" in low:
        return ("Atlas 拒絕了這台伺服器的連線：通常是 Network Access 沒有開放 0.0.0.0/0，"
                "或剛加完還在 Pending（等 1～2 分鐘）。也確認加在『同一個 Project』底下")
    if "certificate verify failed" in low:
        return "憑證驗證失敗（已內建 certifi 憑證，若仍出現請把這段訊息傳給 Claude）"
    if "bad auth" in low or "authentication failed" in low or "auth failed" in low:
        return "帳號或密碼不對：確認是 Atlas『Database Access』裡的資料庫使用者，不是登入 Atlas 網站的密碼"
    if "dns" in low or "nodename" in low or "name or service not known" in low or "no answer" in low:
        return "找不到這個資料庫網址：連線字串 @ 後面的 cluster 網址可能打錯或複製不完整"
    if "timed out" in low or "serverselectiontimeout" in low or "connection refused" in low:
        return "連線逾時：通常也是 Network Access 沒開 0.0.0.0/0，或 cluster 被暫停（Atlas 首頁看是否 Paused）"
    return "其他錯誤，請把 Logs 裡這一行傳給 Claude"


def _mongo():
    """第一次用到時才連線；連不上就改存檔案，60 秒後再試。回傳 collection 或 None。"""
    global _col, _mongo_error, _mongo_hint, _next_try
    import time
    uri = _clean_uri(os.environ.get("MONGODB_URI", ""))
    if not uri:
        return None
    if _col is not None:
        return _col
    if time.time() < _next_try:
        return None
    try:
        from pymongo import MongoClient
        kw = {"serverSelectionTimeoutMS": 8000, "connectTimeoutMS": 8000}
        if uri.startswith("mongodb+srv://") or "tls=true" in uri.lower() or "ssl=true" in uri.lower():
            try:
                import certifi                                  # 用 certifi 的根憑證，避免主機少憑證
                kw["tlsCAFile"] = certifi.where()
            except ImportError:
                pass
        client = MongoClient(uri, **kw)
        client.admin.command("ping")
        _col = client[os.environ.get("MONGODB_DB", "tidy_room")]["progress"]
        _mongo_error, _mongo_hint = None, ""
        print("  [存檔] 已連上 MongoDB", flush=True)
    except Exception as e:                      # 連不上：記下來，改用檔案，等一下再試
        _mongo_error = str(e)[:600]
        _mongo_hint = explain(e, uri)
        _next_try = time.time() + RETRY_SEC
        print("  [存檔] MongoDB 連不上，先改存檔案（%d 秒後再試）" % RETRY_SEC, flush=True)
        print("  [存檔] 原因：" + _mongo_hint, flush=True)
        print("  [存檔] 錯誤訊息：" + _mongo_error.splitlines()[0][:300], flush=True)
        return None
    return _col


def status():
    """給 /dbcheck 頁面看的連線狀態（不含密碼）。"""
    uri = _clean_uri(os.environ.get("MONGODB_URI", ""))
    ok = _mongo() is not None
    host = uri.split("@", 1)[1].split("/", 1)[0].split("?", 1)[0] if "@" in uri else ""
    try:
        import pymongo
        ver = pymongo.version
    except Exception:
        ver = "沒有安裝"
    return {"configured": bool(uri), "connected": ok, "host": host, "hint": _mongo_hint,
            "error": (_mongo_error or "").splitlines()[0][:300] if _mongo_error else "", "pymongo": ver}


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
