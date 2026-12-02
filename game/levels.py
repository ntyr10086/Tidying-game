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

# 房間（斜俯視的偽 3D）：上面一條是後牆，下面是地板平面。
#   wall_y：牆和地板的交界（% 由上往下）
#   furniture：靠牆的家具，東西可以掉在上面。
#     x / y：家具「地面上的」左後角（%）；w：寬；d：深（往前多少）；h：高（%）
#     top / front：頂面、正面顏色（沒有像素背景圖時用）
#   static/rooms/<房間>.png 存在就用那張當背景（由 tools/make_rooms.py 依這裡的資料畫）。
ROOMS = {
    "bed": {
        "name": "臥室", "wall": "#fde3e8", "floor": "#e5b98d", "wall_y": 26,
        "furniture": [
            {"name": "床", "x": 2, "y": 26, "w": 50, "d": 34, "h": 7, "top": "#a9d4ff", "front": "#7fb0e6"},
            {"name": "書桌", "x": 64, "y": 26, "w": 34, "d": 13, "h": 13, "top": "#e0a678", "front": "#c98a5c"},
        ],
    },
    "kitchen": {
        "name": "廚房", "wall": "#dff4e8", "floor": "#efe3cf", "wall_y": 26,
        "furniture": [
            {"name": "流理台", "x": 0, "y": 26, "w": 62, "d": 14, "h": 13, "top": "#f7f2ea", "front": "#ffd59e"},
            {"name": "冰箱", "x": 68, "y": 26, "w": 30, "d": 12, "h": 22, "top": "#e8eef2", "front": "#f2f7fa"},
        ],
    },
    "living": {
        "name": "客廳", "wall": "#ece0fb", "floor": "#d9a57a", "wall_y": 26,
        "furniture": [
            {"name": "沙發", "x": 6, "y": 26, "w": 88, "d": 16, "h": 8, "top": "#9ad7c4", "front": "#6fb8a2"},
        ],
    },
}

# 同一類別可以出現好幾次（= 好幾個箱子），房間就會塞得超滿。
def _x2(*pairs):
    """每個 (類別, 數量) 各出兩箱。"""
    return [p for p in pairs for _ in range(2)]


LEVELS = [
    {"id": "1-1", "name": "臥室 1-1", "room": "bed",
     "tasks": _x2(("book", 6), ("plush", 6), ("bag", 6))},                                            # 36 件
    {"id": "1-2", "name": "臥室 1-2", "room": "bed",
     "tasks": _x2(("book", 6), ("plush", 6), ("bag", 6), ("toy", 6))},                                # 48 件
    {"id": "2-1", "name": "廚房 2-1", "room": "kitchen",
     "tasks": _x2(("fruit", 6), ("bread", 6), ("drink", 6), ("dessert", 6), ("dairy", 6))},           # 60 件
    {"id": "2-2", "name": "廚房 2-2", "room": "kitchen",
     "tasks": _x2(("fruit", 6), ("bread", 6), ("drink", 6), ("dessert", 6), ("dairy", 6), ("snack", 6))},  # 72 件
    {"id": "3-1", "name": "客廳 3-1", "room": "living",
     "tasks": _x2(("gadget", 6), ("cushion", 6), ("plant", 6), ("book", 6), ("toy", 6), ("snack", 6), ("drink", 6))},  # 84 件
]

SLOT_CAPACITY = 7   # 暫存槽格數
WORLD = {"w": 360}  # 物理世界寬度（高度依螢幕比例決定，畫面再縮放）
ACTIVE_BINS = 2     # 同時開放的箱子數
