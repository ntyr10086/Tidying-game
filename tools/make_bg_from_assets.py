"""把素材包的橫式房間圖（1024x559）接成遊戲用的直式背景（690x1000）。

原圖 1:1 不縮放，放在上面（左右依 X0 裁掉一點），下面畫延伸的木地板；臥室、浴室另外畫收納箱。
用法：python tools/make_bg_from_assets.py <素材包的 Assets/Sprites/Rooms 資料夾>
輸出：static/rooms/bed.webp、kitchen.webp、study.webp、bath.webp
"""
import os
import random
import sys

import numpy as np
from PIL import Image, ImageDraw

W, H = 690, 1000
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "static", "rooms")
ROOMS = [("bed", "Bedroom/Background/bg_bedroom_dreamy.png"),
         ("kitchen", "Kitchen/Background/bg_kitchen_dreamy.png"),
         ("study", "Study/Background/bg_study_dreamy.png"),
         ("bath", "Bathroom/Background/bg_bathroom_dreamy.png")]
X0 = 334          # 原圖 1024 寬，畫面 690 寬：從 x=334 開始取（levels.py 的收納框依這個對齊）
BOXES = {"bed": [(5, 82, 47, 96, (191, 227, 211)), (55, 82, 95, 96, (243, 199, 211))],   # 衣物收納箱、鞋櫃
         "bath": [(8, 82, 48, 96, (200, 230, 240))]}                                       # 沐浴用品籃
LINE = (150, 122, 116)


def box(d, x0, y0, x1, y1, fill):
    """柔和線稿風的收納箱：圓角箱身、箱蓋、把手、影子。"""
    X0, Y0, X1, Y1 = x0 * W / 100, y0 * H / 100, x1 * W / 100, y1 * H / 100
    d.ellipse([X0 + 6, Y1 - 10, X1 - 6, Y1 + 10], fill=(0, 0, 0, 30))
    d.rounded_rectangle([X0, Y0, X1, Y1], 14, fill=fill, outline=LINE, width=3)
    lid = tuple(int(c * 0.93) for c in fill)
    d.rounded_rectangle([X0 - 6, Y0 - 4, X1 + 6, Y0 + (Y1 - Y0) * 0.28], 12, fill=lid, outline=LINE, width=3)
    cx, cy = (X0 + X1) / 2, Y0 + (Y1 - Y0) * 0.62
    d.rounded_rectangle([cx - 26, cy - 7, cx + 26, cy + 7], 7, fill=(255, 255, 255), outline=LINE, width=3)


def make(key, path):
    im = Image.open(path).convert("RGB")
    h = im.height
    top = im.crop((X0, 0, X0 + W, h))
    a = np.array(top).astype(float)
    row = a[h - 3]
    base = tuple(int(v) for v in np.median(row[row.min(1) < 238], axis=0))     # 地板顏色（避開白地毯）
    line = tuple(int(v * 0.9) for v in base)
    img = Image.new("RGB", (W, H), base)
    img.paste(top, (0, 0))
    d = ImageDraw.Draw(img)
    rnd, y, gap = random.Random(3), h + 8, 26.0
    while y < H:                                                                # 一條條木地板，越前面越寬
        d.line([(0, y), (W, y)], fill=line, width=2)
        x = rnd.randint(0, 200)
        while x < W:
            d.line([(x, y), (x, y + int(gap))], fill=line, width=2)
            x += rnd.randint(170, 260)
        y += int(gap)
        gap *= 1.07
    arr = np.array(img).astype(float)                                           # 原圖最下面 50 行淡進地板
    for i in range(50):
        t = ((i + 1) / 50) ** 1.5
        arr[h - 50 + i] = a[h - 50 + i] * (1 - t) + np.array(base) * t
    img = Image.fromarray(arr.clip(0, 255).astype(np.uint8)).convert("RGBA")
    if key in BOXES:
        layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)
        for b in BOXES[key]:
            box(d, *b)
        img = Image.alpha_composite(img, layer)
    img.convert("RGB").save(os.path.join(OUT, key + ".webp"), quality=88)
    print("已產生", key + ".webp")


if __name__ == "__main__":
    src = sys.argv[1] if len(sys.argv) > 1 else "Assets/Sprites/Rooms"
    for k, p in ROOMS:
        make(k, os.path.join(src, p))
