"""關卡資料：類別、房間、關卡。

想新增關卡或改數量，只要改這個檔案，不用動遊戲邏輯。
"""

# 物品類別
#   name   ：箱子上顯示的中文
#   color  ：箱子標籤的顏色
#   emoji  ：沒有像素圖時用的替代圖（static/sprites/<類別代號>/ 放了 PNG 就會改用圖片）
CATEGORIES = {
    # 臥室
    "tops":      {"name": "上衣外套", "color": "#e5739a", "emoji": ["👕", "🧥", "👚"]},
    "bottoms":   {"name": "褲裙洋裝", "color": "#8a6fd1", "emoji": ["👖", "👗", "🩳"]},
    "shoes":     {"name": "鞋襪",     "color": "#c98a3f", "emoji": ["👢", "🧦", "🩴"]},
    "accessory": {"name": "配件",     "color": "#d8669e", "emoji": ["🧣", "👒", "🕶️"]},
    "personal":  {"name": "個人小物", "color": "#5f9e8f", "emoji": ["⏰", "🧸", "📚"]},
    # 廚房
    "cookware":  {"name": "鍋具",     "color": "#e0a526", "emoji": ["🍳", "🍲"]},
    "dishes":    {"name": "碗盤餐具", "color": "#2f86c9", "emoji": ["🍽️", "🥣", "🥢"]},
    "drink":     {"name": "飲料",     "color": "#4ab0c9", "emoji": ["🧋", "🧃", "🥤"]},
    "condiment": {"name": "調味料",   "color": "#c9a227", "emoji": ["🧂", "🍯", "🫙"]},
    "fridge":    {"name": "冷藏食品", "color": "#7fa8d8", "emoji": ["🧈", "🧀", "🥚", "🥛"]},
    "produce":   {"name": "蔬果",     "color": "#3e9a5a", "emoji": ["🍎", "🥕", "🥦", "🍅"]},
    "serveware": {"name": "餐桌器皿", "color": "#b07ab8", "emoji": ["🫖", "🥛"]},
    "utensil":   {"name": "廚房工具", "color": "#e2504c", "emoji": ["🥄", "🧤", "🔪"]},
    # 客廳、書房
    "book":       {"name": "書本閱讀", "color": "#d9822b", "emoji": ["📕", "📒", "📚", "🗒️"]},
    "toy":        {"name": "小物",     "color": "#e2504c", "emoji": ["⏰", "⏰", "🎧", "🌏", "⏰", "🎧"]},
    "snack":      {"name": "杯碗",     "color": "#c98a3f", "emoji": ["☕", "🥣", "☕", "🍵", "🍴"]},
    "gadget":     {"name": "3C",       "color": "#4a5aa8", "emoji": ["💻", "📱", "🔊", "🧮", "🧮"]},
    "cushion":    {"name": "抱枕毯子", "color": "#5f9e8f", "emoji": ["🛏️", "🛋️", "🧺", "🧺"]},
    "plant":      {"name": "植物",     "color": "#3e9a5a", "emoji": ["🪴", "🌿", "🪴", "🌱"]},
    "stationery": {"name": "文具",     "color": "#e07a8a", "emoji": ["🖊️", "📎", "🗒️", "✏️"]},
    "decor":      {"name": "擺飾",     "color": "#b07ab8", "emoji": ["📷", "🪴", "⏳", "🖼️"]},
    "tech":       {"name": "3C用品",   "color": "#4a5aa8", "emoji": ["🖱️", "🎧", "📱", "💾"]},
    # 浴室
    "bathcare":   {"name": "沐浴用品", "color": "#4ab0c9", "emoji": ["🧴", "🧼", "🦆", "🛁"]},
    "oral":       {"name": "口腔清潔", "color": "#7fa8d8", "emoji": ["🪥", "🦷"]},
    "towel":      {"name": "毛巾浴巾", "color": "#e5739a", "emoji": ["🧺", "👘"]},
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
    # 臥室、廚房、書房、浴室：背景是素材包的房間圖，整張完整顯示（畫面是橫的 1024:559，不裁、不接地板）。
    #   zones：東西會散落的地方（%，x0, y0, x1, y1，指東西「底部」的位置）：地板、地毯、床上、桌面…
    #   item_scale：橫的畫面比較矮，東西畫小一點
    #   storage 的框對準圖上的家具。
    "bed": {
        "name": "臥室", "wall": "#e6dcf5", "floor": "#e9d6cc", "wall_y": 0, "furniture": [], "item_scale": 0.55,
        "zones": [(14, 48, 40, 60), (30, 75, 88, 95), (50, 61, 62, 72), (80, 73, 98, 95), (23, 88, 30, 95)],
        "storage": [
            _s("personal", "cabinet", 30.5, 30, 11, 18, "#f6efe6", "床頭櫃"),
            _s("accessory", "drawer", 62, 38, 27, 15, "#f6f3f0", "梳妝台"),
            _s("bottoms", "drawer", 91, 42, 9, 30, "#c9bde3", "抽屜櫃"),
            _s("tops", "wardrobe", 43.5, 13, 15.5, 38, "#cdbfe0", "衣櫃"),            # 收納櫃素材（static/furniture）
            _s("shoes", "chest", 1, 79.1, 20.5, 20, "#d9b48a", "藤籃矮櫃"),
        ],
    },
    "kitchen": {
        "name": "廚房", "wall": "#f4f4f2", "floor": "#ecdcc8", "wall_y": 0, "furniture": [], "item_scale": 0.55,
        "zones": [(43, 57, 77, 62), (9, 57, 27, 61), (2, 88, 98, 95), (24, 66, 41, 86), (80, 81, 98, 90)],
        "storage": [
            _s("dishes", "cabinet", 25, 21, 24, 15, "#f6f3ea", "吊櫃"),
            _s("serveware", "cabinet", 15, 23.1, 9, 23.1, "#f2c6c6", "碗盤展示櫃"),
            _s("utensil", "drawer", 25, 49, 16, 12, "#bfe3cf", "流理台下櫃"),
            _s("drink", "fridge", 63, 30, 11, 11, "#f6c6cf", "冰箱上層"),
            _s("fridge", "fridge", 63, 41, 11, 16, "#f6c6cf", "冰箱下層"),
            _s("cookware", "wardrobe", 81, 20, 14, 60, "#ead7b4", "高櫃"),
            _s("produce", "drawer", 42, 63, 19, 22, "#bfe3cf", "中島左邊"),
            _s("condiment", "cabinet", 61, 63, 18, 22, "#bfe3cf", "中島右邊"),
        ],
    },
    "study": {
        "name": "書房", "wall": "#f4f4f2", "floor": "#f0dcb8", "wall_y": 0, "furniture": [], "item_scale": 0.55,
        "zones": [(38, 49, 80, 52), (39, 80, 81, 95), (7, 72, 25, 79), (2, 92, 28, 95)],
        "storage": [
            _s("stationery", "drawer", 27.5, 52.1, 10.2, 28.1, "#b8bccb", "檔案櫃"),
            _s("decor", "cabinet", 55, 21, 19, 14, "#ead7b4", "壁架"),
            _s("tech", "cabinet", 74, 57, 8, 25, "#bfe3cf", "書桌櫃"),
            _s("book", "bookcase", 82, 14, 15, 83, "#ead7b4", "書櫃"),
        ],
    },
    "bath": {
        "name": "浴室", "wall": "#e6dcf5", "floor": "#efdcc4", "wall_y": 0, "furniture": [], "item_scale": 0.55,
        "zones": [(10, 54, 38, 60), (57, 45, 86, 47.5), (40, 77, 88, 95), (2, 91, 40, 95)],
        "storage": [
            _s("bathcare", "wardrobe", 47.5, 45.1, 11.5, 30.1, "#a9cfc2", "置物櫃"),
            _s("oral", "cabinet", 1.5, 13.1, 10.4, 22, "#eef2f6", "鏡櫃"),
            _s("towel", "bookcase", 87, 14, 10, 66, "#ead7b4", "毛巾架"),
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
            _s("snack", "drawer", 84, 4, 14, 34, "#c98a5c", "杯碗抽屜櫃"),
            _s("cushion", "chest", 4, 84, 28, 13, "#5f9e8f", "抱枕收納箱"),
            _s("drink", "fridge", 38, 86, 22, 12, "#f2f7fa", "小冰箱"),
            _s("toy", "chest", 66, 84, 30, 13, "#6fb0d8", "小物箱"),
        ],
    },
}

