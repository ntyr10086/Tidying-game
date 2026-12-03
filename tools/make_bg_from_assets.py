"""把素材包的房間圖（1024x559）轉成遊戲背景 static/rooms/<房間>.webp（整張保留、不裁切）。

遊戲畫面會照這個比例（橫的）完整顯示房間；東西散落的位置寫在 levels.py 的 zones。
用法：python tools/make_bg_from_assets.py <素材包的 Assets/Sprites/Rooms 資料夾>
"""
import os
import sys

from PIL import Image

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "static", "rooms")
ROOMS = [("bed", "Bedroom/Background/bg_bedroom_dreamy.png"),
         ("kitchen", "Kitchen/Background/bg_kitchen_dreamy.png"),
         ("study", "Study/Background/bg_study_dreamy.png"),
         ("bath", "Bathroom/Background/bg_bathroom_dreamy.png")]

if __name__ == "__main__":
    src = sys.argv[1] if len(sys.argv) > 1 else "Assets/Sprites/Rooms"
    for key, path in ROOMS:
        Image.open(os.path.join(src, path)).convert("RGB").save(os.path.join(OUT, key + ".webp"), quality=90)
        print("已產生", key + ".webp")
