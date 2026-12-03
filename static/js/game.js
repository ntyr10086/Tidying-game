// 《整理出租屋》前端：只管畫面、動畫、音效。
// 規則都在伺服器（game/engine.py）：這裡把點擊位置送過去，收到事件後照順序播動畫。
(() => {
const C = window.CONFIG, CATS = C.categories, CAP = C.cap, NBINS = C.bins;
const $ = id => document.getElementById(id);
const area = $('area'), field = $('field'), fx = $('fx'), world = $('world');
const V = { ox: 0, oy: 0, ww: 0, wh: 0, max: 0, pano: false };   // 房間怎麼放在畫面上：縮放後的大小、左右拖到哪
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
socket.on('level', data => { busy = false; sel = null; drag = null; closeCab(true); $('shelf').classList.remove('tray'); buildLevel(data); });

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
// 有 zones 的房間：東西只能待在地板、床上、桌面這些區域（滑出去就拉回最近的區域）
function inZone(it, W, H) {
  let best = null, bd = 1e9;
  for (const z of G.zones) {
    const x0 = z[0] / 100 * W, y0 = z[1] / 100 * H, x1 = z[2] / 100 * W, y1 = z[3] / 100 * H;
    const cx = Math.min(x1, Math.max(x0, it.X)), cy = Math.min(y1, Math.max(y0, it.Y)), dd = (cx - it.X) ** 2 + (cy - it.Y) ** 2;
    if (dd < bd) { bd = dd; best = [cx, cy]; }
    if (dd === 0) return;
  }
  if (best) { it.X = best[0]; it.Y = best[1]; }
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
    it.Y = Math.min(G.zones ? H * .95 : H - r * 0.5, Math.max(wallY + r * 0.5, it.Y));   // 有 zones 的房間：底下留一點，不要被畫面下緣切到
    if (G.zones) inZone(it, W, H);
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
    const sy = it.Y - it.z;                           // 底部碰到的位置（站在地上或別的東西上）
    it.el.style.transform = `translate(${it.X - hs}px,${sy - s}px)`;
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
  const rx = G.size * .42, ry = G.size * .46;          // 直立的圖：以圖的中心算
  for (const it of G.live) {
    const cx = it.X, cy = it.Y - it.z - G.size / 2;
    const dx = (px - cx) / rx, dy = (py - cy) / ry;
    if (dx * dx + dy * dy <= 1) { const k = drawKey(it.Y, it.z); if (k > bestKey) { bestKey = k; best = it; } }
  }
  return best;
}

// ---- 畫關卡 ----
function buildLevel(d) {
  const bgUrl = C.roomImages[d.room], wide = !!(bgUrl && bgUrl.endsWith('.webp'));   // 素材包的房間圖：橫的、整張完整顯示
  $('app').classList.toggle('wide', wide); area.classList.toggle('wide', wide);
  V.pano = false; V.ox = null;                                  // 新關卡：從房間中間開始看
  const W = d.world.w, H = wide ? Math.round(W * 559 / 1024)
    : Math.max(420, Math.min(900, Math.round(W * area.clientHeight / Math.max(1, area.clientWidth))));
  G = { ...d, wide, world: { w: W, h: H }, itemsById: {}, left: d.items.length, dropQueue: [], dropClock: 0, settled: false, live: [] };
  G.r = d.size * 0.4; G.t = d.size * 0.2;
  G.furn = d.furniture.map(f => ({ x: f.x / 100 * W, y: f.y / 100 * H, w: f.w / 100 * W, d: f.d / 100 * H, h: f.h / 100 * H }));
  G.dropEvery = Math.min(50, 2400 / d.items.length);
  $('lvName').textContent = d.name;
  const room = C.rooms[d.room], bg = C.roomImages[d.room];
  const scene = $('scene');
  scene.style.backgroundImage = bg ? `url(${bg})` : `linear-gradient(${room.wall} ${d.wall_y}%, ${room.floor} ${d.wall_y}%)`;
  scene.style.imageRendering = bg && bg.endsWith('.webp') ? 'auto' : '';   // 素材包的手繪背景不要像素化
  scene.innerHTML = bg ? '' : d.furniture.map(f =>      // 沒有背景圖時，用色塊畫家具（頂面＋正面）
    `<div style="left:${f.x}%;top:${f.y - f.h}%;width:${f.w}%;height:${f.d}%;background:${f.top};box-shadow:inset 0 0 0 2px #5a3a4a"></div>` +
    `<div style="left:${f.x}%;top:${f.y + f.d - f.h}%;width:${f.w}%;height:${f.h}%;background:${f.front};box-shadow:inset 0 0 0 2px #5a3a4a"></div>`).join('');
  field.innerHTML = '';
  field.style.width = W + 'px'; field.style.height = H + 'px';
  field.style.setProperty('--s', d.size + 'px');
  d.items.forEach(it => {
    const el = document.createElement('div'); el.className = 'it'; el.hidden = true;
    const tilt = ((it.rot % 30) + 30) % 30 - 15;                 // 直立的貼紙，只歪一點點（不壓扁、不躺平）
    el.innerHTML = `<div style="transform:rotate(${tilt * .7}deg)">${icon(it.cat, it.v)}</div>`;
    const sh = document.createElement('div'); sh.className = 'shadow'; sh.hidden = true;
    sh.style.width = G.r * 2.2 + 'px'; sh.style.height = G.r * 1.24 + 'px';
    field.appendChild(sh); field.appendChild(el);
    G.itemsById[it.id] = { ...it, el, sh };
  });
  G.dropQueue = d.items.slice().sort((a, b) => a.drop - b.drop).map(it => G.itemsById[it.id]);
  closeCab(true); $('badges').innerHTML = '';
  G.t0 = performance.now(); G.askedTime = false; G.mistakes = 0;
  $('toast').hidden = true;
  $('mini').style.backgroundImage = bg ? `url(${bg})` : '';
  $('bins').hidden = false; $('chips').hidden = true; area.classList.remove('dim', 'cab-open');
  G.slot = d.slot.map(s => ({ ...s, sEl: null }));
  $('slots').innerHTML = ''; $('slots').style.setProperty('--cap', CAP);
  for (let i = 0; i < CAP; i++) { const c = document.createElement('div'); c.className = 'cell'; $('slots').appendChild(c); }
  layout(); renderBins(); renderSlots(true); renderInfo();
  setTimeout(() => { if (G && G.state === 'play') toast('點最上面的東西，收進對的箱子', 3500); }, T(400));
}
function layout() {
  if (!G) return;
  const aw = area.clientWidth, ah = area.clientHeight, W = G.world.w, H = G.world.h;
  if (!G.wide) {                                              // 像素客廳：整個房間剛好填滿
    scaleX = aw / W; scaleY = ah / H; V.ww = aw; V.wh = ah; V.max = 0; V.ox = 0; V.oy = 0;
  } else {                                                    // 橫的房間：照高度放大，左右拖著看；「看全景」就整張縮進來
    let s = ah / H;
    if (V.pano || W * s <= aw) s = Math.min(aw / W, ah / H);
    scaleX = scaleY = s; V.ww = W * s; V.wh = H * s; V.max = V.ww - aw > 1 ? V.ww - aw : 0; V.oy = (ah - V.wh) / 2;
    V.ox = V.max ? clampX(V.ox == null ? -V.max / 2 : V.ox) : (aw - V.ww) / 2;
  }
  world.style.width = V.ww + 'px'; world.style.height = V.wh + 'px';
  field.style.transform = `scale(${scaleX},${scaleY})`;
  applyPan();
  $('slots').style.setProperty('--ss', Math.round(Math.min(56, $('slots').clientWidth / (G.state === 'tidy' ? TRAY : CAP)) * .7) + 'px');
}
const clampX = x => Math.min(0, Math.max(-V.max, x));
function applyPan(glide) {
  world.classList.toggle('glide', !!glide);
  world.style.transform = `translate(${V.ox}px,${V.oy}px)`;
  const can = V.max > 0;
  $('eL').hidden = !can || V.ox > -2; $('eR').hidden = !can || V.ox < -V.max + 2;
  $('bPano').hidden = !(G && G.wide && (can || V.pano));
  $('bPano').querySelector('span').textContent = V.pano ? '放大看' : '看全景';
  $('mini').hidden = !can;
  if (can) { const b = $('miniBox'); b.style.left = (-V.ox / V.ww * 100) + '%'; b.style.width = (area.clientWidth / V.ww * 100) + '%'; }
}
function panTo(x, glide = true) {                             // 讓房間裡的這個位置（縮放後的像素）跑到畫面中間
  if (!V.max) return;
  V.ox = clampX(area.clientWidth / 2 - x); applyPan(glide);
}
$('eL').onclick = e => { e.stopPropagation(); V.ox = clampX(V.ox + area.clientWidth * .6); applyPan(true); };
$('eR').onclick = e => { e.stopPropagation(); V.ox = clampX(V.ox - area.clientWidth * .6); applyPan(true); };
$('bPano').onclick = e => { e.stopPropagation(); V.pano = !V.pano; layout(); };
$('mini').addEventListener('pointerdown', e => {
  e.stopPropagation(); e.preventDefault();
  const r = $('mini').getBoundingClientRect(); panTo((e.clientX - r.left) / r.width * V.ww);
});
for (const id of ['eL', 'eR', 'bPano']) $(id).addEventListener('pointerdown', e => e.stopPropagation());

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
    it.sEl.style.left = `calc((100% - ${(CAP - 1) * 6}px) / ${CAP} * ${i} + ${i * 6}px)`;
    it.sEl.style.width = `calc((100% - ${(CAP - 1) * 6}px) / ${CAP})`;
  });
  $('shelf').classList.toggle('warn', CAP - G.slot.length <= 2);
}
function timeLeft() { return G.limit ? G.limit + G.grace - (performance.now() - G.t0) / 1000 : null; }
function renderInfo() {
  if (G.state === 'tidy') {
    const n = G.store.reduce((a, c) => a + c.total - c.count, 0);
    $('left').textContent = `收納 · 還有 ${n} 件 · 放錯 ${G.mistakes} 次`;
    $('left').classList.remove('hurry');
    const nx = G.boxesLeft[0];
    $('pend').textContent = (G.loose.length ? `托盤上：${CATS[G.curCat].name} ${G.loose.length} 件` : '托盤空了') +
      (nx ? ` · 下一箱：${CATS[nx.cat].name}` + (G.boxesLeft.length > 1 ? `（後面還有 ${G.boxesLeft.length - 1} 箱）` : '') : ' · 最後一箱了');
    $('trayT').innerHTML = `托盤 <b>${G.loose.length}</b> 件`;
    $('trayS').textContent = '先點一件，再點櫃子';
    return;
  }
  const tl = timeLeft();
  $('left').textContent = `剩 ${G.left} 件` + (tl != null && G.state === 'play' ? ` · ⏱ ${fmt(Math.max(0, Math.ceil(Math.min(tl, G.limit))))}` : '');
  $('left').classList.toggle('hurry', tl != null && tl < 20 && G.state === 'play');
  $('pend').textContent = G.pending.length ? `下一箱：${CATS[G.pending[0]].name} · 後面還有 ${G.pending.length} 箱` : '最後的箱子了';
  $('trayT').innerHTML = `暫存托盤 <b>${G.slot.length} / ${CAP}</b>`;
  $('trayS').textContent = '放滿就輸囉';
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

// ---- 點房間：按下去拖動＝左右看房間；沒拖動就放開＝點東西 ----
let pan = null;
area.addEventListener('pointerdown', e => {
  e.preventDefault();
  pan = { x: e.clientX, y: e.clientY, ox: V.ox, moved: false };
});
document.addEventListener('pointermove', e => {
  if (!pan) return;
  const dx = e.clientX - pan.x;
  if (!pan.moved && Math.abs(dx) > 8 && V.max) { pan.moved = true; area.classList.add('panning'); }
  if (pan.moved) { V.ox = clampX(pan.ox + dx); applyPan(); }
});
document.addEventListener('pointerup', e => {
  if (!pan) return;
  const p = pan; pan = null; area.classList.remove('panning');
  if (!p.moved) tapRoom(p.x, p.y);
});
document.addEventListener('pointercancel', () => { pan = null; area.classList.remove('panning'); });

function tapRoom(cx, cy) {
  if (G && G.state === 'tidy') { tidyTap(cx, cy); return; }
  if (busy || !G || G.state !== 'play' || !G.settled) return;
  const r = world.getBoundingClientRect();
  const hit = hitTest((cx - r.left) / scaleX, (cy - r.top) / scaleY);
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
}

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
      startTidy(ev);
    } else if (ev.t === 'win' || ev.t === 'lose') {
      renderInfo(); end(ev);
    }
  }
}

