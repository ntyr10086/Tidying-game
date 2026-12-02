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
#   homes：牆上的收納位置（整理階段把東西放回這裡）。x / y / w / h 是畫面上的位置（%），
#     cat 是放哪一類，rows 是最多幾層（遊戲會自己挑放得最大的層數），kind 是外觀（shelf 層架、hooks 掛勾、basket 籃子）。
#   static/rooms/<房間>.png 存在就用那張當背景（由 tools/make_rooms.py 依這裡的資料畫）。
def _band(cats, y, h, kinds=None, colors=None):
    """把一排收納位置平均排在牆上。"""
    n, gap = len(cats), 2
    w = (100 - gap * (n + 1)) / n
    return [{"cat": c, "x": round(gap + k * (w + gap), 2), "y": y, "w": round(w, 2), "h": h, "rows": 4,
             "kind": (kinds or {}).get(c, "shelf"), "color": (colors or {}).get(c, "#c98a5c")}
            for k, c in enumerate(cats)]


ROOMS = {
    "bed": {
        "name": "臥室", "wall": "#fde3e8", "floor": "#e5b98d", "wall_y": 38,
        "furniture": [
            {"name": "床", "x": 2, "y": 38, "w": 50, "d": 28, "h": 5, "top": "#a9d4ff", "front": "#7fb0e6"},
            {"name": "矮桌", "x": 64, "y": 40, "w": 32, "d": 11, "h": 6, "top": "#e0a678", "front": "#c98a5c"},
        ],
        "homes": _band(["book", "plush"], 3, 15, colors={"book": "#b9784a", "plush": "#e79ab4"})
               + _band(["bag", "toy"], 19, 13, kinds={"bag": "hooks"}, colors={"bag": "#8a6fd1", "toy": "#6fb0d8"}),
    },
    "kitchen": {
        "name": "廚房", "wall": "#dff4e8", "floor": "#efe3cf", "wall_y": 38,
        "furniture": [
            {"name": "流理台", "x": 0, "y": 38, "w": 58, "d": 11, "h": 6, "top": "#f7f2ea", "front": "#ffd59e"},
            {"name": "餐桌", "x": 66, "y": 42, "w": 30, "d": 12, "h": 6, "top": "#e0a678", "front": "#c98a5c"},
        ],
        "homes": _band(["fruit", "bread", "drink"], 3, 15, kinds={"fruit": "basket", "bread": "basket"},
                       colors={"fruit": "#c98a3f", "bread": "#d9a96a", "drink": "#7fb0e6"})
               + _band(["dessert", "dairy", "snack"], 19, 13, colors={"dessert": "#e79ab4", "dairy": "#e8d27a", "snack": "#c98a5c"}),
    },
    "living": {
        "name": "客廳", "wall": "#ece0fb", "floor": "#d9a57a", "wall_y": 38,
        "furniture": [
            {"name": "沙發", "x": 6, "y": 38, "w": 88, "d": 14, "h": 6, "top": "#9ad7c4", "front": "#6fb8a2"},
        ],
        "homes": _band(["book", "plant", "gadget", "toy"], 3, 15, colors={"book": "#b9784a", "plant": "#7cb36a", "gadget": "#6b7bc4", "toy": "#6fb0d8"})
               + _band(["cushion", "snack", "drink"], 19, 13, kinds={"cushion": "basket"},
                       colors={"cushion": "#5f9e8f", "snack": "#c98a5c", "drink": "#7fb0e6"}),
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
