"""找像素圖：static/sprites/<類別代號>/*.png 和 static/rooms/<房間代號>.png。

有放圖就用圖，沒放就用 emoji。重新整理網頁就會重新掃描，不用重開伺服器。
"""
import os

STATIC = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "static")
EXTS = (".png", ".gif", ".webp")
PREFER = ("rm_", "st_")      # rm_ 素材包的圖 > st_ 貼紙圖 > 其他（舊像素圖）
ROOM_EXTS = (".webp", ".png", ".gif")   # 房間背景：素材包接好的 .webp 優先


def item_sprites(categories):
    out = {}
    for key in categories:
        folder = os.path.join(STATIC, "sprites", key)
        if os.path.isdir(folder):
            files = sorted(f for f in os.listdir(folder) if f.lower().endswith(EXTS))
            for pre in PREFER:                                   # 新圖優先，舊圖留著也不會被用到（網頁上傳刪不掉舊檔）
                if any(f.startswith(pre) for f in files):
                    files = [f for f in files if f.startswith(pre)]
                    break
            if files:
                out[key] = [f"/static/sprites/{key}/{f}" for f in files]
    return out


def room_backgrounds(rooms):
    out = {}
    for key in rooms:
        for ext in ROOM_EXTS:
            if os.path.isfile(os.path.join(STATIC, "rooms", key + ext)):
                out[key] = f"/static/rooms/{key}{ext}"
                break
    return out