// ---- 整理階段：打開收納家具，把東西一件件放上層板 ----
// 房間清空後，箱子一箱箱拆開放在下面的托盤。點房間裡的收納家具（書櫃、衣櫃、冰箱、抽屜、玩具箱…）
// 門會打開，裡面是一層層的層板。東西照原本的比例有大有小（大熊、小書、長麵包），放上去會自己靠攏排好。
// 一層放不下就換一層；想重排就點層板上的東西把它拿下來。家具放滿會自動關上。
let sel = null, drag = null, cab = null;
const TRAY = 8;
const info = {};                                            // 物品編號 → {cat, v, size}
function toast(html, ms = 2600) {
  const t = $('toast'); t.innerHTML = html; t.hidden = false;
  clearTimeout(toast.h); toast.h = setTimeout(() => { t.hidden = true; }, ms);
}
const remember = list => list.forEach(o => { info[o.id] = o; });
function startTidy(ev) {
  G.state = 'tidy'; G.mistakes = 0; remember(ev.loose);
  G.store = ev.store.map(c => ({ ...c, rect: G.storage.find(s => s.cat === c.cat) }));
  G.plan = ev.plan; G.loose = ev.loose; G.boxesLeft = ev.boxes; G.curCat = ev.loose.length ? ev.loose[0].cat : null;
  $('shelf').classList.remove('warn'); $('shelf').classList.add('tray');
  $('bins').hidden = true; $('chips').hidden = false;
  buildBadges(); buildChips(); renderTray(); renderInfo(); layout();
  toast('<b>房間清空了！</b>點有標籤的櫃子打開，再點層板放進去', 5000);
}
function buildBadges() {                                   // 房間裡每個收納家具上的小標籤（點了打開）
  const box = $('badges'); box.innerHTML = '';
  G.store.forEach((c, ci) => {
    const r = c.rect, d = document.createElement('div');
    d.className = 'sbadge'; d.dataset.ci = ci;
    d.style.cssText = `left:${r.x}%;top:${r.y}%;width:${r.w}%;height:${r.h}%`;
    d.innerHTML = `<span>${icon(c.cat)}<b></b></span>`;
    box.appendChild(d); c.badge = d;
  });
  updateBadges();
  requestAnimationFrame(() => {                              // 靠邊的家具：標籤往內推，不要被切掉
    const ar = box.getBoundingClientRect();
    G.store.forEach(c => {
      const sp = c.badge.querySelector('span'), r = sp.getBoundingClientRect();
      const dx = Math.max(0, ar.left + 4 - r.left) - Math.max(0, r.right - (ar.right - 4));
      if (dx) sp.style.translate = `${dx}px 0`;
    });
  });
}
function buildChips() {                                    // 上面一排：每個收納家具的快捷鈕（房間拖到哪都點得到）
  const box = $('chips'); box.innerHTML = '';
  G.store.forEach((c, ci) => {
    const b = document.createElement('button'); b.className = 'chip'; b.dataset.ci = ci;
    b.onclick = () => { if (!busy) openCab(ci); };
    box.appendChild(b); c.chip = b;
  });
  updateBadges();
}
function updateBadges() {
  G.store.forEach((c, ci) => {
    const done = c.count === c.total;
    if (c.badge) { c.badge.querySelector('b').textContent = done ? '✓' : `${c.count}/${c.total}`; c.badge.classList.toggle('full', done); }
    if (c.chip) {
      c.chip.innerHTML = `${c.name} ${c.count}/${c.total}` + (done ? ' <span class="ok">✓</span>' : '');
      c.chip.classList.toggle('on', !!cab && cab.ci === ci);
    }
  });
}
function renderTray() {                                    // 托盤：櫃子關著時在最下面；打開時在面板裡
  const inSheet = !!(cab && cab.tray);
  const box = inSheet ? cab.tray : $('slots');
  box.innerHTML = '';
  if (!inSheet) {
    box.style.setProperty('--cap', TRAY);
    for (let i = 0; i < TRAY; i++) { const c = document.createElement('div'); c.className = 'cell'; box.appendChild(c); }
  } else if (!G.loose.length) box.innerHTML = '<span class="empty">托盤空了</span>';
  G.loose.forEach((it, i) => {
    const d = document.createElement(inSheet ? 'button' : 'div'); d.className = 'sitem titem';
    d.setAttribute('aria-label', CATS[it.cat].name);
    d.innerHTML = `<span class="tz" style="--z:${inSheet ? .55 + it.size * .1 : .45 + it.size * .13}">${icon(it.cat, it.v)}</span>`;   // 大的看起來就大
    if (!inSheet) {
      d.style.left = `calc((100% - ${(TRAY - 1) * 6}px) / ${TRAY} * ${i} + ${i * 6}px)`;
      d.style.width = `calc((100% - ${(TRAY - 1) * 6}px) / ${TRAY})`;
    }
    d.addEventListener('pointerdown', e => {
      e.preventDefault(); e.stopPropagation();
      select(it); SFX.pick(); drag = { it, x: e.clientX, y: e.clientY, el: null };
      if (!cab) toast('選好了！點對的櫃子把它打開', 1400);
    });
    it.sEl = d; box.appendChild(d);
  });
  if (!inSheet) box.style.setProperty('--ss', Math.round(Math.min(56, box.clientWidth / TRAY) * .62) + 'px');
  if (!G.loose.includes(sel)) sel = null;
  select(sel || G.loose[0]);
}
function select(it) {
  if (sel && sel.sEl) sel.sEl.classList.remove('sel');
  sel = it || null; if (sel && sel.sEl) sel.sEl.classList.add('sel');
  markFits();
}

