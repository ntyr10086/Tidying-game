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


def window(d, x, y, w, h):
    rect(d, x, y, x + w, y + h, "#bfe8ff")
    d.line([x + w // 2, y, x + w // 2, y + h - 1], fill="#fffaf3")
    d.line([x, y + h // 2, x + w - 1, y + h // 2], fill="#fffaf3")
    d.point((x + 2, y + 2), fill="#ffffff")
    rect(d, x - 3, y - 2, x + 1, y + h + 2, "#ffb3c6")
    rect(d, x + w - 1, y - 2, x + w + 3, y + h + 2, "#ffb3c6")


def bedroom():
    im = Image.new("RGB", (W, H)); d = ImageDraw.Draw(im)
    wy = wall_and_floor(d, ROOM, "planks")
    for j, yy in enumerate(range(4, wy - 4, 8)):                        # 點點壁紙
        for xx in range(4 + (j % 2) * 4, W, 8):
            d.point((xx, yy), fill=shade(ROOM["wall"], 0.9))
    window(d, 64, 4, 22, 14)
    bed, desk = ROOM["furniture"]
    # 床頭板（貼牆，畫在床的後面）
    rect(d, X(bed["x"]), Y(bed["y"] - bed["h"]) - 12, X(bed["x"] + bed["w"]), Y(bed["y"] - bed["h"]) + 2, "#e0a678")
    d.line([X(bed["x"]) + 1, Y(bed["y"] - bed["h"]) - 11, X(bed["x"] + bed["w"]) - 2, Y(bed["y"] - bed["h"]) - 11], fill="#f0c49a")
    # 地毯
    rx0, ry0, rx1, ry1 = X(20), Y(72), X(80), Y(92)
    d.ellipse([rx0, ry0, rx1, ry1], fill="#c7e8b0", outline=INK)
    d.ellipse([rx0 + 3, ry0 + 2, rx1 - 3, ry1 - 2], outline="#e1f5d2")
    x0, t0, x1, t1, b = box(d, bed)
    rect(d, x0 + 3, t0 + 2, x0 + 17, t0 + 7, "#fffaf3")                   # 枕頭
    rect(d, x0 + 20, t0 + 2, x0 + 34, t0 + 7, "#ffd3df")
    d.line([x0 + 1, t0 + 12, x1 - 2, t0 + 12], fill="#fffaf3")           # 被子翻邊
    for xx in range(x0 + 4, x1 - 2, 6):
        d.point((xx, t1 + 3), fill="#d0e8ff")
    x0, t0, x1, t1, b = box(d, desk)
    rect(d, x0 + 4, t1 + 3, x1 - 4, t1 + 9, shade(desk["front"], 1.1))   # 抽屜
    d.line([(x0 + x1) // 2 - 2, t1 + 6, (x0 + x1) // 2 + 2, t1 + 6], fill=INK)
    return im


def kitchen():
    im = Image.new("RGB", (W, H)); d = ImageDraw.Draw(im)
    wy = wall_and_floor(d, ROOM, "checker")
    for yy in range(0, wy - 2, 6):                                       # 磁磚
        d.line([0, yy, W, yy], fill="#ffffff")
        for xx in range(0 if (yy // 6) % 2 else 3, W, 6):
            d.line([xx, yy, xx, yy + 5], fill="#ffffff")
    counter, fridge = ROOM["furniture"]
    rect(d, X(4), 2, X(28), 12, "#ffd59e"); rect(d, X(32), 2, X(56), 12, "#ffd59e")   # 吊櫃
    x0, t0, x1, t1, b = box(d, counter)
    rect(d, x0 + 30, t0 + 2, x0 + 44, t1 - 1, "#c9d6de")                  # 水槽
    n = 3; wseg = (x1 - x0) // n
    for k in range(n):                                                   # 抽屜
        cx = x0 + k * wseg
        d.rectangle([cx + 2, t1 + 3, cx + wseg - 3, b - 4], outline=shade(counter["front"], 0.8))
        d.line([cx + wseg // 2 - 2, t1 + 5, cx + wseg // 2 + 2, t1 + 5], fill=INK)
    x0, t0, x1, t1, b = box(d, fridge)
    mid = (t1 + b) // 2
    d.line([x0, mid, x1 - 1, mid], fill=INK)
    d.line([x0 + 3, t1 + 4, x0 + 3, mid - 4], fill="#9fb3bf"); d.line([x0 + 3, mid + 4, x0 + 3, mid + 12], fill="#9fb3bf")
    for (cx, cy, col) in ((x0 + 12, t1 + 6, "#ff8fab"), (x0 + 18, t1 + 12, "#8fd3ff"), (x0 + 14, mid + 8, "#ffd95a")):
        rect(d, cx, cy, cx + 3, cy + 3, col)
    return im


def living():
    im = Image.new("RGB", (W, H)); d = ImageDraw.Draw(im)
    wy = wall_and_floor(d, ROOM, "planks")
    for xx in range(0, W, 8):                                            # 直條壁紙
        d.line([xx, 0, xx, wy - 3], fill=shade(ROOM["wall"], 0.95))
    rect(d, X(36), 2, X(64), 13, "#fff3b0")                              # 掛畫
    d.ellipse([X(40), 4, X(40) + 4, 8], fill="#ff9f6b")
    d.polygon([(X(38), 11), (X(46), 6), (X(62), 11)], fill="#8ad08a")
    sofa = ROOM["furniture"][0]
    # 地毯
    rx0, ry0, rx1, ry1 = X(10), Y(62), X(90), Y(94)
    d.ellipse([rx0, ry0, rx1, ry1], fill="#ffb3a7", outline=INK)
    d.ellipse([rx0 + 4, ry0 + 3, rx1 - 4, ry1 - 3], outline="#fffaf3")
    # 椅背（貼牆）
    rect(d, X(sofa["x"]), Y(sofa["y"] - sofa["h"]) - 13, X(sofa["x"] + sofa["w"]), Y(sofa["y"] - sofa["h"]) + 2, shade(sofa["top"], 0.92))
    x0, t0, x1, t1, b = box(d, sofa)
    for k in range(1, 3):                                                # 坐墊分隔
        xx = x0 + (x1 - x0) * k // 3
        d.line([xx, t0 + 1, xx, t1 - 1], fill=shade(sofa["top"], 0.85))
    rect(d, x0 - 2, t0 - 4, x0 + 5, b, shade(sofa["front"], 0.95))       # 扶手
    rect(d, x1 - 5, t0 - 4, x1 + 2, b, shade(sofa["front"], 0.95))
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