# 收納時每種造型有多大（單位：半格，2 = 小、3 = 中、4 = 大）。圖照原比例畫，大的就畫大一點。
# 每層層板有固定長度，要想好哪些放同一層才剛好放得下。
SIZES = {"accessory":[3, 2, 3, 2, 3, 4, 4, 3], "book":[2, 4, 1, 2, 3, 2, 4, 3, 1, 2], "bottoms":[3, 4, 3, 3, 4, 2, 2, 4], "condiment":[2, 2, 2, 2, 2, 2, 2, 4, 2], "cookware":[4, 4, 3, 3, 4, 4, 4, 3, 3],
         "cushion":[4, 4, 4, 3], "dishes":[3, 3, 2, 3, 3, 2, 3, 3, 2], "drink":[2, 2, 2, 2, 2, 2, 2, 3, 2], "fridge":[2, 3, 3, 2, 2, 3, 2], "gadget":[4, 2, 3, 3, 3],
         "personal":[2, 3, 2, 3, 2, 2, 4, 3, 4], "plant":[3, 3, 3, 4], "produce":[2, 3, 3, 3, 2, 2, 2, 2, 2, 2], "serveware":[3, 2, 2, 3, 3, 3, 2, 3], "shoes":[3, 2, 3, 3, 3, 2, 2],
         "snack":[2, 3, 2, 2, 3], "stationery":[3, 4, 3, 3, 4, 2, 3, 3, 3], "tops":[3, 3, 4, 3, 3, 4, 3, 3, 3, 4, 4], "toy":[2, 2, 3, 3, 2, 3], "utensil":[3, 2, 2, 4, 3, 2, 2],
         "bathcare":[2, 3, 3, 3, 3, 3, 3, 3, 3, 3], "oral":[2, 2, 2, 3, 2, 2, 2, 3, 2], "towel":[4, 4, 4, 4, 4, 3, 3, 3, 3], "decor":[3, 3, 3, 3, 3, 4, 3, 3], "tech":[3, 3, 2, 3, 4, 2, 4, 3, 3]}