// 打開收納家具：面板從下面滑上來，門打開（抽屜拉出、箱蓋掀開），裡面是 S 層層板，每層長 L（半格 hu 像素）
function openCab(ci) {
  if (cab && cab.ci === ci) return;
  const c = G.store[ci], app = $('app'), ar = app.getBoundingClientRect(), at = area.getBoundingClientRect();
  const root = $('cab'), wasOpen = !!cab && root.classList.contains('open');
  const book = c.cat === 'book', ov = book ? .55 : .8, W = book ? c.L * ov : c.L * ov + (1 - ov) * 4;   // 書只露出細細的書脊緊緊排；其他東西微微重疊
  const sheetMax = Math.max(320, ar.bottom - at.top - 60);      // 面板上緣留一點房間（看得到提示和櫃子）
  const sw = Math.min(ar.width, 560);
  const hu = Math.max(6, Math.floor(Math.min((sw - 32 - 22) / (W + .8), (sheetMax - 210) / (c.S * 5 + 1), 30)));
  root.innerHTML = ''; root.hidden = false; root.className = 'cab k-' + c.kind + (wasOpen ? ' open' : '');
  root.style.setProperty('--cc', c.rect.color); root.style.setProperty('--hu', hu + 'px');
  root.style.maxHeight = sheetMax + 'px';
  const grab = document.createElement('div'); grab.className = 'grab';
  const head = document.createElement('div'); head.className = 'cabhead';
  head.innerHTML = `${icon(c.cat)}<h2>${c.name}</h2><span id="cabCount"></span><i></i><button class="btn main" id="bClose">關上</button>`;
  const frame = document.createElement('div'); frame.className = 'cabf';
  const inner = document.createElement('div'); inner.className = 'cabin';
  for (let s = 0; s < c.S; s++) {
    const row = document.createElement('div'); row.className = 'srow'; row.dataset.s = s;
    row.style.width = W * hu + 'px'; row.style.height = 4.5 * hu + 'px';
    inner.appendChild(row);
  }
  frame.appendChild(inner);
  const doors = document.createElement('div'); doors.className = 'doors';
  doors.innerHTML = c.kind === 'drawer' ? '<i class="dw"></i>' : c.kind === 'chest' ? '<i class="lid"></i>' : c.kind === 'fridge' ? '<i class="door one"></i>' : '<i class="door l"></i><i class="door r"></i>';
  frame.appendChild(doors);
  const ct = document.createElement('div'); ct.className = 'ctray';
  ct.innerHTML = '<span>要收的東西（先點一件，再點亮起來的層板；長按層板上的東西可以拿下來）</span><div class="list"></div>';
  root.append(grab, head, frame, ct);
  cab = { ci, c, hu, ov, W, inner, root, tray: ct.querySelector('.list') };
  for (let s = 0; s < c.S; s++) layShelf(s);
  $('bClose').onclick = () => closeCab();
  area.classList.add('dim', 'cab-open');
  renderTray(); cabCount(); updateBadges();
  const r = c.rect; panTo((r.x + r.w / 2) / 100 * V.ww);   // 房間轉到這個櫃子
  c.chip && c.chip.scrollIntoView({ block: 'nearest', inline: 'nearest', behavior: RM ? 'auto' : 'smooth' });
  requestAnimationFrame(() => requestAnimationFrame(() => root.classList.add('open', 'doors-open')));
  tone(420, .08, 'triangle', .08); tone(560, .1, 'triangle', .08, .08);
}
// 依照伺服器給的順序，把一層的東西由左到右靠攏排好（已經在的會滑過去，不會重畫）
// 真的書才畫書脊；書櫃裡的書擋、眼鏡盒、閱讀燈照原圖
function isSpine(o) {
  if (o.cat !== 'book') return false;
  const sp = C.sprites.book; if (!sp || !sp.length) return true;
  return /antique|comics|dictionary|sketchbook|stack|open_book|notebook|books/.test(sp[o.v % sp.length]);
}
const SPINE = ['#c8524a', '#3f7cb8', '#e0a43a', '#5a9a5a', '#8a5aa8', '#d97a9a', '#3a9a9a', '#b87a4a'];
function layShelf(s, fresh) {
  if (!cab) return;
  const row = cab.inner.children[s], hu = cab.hu, ids = cab.c.shelves[s];
  const els = {}; row.querySelectorAll('.itm').forEach(e => { els[e.dataset.id] = e; });
  let x = 0;
  const sc = cab.c.cat === 'book' ? cab.ov : 1;             // 書櫃：東西照比例縮小，書脊細細的
  ids.forEach((id, n) => {
    const o = info[id], book = isSpine(o); let d = els[id];
    if (!d) {
      d = document.createElement('div'); d.className = 'itm' + (book ? ' spine' : ''); d.dataset.id = id;
      d.innerHTML = book ? '<i></i>' : icon(o.cat, o.v); row.appendChild(d);
      if (id === fresh) d.classList.add('put');
    }
    delete els[id];
    const h = book ? (3 + (id % 3) * .45) * hu : o.size * hu * sc;       // 書：只看得到書脊，高矮不一
    d.style.cssText = `left:${x * hu}px;width:${o.size * hu * sc}px;height:${h}px;font-size:${o.size * hu * sc * .85}px;z-index:${n + 1}` +
      (book ? `;--sc:${SPINE[(o.v * 3 + o.k + id) % SPINE.length]}` : '');
    x += o.size * cab.ov;
  });
  Object.values(els).forEach(e => e.remove());
  const last = ids.length && info[ids[ids.length - 1]], used = !last ? 0 : sc !== 1 ? x : x + (1 - cab.ov) * last.size;
  row.style.setProperty('--free', Math.max(0, cab.W - used) * hu + 'px');
  markFits();
}
// 選好的東西放得進哪幾層：那幾層亮起來，第一層寫「點這層放進去」
function markFits() {
  if (!cab) return;
  let first = true;
  [...cab.inner.children].forEach((row, s) => {
    const used = cab.c.shelves[s].reduce((a, id) => a + info[id].size, 0);
    const ok = !!sel && sel.cat === cab.c.cat && used + sel.size <= cab.c.L;
    row.classList.toggle('fits', ok); row.classList.toggle('first', ok && first);
    let h = row.querySelector('.hint');
    if (ok && first) { if (!h) { h = document.createElement('span'); h.className = 'hint'; h.textContent = '點這層放進去'; row.appendChild(h); } }
    else if (h) h.remove();
    if (ok) first = false;
  });
}
function cabCount() { if (cab) $('cabCount').textContent = `${cab.c.count} / ${cab.c.total}`; }
function closeCab(now) {
  const root = $('cab'); if (!root) return;
  area.classList.remove('dim', 'cab-open');
  const had = !!cab; cab = null;
  if (G && G.state === 'tidy' && had) { renderTray(); updateBadges(); }
  if (now || !had) { root.hidden = true; root.innerHTML = ''; root.className = 'cab'; return; }
  root.classList.remove('open', 'doors-open'); tone(300, .1, 'triangle', .08);
  setTimeout(() => { if (!cab) { root.hidden = true; root.innerHTML = ''; } }, T(360));
}

