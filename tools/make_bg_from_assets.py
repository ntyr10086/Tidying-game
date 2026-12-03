"""把素材包的房間圖（1024x559）轉成遊戲背景 static/rooms/<房間>.webp（整張保留、不裁切），
再把收納櫃素材（static/furniture/*.png，綠幕去背過的）擺進房間，變成可以收納的櫃子。

遊戲畫面會照這個比例（橫的）完整顯示房間；東西散落的位置寫在 levels.py 的 zones，
收納櫃的位置要和 levels.py 的 storage 框對齊（PLACE 的數字就是框的 x、底部 y、高度，單位 %）。
用法：python tools/make_bg_from_assets.py <素材包的 Assets/Sprites/Rooms 資料夾>
"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "static", "rooms")
FURN = os.path.join(ROOT, "static", "furniture")
ROOMS = [("bed", "Bedroom/Background/bg_bedroom_dreamy.png"),
         ("kitchen", "Kitchen/Background/bg_kitchen_dreamy.png"),
         ("study", "Study/Background/bg_study_dreamy.png"),
         ("bath", "Bathroom/Background/bg_bathroom_dreamy.png")]
# (素材, 左邊 x%, 底部 y%, 高度%, 掛牆?, 只畫在白牆上?) —— 只畫在白牆上＝前面的桌椅、檯燈會擋住它，看起來在後面
PLACE = {
    "bed": [("wardrobe", 43.5, 51, 38, False, False), ("basket_bench", 1, 99, 20, False, False)],
    "kitchen": [("dish_cabinet", 15, 46, 23, True, False)],
    "study": [("filecab", 27.5, 80, 28, False, False)],
    "bath": [("double_locker", 47.5, 75, 30, False, False), ("glass_cabinet", 1.5, 35, 22, True, False)],
}


def rect(name, x, bottom, h, W=1024, H=559):
    """回傳 (左, 上, 寬, 高) 像素，寬度照素材比例。"""
    im = Image.open(os.path.join(FURN, name + ".png"))
    hp = h / 100 * H
    wp = hp * im.width / im.height
    return round(x / 100 * W), round(bottom / 100 * H - hp), round(wp), round(hp)


def place(bg, name, x, bottom, h, wall, behind):
    left, top, w, hp = rect(name, x, bottom, h, *bg.size)
    furn = Image.open(os.path.join(FURN, name + ".png")).convert("RGBA").resize((w, hp), Image.LANCZOS)
    if not wall:                                           # 地上的櫃子：底下一點影子
        sh = Image.new("RGBA", bg.size, (0, 0, 0, 0))
        ImageDraw.Draw(sh).ellipse([left - 4, top + hp - 7, left + w + 4, top + hp + 6], fill=(90, 70, 80, 60))
        bg = Image.alpha_composite(bg, sh.filter(ImageFilter.GaussianBlur(3)))
    layer = Image.new("RGBA", bg.size, (0, 0, 0, 0))
    layer.paste(furn, (left, top))
    if behind:                                             # 只蓋在白牆上：前面的家具保留
        a = np.array(layer)
        wallpx = np.array(bg.convert("RGB")).min(2) > 226
        a[..., 3] = (a[..., 3] * wallpx).astype(np.uint8)
        layer = Image.fromarray(a, "RGBA")
    return Image.alpha_composite(bg, layer)


def vivid(im, dark=1.22, sat=1.3):
    """白的維持白，其他顏色往深拉（線條和家具更清楚），再加一點飽和度。"""
    from PIL import ImageEnhance
    a = np.asarray(im).astype(float)
    a = 255 - (255 - a) * dark
    im = Image.fromarray(a.clip(0, 255).astype(np.uint8), "RGB")
    return ImageEnhance.Color(im).enhance(sat)


if __name__ == "__main__":
    src = sys.argv[1] if len(sys.argv) > 1 else "Assets/Sprites/Rooms"
    for key, path in ROOMS:
        bg = Image.open(os.path.join(src, path)).convert("RGBA")
        for p in PLACE.get(key, []):
            bg = place(bg, *p)
        bg = vivid(bg.convert("RGB"))                       # 整張一起調：原圖偏灰白，線條加深、顏色飽和一點，櫃子也跟著同一個色調
        bg.save(os.path.join(OUT, key + ".webp"), quality=92)
        print("已產生", key + ".webp", [p[0] for p in PLACE.get(key, [])])
    for key, items in PLACE.items():                        # 印出 storage 框（貼到 levels.py）
        for p in items:
            l, t, w, h = rect(*p[:4])
            print(key, p[0], "框 x=%.1f y=%.1f w=%.1f h=%.1f" % (l / 10.24, t / 5.59, w / 10.24, h / 5.59))
