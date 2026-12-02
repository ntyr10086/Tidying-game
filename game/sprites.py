"""找像素圖：static/sprites/<類別代號>/*.png 和 static/rooms/<房間代號>.png。

有放圖就用圖，沒放就用 emoji。重新整理網頁就會重新掃描，不用重開伺服器。
"""
import os

STATIC = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "static")
EXTS = (".png", ".gif", ".webp")


def item_sprites(categories):
    out = {}
    for key in categories:
        folder = os.path.join(STATIC, "sprites", key)
        if os.path.isdir(folder):
            files = sorted(f for f in os.listdir(folder) if f.lower().endswith(EXTS))
            if files:
                out[key] = [f"/static/sprites/{key}/{f}" for f in files]
    return out


def room_backgrounds(rooms):
    out = {}
    for key in rooms:
        for ext in EXTS:
            if os.path.isfile(os.path.join(STATIC, "rooms", key + ext)):
                out[key] = f"/static/rooms/{key}{ext}"
                break
    return out