document.addEventListener('pointermove', e => {
  if (!drag) return;
  if (!drag.el && Math.hypot(e.clientX - drag.x, e.clientY - drag.y) > 10) {
    drag.el = document.createElement('div'); drag.el.className = 'fly drag'; drag.el.innerHTML = icon(drag.it.cat, drag.it.v);
    drag.el.style.fontSize = slotPx() * 1.3 + 'px'; fx.appendChild(drag.el);
  }
  if (drag.el) drag.el.style.transform = `translate(${e.clientX}px,${e.clientY}px) translate(-50%,-60%)`;
});
document.addEventListener('pointerup', e => {
  if (!drag) return;
  const d = drag; drag = null;
  if (d.el) { d.el.remove(); tidyTap(e.clientX, e.clientY, true); }
});
// 面板裡：點層板放進去；長按層板上的東西＝拿下來重排
let hold = null;
$('cab').addEventListener('pointerdown', e => {
  if (e.target.closest('button')) return;
  e.preventDefault();
  const pc = e.target.closest('.itm');
  if (!pc) { tidyTap(e.clientX, e.clientY); return; }
  hold = { x: e.clientX, y: e.clientY, id: +pc.dataset.id, t: setTimeout(() => { hold = null; if (!busy) liftItem(+pc.dataset.id); }, T(450)) };
});
document.addEventListener('pointerup', () => {
  if (!hold) return;
  const h = hold; hold = null; clearTimeout(h.t); tidyTap(h.x, h.y);
});
document.addEventListener('pointercancel', () => { if (hold) { clearTimeout(hold.t); hold = null; } });

