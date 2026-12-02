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
#   storage：收納家具（整理階段點它 → 打開門／拉出抽屜／掀開箱蓋，把東西拼著塞進去）。
#     x / y / w / h：在畫面上的位置（%）；cat：收哪一類；kind：外觀和打開的方式
#       bookcase 玻璃門書櫃、wardrobe 衣櫃、cabinet 櫥櫃、fridge 冰箱、drawer 抽屜櫃、chest 有蓋的箱子
#     裡面有幾層、每層多寬，遊戲會依這關要收的東西自動算（保證塞得下）。
#   rug / window：背景裝飾。
#   static/rooms/<房間>.png 存在就用那張當背景（由 tools/make_rooms.py 依這裡的資料畫）。
def _f(name, x, y, w, d, h, top, front):
    return {"name": name, "x": x, "y": y, "w": w, "d": d, "h": h, "top": top, "front": front}


def _s(cat, kind, x, y, w, h, color, name):
    return {"cat": cat, "kind": kind, "x": x, "y": y, "w": w, "h": h, "color": color, "name": name}


ROOMS = {
    "bed": {
        "name": "臥室", "wall": "#fde3e8", "floor": "#e5b98d", "wall_y": 38,
        "furniture": [_f("床", 2, 40, 46, 28, 5, "#a9d4ff", "#7fb0e6")],
        "rug": {"x": 8, "y": 74, "w": 50, "h": 20, "color": "#c7e8b0"},
        "storage": [
            _s("book", "bookcase", 2, 4, 26, 33, "#b9784a", "書櫃"),
            _s("plush", "cabinet", 31, 8, 24, 20, "#f4a7bf", "娃娃櫃"),
            _s("bag", "wardrobe", 70, 2, 28, 37, "#c98a5c", "衣櫃"),
            _s("toy", "chest", 64, 80, 30, 15, "#6fb0d8", "玩具箱"),
        ],
    },
    "kitchen": {
        "name": "廚房", "wall": "#dff4e8", "floor": "#efe3cf", "wall_y": 38,
        "furniture": [_f("流理台", 0, 38, 62, 12, 7, "#f7f2ea", "#ffd59e")],
        "storage": [
            _s("snack", "cabinet", 2, 3, 28, 16, "#ffd59e", "零食櫃"),
            _s("bread", "cabinet", 33, 3, 28, 16, "#e0a678", "麵包櫃"),
            _s("dairy", "fridge", 68, 3, 30, 17, "#f2f7fa", "冰箱上層"),
            _s("drink", "fridge", 68, 21, 30, 18, "#f2f7fa", "冰箱下層"),
            _s("fruit", "drawer", 2, 43, 58, 7, "#ffd59e", "流理台抽屜"),
            _s("dessert", "cabinet", 64, 76, 30, 18, "#f4a7bf", "點心櫃"),
        ],
    },
    "living": {
        "name": "客廳", "wall": "#ece0fb", "floor": "#d9a57a", "wall_y": 38,
        "furniture": [_f("沙發", 18, 40, 64, 13, 6, "#9ad7c4", "#6fb8a2")],
        "rug": {"x": 22, "y": 66, "w": 56, "h": 18, "color": "#ffb3a7"},
        "storage": [
            _s("book", "bookcase", 2, 4, 14, 34, "#b9784a", "書櫃"),
            _s("plant", "cabinet", 20, 3, 28, 13, "#7cb36a", "花架櫃"),
            _s("gadget", "cabinet", 52, 3, 28, 13, "#6b7bc4", "電視櫃"),
            _s("snack", "drawer", 84, 4, 14, 34, "#c98a5c", "零食抽屜櫃"),
            _s("cushion", "chest", 4, 84, 28, 13, "#5f9e8f", "抱枕收納箱"),
            _s("drink", "fridge", 38, 86, 22, 12, "#f2f7fa", "小冰箱"),
            _s("toy", "chest", 66, 84, 30, 13, "#6fb0d8", "玩具箱"),
        ],
    },
}

# 物品在收納空間裡佔幾格（寬, 高），依造型不同（第幾種圖）：高的書、大的熊、扁的麵包…
# 收納時可以轉 90 度。
SHAPES = {
    "book":    [(1, 2), (1, 2), (2, 2), (1, 1)],
    "plush":   [(2, 2), (1, 2), (2, 2), (1, 2)],
    "bag":     [(2, 1), (2, 2), (2, 1), (2, 2)],
    "toy":     [(1, 1), (2, 1), (1, 1), (2, 2)],
    "fruit":   [(1, 1), (1, 1), (2, 1), (1, 1)],
    "bread":   [(2, 1), (1, 1), (2, 1)],
    "drink":   [(1, 2), (1, 2), (1, 2), (1, 1)],
    "dessert": [(1, 1), (2, 1), (1, 1)],
    "dairy":   [(1, 1), (2, 1), (1, 1)],
    "snack":   [(2, 1), (1, 1), (1, 2)],
    "gadget":  [(2, 1), (1, 2), (2, 1)],
    "cushion": [(2, 2), (2, 1), (2, 2)],
    "plant":   [(1, 2), (1, 1), (1, 2)],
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
