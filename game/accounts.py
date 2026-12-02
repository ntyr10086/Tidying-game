"""玩家帳號：自己設定帳號密碼。

密碼不會存原文：用 werkzeug 的 generate_password_hash（scrypt，每個人加不同的鹽）存「雜湊值」，
登入時用 check_password_hash 比對。就算資料庫外流也看不出密碼。

有 MONGODB_URI → 存在 MongoDB 的 tidy_room.users；沒有或連不上 → 存在 data/users.json。
"""
import json
import os
import re
import threading
import time

from werkzeug.security import check_password_hash, generate_password_hash

from . import progress

_lock = threading.Lock()
PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "users.json")
NAME_RE = re.compile(r"^[\w一-鿿]{2,20}$")      # 2～20 個字：中文、英文、數字、底線
PW_MIN = 6

_fails = {}            # 連續打錯密碼的紀錄 {帳號: [時間, ...]}，擋暴力猜密碼


def _users():
    col = progress._mongo()
    if col is not None:
        return col.database["users"]
    return None


def _load():
    try:
        with open(PATH, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def _save(data):
    os.makedirs(os.path.dirname(PATH), exist_ok=True)
    tmp = PATH + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    os.replace(tmp, PATH)


def _find(key):
    col = _users()
    if col is not None:
        try:
            return col.find_one({"_id": key})
        except Exception as e:
            print("  [帳號] 讀取 MongoDB 失敗：", e)
    return _load().get(key)


def _key(name):
    return name.strip().lower()


def register(name, password):
    """註冊。成功回傳 (帳號代號, 顯示名稱)，失敗丟 ValueError（訊息直接給玩家看）。"""
    name = (name or "").strip()
    if not NAME_RE.match(name):
        raise ValueError("帳號要 2～20 個字，只能用中文、英文、數字或底線")
    if len(password or "") < PW_MIN:
        raise ValueError(f"密碼至少要 {PW_MIN} 個字")
    if len(password) > 128:
        raise ValueError("密碼太長了")
    key = _key(name)
    doc = {"_id": key, "name": name, "pw": generate_password_hash(password), "created": int(time.time())}
    with _lock:
        if _find(key):
            raise ValueError("這個帳號已經有人用了，換一個吧")
        col = _users()
        if col is not None:
            try:
                col.insert_one(doc)
                return "user:" + key, name
            except Exception as e:
                if "duplicate" in str(e).lower():
                    raise ValueError("這個帳號已經有人用了，換一個吧")
                print("  [帳號] 寫入 MongoDB 失敗，先存檔案：", e)
        data = _load()
        data[key] = doc
        _save(data)
    return "user:" + key, name


def login(name, password):
    """登入。成功回傳 (帳號代號, 顯示名稱)，失敗丟 ValueError。"""
    key = _key(name or "")
    now = time.time()
    recent = [t for t in _fails.get(key, []) if now - t < 300]
    if len(recent) >= 5:
        raise ValueError("密碼錯太多次了，請 5 分鐘後再試")
    doc = _find(key) if key else None
    if not doc or not check_password_hash(doc.get("pw", ""), password or ""):
        recent.append(now)
        _fails[key] = recent
        raise ValueError("帳號或密碼不對")
    _fails.pop(key, None)
    return "user:" + key, doc.get("name", name)