function tidyTap(cx, cy, dropped) {
  if (busy || !G || G.state !== 'tidy') return;
  const el = document.elementFromPoint(cx, cy);
  if (!el || el.closest('button')) return;
  if (el.closest('#cab')) {
    if (!cab) return;
    const pc = el.closest('.itm'), row = el.closest('.srow');
    // 點到層板上的東西：有選東西、而且這層放得下 → 放進去（插在點的位置）；不然就拿下來
    if (pc && !(sel && row && row.classList.contains('fits'))) return liftItem(+pc.dataset.id);
    if (row) {
      const s = +row.dataset.s;
      let idx = 0;                                          // 插在點的位置：數一數左邊有幾件
      row.querySelectorAll('.itm').forEach(e => { const r = e.getBoundingClientRect(); if (r.left + r.width / 2 < cx) idx++; });
      return placeAt(s, Math.min(idx, cab.c.shelves[s].length));
    }
    return;
  }
  if (!el.closest('#area')) return;
  const b = el.closest('.sbadge');
  if (b) openCab(+b.dataset.ci);
  else if (cab) { if (!dropped) closeCab(); }             // 點房間空的地方＝關上
  else if (!dropped) toast('點有小標籤的櫃子，或上面的按鈕把它打開', 1600);
}
function placeAt(s, index) {
  if (!sel) { toast('托盤空了，可以關上或拿出來重排', 1400); return; }
  const it = sel;
  busy = true;
  socket.timeout(5000).emit('place', { id: it.id, c: cab.ci, shelf: s, index }, async (err, res) => {
    try { if (!err && res) await playTidy(res.events, { it, s }); }
    finally { busy = false; }
  });
}
function liftItem(id) {
  busy = true;
  socket.timeout(5000).emit('lift', { id }, async (err, res) => {
    try {
      if (err || !res || !res.events.length) { toast('托盤滿了，先把托盤上的東西收好', 1500); return; }
      await playTidy(res.events, {});
    } finally { busy = false; }
  });
}
function flashShelf(s) {
  if (!cab) return;
  const row = cab.inner.children[s]; row.classList.remove('bad'); void row.offsetWidth; row.classList.add('bad');
}
async function playTidy(events, a) {
  for (const ev of events) {
    if (ev.t === 'placed') {
      const it = a.it, c = G.store[ev.c];
      c.shelves[ev.shelf] = ev.row; c.count++;
      const from = center(it.sEl);
      G.loose = G.loose.filter(o => o !== it); sel = null; renderTray();
      if (cab && cab.ci === ev.c) {
        layShelf(ev.shelf, it.id);
        const el = cab.inner.children[ev.shelf].querySelector(`.itm[data-id="${it.id}"]`);
        if (el) {
          const r = el.getBoundingClientRect(), to = { x: r.left + r.width / 2, y: r.top + r.height / 2 };
          el.style.visibility = 'hidden';
          await fly(icon(it.cat, it.v), from, to, slotPx(), r.width, 240, 30);
          el.style.visibility = '';
        }
      }
      SFX.bin(); cabCount(); updateBadges(); renderInfo();
    } else if (ev.t === 'full') {
      SFX.full(); const c = G.store[ev.c];
      if (cab && cab.ci === ev.c) {
        cab.root.classList.add('tidy');
        toast(`<b>${c.name}收得整整齊齊！</b>`, 1600);
        await wait(900); closeCab();
      }
      updateBadges(); c.badge.classList.remove('pop'); void c.badge.offsetWidth; c.badge.classList.add('pop');
    } else if (ev.t === 'misplace') {
      G.mistakes = ev.mistakes; SFX.nope(); renderInfo();
      if (cab) { const f = cab.root.querySelector('.cabf'); f.classList.remove('nope'); void f.offsetWidth; f.classList.add('nope'); }
      toast(`${CATS[a.it.cat].name}不是收在${cab ? cab.c.name : '這裡'}的（放錯 ${ev.mistakes} 次）`, 1700);
    } else if (ev.t === 'nofit') {
      SFX.nope(); flashShelf(ev.shelf);
      toast('這層塞不下了：放到別層，或點層板上的東西拿下來重排', 1800);
    } else if (ev.t === 'lifted') {
      const c = G.store[ev.c];
      c.shelves[ev.shelf] = ev.row; c.count--;
      if (cab && cab.ci === ev.c) layShelf(ev.shelf);
      remember(ev.loose);
      const keep = Object.fromEntries(G.loose.map(o => [o.id, o]));
      G.loose = ev.loose.map(o => keep[o.id] || o);
      sel = G.loose[0]; renderTray(); SFX.slot();
      cabCount(); updateBadges(); renderInfo();
    } else if (ev.t === 'box_next') {
      remember(ev.loose);
      G.loose = ev.loose; G.boxesLeft = ev.boxes; G.curCat = G.loose[0].cat;
      await wait(200); SFX.full(); renderTray(); renderInfo();
      toast(`拆開下一箱：${CATS[G.curCat].name}`, 1500);
    } else if (ev.t === 'win') {
      renderInfo(); await wait(cab ? 200 : 900); closeCab(); await wait(700); end(ev);
    }
  }
}

