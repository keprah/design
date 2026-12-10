/* Сфера ассистента (orb.js): код элемента из orb-demo-embed.html. Единственная правка: шрифт слова из точек — Geist 500, как на сайте (вместо Zen Kaku Gothic New). Градиент сферы прежний: #216CFF → #8A3FFC. */
/*! Orb: сфера из точек для ассистента. Глобус в ортогональной проекции, глубина через размер и 8 уровней яркости,
    состояния idle / listening / searching / working / solving / composing / shaping и превращение в текст и обратно.
    Идея и устройство по мотивам ThinkingOrb (panelui.dev): точки на сфере, одна заливка на уровень яркости. */
(function (root) {
'use strict';

var TAU = Math.PI * 2, PI = Math.PI, TILT = .34, NS = 'http://www.w3.org/2000/svg', UID = 0;
/* прозрачность уровня яркости: самые дальние точки остаются различимыми */
var ARC = [];
function lvA(l) { return .3 + .7 * (l - 1) / 7; }
var LABEL = {
  idle: 'Ассистент готов', listening: 'Ассистент слушает', searching: 'Ассистент ищет',
  working: 'Ассистент работает', solving: 'Ассистент решает задачу', composing: 'Ассистент пишет ответ', recording: 'Ассистент записывает голос', shaping: 'Ассистент собирает структуру'
};
var DEF = {
  colors: ['#216CFF', '#8A3FFC'],          // градиент заливки; null: цвет текста хоста
  font: '500 {s}px Geist,system-ui,-apple-system,"Segoe UI",sans-serif',
  textSize: 0,                              // 0: подбирается по ширине
  textPoints: 2400,                         // сколько точек собирает текст
  state: 'idle', intro: true, blank: false, onClick: null,   // blank: до первого say() холст пуст, сферы нет
  hint: 'Нажмите, и сфера отреагирует'     // хвост aria-label для кликабельной сферы
};

function clamp(x, a, b) { return x < a ? a : x > b ? b : x; }
function lerp(a, b, t) { return a + (b - a) * t; }
function smooth(x) { x = clamp(x, 0, 1); return x * x * (3 - 2 * x); }
function ease(x) { return x < .5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2; }
function wrap(a) { a %= TAU; if (a > PI) a -= TAU; if (a < -PI) a += TAU; return a; }
function hash(a, b) { var x = Math.sin(a * 127.1 + b * 311.7) * 43758.5453; return x - Math.floor(x); }
function rot(x, y, z, yaw, tilt, o) {
  var c = Math.cos(yaw), s = Math.sin(yaw), x1 = x * c + z * s, z1 = -x * s + z * c, ct = Math.cos(tilt), st = Math.sin(tilt);
  o.x = x1; o.y = y * ct - z1 * st; o.z = y * st + z1 * ct;
}
function lattice(nlat, nlon) {
  var A = [], id = 0;
  for (var a = 0; a < nlat; a++) {
    var lat = -PI / 2 + PI * (a + 1) / (nlat + 1);
    for (var b = 0; b < nlon; b++) {
      var lon = TAU * b / nlon;
      A.push({ id: id++, ring: a, col: b, lat: lat, lon: lon, ux: Math.cos(lat) * Math.cos(lon), uy: Math.sin(lat), uz: Math.cos(lat) * Math.sin(lon) });
    }
  }
  return A;
}

/* ───────── геометрия состояний ─────────
   каждая функция пишет в out: x, y, z (в радиусах сферы, y вверх), b (яркость, -.3…1), v (видимость 0…1) */
var ORBIT_TILT = [.35, .9, 1.35, -.6, -1.1, .15], ORBIT_NODE = [0, 1.1, 2.2, 3.3, 4.4, 5.5],
    ORBIT_RAD = [.62, .82, 1, .72, .92, .5], ORBIT_SP = [1.6, -1.2, 1.0, -1.9, 1.4, -.9];
var POLY = [3, 4, 5];

var STATE = {
  /* покой: медленно вращающийся глобус */
  idle: function (o, d, t, out) {
    rot(d.ux, d.uy, d.uz, t * .3 * o.spd, TILT, out);
    var br = 1 + .012 * Math.sin(t * 1.4); out.x *= br; out.y *= br; out.z *= br; out.b = 0; out.v = 1;
  },
  /* слушает: по широтам бегут кольца, амплитуда растёт от голоса и набора текста */
  listening: function (o, d, t, out) {
    var lv = Math.max(o.level, .26), w = Math.sin(d.lat * 3.4 - t * 3 * o.spd), s = 1 + (.03 + .1 * lv) * w;
    rot(d.ux, d.uy, d.uz, t * .3 * o.spd, TILT, out); out.x *= s; out.y *= s; out.z *= s;
    var cr = .5 + .5 * w; out.b = .1 + .3 * cr + .6 * lv * cr; out.v = 1;
  },
  /* ищет: по глобусу проходит яркий меридиан */
  searching: function (o, d, t, out) {
    var dl = wrap(d.lon - (-t * 2.1 * o.spd)), g = Math.exp(-dl * dl / (2 * .2 * .2)), s = 1 + .07 * g;
    rot(d.ux, d.uy, d.uz, t * .26 * o.spd, TILT, out); out.x *= s; out.y *= s; out.z *= s; out.b = g - .2 * (1 - g); out.v = 1;
  },
  /* работает: часть точек уходит в наклонные орбиты, остальные гаснут */
  working: function (o, d, t, out) {
    var k = d.id % 6, n = (d.id / 6) | 0, per = o.L / 6, th = n / per * TAU + ORBIT_SP[k] * t * o.spd,
        node = ORBIT_NODE[k] + t * .25 * o.spd, r = ORBIT_RAD[k];
    var px = Math.cos(th) * r, pz = Math.sin(th) * r, ct = Math.cos(ORBIT_TILT[k]), st = Math.sin(ORBIT_TILT[k]);
    var py = -pz * st; pz = pz * ct;
    var c = Math.cos(node), s = Math.sin(node);
    out.x = px * c + pz * s; out.z = -px * s + pz * c; out.y = py;
    out.b = .25; out.v = (n % 3 === 0) ? 1 : 0;
  },
  /* решает: широтные пояса прокручиваются в разные стороны и со щелчком встают на место */
  solving: function (o, d, t, out) {
    var cyc = 2.7 / o.spd, ci = Math.floor(t / cyc), p = t / cyc - ci, scr;
    if (p < .5) scr = ease(p / .5); else if (p < .78) scr = 1; else if (p < .88) scr = 1 - smooth((p - .78) / .1); else scr = 0;
    var off = (hash(ci, d.ring) - .5) * TAU * .9 * scr, lon = d.lon + off, cl = Math.cos(d.lat);
    rot(cl * Math.cos(lon), d.uy, cl * Math.sin(lon), t * .3 * o.spd, TILT, out);
    out.b = (p > .86 && p < .95) ? (1 - (p - .86) / .09) * .8 : (p < .78 ? .12 * scr : 0); out.v = 1;
  },
  /* пишет ответ: все точки собираются в волнистую ленту */
  composing: function (o, d, t, out) {
    var s = d.lon + t * .55 * o.spd, w = d.ring / (o.nlat - 1) * 2 - 1,
        h = .17 * Math.sin(3 * s - t * 2.6 * o.spd) + w * .2, x = .92 * Math.cos(s), z = .92 * Math.sin(s), ct = Math.cos(.62), st = Math.sin(.62);
    out.x = x; out.y = h * ct - z * st; out.z = h * st + z * ct;
    out.b = .6 * (.5 + .5 * Math.sin(3 * s - t * 2.6 * o.spd)) - .1; out.v = 1;
  },
  /* записывает голос: та же анимация, что «ищет» (по глобусу бежит яркий меридиан); подпись у состояния своя */
  recording: function (o, d, t, out) { STATE.searching(o, d, t, out); },
  /* собирает структуру: контур многоугольника с плавным 3 → 4 → 5 → 3 углов */
  shaping: function (o, d, t, out) {
    var u = d.id / o.L, cyc = 2.4 / o.spd, ci = Math.floor(t / cyc), p = t / cyc - ci,
        n1 = POLY[ci % 3], n2 = POLY[(ci + 1) % 3], m = smooth((p - .5) / .45), a = [0, 0], b = [0, 0];
    poly(n1, u, a); poly(n2, u, b);
    var x = lerp(a[0], b[0], m) * .82, y = lerp(a[1], b[1], m) * .82, yaw = Math.sin(t * .7 * o.spd) * .5, c = Math.cos(yaw), s = Math.sin(yaw);
    out.x = x * c; out.z = -x * s; out.y = y; out.b = .2; out.v = (d.id % 3 === 0) ? 1 : 0;
  }
};
function poly(n, u, o) {
  var f = u * n, e = Math.floor(f) % n, r = f - Math.floor(f), a0 = TAU * e / n - PI / 2, a1 = TAU * (e + 1) / n - PI / 2;
  o[0] = lerp(Math.cos(a0), Math.cos(a1), r); o[1] = -lerp(Math.sin(a0), Math.sin(a1), r);
}

/* ───────── компонент ───────── */
function Orb(host, opts) {
  var o = this.o = {}, k; for (k in DEF) o[k] = DEF[k]; for (k in (opts || {})) o[k] = opts[k];
  this.host = host;
  this.reduced = !!(root.matchMedia && root.matchMedia('(prefers-reduced-motion: reduce)').matches);
  var cv = this.cv = host.querySelector('canvas') || document.createElement('canvas');
  if (!cv.parentNode) host.appendChild(cv);
  cv.setAttribute('aria-hidden', 'true');
  this.ctx = cv.getContext('2d');
  /* векторный слой: сфера в покое и малые сферы рисуются путями SVG, а не пикселями; canvas нужен только на время превращения в слово */
  var sv = this.sv = document.createElementNS(NS, 'svg'), gid = 'orbg' + (++UID), li, pa;
  sv.setAttribute('class', 'orb-vec'); sv.setAttribute('aria-hidden', 'true'); sv.setAttribute('focusable', 'false');
  if (o.colors) {
    var df = document.createElementNS(NS, 'defs'), gr = this.gr = document.createElementNS(NS, 'linearGradient');
    gr.setAttribute('id', gid); gr.setAttribute('gradientUnits', 'userSpaceOnUse');
    for (li = 0; li < 2; li++) { var st = document.createElementNS(NS, 'stop'); st.setAttribute('offset', String(li)); st.setAttribute('stop-color', o.colors[li]); gr.appendChild(st); }
    df.appendChild(gr); sv.appendChild(df);
  }
  this.pv = [null]; this._pd = [];
  for (li = 1; li < 9; li++) {
    pa = document.createElementNS(NS, 'path'); pa.setAttribute('fill', o.colors ? 'url(#' + gid + ')' : 'currentColor');
    pa.setAttribute('fill-opacity', lvA(li).toFixed(3)); sv.appendChild(pa); this.pv.push(pa); this._pd.push('');
  }
  host.insertBefore(sv, cv); this._vec = false; this._cvInk = false;
  this.state = this.prev = STATE[o.state] ? o.state : 'idle'; this.k = 1;
  this.t = this.reduced ? .9 : 0; this.level = 0; this.speed = 1; this.paused = false; this.ag = 0; this.agT = 0; this.kick = 0; this._gone = false;
  this.phase = 'orb'; this.T = 0; this.dir = 1; this.holdT = 0; this.hold = 0; this.q = []; this.text = ''; this.tw = 200; this.th = 60;
  this.intro = (o.intro && !this.reduced) ? 0 : 1; this._blank = !!o.blank && !this.reduced; this._tok = 0; this.dirty = true; this._vis = true; this._o1 = {}; this._o2 = {};
  this.spd = 1; this.dpr = 1; this.W = 0; this.H = 0; this.R = 40; this.N = 0; this.L = 0;
  host.setAttribute('role', o.onClick ? 'button' : 'img'); if (o.onClick) { host.tabIndex = 0; }
  this._label();
  var self = this;
  if (o.onClick) {
    host.addEventListener('click', function () { if (!self._gone) o.onClick.call(self, self); });
    host.addEventListener('keydown', function (e) { if (!self._gone && (e.key === 'Enter' || e.key === ' ')) { e.preventDefault(); o.onClick.call(self, self); } });
  }
  this._resize();
  if (root.ResizeObserver) { this._ro = new ResizeObserver(function () { self._resize(); }); this._ro.observe(host); this._ro.observe(cv); }
  this._onWin = function () { if ((root.devicePixelRatio || 1) !== self._dpr0) self._resize(); };
  root.addEventListener('resize', this._onWin);
  if (root.IntersectionObserver) { this._io = new IntersectionObserver(function (e) { self._vis = e[0].isIntersecting; }, { rootMargin: '80px' }); this._io.observe(host); }
  this._last = performance.now(); this._bound = function (n) { self._tick(n); }; this._raf = requestAnimationFrame(this._bound);
}
var P = Orb.prototype;

P._label = function () {
  if (this._gone) { this.host.setAttribute('aria-label', 'Сфера рассыпалась'); return; }
  this.host.setAttribute('aria-label', this.phase !== 'orb' && this.text ? this.text : (LABEL[this.state] || 'Ассистент') + (this.o.onClick && this.o.hint ? '. ' + this.o.hint : ''));
};

P._resize = function () {
  var cv = this.cv, w = cv.clientWidth || this.host.clientWidth || 100, h = cv.clientHeight || this.host.clientHeight || 100;
  var R = (this.host.clientWidth || Math.min(w, h)) / 2, dpr = Math.min(root.devicePixelRatio || 1, 4);
  var small = R <= 16.5;
  if (small !== this.small || !this.lat) {
    this.small = small; this.lat = small ? lattice(6, 9) : lattice(13, 22);
    this.L = this.lat.length; this.nlat = small ? 6 : 13; this.spd = small ? 1.5 : 1;
    this.K = small ? 1 : Math.max(1, Math.ceil(this.o.textPoints / this.L)); this.N = this.L * this.K;
    var N = this.N, L = this.L, f = function (n) { return new Float32Array(n); };
    this.TX = f(N); this.TY = f(N); this.OX = f(N); this.OY = f(N); this.OZ = f(N); this.DF = f(N); this.DB = f(N);
    this.PX = f(L); this.PY = f(L); this.PZ = f(L); this.PB = f(L); this.PV = f(L);
    for (var i = 0; i < N; i++) {
      var a, b, c; do { a = Math.random() * 2 - 1; b = Math.random() * 2 - 1; c = Math.random() * 2 - 1; } while (a * a + b * b + c * c > 1);
      var q = .3 + .7 * Math.random(); this.OX[i] = a * q; this.OY[i] = b * q; this.OZ[i] = c * q; this.DB[i] = Math.random();
    }
    this.bins = []; for (var l = 0; l < 12; l++) this.bins.push({ n: 0, x: f(N), y: f(N), r: f(N) });
    this.targets = null;
  }
  this._dpr0 = root.devicePixelRatio || 1;
  this.sv.setAttribute('viewBox', '0 0 ' + w + ' ' + h); this.sv.setAttribute('width', w); this.sv.setAttribute('height', h);
  this.W = w; this.H = h; this.R = R; this.dpr = dpr; this.cx = w / 2; this.cy = h / 2;
  this.rb = small ? 1.55 : 1.55 * Math.pow(R / 84, .6);
  cv.width = Math.round(w * dpr); cv.height = Math.round(h * dpr);
  if (this.phase === 'text' || this.phase === 'in') { this._buildTargets(this.text); this._assign(); }
  this.dirty = true;
};

/* ───────── управление ───────── */
P.setState = function (s) {
  if (this._gone || !STATE[s] || s === this.state) return this;
  this.prev = this.state; this.state = s; this.k = this.reduced ? 1 : 0; this._label(); this.dirty = true; return this;
};
/* возбуждение 0…8: время идёт быстрее, у каждой точки своё дрожание, вся сфера подрагивает; каждый вызов добавляет рывок */
P.agitate = function (n) { if (this._gone) return this; this.agT = clamp(n, 0, 10); this.kick = 1; this.dirty = true; return this; };
/* рассыпать: сфера исчезает и отдаёт точки в координатах окна (x, y, радиус, непрозрачность, доля градиента) */
P.shatter = function () {
  if (this._gone || this.phase !== 'orb') return null;
  this._calc();
  var rc = this.cv.getBoundingClientRect(), out = [], gw = this.R * 1.05;
  for (var i = 0; i < this.L; i++) {
    if (this.PV[i] < .03) continue;
    var ink = clamp(.5 + .5 * this.PZ[i], 0, 1), a = clamp((.2 + .8 * Math.pow(ink, 1.05) + .42 * this.PB[i]) * this.PV[i], 0, 1);
    out.push({ x: rc.left + this.PX[i], y: rc.top + this.PY[i], r: this.rb * (.4 + .88 * ink) * (1 + .5 * Math.max(this.PB[i], 0)), a: a,
      g: clamp(.5 + ((this.PX[i] - this.cx) + (this.PY[i] - this.cy)) / (4 * gw), 0, 1) });
  }
  this._gone = true; this.q.length = 0; cancelAnimationFrame(this._raf);
  this._svShow(false); this.ctx.setTransform(1, 0, 0, 1, 0, 0); this.ctx.clearRect(0, 0, this.cv.width, this.cv.height);
  this.host.classList.add('gone'); this.host.setAttribute('role', 'img'); this.host.removeAttribute('tabindex'); this._label();
  return { dots: out, cx: rc.left + this.cx, cy: rc.top + this.cy, R: this.R, colors: this.o.colors };
};
P.pulse = function (v) { if (this._gone) return this; this.level = Math.max(this.level, clamp(v == null ? .6 : v, 0, 1)); return this; };
P.setSpeed = function (x) { this.speed = x; return this; };
P.pause = function (on) { this.paused = on !== false; return this; };
/* произнести текст и вернуться в сферу; hold в миллисекундах */
/* o.hold: сколько держать слово, мс; o.size: размер шрифта, px; o.onOut: слово начало собираться обратно; o.done: сфера снова целая;
   o.scatter: слово собирается сразу из россыпи точек, а не из сферы (стартовое приветствие без сферы) */
P.say = function (text, o) {
  if (this._gone || this.small || !text) return this;
  this.q.push({ text: String(text), hold: (o && o.hold != null ? o.hold : 1500 + 70 * String(text).length) / 1000,
    size: (o && o.size) || 0, scatter: !!(o && o.scatter), onOut: o && o.onOut, done: o && o.done });
  this._pump(); return this;
};
/* прервать слово: оно сразу начинает собираться обратно в сферу, очередь очищается */
P.cancel = function () {
  this.q.length = 0; this._tok++;
  if (this._blank) { this._blank = false; this.intro = this.reduced ? 1 : 0; this.dirty = true; }
  if (this.phase === 'in' || this.phase === 'text') { this._leave(); this.phase = 'out'; this.dir = -1; this._fire('onOut'); }
  return this;
};
/* слово начало собираться обратно в сферу: порядок точек пересчитывается от сферы */
P._leave = function () { if (this.cur && this.cur.scatter) { this.cur.scatter = false; this._assign(); } };
P._fire = function (k) { var c = this.cur, f = c && c[k]; if (f) { c[k] = null; try { f(this); } catch (e) {} } };
P.toText = function (text) { return this.say(text, { hold: 1e9 }); };
P.toOrb = function () { if (this.phase === 'text') { this.holdT = this.hold; } this.q.length = 0; return this; };
P.destroy = function () { this._dead = true; root.removeEventListener('resize', this._onWin); if (this.sv && this.sv.parentNode) this.sv.parentNode.removeChild(this.sv); cancelAnimationFrame(this._raf); if (this._ro) this._ro.disconnect(); if (this._io) this._io.disconnect(); };

P._pump = function () {
  if (this.phase !== 'orb' || !this.q.length || this._loading) return;
  var it = this.q.shift(), self = this, spec = this.o.font.replace('{s}', '48'), tok = this._tok;
  this._loading = true;
  var go = function () {
    self._loading = false;
    if (self._dead) return;
    if (tok !== self._tok) { self._pump(); return; }
    self._blank = false;
    self.cur = it; self.text = it.text; self.hold = it.hold; self._buildTargets(it.text); self._assign();
    self.phase = 'in'; self.dir = 1; self.T = 0; self._label();
  };
  var ready = root.document && document.fonts && document.fonts.load ? document.fonts.load(spec, it.text) : null;
  if (ready && ready.then) ready.then(go, go); else go();
};

/* ───────── текст → точки ───────── */
P._buildTargets = function (text) {
  var N = this.N, W = this.W, R = this.R, fam = this.o.font;
  var m = document.createElement('canvas').getContext('2d'); m.font = fam.replace('{s}', 100);
  var w100 = Math.max(1, m.measureText(text).width), maxW = W * .9;
  var fs = Math.min((this.cur && this.cur.size) || this.o.textSize || R * .66, 100 * maxW / w100);
  var S = 2, tw = Math.ceil(w100 * fs / 100) + 24, th = Math.ceil(fs * 1.6);
  var c = document.createElement('canvas'); c.width = tw * S; c.height = th * S;
  var g = c.getContext('2d', { willReadFrequently: true }); g.scale(S, S);
  g.font = fam.replace('{s}', fs); g.textAlign = 'center'; g.fillStyle = '#fff';
  var mt = g.measureText(text), asc = mt.actualBoundingBoxAscent || fs * .75, desc = mt.actualBoundingBoxDescent || 0;
  g.fillText(text, tw / 2, th / 2 + (asc - desc) / 2);
  var px = g.getImageData(0, 0, c.width, c.height).data, cw = c.width, ch = c.height;
  var inside = function (x, y) { var ix = x * S | 0, iy = y * S | 0; return ix >= 0 && iy >= 0 && ix < cw && iy < ch && px[(iy * cw + ix) * 4 + 3] > 128; };
  var collect = function (s) {
    var out = [];
    for (var y = s / 2; y < th; y += s) for (var x = s / 2; x < tw; x += s) {
      var jx = x + (Math.random() - .5) * s * .7, jy = y + (Math.random() - .5) * s * .7;
      if (inside(jx, jy)) out.push(jx - tw / 2, jy - th / 2);
    }
    return out;
  };
  var lo = .7, hi = 7, best = collect(lo);
  for (var k = 0; k < 12; k++) { var mid = (lo + hi) / 2, pts = collect(mid); if (pts.length / 2 >= N) { lo = mid; best = pts; } else hi = mid; }
  var cnt = Math.max(1, best.length / 2), order = []; for (var i = 0; i < cnt; i++) order.push(i);
  for (i = cnt - 1; i > 0; i--) { var j = Math.random() * (i + 1) | 0, tmp = order[i]; order[i] = order[j]; order[j] = tmp; }
  this.TPX = new Float32Array(N); this.TPY = new Float32Array(N);
  for (i = 0; i < N; i++) {
    var o = order[i % cnt], jit = i < cnt ? 0 : .6;
    this.TPX[i] = (best[o * 2] || 0) + (Math.random() - .5) * jit; this.TPY[i] = (best[o * 2 + 1] || 0) + (Math.random() - .5) * jit;
  }
  this.tw = tw; this.th = fs * .9;
};
function orderBy(xs, ys, N) {
  var idx = []; for (var i = 0; i < N; i++) idx.push(i);
  idx.sort(function (a, b) { return xs[a] - xs[b]; });
  var K = 40, sz = Math.ceil(N / K);
  for (var s = 0; s < N; s += sz) {
    var part = idx.slice(s, s + sz).sort(function (a, b) { return ys[a] - ys[b]; });
    for (var j = 0; j < part.length; j++) idx[s + j] = part[j];
  }
  return idx;
}
/* левая часть сферы уходит в левую часть текста, поэтому волна идёт слева направо */
P._assign = function () {
  var N = this.N, L = this.L, cx = this.cx, sx = new Float32Array(N), sy = new Float32Array(N), tx = new Float32Array(N), ty = new Float32Array(N), i;
  var sc = !!(this.cur && this.cur.scatter);
  this._calc();
  if (sc) this._scatter();
  for (i = 0; i < N; i++) { sx[i] = sc ? this.SBX[i] : this.PX[i % L]; sy[i] = sc ? this.SBY[i] : this.PY[i % L]; tx[i] = this.TPX[i] + cx; ty[i] = this.TPY[i]; }
  var ip = orderBy(sx, sy, N), it = orderBy(tx, ty, N), mn = 1e9, mx = -1e9;
  for (var k = 0; k < N; k++) { var a = ip[k], b = it[k]; this.TX[a] = this.TPX[b]; this.TY[a] = this.TPY[b]; if (this.TX[a] < mn) mn = this.TX[a]; if (this.TX[a] > mx) mx = this.TX[a]; }
  var span = Math.max(1, mx - mn);
  var ws = sc ? .5 : .82;
  for (i = 0; i < N; i++) this.DF[i] = clamp(ws * (this.TX[i] - mn) / span + (1 - ws) * Math.random(), 0, 1);
};

/* россыпь точек вокруг центра: откуда слово собирается при старте без сферы */
P._scatter = function () {
  var N = this.N, sx = Math.min(this.W * .17, 150), sy = Math.min(this.H * .2, this.R * 1.25), cx = this.cx, cy = this.cy;
  this.SBX = new Float32Array(N); this.SBY = new Float32Array(N);
  for (var i = 0; i < N; i++) {
    var r = Math.min(Math.sqrt(-2 * Math.log(Math.max(hash(i, 11), 1e-4))), 2.3), th = TAU * hash(i, 12);
    this.SBX[i] = cx + r * Math.cos(th) * sx; this.SBY[i] = cy + r * Math.sin(th) * sy;
  }
};

/* ───────── кадр ───────── */
P._tick = function (now) {
  if (this._dead || this._gone) return;
  this._raf = requestAnimationFrame(this._bound);
  var dt = Math.min(.05, (now - this._last) / 1000); this._last = now;
  if (!this._vis || (root.document && document.hidden)) return;
  var animating = !this.reduced || this.phase !== 'orb' || this.k < 1 || this.intro < 1 || this.dirty;
  if (!animating) return;
  this._advance(dt); this._calc(); this._draw(); this.dirty = false;
};
P._advance = function (dt) {
  this.ag += (this.agT - this.ag) * Math.min(1, dt * 4); if (Math.abs(this.agT - this.ag) < .004) this.ag = this.agT; this.kick *= Math.exp(-dt * 6);
  if (!this.paused && !this.reduced) this.t += dt * this.speed * (1 + .4 * this.ag);
  this.level *= Math.exp(-dt * 2.6);
  if (this.k < 1) this.k = Math.min(1, this.k + dt / .7);
  if (this.intro < 1) this.intro = Math.min(1, this.intro + dt / 1.7);
  var fast = this.reduced ? 3 : 1;
  if (this.phase === 'in') { this.T += dt * fast / 1.5; if (this.T >= 1) { this.T = 1; this.phase = 'text'; this.holdT = 0; } }
  else if (this.phase === 'text') { this.holdT += dt; if (this.holdT >= this.hold) { this._leave(); this.phase = 'out'; this.dir = -1; this._fire('onOut'); } }
  else if (this.phase === 'out') { this.T -= dt * fast / 1.15; if (this.T <= 0) { this.T = 0; this.phase = 'orb'; this.text = ''; this._label(); this._fire('onOut'); this._fire('done'); this._pump(); } }
};
/* положения опорных точек сферы для текущего состояния (с плавным переходом между состояниями) */
P._calc = function () {
  var L = this.L, t = this.t, cur = STATE[this.state], prv = STATE[this.prev], k = smooth(this.k), a = this._o1, b = this._o2, R = this.R, cx = this.cx, cy = this.cy, ip = this.intro;
  var ag = this.ag, kk = this.kick, chaos = (ag > .01 || kk > .01) && !this.reduced, shx = 0, shy = 0;
  if (chaos) { var qs = Math.floor(t * 28); var sk = Math.max(0, ag - 1) * 2.4; shx = (hash(qs, 5) - .5) * sk; shy = (hash(qs, 6) - .5) * sk; }
  for (var j = 0; j < L; j++) {
    var d = this.lat[j];
    cur(this, d, t, a);
    var x = a.x, y = a.y, z = a.z, bb = a.b, v = a.v;
    if (k < 1) { prv(this, d, t, b); x = lerp(b.x, x, k); y = lerp(b.y, y, k); z = lerp(b.z, z, k); bb = lerp(b.b, bb, k); v = lerp(b.v, v, k); }
    if (ip < 1) {
      var li = smooth((ip - d.lon / TAU * .3) / .7);
      x = lerp((hash(j, 1) - .5) * 3.4, x, li); y = lerp((hash(j, 2) - .5) * 3.4, y, li); z = lerp((hash(j, 3) - .5) * 2, z, li); v *= li;
    }
    if (chaos) {
      var h1 = hash(j, 21), h2 = hash(j, 22), h3 = hash(j, 23), w = t * (1.4 + 4.6 * h1), A = .05 * ag, rs = 1 + .04 * ag * Math.sin(t * (4 + 9 * h2) + h3 * TAU * 3) + .06 * kk;
      x = (x + A * Math.sin(w + h2 * TAU)) * rs; y = (y + A * Math.sin(w * 1.27 + h3 * TAU)) * rs; z = (z + A * .6 * Math.sin(w * .83 + h1 * TAU)) * rs;
      bb += .06 * ag * Math.sin(w * 2 + h3 * 9);
    }
    this.PX[j] = cx + x * R + shx; this.PY[j] = cy - y * R + shy; this.PZ[j] = z; this.PB[j] = bb; this.PV[j] = v;
  }
};
P._draw = function () {
  var ctx = this.ctx, L = this.L, N = this.N, R = this.R, cx = this.cx, cy = this.cy, bins = this.bins, rb = this.rb, T = this.T, i, l;
  var blank = this._blank && this.phase === 'orb', vec = !blank && ((T <= 0 && this.phase === 'orb') || this.small);
  if (!vec || this._cvInk) { ctx.setTransform(this.dpr, 0, 0, this.dpr, 0, 0); ctx.clearRect(0, 0, this.W, this.H); this._cvInk = false; }
  if (blank) { this._svShow(false); return; }
  for (l = 0; l < 12; l++) bins[l].n = 0;
  var push = function (lv, x, y, r) { var b = bins[lv]; b.x[b.n] = x; b.y[b.n] = y; b.r[b.n++] = r; };
  var PX = this.PX, PY = this.PY, PZ = this.PZ, PB = this.PB, PV = this.PV;
  if ((T <= 0 && this.phase === 'orb') || this.small) {
    for (i = 0; i < L; i++) {
      if (PV[i] < .03) continue;
      var ink = clamp(.5 + .5 * PZ[i], 0, 1), a = (.2 + .8 * Math.pow(ink, 1.05) + .42 * PB[i]) * PV[i], lv = Math.ceil(clamp(a, 0, 1) * 8);
      if (lv > 0) push(lv, PX[i], PY[i], rb * (.4 + .88 * ink) * (1 + .5 * Math.max(PB[i], 0)));
    }
  } else {
    var sc = this.dir > 0 && !!(this.cur && this.cur.scatter), SBX = this.SBX, SBY = this.SBY, fwd = this.dir > 0, wd = fwd ? .9 : .5, amp = (fwd ? .36 : .62) * R, D = fwd ? this.DF : this.DB, tr = rb * .8, now = this.t;
    for (i = 0; i < N; i++) {
      var j = i % L, child = i >= L, bx = sc ? SBX[i] : PX[j], by = sc ? SBY[i] : PY[j];
      var Lp = clamp(T * (1 + wd) - D[i] * wd, 0, 1), e = ease(Lp), bell = Math.sin(PI * Lp);
      var x = bx + (this.cx + this.TX[i] - bx) * e + this.OX[i] * amp * bell, y = by + (cy + this.TY[i] - by) * e + this.OY[i] * amp * bell;
      if (bell > 0) { x += Math.sin(now * 9 + i) * 1.3 * bell; y += Math.cos(now * 8 + i * 1.7) * 1.3 * bell; }
      var pz = (sc ? 0 : PZ[j]) * (1 - e) + this.OZ[i] * bell * .8, ink2 = clamp(.5 + .5 * pz, 0, 1);
      var a0 = (child || sc) ? 0 : (.2 + .8 * Math.pow(clamp(.5 + .5 * PZ[j], 0, 1), 1.05) + .42 * PB[j]) * PV[j];
      var ac = clamp(a0 * (1 - e) + .98 * (child ? smooth(e * 1.7) : e) + .26 * bell, 0, 1), lv2;
      if (ac < .004) continue;
      lv2 = ac > .125 ? Math.ceil(ac * 8) : (ac < .09375 ? 8 + Math.ceil(ac / .03125) : 1);
      var r0 = (child || sc) ? tr : rb * (.4 + .88 * ink2);
      push(lv2, x, y, lerp(r0, tr, e));
    }
  }
  if (vec) { this._drawVec(bins, R, cx, cy); return; }
  this._svShow(false); this._cvInk = true;
  /* градиент по размеру фигуры: сфера или строка текста */
  var fill, cs = this.o.colors;
  if (cs) {
    var gm = smooth(T), gw = lerp(R * 1.05, this.tw / 2 + R * .1, gm), gh = lerp(R * 1.05, this.th / 2 + R * .2, gm), g = ctx.createLinearGradient(cx - gw, cy - gh, cx + gw, cy + gh);
    g.addColorStop(0, cs[0]); g.addColorStop(1, cs[1]); fill = g;
  } else fill = getComputedStyle(this.host).color;
  ctx.fillStyle = fill;
  for (l = 1; l < 12; l++) {
    var bn = bins[l]; if (!bn.n) continue;
    ctx.globalAlpha = l < 9 ? lvA(l) : .3 * (l - 8) / 4; ctx.beginPath();
    for (i = 0; i < bn.n; i++) { var r = bn.r[i]; ctx.moveTo(bn.x[i] + r, bn.y[i]); ctx.arc(bn.x[i], bn.y[i], r, 0, TAU); }
    ctx.fill();
  }
  ctx.globalAlpha = 1;
};

/* векторный кадр: на каждый уровень яркости один путь из окружностей */
P._svShow = function (on) { if (on !== this._vec) { this._vec = on; this.sv.style.display = on ? '' : 'none'; } };
P._drawVec = function (bins, R, cx, cy) {
  this._svShow(true);
  var gk = cx + ',' + cy + ',' + R;
  if (this.gr && gk !== this._gk) {
    var gw = R * 1.05, g = this.gr; this._gk = gk; g.setAttribute('x1', cx - gw); g.setAttribute('y1', cy - gw); g.setAttribute('x2', cx + gw); g.setAttribute('y2', cy + gw);
  }
  /* радиус округляется до 0.05 px: строки дуг берутся из общего кэша, на точку остаётся два числа */
  var l, i, bn, d, rq, ar, x;
  for (l = 1; l < 9; l++) {
    bn = bins[l]; d = '';
    for (i = 0; i < bn.n; i++) {
      rq = Math.round(bn.r[i] * 20); ar = ARC[rq];
      if (!ar) { var r = rq / 20; ar = ARC[rq] = ' a' + r + ' ' + r + ' 0 1 0 ' + (-2 * r) + ' 0a' + r + ' ' + r + ' 0 1 0 ' + (2 * r) + ' 0'; }
      x = Math.round((bn.x[i] + rq / 20) * 100) / 100;
      d += 'M' + x + ' ' + (Math.round(bn.y[i] * 100) / 100) + ar;
    }
    if (d !== this._pd[l - 1]) { this._pd[l - 1] = d; this.pv[l].setAttribute('d', d); }
  }
};

Orb.mountAll = function (scope) {
  var list = (scope || document).querySelectorAll('[data-orb]'), out = [];
  for (var i = 0; i < list.length; i++) out.push(new Orb(list[i], { state: list[i].getAttribute('data-orb') || 'idle' }));
  return out;
};
Orb.states = Object.keys(STATE);
root.Orb = Orb;
})(window);

