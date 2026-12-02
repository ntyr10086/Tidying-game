"""畫斜俯視（偽 3D）的像素房間背景，輸出到 static/rooms/<房間>.png（90x130，網頁上放大）。

用法：python tools/make_rooms.py
家具的位置、大小、高度直接讀 game/levels.py 的 ROOMS，所以改了家具資料後重跑一次就會對齊。
"""
import os
import sys

from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from game.levels import ROOMS  # noqa: E402

OUT = os.path.join(ROOT, "static", "rooms")
W, H = 90, 130
INK = "#5a3a4a"


def X(p):
    return round(p / 100 * W)


def Y(p):
    return round(p / 100 * H)


def shade(hex_color, k):
    r, g, b = (int(hex_color[i:i + 2], 16) for i in (1, 3, 5))
    return "#%02x%02x%02x" % tuple(max(0, min(255, int(v * k))) for v in (r, g, b))


def rect(d, x0, y0, x1, y1, fill, outline=INK):
    d.rectangle([x0, y0, x1 - 1, y1 - 1], fill=fill, outline=outline)


def box(d, f):
    """畫一件家具：頂面＋正面。回傳 (左, 頂面上緣, 右, 頂面下緣, 正面下緣) 的像素座標。"""
    x0, x1 = X(f["x"]), X(f["x"] + f["w"])
    top0, top1 = Y(f["y"] - f["h"]), Y(f["y"] + f["d"] - f["h"])
    bottom = Y(f["y"] + f["d"])
    rect(d, x0, top0, x1, top1 + 1, f["top"])
    d.line([x0 + 1, top0 + 1, x1 - 2, top0 + 1], fill=shade(f["top"], 1.08))
    rect(d, x0, top1, x1, bottom, f["front"])
    d.line([x0 + 1, bottom - 2, x1 - 2, bottom - 2], fill=shade(f["front"], 0.85))
    # 地上的影子
    d.line([x0 + 1, bottom, x1 - 1, bottom], fill=shade(ROOM["floor"], 0.8))
    return x0, top0, x1, top1, bottom