// ---- 結算、選單 ----
const STAR = (sz, on) => `<svg width="${sz}" height="${sz}" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 2.5l2.9 6 6.6.8-4.9 4.6 1.3 6.6L12 17.3l-5.9 3.2 1.3-6.6L2.5 9.3l6.6-.8z" fill="${on ? '#F2B33D' : '#E4D8C6'}" stroke="${on ? '#C98A1E' : '#CDBDA6'}" stroke-width="1.2" stroke-linejoin="round"/></svg>`;
function end(ev) {
  const win = ev.t === 'win';
  G.state = win ? 'won' : 'lost';
  if (win) { SFX.win(); prog = ev.progress; } else SFX.lose();
  const next = win && G.idx < C.levels.length - 1 ? C.levels[G.idx + 1] : null;
  $('toast').hidden = true; closeMore();
  const rib = `<div class="ribbon">${G.name}</div>`;
  if (win) {
    const n = ev.stars || 0, cf = ['#F2B33D', '#E5739A', '#7FC8E0', '#8A6FD1', '#7FD39A'];
    const conf = RM ? '' : cf.map((c, i) => `<div class="cf" style="left:${12 + i * 18}%;top:${-150 + (i % 2) * 24}px;background:${c};animation-delay:${i * .3}s"></div>`).join('');
    showCard(`${conf}${rib}<h2>房間收納好了！</h2>
      <div class="bigstars" role="img" aria-label="${n} 顆星">${STAR(52, n >= 1)}${STAR(68, n >= 2)}${STAR(52, n >= 3)}</div>
      <div class="stats"><div><small>用時</small><b>${fmt(ev.seconds)}</b>${ev.record ? '<em>新紀錄！</em>' : ''}</div>
      <div><small>放錯家具</small><b>${ev.mistakes} 次</b>${ev.mistakes ? '<em>零失誤就三顆星</em>' : '<em class="g">一次都沒錯</em>'}</div></div>`,
      [next ? [`下一關：${next.name}`, () => startLevel(G.idx + 1), 1] : ['再玩一次', () => startLevel(G.idx), 1],
       next ? ['再玩一次', () => startLevel(G.idx), 0] : null, ['選關卡', showMenu, 0]].filter(Boolean), 'win');
  } else {
    showCard(`${rib}<h2>${ev.why === 'time' ? '時間到了' : '暫存托盤滿了'}</h2><p>${ev.why === 'time'
      ? '沒在時間內清空房間。先找箱子要的東西，眼睛先掃最上面那層。'
      : `${CAP} 格都塞滿，沒地方放了。先找箱子要的東西，用不到的別亂拿。`}</p>`,
      [['再試一次', () => startLevel(G.idx), 1], ['選關卡', showMenu, 0]], 'end');
  }
}
// 卡片：第一個主要按鈕放大一排，其他並排在下面
function showCard(html, buttons, mode = '') {
  const ov = $('ov'), c = $('card');
  ov.className = 'ov' + (mode ? ' ' + mode : '');
  ov.style.backgroundImage = mode === 'win' && G && C.roomImages[G.room] ? `url(${C.roomImages[G.room]})` : '';
  c.innerHTML = html + '<div class="btns"></div>';
  const box = c.querySelector('.btns'); let two = null;
  buttons.forEach(([t, fn, main]) => {
    const b = document.createElement('button'); b.className = main ? 'big' : 'sec';
    b.textContent = t; b.onclick = () => { ov.hidden = true; fn(); };
    if (main) box.appendChild(b);
    else { if (!two) { two = document.createElement('div'); two.className = 'two'; box.appendChild(two); } two.appendChild(b); }
  });
  ov.hidden = false;
}
// 關卡選單：一個房間一張卡片，縮圖用房間整張圖
function showMenu() {
  closeMore();
  const ov = $('ov'), c = $('card');
  ov.className = 'ov page'; ov.style.backgroundImage = '';
  const stars = C.levels.reduce((a, lv) => a + ((prog.stars || {})[lv.id] || 0), 0);
  const rooms = [];
  C.levels.forEach((lv, i) => {
    let r = rooms.find(x => x.room === lv.room);
    if (!r) rooms.push(r = { room: lv.room, list: [] });
    r.list.push(i);
  });
  const cur = Math.min(C.levels.length - 1, prog.unlocked - 1);
  const lock = `<svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" aria-label="未解鎖" role="img"><rect x="5" y="11" width="14" height="10" rx="2"/><path d="M8 11V8a4 4 0 0 1 8 0v3"/></svg>`;
  c.innerHTML = `<header class="mh"><div><h2>整理出租屋</h2><p>今天也來收一間房間吧</p></div><div class="stot">${STAR(16, true)}<span>${stars} / ${C.levels.length * 3}</span></div></header>` +
    rooms.map(r => {
      const rm = C.rooms[r.room], img = C.roomImages[r.room], first = r.list[0];
      const opened = first < prog.unlocked, done = r.list.every(i => prog.best[C.levels[i].id]), here = r.list.includes(cur) && !done;
      const cats = [...new Set(r.list.flatMap(i => C.levels[i].cats))].slice(0, 3).map(k => CATS[k].name).join('、');
      const thumb = `<div class="rthumb">${img ? `<img src="${img}" alt="${rm.name}"${img.endsWith('.webp') ? '' : ' class="pix"'}>` : ''}` +
        (!opened ? `<div class="lock">${lock.replace('12', '18').replace('12', '18')}過了${C.levels[first - 1] ? C.levels[first - 1].name : '前一關'}才會開</div>`
         : done ? '<span class="tag done">全部過關</span>' : here ? '<span class="tag here">玩到這裡</span>' : '') + '</div>';
      if (!opened) return `<section class="rcard locked">${thumb}</section>`;
      const btns = r.list.map(i => {
        const lv = C.levels[i], id = lv.id.replace(/^\D+/, ''), st = (prog.stars || {})[lv.id] || 0, beaten = !!prog.best[lv.id];
        if (i >= prog.unlocked) return `<button class="lv" data-i="${i}" disabled><b>${id}</b>${lock}</button>`;
        if (!beaten) return `<button class="lv go" data-i="${i}"><b>${id}</b><span class="st">開始 ▶</span></button>`;
        return `<button class="lv" data-i="${i}" title="最佳 ${fmt(prog.best[lv.id])}"><b>${id}</b><span class="st">${'★'.repeat(st)}<i>${'★'.repeat(3 - st)}</i></span></button>`;
      }).join('');
      return `<section class="rcard${here ? ' cur' : ''}">${thumb}<div class="rrow"><div><h3>${rm.name}</h3><small>${cats}</small></div>${btns}</div></section>`;
    }).join('') + accountHTML() +
    `<p class="note">${C.cloudSave ? '進度存在雲端資料庫（MongoDB）。' : '進度存在伺服器的 data/progress.json。'}${C.user ? '' : '沒登入時進度只跟著這個瀏覽器。'}</p>`;
  c.querySelectorAll('.lv').forEach(b => b.onclick = () => startLevel(+b.dataset.i));
  bindAccount(c);
  ov.hidden = false; ov.scrollTop = 0;
}

