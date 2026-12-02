"""存檔：解鎖到第幾關、每關最佳時間。存在 data/progress.json（伺服器這台電腦上）。"""
import json
import os
import threading

_lock = threading.Lock()
PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "progress.json")


def _load_all():
    try:
        with open(PATH, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def get(player):
    p = _load_all().get(player, {})
    return {"unlocked": p.get("unlocked", 1), "best": p.get("best", {}), "stars": p.get("stars", {})}


def record_win(player, level_index, level_id, seconds, level_count, stars=0):
    """過關：解鎖下一關、更新最佳時間和最多星星。回傳 (新進度, 是否新紀錄)。"""
    with _lock:
        data = _load_all()
        p = data.setdefault(player, {"unlocked": 1, "best": {}})
        p["unlocked"] = max(p.get("unlocked", 1), min(level_count, level_index + 2))
        best = p.setdefault("best", {})
        is_record = level_id not in best or seconds < best[level_id]
        if is_record:
            best[level_id] = seconds
        st = p.setdefault("stars", {})
        st[level_id] = max(st.get(level_id, 0), stars)
        os.makedirs(os.path.dirname(PATH), exist_ok=True)
        tmp = PATH + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        os.replace(tmp, PATH)
    return {"unlocked": p["unlocked"], "best": best, "stars": st}, is_record
