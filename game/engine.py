"""遊戲規則（伺服器端）。

伺服器決定：每局有哪些物品、從房間哪裡掉下來、掉落的先後順序，以及「進箱還是進槽、換箱、輸贏」。
瀏覽器負責：偽 3D 的物理（掉落、疊高、拿走後上面的掉下來）、判斷點到最上面的哪件、動畫和音效。

「一定有解」的做法：
  先照規則排出一條走得通的拿取順序，再「倒過來」決定掉落順序：越早要拿的越晚掉。
  晚掉的東西只會疊在早掉的上面，不會被壓在下面；所以照這條順序拿，
  每次要拿的那件上面都沒東西壓著、一定點得到 → 每局保證有解。
"""
import random
import time

from .levels import CATEGORIES, ROOMS, LEVELS, SLOT_CAPACITY, ACTIVE_BINS, WORLD


def item_size(total):
    """物品大小（物理世界單位，世界寬 360）。件數越多稍微小一點。"""
    f = 0.18 if total <= 48 else 0.17 if total <= 60 else 0.16 if total <= 72 else 0.15 if total <= 84 else 0.145
    return round(WORLD["w"] * f)


class Game:
    SAFE_SLOTS = 4      # 生成時解答最多用到的暫存格（玩家有 6 格，只留 2 格犯錯空間）
    GRACE = 4           # 開場東西掉下來的時間，不算進限時
    DETOUR = 0.7        # 解答中「先放暫存槽」步驟的機率，越高越難（最上面常常是現在用不到的）

    def __init__(self, level_index, rng=None, variants=None):
        """variants：每類有幾種造型 {類別: 數量}（整理階段要「同款排在一起」）。"""
        self.rng = rng or random.Random()
        self.idx = level_index
        self.level = LEVELS[level_index]
        self.room = ROOMS[self.level["room"]]
        self.cap = SLOT_CAPACITY
        self.state = "play"          # play（清空房間）/ tidy（整理擺放）/ won / lost
        self.variants = variants or {}
        self.started = time.time()
        self.seconds = 0
        self.limit = self.level.get("time", 0)
        self.total = sum(n for _, n in self.level["tasks"])
        self.size = item_size(self.total)
        order = [{"cat": c, "need": n} for c, n in self.level["tasks"]]
        self.rng.shuffle(order)
        self.solution = self._solution_sequence(order)    # 一條保證走得通的拿取順序（類別）
        self.items = self._make_items(self.solution)
        self.pending = order                     # 還沒開放的箱子任務
        self.bins = [self._next_bin() for _ in range(ACTIVE_BINS)]
        self.slot = []                           # 暫存槽裡的物品 id（依序）
        self.bin_items = [[] for _ in range(ACTIVE_BINS)]   # 每個箱子目前裝了哪些物品
        self.boxes = []                          # 裝滿的箱子（整理階段要一箱一箱拆開擺好）
        self.mistakes = 0                        # 整理時放錯的次數

    # ---------- 生成 ----------
    def _make_items(self, seq):
        """seq[0] 是第一件要拿的。掉落順序倒過來：最後才拿的最先掉（墊在最底下）。"""
        n = len(seq)
        wall_y = self.room["wall_y"]
        # 幾個「堆」的中心，散在整片地板和家具上，物品落在堆的附近 → 堆成一座座小山
        piles = [(self.rng.uniform(8, 92), self.rng.uniform(wall_y + 4, 94)) for _ in range(max(5, n // 6))]
        items = []
        for k, cat in enumerate(seq):
            if self.rng.random() < 0.4:                 # 四成平均撒滿整片地板
                cx, cy, sx, sy = 50, (wall_y + 96) / 2, 28, (96 - wall_y) / 3.2
            else:                                       # 六成落在某一堆附近
                (cx, cy), sx, sy = self.rng.choice(piles), 9, 6
            items.append({
                "id": k, "cat": cat, "v": self.rng.randrange(100),
                "x": round(min(95, max(5, self.rng.gauss(cx, sx))), 1),          # 掉落位置（地板平面 %）
                "y": round(min(96, max(wall_y + 3, self.rng.gauss(cy, sy))), 1),
                "rot": round(self.rng.uniform(-35, 35), 1),                      # 平躺時轉的角度（度）
                "k": 0,                                                          # 第幾種造型（下面算）
                "drop": n - 1 - k,                                               # 越早要拿的越晚掉
                "alive": True,
            })
        ids = list(range(n))            # 打亂 id，讓 id 看不出解答順序
        self.rng.shuffle(ids)
        for it, new_id in zip(items, ids):
            it["id"] = new_id
        items.sort(key=lambda it: it["id"])
        for it in items:
            it["k"] = it["v"] % max(1, self.variants.get(it["cat"], 1))
        return items

    def _solution_sequence(self, order):
        remain = {}
        for t in order:
            remain[t["cat"]] = remain.get(t["cat"], 0) + t["need"]
        pend = [dict(t) for t in order]
        bins = [dict(pend.pop(0), cur=0) if pend else None for _ in range(ACTIVE_BINS)]
        slot, seq = [], []

        def resolve(b):
            while bins[b] and bins[b]["cur"] >= bins[b]["need"]:
                if not pend:
                    bins[b] = None
                    return
                bins[b] = dict(pend.pop(0), cur=0)
                take = [i for i, c in enumerate(slot) if c == bins[b]["cat"]][: bins[b]["need"]]
                for i in reversed(take):
                    slot.pop(i)
                bins[b]["cur"] += len(take)
                if not take:
                    return

        while sum(remain.values()):
            needed = [b["cat"] for b in bins if b and b["cur"] < b["need"]]
            # 「需要的」裡扣掉已經在暫存槽、之後會被吸走的，避免算錯數量
            open_need = [c for c in needed if remain.get(c, 0) > 0]
            others = [c for c, k in remain.items() if k > 0 and c not in needed]
            if others and len(slot) < self.SAFE_SLOTS and (self.rng.random() < self.DETOUR or not open_need):
                cat = self.rng.choice(others)
            elif open_need:
                cat = self.rng.choice(open_need)
            else:
                cat = self.rng.choice(others)
            remain[cat] -= 1
            seq.append(cat)
            cand = [i for i, b in enumerate(bins) if b and b["cat"] == cat and b["cur"] < b["need"]]
            if cand:
                bi = max(cand, key=lambda i: bins[i]["cur"])
                bins[bi]["cur"] += 1
                resolve(bi)
            else:
                slot.append(cat)
            assert len(slot) < self.cap, "解答序列用光暫存槽（不應發生）"
        return seq


    # ---------- 遊玩 ----------
    def _next_bin(self):
        return dict(self.pending.pop(0), cur=0) if self.pending else None

    def is_blocked(self, item_id, snap):
        """被壓住＝有比它晚掉的物品躺在它的頂面上（和前端 isBlocked 同一條規則）。
        物品只會疊在比它早掉的東西上，所以解答的下一件（還在場上最晚掉的）永遠不會被壓住 → 一定能通關。

        snap 是瀏覽器送來的目前位置 {id: [X, Y, z]}（物理在瀏覽器算，伺服器拿位置來檢查）。
        """
        if item_id not in snap:
            return False
        r, t = self.size * 0.4, self.size * 0.2
        x, y, z = snap[item_id]
        for oid, (ox, oy, oz) in snap.items():
            if oid == item_id or not self.items[oid]["alive"]:
                continue
            if self.items[oid]["drop"] < self.items[item_id]["drop"]:   # 只有「比它晚掉」的才可能壓在它上面
                continue
            if abs(oz - (z + t)) <= 2 and (ox - x) ** 2 + (oy - y) ** 2 < (r * 1.6) ** 2:
                return True
        return False

    def time_left(self):
        if not self.limit:
            return None
        return self.limit + self.GRACE - (time.time() - self.started)

    def check_time(self):
        """時間到了就輸（瀏覽器倒數到 0 時會問一次；每次拿東西也會檢查）。"""
        if self.state == "play" and self.limit and self.time_left() <= 0:
            return self._end(False, "time")
        return []

    def pick(self, item_id, snap=None):
        """玩家拿起某件物品。被壓住的不接受。回傳事件清單。"""
        if self.state != "play" or not (0 <= item_id < len(self.items)):
            return []
        late = self.check_time()
        if late:
            return late
        it = self.items[item_id]
        if not it["alive"]:
            return []
        if snap and self.is_blocked(item_id, snap):
            return [{"t": "blocked", "item": item_id}]
        it["alive"] = False
        events = [{"t": "pick", "item": it["id"]}]
        bi = self._find_bin(it["cat"])
        if bi is not None:
            self.bins[bi]["cur"] += 1
            self.bin_items[bi].append(it["id"])
            events.append({"t": "to_bin", "item": it["id"], "bin": bi, "cur": self.bins[bi]["cur"]})
            self._resolve_full(bi, events)
        else:
            # 同類排在一起：插到同類最後一格後面
            last = max((k for k, oid in enumerate(self.slot) if self.items[oid]["cat"] == it["cat"]), default=-1)
            pos = len(self.slot) if last < 0 else last + 1
            self.slot.insert(pos, it["id"])
            events.append({"t": "to_slot", "item": it["id"], "slot": list(self.slot)})
        events.extend(self._check())     # 一定等落位與換箱都處理完才判定（企劃書 4.6）
        return events

    def _find_bin(self, cat):
        cand = [i for i, b in enumerate(self.bins) if b and b["cat"] == cat and b["cur"] < b["need"]]
        return max(cand, key=lambda i: self.bins[i]["cur"]) if cand else None

    def _resolve_full(self, bi, events):
        while self.bins[bi] and self.bins[bi]["cur"] >= self.bins[bi]["need"]:
            events.append({"t": "bin_done", "bin": bi})
            self.boxes.append({"cat": self.bins[bi]["cat"], "items": self.bin_items[bi]})
            self.bin_items[bi] = []
            nb = self._next_bin()
            self.bins[bi] = nb
            events.append({"t": "bin_new", "bin": bi, "task": dict(nb) if nb else None, "pending": self.pending_view()})
            if nb is None:
                return
            pulled = [oid for oid in self.slot if self.items[oid]["cat"] == nb["cat"]][: nb["need"]]
            if not pulled:
                return
            self.slot = [oid for oid in self.slot if oid not in pulled]
            nb["cur"] += len(pulled)
            self.bin_items[bi].extend(pulled)
            events.append({"t": "slot_to_bin", "items": pulled, "bin": bi, "cur": nb["cur"], "slot": list(self.slot)})

    def _check(self):
        alive = sum(1 for it in self.items if it["alive"])
        if len(self.slot) >= self.cap:
            return self._end(False)
        if alive == 0:
            done = not self.slot and not self.pending and all(b is None for b in self.bins)
            if not done:
                return self._end(False)
            self.state = "tidy"              # 房間清空 → 進入整理階段
            return [{"t": "tidy", "boxes": self.boxes_view()}]
        return []

    # ---------- 整理階段：從箱子拿出來，放到對的收納位置 ----------
    def boxes_view(self):
        return [{"cat": b["cat"], "items": [self.item_brief(i) for i in b["items"]]} for b in self.boxes]

    def item_brief(self, oid):
        it = self.items[oid]
        return {"id": oid, "cat": it["cat"], "v": it["v"], "k": it["k"]}

    def place(self, item_id, home, section):
        """把目前打開的箱子裡的一件，放到 home（類別）的第 section 區（造型）。放錯不會放上去。"""
        if self.state != "tidy" or not self.boxes:
            return []
        box = self.boxes[0]
        if item_id not in box["items"]:
            return []
        it = self.items[item_id]
        if it["cat"] != home or it["k"] != section:
            self.mistakes += 1
            wrong = "home" if it["cat"] != home else "section"
            return [{"t": "misplace", "item": item_id, "wrong": wrong, "mistakes": self.mistakes}]
        box["items"].remove(item_id)
        events = [{"t": "placed", "item": item_id, "home": home, "section": section}]
        if not box["items"]:
            self.boxes.pop(0)
            events.append({"t": "box_next", "boxes": self.boxes_view()})
            if not self.boxes:
                events.extend(self._end(True))
        return events

    def stars(self):
        return 3 if self.mistakes == 0 else 2 if self.mistakes <= 3 else 1

    def _end(self, win, why="slots"):
        self.state = "won" if win else "lost"
        self.seconds = round(time.time() - self.started)
        ev = {"t": "win" if win else "lose", "seconds": self.seconds, "why": why}
        if win:
            ev["stars"], ev["mistakes"] = self.stars(), self.mistakes
        return [ev]

    # ---------- 給前端的畫面資料 ----------
    def pending_view(self):
        return [t["cat"] for t in self.pending]

    def view(self):
        return {
            "idx": self.idx, "id": self.level["id"], "name": self.level["name"], "room": self.level["room"],
            "cap": self.cap, "limit": self.limit, "grace": self.GRACE, "total": self.total, "size": self.size, "world": WORLD,
            "wall_y": self.room["wall_y"], "furniture": [f for f in self.room["furniture"] if f.get("solid", True)],
            "items": [{k: it[k] for k in ("id", "cat", "v", "k", "x", "y", "drop", "rot")} for it in self.items if it["alive"]],
            "homes": self.room["homes"],
            "bins": self.bins, "pending": self.pending_view(),
            "slot": [{"id": oid, "cat": self.items[oid]["cat"], "v": self.items[oid]["v"]} for oid in self.slot],
            "state": self.state,
        }