def wall_and_floor(d, room, pattern):
    wy = Y(room["wall_y"])
    d.rectangle([0, 0, W, wy], fill=room["wall"])
    d.rectangle([0, wy, W, H], fill=room["floor"])
    d.line([0, wy, W, wy], fill=INK)
    d.line([0, wy - 2, W, wy - 2], fill=shade(room["wall"], 0.85))      # 踢腳板
    d.line([0, wy - 1, W, wy - 1], fill="#fffaf3")
    fl = shade(room["floor"], 0.88)
    if pattern == "planks":
        for k, yy in enumerate(range(wy + 5, H, 7)):
            d.line([0, yy, W, yy], fill=fl)
            for xx in range((k % 2) * 11, W, 22):
                d.line([xx, yy - 6, xx, yy - 1], fill=fl)
    elif pattern == "checker":
        for yy in range(wy + 1, H, 7):
            for xx in range(0, W, 7):
                if ((xx + yy) // 7) % 2:
                    d.rectangle([xx, yy, xx + 6, yy + 6], fill=fl)
    return wy


def storage(d, st, floor_color):
    """收納家具（關著的樣子）。打開後的樣子由遊戲畫面畫。"""
    x0, x1 = X(st["x"]), X(st["x"] + st["w"])
    y0, y1 = Y(st["y"]), Y(st["y"] + st["h"])
    col, kind = st["color"], st["kind"]
    on_floor = kind in ("chest",) or st["y"] > 45
    if on_floor:                                                     # 地上的：頂面＋影子，有立體感
        d.line([x0 + 1, y1, x1 - 1, y1], fill=shade(floor_color, 0.75))
        rect(d, x0, y0 - 3, x1, y0 + 1, shade(col, 1.18))
    rect(d, x0, y0, x1, y1, col)
    d.line([x0 + 1, y0 + 1, x1 - 2, y0 + 1], fill=shade(col, 1.15))
    mid = (x0 + x1) // 2
    if kind == "bookcase":
        rect(d, x0 + 2, y0 + 2, x1 - 2, y1 - 3, "#d8eef8")
        n = 3
        for k in range(n):                                           # 玻璃後面看得到書背
            yb = y0 + 2 + (y1 - y0 - 5) * (k + 1) // n
            d.line([x0 + 2, yb, x1 - 3, yb], fill=shade(col, 0.8))
            for xx in range(x0 + 3, x1 - 3, 2):
                h = 3 + (xx * 7 + k) % 3
                d.line([xx, yb - h, xx, yb - 1], fill=["#e2504c", "#3e9a5a", "#2f86c9", "#e0a526"][(xx + k) % 4])
        d.line([mid, y0 + 2, mid, y1 - 4], fill=col)
        d.point((x0 + 3, y0 + 3), fill="#ffffff"); d.point((mid + 2, y0 + 3), fill="#ffffff")
    elif kind in ("wardrobe", "cabinet"):
        d.line([mid, y0 + 2, mid, y1 - 2], fill=INK)
        hy = (y0 + y1) // 2
        d.line([mid - 2, hy - 1, mid - 2, hy + 1], fill=INK); d.line([mid + 2, hy - 1, mid + 2, hy + 1], fill=INK)
        d.rectangle([x0 + 2, y0 + 2, mid - 2, y1 - 3], outline=shade(col, 0.85))
        d.rectangle([mid + 2, y0 + 2, x1 - 3, y1 - 3], outline=shade(col, 0.85))
        if kind == "wardrobe":
            rect(d, x0 - 1, y0 - 2, x1 + 1, y0 + 1, shade(col, 0.85))
    elif kind == "fridge":
        d.line([x0 + 3, y0 + 3, x0 + 3, y1 - 4], fill="#9fb3bf")
        d.point((x1 - 4, y0 + 3), fill="#ff8fab"); d.point((x1 - 6, y0 + 4), fill="#8fd3ff")
    elif kind == "drawer":
        n = max(1, (y1 - y0) // 7)
        for k in range(n):
            yy = y0 + (y1 - y0) * k // n
            if k:
                d.line([x0 + 1, yy, x1 - 2, yy], fill=INK)
            cy = yy + (y1 - y0) // n // 2
            d.line([mid - 2, cy, mid + 2, cy], fill=INK)
    elif kind == "chest":
        ly = y0 + max(2, (y1 - y0) // 3)
        d.line([x0, ly, x1 - 1, ly], fill=INK)
        rect(d, mid - 2, ly - 1, mid + 2, ly + 3, "#ffd95a")


def homes(d, room):
    for st in room.get("storage", []):
        storage(d, st, room["floor"])


def window(d, x, y, w, h):
    rect(d, x, y, x + w, y + h, "#bfe8ff")
    d.line([x + w // 2, y, x + w // 2, y + h - 1], fill="#fffaf3")
    d.line([x, y + h // 2, x + w - 1, y + h // 2], fill="#fffaf3")
    d.point((x + 2, y + 2), fill="#ffffff")
    rect(d, x - 3, y - 2, x + 1, y + h + 2, "#ffb3c6")
    rect(d, x + w - 1, y - 2, x + w + 3, y + h + 2, "#ffb3c6")


def rug(d, room):
    r = room.get("rug")
    if not r:
        return
    x0, y0, x1, y1 = X(r["x"]), Y(r["y"]), X(r["x"] + r["w"]), Y(r["y"] + r["h"])
    d.ellipse([x0, y0, x1, y1], fill=r["color"], outline=INK)
    d.ellipse([x0 + 3, y0 + 2, x1 - 3, y1 - 2], outline=shade(r["color"], 1.12))


def bedroom():
    im = Image.new("RGB", (W, H)); d = ImageDraw.Draw(im)
    wy = wall_and_floor(d, ROOM, "planks")
    for j, yy in enumerate(range(4, wy - 4, 8)):                        # 點點壁紙
        for xx in range(4 + (j % 2) * 4, W, 8):
            d.point((xx, yy), fill=shade(ROOM["wall"], 0.9))
    rug(d, ROOM)
    walls = [st for st in ROOM["storage"] if st["y"] < 40]
    for st in walls:
        storage(d, st, ROOM["floor"])
    bed = ROOM["furniture"][0]
    x0, t0, x1, t1, b = box(d, bed)
    rect(d, x0, t0 - 3, x1, t0 + 1, "#e0a678")                           # 床頭
    rect(d, x0 + 3, t0 + 3, x0 + 15, t0 + 8, "#fffaf3")                   # 枕頭
    d.line([x0 + 1, t0 + 14, x1 - 2, t0 + 14], fill="#fffaf3")           # 被子翻邊
    for xx in range(x0 + 4, x1 - 2, 6):
        d.point((xx, t1 + 3), fill="#d0e8ff")
    for st in ROOM["storage"]:
        if st not in walls:
            storage(d, st, ROOM["floor"])
    return im


def kitchen():
    im = Image.new("RGB", (W, H)); d = ImageDraw.Draw(im)
    wy = wall_and_floor(d, ROOM, "checker")
    for yy in range(0, wy - 2, 6):                                       # 磁磚
        d.line([0, yy, W, yy], fill="#ffffff")
        for xx in range(0 if (yy // 6) % 2 else 3, W, 6):
            d.line([xx, yy, xx, yy + 5], fill="#ffffff")
    counter = ROOM["furniture"][0]
    st = {s["cat"]: s for s in ROOM["storage"]}
    for k in ("snack", "bread"):
        storage(d, st[k], ROOM["floor"])
    # 冰箱：上下兩門一台
    rect(d, X(68), Y(3), X(98), Y(39), "#f2f7fa")
    storage(d, st["dairy"], ROOM["floor"]); storage(d, st["drink"], ROOM["floor"])
    x0, t0, x1, t1, b = box(d, counter)
    rect(d, x0 + 32, t0 + 2, x0 + 44, t1 - 2, "#c9d6de")                  # 水槽
    storage(d, st["fruit"], ROOM["floor"])                                # 流理台的抽屜
    storage(d, st["dessert"], ROOM["floor"])
    return im


def living():
    im = Image.new("RGB", (W, H)); d = ImageDraw.Draw(im)
    wy = wall_and_floor(d, ROOM, "planks")
    for xx in range(0, W, 8):                                            # 直條壁紙
        d.line([xx, 0, xx, wy - 3], fill=shade(ROOM["wall"], 0.95))
    rect(d, X(36), Y(18), X(64), Y(30), "#3a3f5c")                       # 電視
    rect(d, X(36) + 2, Y(18) + 2, X(64) - 2, Y(30) - 2, "#7fa8d8")
    rug(d, ROOM)
    walls = [s for s in ROOM["storage"] if s["y"] < 40]
    for s_ in walls:
        storage(d, s_, ROOM["floor"])
    sofa = ROOM["furniture"][0]
    rect(d, X(sofa["x"]), Y(sofa["y"] - sofa["h"]) - 4, X(sofa["x"] + sofa["w"]), Y(sofa["y"] - sofa["h"]) + 2, shade(sofa["top"], 0.92))
    x0, t0, x1, t1, b = box(d, sofa)
    for k in range(1, 3):                                                # 坐墊分隔
        xx = x0 + (x1 - x0) * k // 3
        d.line([xx, t0 + 1, xx, t1 - 1], fill=shade(sofa["top"], 0.85))
    rect(d, x0 - 2, t0 - 4, x0 + 5, b, shade(sofa["front"], 0.95))       # 扶手
    rect(d, x1 - 5, t0 - 4, x1 + 2, b, shade(sofa["front"], 0.95))
    for s_ in ROOM["storage"]:
        if s_ not in walls:
            storage(d, s_, ROOM["floor"])
    return im


def main():
    global ROOM
    os.makedirs(OUT, exist_ok=True)
    for key, fn in (("bed", bedroom), ("kitchen", kitchen), ("living", living)):
        ROOM = ROOMS[key]
        fn().save(os.path.join(OUT, key + ".png"))
    print("完成：", OUT)


ROOM = None
if __name__ == "__main__":
    main()
