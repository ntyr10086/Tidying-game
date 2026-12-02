// 《整理出租屋》前端：只管畫面、動畫、音效。
// 規則都在伺服器（game/engine.py）：這裡把點擊位置送過去，收到事件後照順序播動畫。
(() => {
const C = window.CONFIG, CATS = C.categories, CAP = C.cap, NBINS = C.bins;
const $ = id => document.getElementById(id);
const area = $('area'), field = $('field'), fx = $('fx');
const store = {
  get(k, d) { try { const v = localStorage.getItem('tidy_' + k); return v == null ? d : JSON.parse(v); } catch (e) { return d; } },
  set(k, v) { try { localStorage.setItem('tidy_' + k, JSON.stringify(v)); } catch (e) {} },
};
let player = store.get('player', null);
if (!player) { player = 'p' + Math.random().toString(36).slice(2, 10); store.set('player', player); }
let sound = store.get('sound', true);
let prog = { unlocked: 1, best: {} };
const RM = matchMedia('(prefers-reduced-motion: reduce)').matches;
const T = ms => RM ? Math.min(ms, 80) : ms;
const wait = ms => new Promise(r => setTimeout(r, T(ms)));
const fmt = s => `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`;

// ---- 圖示：有像素圖用圖，沒有用 emoji ----
function icon(cat, v = 0) {
  const sp = C.sprites[cat];
  if (sp && sp.length) return `<img class="px" alt="" draggable="false" src="${sp[v % sp.length]}">`;
  const e = CATS[cat].emoji; return e[v % e.length];
}

// ---- 音效（WebAudio 小音，不用音檔）----
let ac = null;
function tone(f, d = .08, type = 'sine', v = .12, delay = 0) {
  if (!sound) return;
  try {
    ac = ac || new (window.AudioContext || window.webkitAudioContext)();
    const t = ac.currentTime + delay, o = ac.createOscillator(), g = ac.createGain();
    o.type = type; o.frequency.setValueAtTime(f, t); g.gain.setValueAtTime(v, t);
    g.gain.exponentialRampToValueAtTime(.001, t + d); o.connect(g).connect(ac.destination); o.start(t); o.stop(t + d);
  } catch (e) {}
}
const SFX = {
  pick: () => tone(660, .06, 'triangle'), nope: () => tone(180, .12, 'square', .05), bin: () => tone(880, .09), slot: () => tone(300, .12, 'triangle'),
  full: () => [660, 880, 1100].forEach((f, i) => tone(f, .12, 'sine', .1, i * .07)),
  win: () => [523, 659, 784, 1046].forEach((f, i) => tone(f, .2, 'triangle', .12, i * .11)),
  lose: () => [392, 330, 262].forEach((f, i) => tone(f, .25, 'sawtooth', .06, i * .14)),
};

// ---- Socket 連線 ----
const socket = io();
let G = null, busy = false, firstProgress = true;
socket.on('connect', () => { $('status').hidden = true; socket.emit('hello', { player }); });
socket.on('disconnect', () => { $('status').hidden = false; });
socket.on('progress', p => {
  prog = p;
  if (firstProgress) {
    firstProgress = false;
    startLevel(Math.min(C.levels.length - 1, prog.unlocked - 1));
    if (!store.get('seenRules', false)) showRules();
  }
});
socket.on('level', data => { busy = false; sel = null; drag = null; $('shelf').classList.remove('tray'); buildLevel(data); });

function startLevel(idx) {
  $('ov').hidden = true;
  socket.emit('start_level', { idx });
}

// ---- 偽 3D 物理（斜俯視）----
// 世界座標：X 左右、Y 地板平面上的前後（越大越靠近你）、z 離地高度。
// 畫到螢幕上：螢幕 x = X，螢幕 y = Y − z（越高越往上畫）。
// 每件物品是一塊「平躺的厚片」：會往下掉，落在地板、家具頂面或其他物品上；下面的被拿走就再往下掉。
const GRAV = 2400;                 // 重力（世界單位 / 秒²）
let scaleX = 1, scaleY = 1, lastT = 0, acc = 0;

const furnTop = (X, Y) => {        // (X, Y) 這一點的家具頂面高度，沒有家具就是 0（地板）
  let h = 0;
  for (const f of G.furn) if (X >= f.x && X <= f.x + f.w && Y >= f.y && Y <= f.y + f.d) h = Math.max(h, f.h);
  return h;
};
function supportOf(it) {           // 它正下方最高的東西（家具、地板或其他物品）
  let h = furnTop(it.X, it.Y), by = null;
  for (const o of G.live) {
    if (o === it || o.z + G.t > it.z + 0.5) continue;               // 只看比它低的
    if (o.drop > it.drop) continue;                                  // 只會疊在「比它早掉」的東西上 → 保證有解
    const dx = o.X - it.X, dy = o.Y - it.Y;
    if (dx * dx + dy * dy < (G.r * 1.6) ** 2 && o.z + G.t > h) { h = o.z + G.t; by = o; }
  }
  return { h, by };
}
function spawn(it) {
  it.X = it.x / 100 * G.world.w; it.Y = it.y / 100 * G.world.h;
  it.z = it.Y + G.size * (1 + Math.random());    // 從畫面上方外面掉進來
  it.vz = 0; it.vx = 0; it.vy = 0; it.slide = 0; it.landed = false;
  it.el.hidden = false; it.sh.hidden = false;
  G.live.push(it);
}
function step(dt) {
  const W = G.world.w, H = G.world.h, r = G.r, wallY = G.wall_y / 100 * H;
  for (const it of G.live) {
    const sup = supportOf(it);
    it.sup = sup.h;
    if (it.z > sup.h + 0.01) {                       // 在空中：往下掉
      it.vz -= GRAV * dt; it.z += it.vz * dt;
      if (it.z <= sup.h) {                             // 落地
        it.z = sup.h; it.vz = 0;
        if (!it.landed && sup.by) {                    // 第一次落在別的東西上，偏太多就往外滑一下（像從小山滑下來）
          const dx = it.X - sup.by.X, dy = it.Y - sup.by.Y, d = Math.hypot(dx, dy) || 1;
          if (d > r * 0.7) { it.vx = dx / d * 140; it.vy = dy / d * 90; it.slide = 0.3; }
        }
        it.landed = true;
      }
    } else {
      it.z = sup.h;
    }
    if (it.slide > 0) {                                // 滑動中
      it.slide -= dt; it.X += it.vx * dt; it.Y += it.vy * dt;
      it.vx *= 0.9; it.vy *= 0.9;
    }
    it.X = Math.min(W - r, Math.max(r, it.X));
    it.Y = Math.min(H - r * 0.5, Math.max(wallY + r * 0.5, it.Y));
  }
  if (!G.settled) {                                    // 開場掉落時：同一高度太近的互相推開，避免整件疊在同一點
    for (let i = 0; i < G.live.length; i++) for (let j = i + 1; j < G.live.length; j++) {
      const a = G.live[i], b = G.live[j];
      if (Math.abs(a.z - b.z) > G.t * 0.6) continue;
      const dx = b.X - a.X, dy = b.Y - a.Y, d = Math.hypot(dx, dy) || 0.01, min = r * 1.5;
      if (d < min) { const k = (min - d) * 0.15 / d; a.X -= dx * k; a.Y -= dy * k; b.X += dx * k; b.Y += dy * k; }
    }
  }
}
const drawKey = (Y, z) => Math.round(Y + z * 6);      // 越前面、越高的畫在越上面

// 被壓住＝有別的東西「躺在它的頂面上」（高度剛好在它上面一層、而且水平距離夠近）。被壓住的點不到。
// 伺服器（game/engine.py 的 is_blocked）用一模一樣的規則再檢查一次。
function isBlocked(it) {
  for (const o of G.live) {
    if (o === it || o.drop < it.drop || Math.abs(o.z - (it.z + G.t)) > 2) continue;
    const dx = o.X - it.X, dy = o.Y - it.Y;
    if (dx * dx + dy * dy < (G.r * 1.6) ** 2) return true;
  }
  return false;
}

function tick(t) {
  requestAnimationFrame(tick);
  if (!G || !G.live) { lastT = t; return; }
  const dt = Math.min(64, t - (lastT || t)); lastT = t;
  if (G.dropQueue.length) {
    G.dropClock += dt;
    while (G.dropQueue.length && G.dropClock >= G.dropEvery) { G.dropClock -= G.dropEvery; spawn(G.dropQueue.shift()); }
  }
  acc += dt;
  while (acc >= 1000 / 60) { step(1 / 60); acc -= 1000 / 60; }
  if (!G.settled && !G.dropQueue.length && G.live.every(it => it.landed && it.slide <= 0 && it.z <= it.sup + 0.01)) {
    G.calm = (G.calm || 0) + dt; if (G.calm > 250) G.settled = true;
  }
  const s = G.size, hs = s / 2;
  for (const it of G.live) {
    const sy = it.Y - it.z - G.t;                     // 頂面中心的螢幕 y
    it.el.style.transform = `translate(${it.X - hs}px,${sy - hs}px)`;
    it.el.style.zIndex = drawKey(it.Y, it.z) * 2 + 2;
    const gap = Math.max(0, it.z - it.sup), k = Math.max(.35, 1 - gap / 200);
    it.sh.style.transform = `translate(${it.X - G.r * 1.1}px,${it.Y - it.sup - G.r * .62}px) scale(${k})`;
    it.sh.style.zIndex = drawKey(it.Y, it.sup) * 2 + 1;
    const blocked = G.settled && isBlocked(it);         // 被壓住的變暗，提示「現在拿不到」
    if (blocked !== it.blocked) { it.blocked = blocked; it.el.classList.toggle('blocked', blocked); }
  }
}
requestAnimationFrame(tick);

// 點擊：找出點到的物品裡「畫在最上面」的那件
function hitTest(px, py) {
  let best = null, bestKey = -1e9;
  const rx = G.size * .44, ry = G.size * .44 * .72;
  for (const it of G.live) {
    const cx = it.X, cy = it.Y - it.z - G.t / 2;
    const dx = (px - cx) / rx, dy = (py - cy) / (ry + G.t / 2);
    if (dx * dx + dy * dy <= 1) { const k = drawKey(it.Y, it.z); if (k > bestKey) { bestKey = k; best = it; } }
  }
  return best;
}

// ---- 收納位置（牆上的櫃子）：整理階段把東西一件件放回來，同款排在同一區 ----
// 每個收納位置依「這關有哪些造型、各幾件」切成幾區，每區有一格一格的淡淡剪影，放對了就填滿。
function buildHomes(items) {
  const W = G.world.w, H = G.world.h;
  G.homeList = [];
  const count = {};                                      // count[類別][造型] = 件數
  for (const it of items) { (count[it.cat] = count[it.cat] || {}); count[it.cat][it.k] = (count[it.cat][it.k] || 0) + 1; }
  for (const h of G.homes) {
    const c = count[h.cat]; if (!c) continue;
    const X0 = h.x / 100 * W, Y0 = h.y / 100 * H, ww = h.w / 100 * W, hh = h.h / 100 * H;
    const keys = Object.keys(c).map(Number).sort((a, b) => a - b), STEP = .55, GAP = .35;
    const flat = h.kind === 'surface' || h.kind === 'floor';   // 家具頂面、地毯：站著排，後排會被前排擋一點（有遠近）
    let rows = 1, cols, units, cell = 0;                 // 試 1～最多排，挑物品能畫最大的那種
    for (let r = 1; r <= h.rows; r++) {
      const cs = keys.map(k => Math.ceil(c[k] / r));
      const u = cs.reduce((a, n) => a + 1 + (n - 1) * STEP, 0) + (keys.length - 1) * GAP + .2;
      const cl = Math.min(hh / r * (flat ? 1.6 : .92), ww / u);
      if (cl > cell * 1.03) { rows = r; cols = cs; units = u; cell = cl; }
    }
    for (let r = 0; r < rows && !flat; r++) {            // 每一層的木板（掛勾是在上面的橫桿、籃子是編織邊）
      const el = document.createElement('div'); el.className = 'board k-' + h.kind;
      const y = h.kind === 'hooks' ? Y0 + r * hh / rows : Y0 + (r + 1) * hh / rows;
      el.style.cssText = `width:${ww}px;transform:translate(${X0}px,${y - (h.kind === 'basket' ? 5 : 2)}px);--bc:${h.color};z-index:${(h.kind === "basket" ? 45 : 5) + r * 50}`;
      field.appendChild(el);
    }
    const home = { cat: h.cat, X0, Y0, ww, hh, cell, secs: [] };
    let x = X0 + (ww - (units - .2) * cell) / 2;
    keys.forEach((k, si) => {
      const sec = { k, cells: [], x0: x, x1: x + cell * (1 + (cols[si] - 1) * STEP), filled: 0 };
      for (let i = 0; i < c[k]; i++) {
        const r = Math.floor(i / cols[si]), col = i % cols[si];
        const cx = x + col * cell * STEP, cy = h.kind === 'hooks' ? Y0 + r * hh / rows + 2 : Y0 + (r + 1) * hh / rows - cell - 1;   // 站在木板上（包包掛在橫桿下）
        const el = document.createElement('div'); el.className = 'hc ghost s-' + h.kind;
        const z = flat ? 10 + Math.round(cy + cell) * 3 + col : 10 + r * 50 + col;   // 家具上的：越前排畫越上面
        el.style.cssText = `width:${cell}px;height:${cell}px;font-size:${cell * .86}px;transform:translate(${cx}px,${cy}px);z-index:${z}`;
        el.innerHTML = icon(h.cat, k);
        field.appendChild(el); sec.cells.push({ el, cx, cy, size: cell });
      }
      x = sec.x1 + GAP * cell;
      home.secs.push(sec);
    });
    G.homeList.push(home);
  }
}
// 點到哪個收納位置的哪一區（世界座標）
function homeAt(px, py) {
  for (const h of G.homeList) {
    if (px < h.X0 || px > h.X0 + h.ww || py < h.Y0 - 4 || py > h.Y0 + h.hh + 4) continue;
    let best = h.secs[0], bd = 1e9;
    for (const s of h.secs) { const d = px < s.x0 ? s.x0 - px : px > s.x1 ? px - s.x1 : 0; if (d < bd) { bd = d; best = s; } }
    return { home: h, sec: best };
  }
  return null;
}

// ---- 畫關卡 ----
function buildLevel(d) {
  const W = d.world.w, H = Math.max(420, Math.min(900, Math.round(W * area.clientHeight / Math.max(1, area.clientWidth))));
  G = { ...d, world: { w: W, h: H }, itemsById: {}, left: d.items.length, dropQueue: [], dropClock: 0, settled: false, live: [] };
  G.r = d.size * 0.4; G.t = d.size * 0.2;
  G.furn = d.furniture.map(f => ({ x: f.x / 100 * W, y: f.y / 100 * H, w: f.w / 100 * W, d: f.d / 100 * H, h: f.h / 100 * H }));
  G.dropEvery = Math.min(50, 2400 / d.items.length);
  $('lvName').textContent = d.name;
  const room = C.rooms[d.room], bg = C.roomImages[d.room];
  const scene = $('scene');
  scene.style.backgroundImage = bg ? `url(${bg})` : `linear-gradient(${room.wall} ${d.wall_y}%, ${room.floor} ${d.wall_y}%)`;
  scene.innerHTML = bg ? '' : d.furniture.map(f =>      // 沒有背景圖時，用色塊畫家具（頂面＋正面）
    `<div style="left:${f.x}%;top:${f.y - f.h}%;width:${f.w}%;height:${f.d}%;background:${f.top};box-shadow:inset 0 0 0 2px #5a3a4a"></div>` +
    `<div style="left:${f.x}%;top:${f.y + f.d - f.h}%;width:${f.w}%;height:${f.h}%;background:${f.front};box-shadow:inset 0 0 0 2px #5a3a4a"></div>`).join('');
  field.innerHTML = '';
  field.style.width = W + 'px'; field.style.height = H + 'px';
  field.style.setProperty('--s', d.size + 'px');
  const tt = G.t * 0.55;
  d.items.forEach(it => {
    const el = document.createElement('div'); el.className = 'it'; el.hidden = true;
    const flat = `scale(1,.72) rotate(${it.rot}deg)`, ic = icon(it.cat, it.v);
    el.innerHTML = `<div class="dk" style="transform:translateY(${tt}px) ${flat}">${ic}</div>` +
                   `<div class="dk" style="transform:translateY(${tt / 2}px) ${flat}">${ic}</div>` +
                   `<div style="transform:${flat}">${ic}</div>`;
    const sh = document.createElement('div'); sh.className = 'shadow'; sh.hidden = true;
    sh.style.width = G.r * 2.2 + 'px'; sh.style.height = G.r * 1.24 + 'px';
    field.appendChild(sh); field.appendChild(el);
    G.itemsById[it.id] = { ...it, el, sh };
  });
  G.dropQueue = d.items.slice().sort((a, b) => a.drop - b.drop).map(it => G.itemsById[it.id]);
  buildHomes(d.items);
  field.classList.add('playing');                        // 清空階段先藏起家具上、地毯上的位置提示
  G.t0 = performance.now(); G.askedTime = false; G.mistakes = 0;
  $('toast').hidden = true;
  G.slot = d.slot.map(s => ({ ...s, sEl: null }));
  $('slots').innerHTML = ''; $('slots').style.setProperty('--cap', CAP);
  for (let i = 0; i < CAP; i++) { const c = document.createElement('div'); c.className = 'cell'; $('slots').appendChild(c); }
  layout(); renderBins(); renderSlots(true); renderInfo();
}
function layout() {
  if (!G) return;
  scaleX = area.clientWidth / G.world.w; scaleY = area.clientHeight / G.world.h;
  field.style.transform = `scale(${scaleX},${scaleY})`;
  $('slots').style.setProperty('--ss', Math.round($('slots').clientWidth / CAP * .66) + 'px');
}
function binHTML(b) {
  if (!b) return `<div class="lab"><div class="nm">完成</div><div class="ct">✓</div></div>`;
  const c = CATS[b.cat];
  return `<div class="ico">${icon(b.cat)}</div><div class="lab" style="--c:${c.color}"><div class="nm">${c.name}</div><div class="ct">${b.cur}<span> / ${b.need}</span></div><div class="bar"><i style="width:${b.cur / b.need * 100}%"></i></div></div>`;
}
function renderBins() {
  const box = $('bins'); box.style.setProperty('--bc', NBINS);
  if (box.children.length !== NBINS) { box.innerHTML = ''; for (let i = 0; i < NBINS; i++) { const d = document.createElement('div'); d.className = 'bin'; box.appendChild(d); } }
  G.bins.forEach((_, i) => updateBin(i));
}
function updateBin(i, cls) {
  const d = $('bins').children[i], b = G.bins[i];
  d.innerHTML = binHTML(b); d.classList.toggle('closed', !b);
  if (b) d.style.setProperty('--c', CATS[b.cat].color);
  if (cls) { d.classList.remove(cls); void d.offsetWidth; d.classList.add(cls); }
}
function renderSlots(show) {
  const box = $('slots');
  G.slot.forEach((it, i) => {
    if (!it.sEl) { it.sEl = document.createElement('div'); it.sEl.className = 'sitem' + (show ? '' : ' hide'); it.sEl.innerHTML = icon(it.cat, it.v); box.appendChild(it.sEl); }
    it.sEl.style.left = `calc((100% - ${(CAP - 1) * 4}px) / ${CAP} * ${i} + ${i * 4}px)`;
    it.sEl.style.width = `calc((100% - ${(CAP - 1) * 4}px) / ${CAP})`;
  });
  $('shelf').classList.toggle('warn', CAP - G.slot.length <= 2);
}
function timeLeft() { return G.limit ? G.limit + G.grace - (performance.now() - G.t0) / 1000 : null; }
function renderInfo() {
  if (G.state === 'tidy') {
    const n = G.boxes.reduce((a, b) => a + b.items.length, 0);
    $('left').textContent = `整理中 · 剩 ${n} 件 · 放錯 ${G.mistakes}`;
    $('left').classList.remove('hurry');
    $('pend').textContent = G.boxes.length > 1 ? `還有 ${G.boxes.length - 1} 箱要拆` : G.boxes.length ? '最後一箱了' : '';
    return;
  }
  const tl = timeLeft();
  $('left').textContent = `剩 ${G.left} 件 · 暫存 ${G.slot.length}/${CAP}` + (tl != null && G.state === 'play' ? ` · ⏱ ${fmt(Math.max(0, Math.ceil(Math.min(tl, G.limit))))}` : '');
  $('left').classList.toggle('hurry', tl != null && tl < 20 && G.state === 'play');
  $('pend').textContent = G.pending.length ? `下一箱：${CATS[G.pending[0]].name}（後面還有 ${G.pending.length} 箱）` : '最後的箱子了';
}
// 倒數計時：時間到了問伺服器（伺服器自己算時間，真的到了才判輸）
setInterval(() => {
  if (!G || G.state !== 'play') return;
  renderInfo();
  if (timeLeft() <= 0 && !busy && !G.askedTime) {
    G.askedTime = true; busy = true;
    socket.timeout(5000).emit('time_up', {}, async (err, res) => {
      try { if (!err && res && res.events.length) await play(res.events); else G.askedTime = false; }
      finally { busy = false; }
    });
  }
}, 250);

// ---- 動畫 ----
const center = el => { const r = el.getBoundingClientRect(); return { x: r.left + r.width / 2, y: r.top + r.height / 2 }; };
const itemPx = () => (G ? G.size * scaleX : 50);
const slotPx = () => parseFloat($('slots').style.getPropertyValue('--ss')) || 30;
function fly(html, from, to, fs, ts, dur = 320, arc = 50) {
  const d = document.createElement('div'); d.className = 'fly'; d.innerHTML = html;
  d.style.cssText = `left:${from.x}px;top:${from.y}px;font-size:${fs}px`; fx.appendChild(d);
  const dx = to.x - from.x, dy = to.y - from.y, k = ts / fs;
  const tr = (p, a, sc) => `translate(calc(-50% + ${dx * p}px),calc(-50% + ${dy * p - a}px)) scale(${sc})`;
  const a = d.animate([{ transform: tr(0, 0, 1.15) }, { transform: tr(.5, arc, (1.15 + k) / 2), offset: .5 }, { transform: tr(1, 0, k) }], { duration: T(dur), easing: 'ease-in-out' });
  return a.finished.then(() => d.remove(), () => d.remove());
}
const binTarget = i => { const b = $('bins').children[i]; return center(b.querySelector('.ico') || b); };

// ---- 點擊：找出點到「最上面」的那件，把它的編號送給伺服器 ----
area.addEventListener('pointerdown', e => {
  e.preventDefault();
  if (G && G.state === 'tidy') { tidyTap(e.clientX, e.clientY); return; }
  if (busy || !G || G.state !== 'play' || !G.settled) return;
  const r = area.getBoundingClientRect();
  const hit = hitTest((e.clientX - r.left) / scaleX, (e.clientY - r.top) / scaleY);
  if (!hit) return;
  if (isBlocked(hit)) {                                  // 上面有東西壓著：拿不起來，抖一下
    hit.el.classList.remove('nope'); void hit.el.offsetWidth; hit.el.classList.add('nope'); SFX.nope();
    return;
  }
  busy = true;
  const snap = {};                                       // 目前每件物品的位置，給伺服器檢查「有沒有被壓住」
  for (const o of G.live) snap[o.id] = [Math.round(o.X * 10) / 10, Math.round(o.Y * 10) / 10, Math.round(o.z * 10) / 10];
  socket.timeout(5000).emit('pick', { id: hit.id, snap }, async (err, res) => {
    try { if (!err && res && res.events.length) await play(res.events); }
    finally { busy = false; }
  });
});

async function play(events) {
  let pickedFrom = null, picked = null;
  for (const ev of events) {
    if (ev.t === 'pick') {
      picked = G.itemsById[ev.item]; pickedFrom = center(picked.el); picked.el.remove();
      G.live = G.live.filter(o => o !== picked); picked.sh.remove();   // 拿走後，壓在它上面的東西下一格就會往下掉
      delete G.itemsById[ev.item]; G.left--; SFX.pick();
    } else if (ev.t === 'to_bin') {
      await fly(icon(picked.cat, picked.v), pickedFrom, binTarget(ev.bin), itemPx() * .86, 30);
      G.bins[ev.bin].cur = ev.cur; SFX.bin(); updateBin(ev.bin, 'bump'); renderInfo();
    } else if (ev.t === 'to_slot') {
      const obj = { id: picked.id, cat: picked.cat, v: picked.v, sEl: null };
      const old = Object.fromEntries(G.slot.map(s => [s.id, s]));
      G.slot = ev.slot.map(id => old[id] || obj);
      renderSlots(); renderInfo();
      await fly(icon(picked.cat, picked.v), pickedFrom, center(obj.sEl), itemPx() * .86, slotPx());
      obj.sEl.classList.remove('hide'); SFX.slot();
    } else if (ev.t === 'bin_done') {
      const box = $('bins').children[ev.bin];
      box.classList.add('done'); SFX.full(); await wait(380);
      box.classList.remove('done'); box.classList.add('leave'); await wait(300); box.classList.remove('leave');
    } else if (ev.t === 'bin_new') {
      G.bins[ev.bin] = ev.task; G.pending = ev.pending;
      updateBin(ev.bin, ev.task ? 'enter' : null); renderInfo();
      if (ev.task) await wait(320);
    } else if (ev.t === 'slot_to_bin') {
      const pulled = G.slot.filter(s => ev.items.includes(s.id)), target = binTarget(ev.bin), b = G.bins[ev.bin];
      G.slot = G.slot.filter(s => !ev.items.includes(s.id));
      await Promise.all(pulled.map((s, k) => {
        const f = center(s.sEl); s.sEl.remove();
        return wait(k * 60).then(() => fly(icon(s.cat, s.v), f, target, slotPx(), 30, 300, 40)).then(() => { b.cur++; SFX.bin(); updateBin(ev.bin, 'bump'); });
      }));
      b.cur = ev.cur; updateBin(ev.bin); renderSlots(); renderInfo(); await wait(160);
    } else if (ev.t === 'blocked') {                       // 伺服器判定被壓住
      const it = G.itemsById[ev.item]; if (it) { it.el.classList.remove('nope'); void it.el.offsetWidth; it.el.classList.add('nope'); } SFX.nope();
    } else if (ev.t === 'tidy') {
      startTidy(ev.boxes);
    } else if (ev.t === 'win' || ev.t === 'lose') {
      renderInfo(); end(ev);
    }
  }
}

// ---- 整理階段：房間清空後，從箱子拿出來，親手擺回櫃子 ----
let sel = null, drag = null;
function toast(html, ms = 2600) {
  const t = $('toast'); t.innerHTML = html; t.hidden = false;
  clearTimeout(toast.h); toast.h = setTimeout(() => { t.hidden = true; }, ms);
}
function startTidy(boxes) {
  G.state = 'tidy'; G.boxes = boxes;
  field.classList.remove('playing');
  $('shelf').classList.remove('warn'); $('shelf').classList.add('tray');
  toast('<b>房間清空了！</b>現在把箱子裡的東西擺回房間：書櫃、床上、桌上、沙發、地毯……點下面的東西，再點它的位置。同款要放同一區。', 4500);
  openBox();
}
function openBox() {
  const box = $('slots'); box.innerHTML = '';
  const b = G.boxes[0]; if (!b) return;
  const n = Math.max(CAP, b.items.length);
  box.style.setProperty('--cap', n);
  for (let i = 0; i < n; i++) { const c = document.createElement('div'); c.className = 'cell'; box.appendChild(c); }
  b.items.forEach(it => {
    const d = document.createElement('div'); d.className = 'sitem titem'; d.innerHTML = icon(it.cat, it.v);
    d.addEventListener('pointerdown', e => { e.preventDefault(); select(it); drag = { it, x: e.clientX, y: e.clientY, el: null }; });
    it.sEl = d; box.appendChild(d);
  });
  box.style.setProperty('--ss', Math.round(box.clientWidth / n * .66) + 'px');
  G.trayN = n; packTray();
  tidyBins(); renderInfo();
  select(b.items[0]);
}
function packTray() {                                     // 箱子裡剩下的東西靠左排好
  const n = G.trayN;
  (G.boxes[0] ? G.boxes[0].items : []).forEach((it, i) => {
    it.sEl.style.left = `calc((100% - ${(n - 1) * 4}px) / ${n} * ${i} + ${i * 4}px)`;
    it.sEl.style.width = `calc((100% - ${(n - 1) * 4}px) / ${n})`;
  });
}
function tidyBins() {
  const b0 = G.boxes[0], b1 = G.boxes[1], el = $('bins').children;
  const card = (b, label) => b ? `<div class="ico">${icon(b.cat)}</div><div class="lab" style="--c:${CATS[b.cat].color}"><div class="nm">${label}</div><div class="ct">${CATS[b.cat].name}<span> ${b.items.length} 件</span></div></div>`
                              : `<div class="lab"><div class="nm">${label}</div><div class="ct">—</div></div>`;
  el[0].innerHTML = card(b0, '拆箱中'); el[0].classList.toggle('closed', !b0);
  if (el[1]) { el[1].innerHTML = card(b1, '下一箱'); el[1].classList.toggle('closed', !b1); }
}
function select(it) {
  if (sel && sel.sEl) sel.sEl.classList.remove('sel');
  sel = it || null; if (sel && sel.sEl) sel.sEl.classList.add('sel');
}
document.addEventListener('pointermove', e => {
  if (!drag) return;
  if (!drag.el && Math.hypot(e.clientX - drag.x, e.clientY - drag.y) > 10) {
    drag.el = document.createElement('div'); drag.el.className = 'fly drag'; drag.el.innerHTML = icon(drag.it.cat, drag.it.v);
    drag.el.style.fontSize = slotPx() * 1.2 + 'px'; fx.appendChild(drag.el);
  }
  if (drag.el) drag.el.style.transform = `translate(${e.clientX}px,${e.clientY}px) translate(-50%,-60%)`;
});
document.addEventListener('pointerup', e => {
  if (!drag) return;
  const d = drag; drag = null;
  if (d.el) { d.el.remove(); const r = area.getBoundingClientRect(); if (e.clientY > r.top && e.clientY < r.bottom) tidyTap(e.clientX, e.clientY); }
});
function tidyTap(cx, cy) {
  if (busy || !sel) return;
  const r = area.getBoundingClientRect();
  const hit = homeAt((cx - r.left) / scaleX, (cy - r.top) / scaleY);
  if (!hit) { toast('放到房間裡淡淡的剪影那邊喔', 1400); return; }
  const it = sel; busy = true;
  socket.timeout(5000).emit('place', { id: it.id, home: hit.home.cat, section: hit.sec.k }, async (err, res) => {
    try { if (!err && res) await playTidy(res.events, it, hit); }
    finally { busy = false; }
  });
}
async function playTidy(events, it, hit) {
  for (const ev of events) {
    if (ev.t === 'placed') {
      const cell = hit.sec.cells[hit.sec.filled++];
      const r = area.getBoundingClientRect();
      const to = { x: r.left + (cell.cx + cell.size / 2) * scaleX, y: r.top + (cell.cy + cell.size / 2) * scaleY };
      const from = center(it.sEl); it.sEl.remove();
      const b = G.boxes[0]; b.items = b.items.filter(o => o.id !== it.id); sel = null;
      tidyBins(); renderInfo(); packTray();
      if (b.items.length) select(b.items[0]);
      await fly(icon(it.cat, it.v), from, to, slotPx(), cell.size * scaleX * .9, 280, 40);
      cell.el.classList.remove('ghost'); cell.el.classList.add('put'); SFX.bin();
      if (hit.sec.filled === hit.sec.cells.length) { SFX.full(); hit.sec.cells.forEach(c => c.el.classList.add('done')); }
    } else if (ev.t === 'misplace') {
      G.mistakes = ev.mistakes; SFX.nope(); renderInfo();
      const cells = ev.wrong === 'home' ? hit.home.secs.flatMap(s => s.cells) : hit.sec.cells;
      cells.forEach(c => { c.el.classList.remove('bad'); void c.el.offsetWidth; c.el.classList.add('bad'); });
      if (it.sEl) { it.sEl.classList.remove('nope'); void it.sEl.offsetWidth; it.sEl.classList.add('nope'); }
      toast(ev.wrong === 'home' ? `${CATS[it.cat].name}不是放這裡的` : '這區是別的款式，同款要放一起', 1500);
    } else if (ev.t === 'box_next') {
      G.boxes = ev.boxes; await wait(250);
      if (G.boxes.length) { SFX.full(); openBox(); }
      else { $('slots').innerHTML = ''; tidyBins(); renderInfo(); }
    } else if (ev.t === 'win') {
      G.boxes = []; renderInfo(); await wait(1200); end(ev);
    }
  }
}

// ---- 結算、選單 ----
function end(ev) {
  const win = ev.t === 'win';
  G.state = win ? 'won' : 'lost';
  if (win) { SFX.win(); prog = ev.progress; } else SFX.lose();
  const next = win && G.idx < C.levels.length - 1;
  $('toast').hidden = true;
  const st = n => '<div class="stars">' + '★'.repeat(n) + '<i>' + '★'.repeat(3 - n) + '</i></div>';
  showCard(win
    ? `<h2>房間整理好了！</h2>${st(ev.stars)}<p>${G.name}，用時 ${fmt(ev.seconds)}${ev.record ? '，新紀錄' : ''}，擺放時放錯 ${ev.mistakes} 次。${ev.stars < 3 ? '一次都不放錯就有三顆星。' : ''}</p>`
    : ev.why === 'time'
    ? `<h2>時間到了</h2><p>沒在時間內清空房間。先找箱子要的東西，眼睛先掃最上面那層。</p>`
    : `<h2>暫存架滿了</h2><p>${CAP} 格都塞滿，沒地方放了。先找箱子要的東西，用不到的別亂拿。</p>`,
    [next ? ['下一關', () => startLevel(G.idx + 1), 1] : null, [win ? '再玩一次' : '重來', () => startLevel(G.idx), !next], ['選關卡', showMenu, 0]].filter(Boolean));
}
function showCard(html, buttons) {
  const c = $('card'); c.innerHTML = html + '<div class="row"></div>';
  buttons.forEach(([t, fn, main]) => {
    const b = document.createElement('button'); b.className = 'btn' + (main ? ' main' : '');
    if (!main) { b.style.background = '#e9dcc8'; b.style.color = '#2b2118'; }
    b.textContent = t; b.onclick = () => { $('ov').hidden = true; fn(); }; c.querySelector('.row').appendChild(b);
  });
  $('ov').hidden = false;
}
function showMenu() {
  const c = $('card');
  c.innerHTML = '<h2>整理出租屋</h2><p>把房間裡的東西收進上面的箱子。</p>' + C.levels.map((lv, i) => {
    const lock = i >= prog.unlocked, pb = prog.best[lv.id], ps = (prog.stars || {})[lv.id] || 0;
    const em = lv.cats.slice(0, 4).map(k => CATS[k].emoji[0]).join('');
    return `<button class="lv" data-i="${i}" ${lock ? 'disabled' : ''}><span class="em">${em}</span><span><b>${lv.name}</b><small>${lv.cats.length} 類 · ${lv.total} 件 · 限時 ${fmt(lv.time)}</small></span><span class="st">${lock ? '未解鎖' : pb ? `${'★'.repeat(ps)}<br>最佳 ${fmt(pb)}` : '可玩'}</span></button>`;
  }).join('') + '<p class="note">進度存在執行 app.py 的電腦裡（data/progress.json）。</p>';
  c.querySelectorAll('.lv').forEach(b => b.onclick = () => startLevel(+b.dataset.i));
  $('ov').hidden = false;
}
function showRules() {
  showCard(`<h2>怎麼玩</h2><ol class="rules"><li>點房間裡的物品，只拿得到最上面那件（被壓住的會變暗）。</li><li>符合上方箱子類別的會飛進箱子；不符合的放上暫存架。</li><li>箱子裝滿就換下一箱，暫存架上同類的會自己飛進去。</li><li>暫存架 ${CAP} 格全滿、或時間到就輸。</li><li>房間清空後要整理：把箱子裡的東西一件件擺回房間裡它的位置（書櫃、床上、桌上、地毯…），同款放同一區。放錯會扣星星。</li></ol><p>每關都一定解得開，但要動作快、別亂拿。</p>`,
    [['開始整理', () => store.set('seenRules', true), 1]]);
}

$('bMenu').onclick = () => { if (!busy) showMenu(); };
$('bRe').onclick = () => { if (!busy && G) startLevel(G.idx); };
const sndLabel = () => $('bSnd').textContent = sound ? '音效開' : '音效關'; sndLabel();
$('bSnd').onclick = () => { sound = !sound; store.set('sound', sound); sndLabel(); SFX.pick(); };
new ResizeObserver(() => layout()).observe(area);
window.__tidy = { get G() { return G; }, get scale() { return [scaleX, scaleY]; }, get busy() { return busy; }, hitTest: (x, y) => hitTest(x, y), isBlocked: it => isBlocked(it) };   // 除錯用
})();