// ---- 帳號登入（自己設定帳號密碼）----
// 登入或註冊成功後重新整理，之後進度存在帳號裡（沒登入時玩的進度會併進去）。
function accountHTML() {
  if (C.user) return `<div class="acct"><span>已登入：<b></b><small>進度存在帳號裡，換裝置登入也在。</small></span><button class="btn" id="bLogout">登出</button></div>`;
  return `<form class="acct login" id="fLogin" autocomplete="on"><span>登入後進度存在帳號裡，換手機也能接著玩。</span>
    <input name="name" placeholder="帳號（2～20 字）" autocomplete="username" maxlength="20" required>
    <input name="password" type="password" placeholder="密碼（至少 6 字）" autocomplete="current-password" maxlength="128" required>
    <div class="row"><button class="btn main" type="submit" data-act="login">登入</button><button class="btn" type="submit" data-act="register">註冊新帳號</button></div>
    <small class="err" id="lErr"></small></form>`;
}
function bindAccount(c) {
  if (C.user) { c.querySelector('.acct b').textContent = C.user.name; $('bLogout').onclick = logout; return; }
  const f = $('fLogin');
  f.onsubmit = async e => {
    e.preventDefault();
    const act = (e.submitter && e.submitter.dataset.act) || 'login';
    if (act === 'register') f.password.autocomplete = 'new-password';
    $('lErr').textContent = act === 'login' ? '登入中…' : '註冊中…';
    try {
      const r = await fetch('/auth/' + act, { method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ name: f.name.value, password: f.password.value, guest: player }) });
      const j = await r.json();
      if (!j.ok) { $('lErr').textContent = j.error || '失敗了，再試一次'; return; }
      location.reload();
    } catch (err) { $('lErr').textContent = '連不上伺服器，再試一次'; }
  };
}
async function logout() {
  try { await fetch('/auth/logout', { method: 'POST' }); } catch (e) {}
  location.reload();
}
function showRules() {
  showCard(`<h2>怎麼玩</h2><ol class="rules"><li>房間可以左右拖曳看，或按「看全景」看整間。</li><li>點房間裡的物品，只拿得到最上面那件（被壓住的會變暗）。</li><li>符合上方箱子類別的會飛進箱子；不符合的放上最下面的暫存托盤。</li><li>箱子裝滿就換下一箱，托盤上同類的會自己飛進去。</li><li>托盤 ${CAP} 格全滿、或時間到就輸。</li><li>房間清空後要收納：點櫃子（或上面的按鈕）讓它從下面滑上來，先點一件東西，再點亮起來的層板放進去。放錯家具會扣星星。</li></ol><p>每關都一定解得開，但要動作快、別亂拿。</p>`,
    [['開始整理', () => store.set('seenRules', true), 1]]);
}

