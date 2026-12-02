"""關卡資料：類別、房間、關卡。

想新增關卡或改數量，只要改這個檔案，不用動遊戲邏輯。
"""

# 物品類別
#   name   ：箱子上顯示的中文
#   color  ：箱子標籤的顏色
#   emoji  ：沒有像素圖時用的替代圖（static/sprites/<類別代號>/ 放了 PNG 就會改用圖片）
CATEGORIES = {
    "book":    {"name": "書本",   "color": "#d9822b", "emoji": ["📕", "📗", "📘", "📙"]},
    "plush":   {"name": "玩偶",   "color": "#e5739a", "emoji": ["🧸", "🐻", "🐰", "🐱"]},
    "bag":     {"name": "包包",   "color": "#8a6fd1", "emoji": ["👜", "🎒", "👝", "💼"]},
    "toy":     {"name": "玩具",   "color": "#e2504c", "emoji": ["🎲", "🪀", "🪁", "🧩"]},
    "fruit":   {"name": "水果",   "color": "#f07b2b", "emoji": ["🍎", "🍌", "🍇", "🍊", "🍓"]},
    "bread":   {"name": "麵包",   "color": "#e0a526", "emoji": ["🍞", "🥐", "🥖", "🥯"]},
    "drink":   {"name": "飲料",   "color": "#2f86c9", "emoji": ["🧃", "🧋", "🥤", "🍶"]},
    "dessert": {"name": "甜點",   "color": "#d8669e", "emoji": ["🍰", "🧁", "🍮", "🍩"]},
    "dairy":   {"name": "蛋奶",   "color": "#c9a227", "emoji": ["🥚", "🧀", "🧈", "🥛"]},
    "snack":   {"name": "零食",   "color": "#c98a3f", "emoji": ["🍪", "🍫", "🍬", "🍿"]},
    "gadget":  {"name": "3C",     "color": "#4a5aa8", "emoji": ["🎮", "🎧", "📱", "🔋"]},
    "cushion": {"name": "抱枕",   "color": "#5f9e8f", "emoji": ["🛋️", "🛏️"]},
    "plant":   {"name": "植物",   "color": "#3e9a5a", "emoji": ["🪴", "🌵", "🌷", "🌻"]},
}

# 房間（斜俯視的偽 3D）：上面一段是後牆，下面是地板平面。
#   wall_y：牆和地板的交界（% 由上往下）
#   furniture：靠牆的矮家具，東西可以掉在上面。
#     x / y：家具「地面上的」左後角（%）；w：寬；d：深（往前多少）；h：高（%）
#     top / front：頂面、正面顏色（沒有像素背景圖時用）
#   homes：整理階段把東西放回去的位置，散在房間各處（牆上層架、床上、流理台、餐桌、沙發、茶几、地毯…）。
#     x / y / w / h：畫面上的範圍（%）；cat：放哪一類；rows：最多幾排（遊戲會自己挑放得最大的排數）
#     kind：shelf 牆上層架、hooks 掛勾、surface 家具頂面（站著排、前後有遠近）、floor 地毯上
#     家具上的位置用 _on(家具, ...) 算，會自動對齊家具頂面。
#   rug：地毯（只是背景裝飾，畫在地板上）。
#   static/rooms/<房間>.png 存在就用那張當背景（由 tools/make_rooms.py 依這裡的資料畫）。
def _f(name, x, y, w, d, h, top, front, solid=True):
    """solid=False：擺在房間中間的桌子。清空階段東西直接掉在地上（不會卡在桌面，避免前後互相整個擋住），
    只在整理階段當擺放的位置。"""
    return {"name": name, "x": x, "y": y, "w": w, "d": d, "h": h, "top": top, "front": front, "solid": solid}


def _wall(cat, x, y, w, h, kind="shelf", color="#c98a5c", rows=4):
    return {"cat": cat, "x": x, "y": y, "w": w, "h": h, "rows": rows, "kind": kind, "color": color}


def _on(f, cat, left=0.0, right=1.0, rows=3, pad=1.5):
    """放在家具頂面上：left/right 是用家具寬度的哪一段（0～1）。"""
    x0 = f["x"] + f["w"] * left + pad
    x1 = f["x"] + f["w"] * right - pad
    top = f["y"] - f["h"]                     # 頂面在畫面上的上緣
    return {"cat": cat, "x": round(x0, 2), "y": round(top + 1, 2), "w": round(x1 - x0, 2), "h": round(f["d"] - 2, 2),
            "rows": rows, "kind": "surface", "color": f["top"]}


_BED = _f("床", 2, 38, 50, 30, 5, "#a9d4ff", "#7fb0e6")
_DESK = _f("書桌", 62, 40, 34, 12, 8, "#e0a678", "#c98a5c")
_COUNTER = _f("流理台", 0, 38, 60, 12, 7, "#f7f2ea", "#ffd59e")
_TABLE = _f("餐桌", 12, 60, 76, 16, 8, "#e0a678", "#c98a5c", solid=False)
_SOFA = _f("沙發", 4, 38, 92, 14, 6, "#9ad7c4", "#6fb8a2")
_COFFEE = _f("茶几", 18, 62, 64, 16, 6, "#e0a678", "#c98a5c", solid=False)