# 每關的箱子：(類別, 這箱要裝幾件)。同一類可以出好幾箱，箱子大小不一樣比較難算。
# time：清空房間的時間限制（秒），超過就輸。整理階段不限時，但放錯會扣星星。
LEVELS = [
    {"id": "1-1", "time": 150, "name": "臥室 1-1", "room": "bed",
     "tasks": [("tops", 6), ("bottoms", 5), ("shoes", 7), ("personal", 6), ("tops", 7), ("bottoms", 6), ("shoes", 5), ("personal", 6)]},   # 48 件
    {"id": "1-2", "time": 175, "name": "臥室 1-2", "room": "bed",
     "tasks": [("tops", 7), ("bottoms", 5), ("shoes", 6), ("accessory", 7), ("personal", 5), ("tops", 6), ("bottoms", 7), ("shoes", 5),
               ("accessory", 6), ("personal", 6)]},                                                                        # 60 件
    {"id": "2-1", "time": 195, "name": "廚房 2-1", "room": "kitchen",
     "tasks": [("dishes", 6), ("cookware", 7), ("drink", 5), ("produce", 6), ("fridge", 7), ("condiment", 5),
               ("dishes", 6), ("cookware", 5), ("drink", 7), ("produce", 6), ("fridge", 5), ("condiment", 7)]},           # 72 件
    {"id": "2-2", "time": 215, "name": "廚房 2-2", "room": "kitchen",
     "tasks": [("dishes", 7), ("cookware", 5), ("drink", 6), ("produce", 7), ("fridge", 5), ("condiment", 6), ("serveware", 5),
               ("utensil", 7), ("dishes", 5), ("drink", 6), ("produce", 5), ("serveware", 7), ("utensil", 6), ("fridge", 7)]},  # 84 件
    {"id": "3-1", "time": 230, "name": "客廳 3-1", "room": "living",
     "tasks": [("gadget", 7), ("cushion", 6), ("plant", 7), ("book", 6), ("toy", 7), ("snack", 7), ("drink", 6),
               ("gadget", 6), ("cushion", 7), ("plant", 6), ("book", 7), ("toy", 6), ("snack", 6), ("drink", 7)]},    # 92 件
    {"id": "4-1", "time": 235, "name": "書房 4-1", "room": "study",
     "tasks": [("book", 7), ("stationery", 7), ("tech", 6), ("decor", 6), ("book", 6), ("stationery", 6), ("tech", 7),
               ("decor", 7), ("book", 6), ("stationery", 7), ("tech", 6), ("decor", 7), ("book", 5)]},                     # 83 件
    {"id": "5-1", "time": 240, "name": "浴室 5-1", "room": "bath",
     "tasks": [("bathcare", 7), ("oral", 6), ("towel", 7), ("bathcare", 6), ("oral", 7), ("towel", 6), ("bathcare", 7),
               ("oral", 6), ("towel", 7), ("bathcare", 6), ("oral", 7), ("towel", 6), ("bathcare", 6)]},                   # 84 件

]

SLOT_CAPACITY = 6   # 暫存槽格數
WORLD = {"w": 360}  # 物理世界寬度（高度依螢幕比例決定，畫面再縮放）
ACTIVE_BINS = 2     # 同時開放的箱子數