/* Без <form>: так элемент работает и внутри чужой формы, и в песочнице iframe без allow-forms.
   Подключение элемента: сфера в .orbw-orb, состояния выбираются кнопками, текст собирается только по кнопке «Преобразовать».
   По нажатию на саму сферу ничего не происходит. Объект сферы доступен как element.orb: orb.setState('working'), orb.say('Готово'). */
(function(){
  var NAMES = {idle:'Покой', listening:'Слушает', searching:'Ищет', working:'Работает', solving:'Решает', composing:'Пишет', shaping:'Строит'};
  [].forEach.call(document.querySelectorAll('.orbw'), function(root){
    if(root.orb) return;
    var orb = new Orb(root.querySelector('.orbw-orb'), {state:'idle'}), chips = root.querySelector('.orbw-chips'),
        row = root.querySelector('.orbw-say'), txt = row.querySelector('input'), go = row.querySelector('button');
    root.orb = orb;
    Object.keys(NAMES).forEach(function(s){
      var b = document.createElement('button'); b.type = 'button'; b.className = 'orbw-chip'; b.textContent = NAMES[s]; b.setAttribute('aria-pressed', s === 'idle');
      b.addEventListener('click', function(){ orb.setState(s); [].forEach.call(chips.children, function(c){ c.setAttribute('aria-pressed', c === b); }); });
      chips.appendChild(b);
    });
    function convert(){ orb.say(txt.value.trim() || 'Готово'); }
    go.addEventListener('click', convert);
    txt.addEventListener('keydown', function(e){ if(e.key === 'Enter' && !e.isComposing){ e.preventDefault(); convert(); } });
  });
})();