ROOMS = {
    "bed": {
        "name": "臥室", "wall": "#fde3e8", "floor": "#e5b98d", "wall_y": 38,
        "furniture": [_BED, _DESK],
        "rug": {"x": 16, "y": 76, "w": 68, "h": 20, "color": "#c7e8b0"},
        "window": {"x": 58, "y": 3, "w": 36, "h": 13},
        "homes": [
            _wall("book", 2, 3, 46, 30, color="#b9784a"),                  # 牆上書櫃
            _wall("bag", 54, 20, 44, 14, kind="hooks", color="#8a6fd1", rows=3),   # 窗戶下的掛勾
            _on(_BED, "plush", 0.02, 0.98, rows=3),                         # 娃娃排在床上
            {"cat": "toy", "x": 22, "y": 78, "w": 56, "h": 13, "rows": 3, "kind": "floor", "color": "#c7e8b0"},  # 玩具排在地毯上
        ],
    },
    "kitchen": {
        "name": "廚房", "wall": "#dff4e8", "floor": "#efe3cf", "wall_y": 38,
        "furniture": [_COUNTER, _TABLE],
        "homes": [
            _wall("drink", 2, 3, 30, 28, color="#7fb0e6"),
            _wall("dairy", 35, 3, 30, 28, color="#e8d27a"),
            _wall("snack", 68, 3, 30, 28, color="#c98a5c"),
            _on(_COUNTER, "bread", 0.0, 1.0, rows=2),                       # 麵包排在流理台上
            _on(_TABLE, "fruit", 0.0, 0.5, rows=3),                         # 水果、甜點擺在餐桌上
            _on(_TABLE, "dessert", 0.5, 1.0, rows=3),
        ],
    },
    "living": {
        "name": "客廳", "wall": "#ece0fb", "floor": "#d9a57a", "wall_y": 38,
        "furniture": [_SOFA, _COFFEE],
        "rug": {"x": 4, "y": 80, "w": 92, "h": 18, "color": "#ffb3a7"},
        "homes": [
            _wall("book", 2, 3, 30, 28, color="#b9784a"),
            _wall("plant", 35, 3, 30, 28, color="#7cb36a"),                # 窗台上的盆栽架
            _wall("gadget", 68, 3, 30, 28, color="#6b7bc4"),               # 電視櫃
            _on(_SOFA, "cushion", 0.0, 1.0, rows=2),                        # 抱枕排在沙發上
            _on(_COFFEE, "snack", 0.0, 0.5, rows=3),                        # 零食、飲料擺在茶几上
            _on(_COFFEE, "drink", 0.5, 1.0, rows=3),
            {"cat": "toy", "x": 12, "y": 82, "w": 76, "h": 12, "rows": 3, "kind": "floor", "color": "#ffb3a7"},
        ],
    },
}

# 每關的箱子：(類別, 這箱要裝幾件)。同一類可以出好幾箱，箱子大小不一樣比較難算。
# time：清空房間的時間限制（秒），超過就輸。整理階段不限時，但放錯會扣星星。
LEVELS = [
    {"id": "1-1", "time": 150, "name": "臥室 1-1", "room": "bed",
     "tasks": [("book", 6), ("plush", 5), ("bag", 7), ("toy", 6), ("book", 7), ("plush", 6), ("bag", 5), ("toy", 6)]},   # 48 件
    {"id": "1-2", "time": 175, "name": "臥室 1-2", "room": "bed",
     "tasks": [("book", 7), ("plush", 5), ("bag", 6), ("toy", 7), ("book", 5), ("plush", 7), ("bag", 6), ("toy", 5),
               ("book", 6), ("plush", 6)]},                                                                           # 60 件
    {"id": "2-1", "time": 195, "name": "廚房 2-1", "room": "kitchen",
     "tasks": [("fruit", 6), ("bread", 7), ("drink", 5), ("dessert", 6), ("dairy", 7), ("snack", 5),
               ("fruit", 6), ("bread", 5), ("drink", 7), ("dessert", 6), ("dairy", 5), ("snack", 7)]},              # 72 件
    {"id": "2-2", "time": 215, "name": "廚房 2-2", "room": "kitchen",
     "tasks": [("fruit", 7), ("bread", 5), ("drink", 6), ("dessert", 7), ("dairy", 5), ("snack", 6), ("fruit", 5),
               ("bread", 7), ("drink", 6), ("dessert", 5), ("dairy", 7), ("snack", 6), ("fruit", 6), ("drink", 6)]},  # 84 件
    {"id": "3-1", "time": 230, "name": "客廳 3-1", "room": "living",
     "tasks": [("gadget", 7), ("cushion", 6), ("plant", 7), ("book", 6), ("toy", 7), ("snack", 7), ("drink", 6),
               ("gadget", 6), ("cushion", 7), ("plant", 6), ("book", 7), ("toy", 6), ("snack", 6), ("drink", 7)]},    # 92 件
]

SLOT_CAPACITY = 6   # 暫存槽格數
WORLD = {"w": 360}  # 物理世界寬度（高度依螢幕比例決定，畫面再縮放）
ACTIVE_BINS = 2     # 同時開放的箱子數