function closeMore() { $('more').hidden = true; $('bMore').setAttribute('aria-expanded', 'false'); }
$('bMenu').onclick = () => { if (!busy) showMenu(); };
$('bMore').onclick = e => { e.stopPropagation(); const h = !$('more').hidden; $('more').hidden = h; $('bMore').setAttribute('aria-expanded', String(!h)); };
document.addEventListener('pointerdown', e => { if (!$('more').hidden && !e.target.closest('#more,#bMore')) closeMore(); }, true);
$('bRe').onclick = () => { closeMore(); if (!busy && G) startLevel(G.idx); };
$('bHelp').onclick = () => { closeMore(); showRules(); };
const sndLabel = () => $('bSnd').textContent = sound ? '音效：開' : '音效：關'; sndLabel();
$('bSnd').onclick = () => { sound = !sound; store.set('sound', sound); sndLabel(); SFX.pick(); };
new ResizeObserver(() => layout()).observe(area);
window.__tidy = { get V() { return V; }, panTo: x => panTo(x, false), get G() { return G; }, get scale() { return [scaleX, scaleY]; }, get busy() { return busy; }, get cab() { return cab; }, get sel() { return sel; }, hitTest: (x, y) => hitTest(x, y), isBlocked: it => isBlocked(it) };   // 除錯用
})();
