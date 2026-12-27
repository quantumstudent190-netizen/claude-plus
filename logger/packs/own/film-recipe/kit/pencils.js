// The pencils of our films: springs, words, actors, camera. Copied from film-recipe/kit; every picture is made from the beat B alone (120 BPM). PLAN = timeline.json
const W = 1920, H = 1080, BEATS = Object.values(PLAN).reduce((a, b) => a + b, 0);
const C = { pink: '#FF86B6', pale: '#F8EDF2', wine: '#2B0A1B', teal: '#0B5A60', white: '#FFFFFF', hot: '#E8307C', sun: '#FFC83D', orange: '#FF7A3D', mint: '#C9EDE4', grey: '#A98497', deep: '#8E1248' /* second line of a caption on light ground, side of a skill card */ }; // another product: Object.assign(C, { ... }) at the top of film.js
let c, B = 0;
const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x)), mix = (a, b, k) => a + (b - a) * k, seg = (a, b) => clamp((B - a) / (b - a));
const io = k => k * k * (3 - 2 * k), inn = k => k * k * k, out = k => 1 - (1 - k) ** 3, bump = (at, len) => { const x = (B - at) / len; return x < 0 ? 0 : Math.exp(-x * 4) * Math.cos(x * 9); };
/** closed spring, 0 to 1, starting on beat `at` */
function sp(at, w = 14, z = .8) { const t = (B - at) / 2; if (t <= 0) return 0; if (z >= 1) return 1 - Math.exp(-w * t) * (1 + w * t); const d = w * Math.sqrt(1 - z * z); return 1 - Math.exp(-z * w * t) * (Math.cos(d * t) + z * w / d * Math.sin(d * t)); }
/** a value with many targets: one spring for each change */
const track = (v0, list, w = 9, z = 1) => { let v = v0, last = v0; for (const [at, to] of list) { v += (to - last) * sp(at, w, z); last = to; } return v; };
const rgb = h => [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16)), blend = (a, b, k) => { const x = rgb(a), y = rgb(b); return '#' + x.map((v, i) => Math.round(mix(v, y[i], clamp(k))).toString(16).padStart(2, '0')).join(''); };
const FONT = { np: 'National Park', hk: 'Hanken Grotesk', mono: 'Spline Sans Mono' };
const font = (size, f = 'np', w = 800) => { c.font = `${w} ${size}px "${FONT[f]}"`; c.letterSpacing = f === 'np' ? `${-size * .02}px` : '0px'; };
function keep(f) { c.save(); f(); c.restore(); }
function shade(k = 1) { c.shadowColor = `rgba(43,10,27,${.2 * k})`; c.shadowBlur = 60; c.shadowOffsetY = 24; }
function box(x, y, w, h, r, fill, sh = 0) { c.save(); if (sh) shade(sh); c.fillStyle = fill; c.beginPath(); c.roundRect(x, y, w, h, Math.min(r, w / 2, h / 2)); c.fill(); c.restore(); }
function put(s, x, y, size, o = {}) { font(size, o.f, o.w ?? (o.f === 'mono' ? 700 : o.f === 'hk' ? 600 : 800)); c.textAlign = o.a || 'left'; c.textBaseline = o.b || 'alphabetic'; c.fillStyle = o.c || C.wine; c.fillText(s, x, y); }
/** words that land one after the other and then stand still */
function words(s, x, y, size, o = {}) {
  font(size, o.f, o.f === 'hk' ? 600 : 800); const gap = c.measureText(' ').width, list = s.split(' '), ws = list.map(w => c.measureText(w).width), all = ws.reduce((a, b) => a + b, 0) + gap * (list.length - 1);
  let at = x - (o.a === 'center' ? all / 2 : 0); const gone = o.out == null ? 0 : inn(seg(o.out - .35, o.out));
  list.forEach((w, i) => { const t0 = o.at + i * (o.step ?? .22), k = sp(t0, 20, .82), a = clamp((B - t0) * 6) * (1 - gone); if (a > 0) keep(() => { c.globalAlpha *= a; c.translate(at + ws[i] / 2, y - size * .33 + (1 - k) * size * .35 - gone * 60); c.scale(mix(.86, 1, k), mix(.86, 1, k)); put(w, -ws[i] / 2, size * .33, size, { f: o.f, c: o.c }); }); at += ws[i] + gap; });
}
/** the camera: world point (x, y) stands in the middle, z times as big */
function view(x, y, z, f, roll = 0) { keep(() => { c.translate(W / 2, H / 2); c.rotate(roll); c.scale(z, z); c.translate(-x, -y); f(); }); }
const ground = col => { c.fillStyle = col; c.fillRect(-4000, -4000, 9000, 9000); };

// ---------- who acts ----------
const CAST = { asdf: { t: 'asdf', w: 300, fill: C.pink, ink: C.wine, lid: .45 }, test: { t: 'test@', w: 330, fill: C.sun, ink: C.wine, lid: 0, h: 150 }, aa: { t: 'a@a', w: 230, fill: C.orange, ink: C.wine, lid: .15, h: 104 }, ghost: { t: '', hint: '(blank)', w: 330, fill: C.white, ink: '#7A5468', lid: .6, h: 132 }, mia: { t: 'mia@example.com', w: 440, fill: C.wine, ink: C.pale, lid: .1, size: 44 } };
/** a mail field that walks. x: middle, y: ground. p: {step, walk, sx, sy, rot, look, hat, lid, happy, air} */
function visitor(who, x, y, s = 1, p = {}) {
  const v = CAST[who], h = v.h || 120, walk = p.walk || 0, ph = (p.step || 0) * Math.PI, leg = 46, bob = walk * Math.abs(Math.sin(ph)) * 12, air = p.air || 0;
  keep(() => { c.translate(x, y); c.scale(s, s);
    keep(() => { c.globalAlpha *= .2 / (1 + air / 60); c.fillStyle = C.wine; c.beginPath(); c.ellipse(0, 4, v.w * .44 / (1 + air / 300), 12, 0, 0, 7); c.fill(); });
    c.translate(0, -air); if (p.rot) { c.translate(0, -h / 2); c.rotate(p.rot); c.translate(0, h / 2); }
    c.strokeStyle = p.legs || C.wine; c.lineCap = 'round'; c.lineJoin = 'round'; c.lineWidth = 15;
    for (const side of [-1, 1]) { const a = ph + (side > 0 ? Math.PI : 0), hx = side * v.w * .2, fx = hx + walk * Math.sin(a) * 40, fy = -8 - walk * Math.max(0, Math.cos(a)) * 24; c.beginPath(); c.moveTo(hx, -leg - bob - 14); c.quadraticCurveTo((hx + fx) / 2 + 12 * walk, -leg * .6 - bob, fx, fy); c.lineTo(fx + 24, fy); c.stroke(); }
    c.translate(0, -leg - bob); c.rotate(walk * .045); const sq = walk * Math.max(0, Math.cos(ph * 2)) * .05; c.translate(p.push || 0, 0); c.scale((p.sx ?? 1) * (1 + sq), (p.sy ?? 1) * (1 - sq));
    for (const e of [-1, 1]) { const ex = v.w * .16 + e * 31 + (p.look || 0) * 10, ey = -h - 8; c.fillStyle = C.wine; c.beginPath(); c.arc(ex, ey, 31, 0, 7); c.fill(); c.fillStyle = C.white; c.beginPath(); c.arc(ex, ey, 25, 0, 7); c.fill(); keep(() => { c.beginPath(); c.arc(ex, ey, 25.5, 0, 7); c.clip(); if (p.out) { c.strokeStyle = C.wine; c.lineWidth = 7; for (const q of [-1, 1]) { c.beginPath(); c.moveTo(ex - 11, ey - 11 * q); c.lineTo(ex + 11, ey + 11 * q); c.stroke(); } } else { c.fillStyle = C.wine; c.beginPath(); c.arc(ex + (p.look ?? .8) * 9, ey + 3, 12.5, 0, 7); c.fill(); } c.fillStyle = v.fill === C.white ? C.grey : v.fill; const l = p.lid ?? v.lid; c.fillRect(ex - 30, ey - 30, 60, 60 * l * .95); }); }
    if (v.hint) box(-v.w / 2 - 6, -h - 6, v.w + 12, h + 12, 40, C.wine); box(-v.w / 2, -h, v.w, h, 34, v.fill, .8);
    const size = v.size || 62; font(size, 'mono', 700); const tw = c.measureText(v.t).width; if (v.hint) put(v.hint, 0, -h / 2 + 3, 56, { f: 'mono', w: 600, a: 'center', b: 'middle', c: v.ink }); else put(v.t, -12, -h / 2 + 4, size, { f: 'mono', a: 'center', b: 'middle', c: v.ink });
    const hat = p.hat || 0; if (hat > .02 || Math.floor(B * 2 + .001) % 2 === 0) keep(() => { c.translate((v.hint ? -v.w * .42 : tw / 2 + 2) + hat * 34, -h / 2 - hat * (h * .5 + 74)); c.rotate(hat * .5); box(-5, -34, 10, 68, 5, v.hint ? C.wine : v.ink); });
  });
}
/** an arrow with a name. press 0..1 */
function arrow(x, y, s, name, o = {}) { const claude = name || o.claude; keep(() => { c.translate(x, y); c.rotate(o.rot || 0); const p = 1 - .14 * (o.press || 0); c.scale(s * p * (o.sx || 1), s * p * (o.sy || 1)); shade(1.2); c.fillStyle = claude ? C.hot : C.white; c.strokeStyle = C.wine; c.lineWidth = 9; c.lineJoin = 'round'; c.beginPath(); c.moveTo(0, 0); c.lineTo(0, 104); c.lineTo(28, 78); c.lineTo(47, 120); c.lineTo(70, 109); c.lineTo(51, 69); c.lineTo(88, 66); c.closePath(); c.fill(); c.shadowColor = 'transparent'; c.stroke();
    if (claude) for (const ex of [17, 40]) { c.fillStyle = c.strokeStyle = C.white; c.lineWidth = 5; c.lineCap = 'round'; c.beginPath(); if (o.sleep > .5) { c.arc(ex, 62, 8, .2, Math.PI - .2); c.stroke(); } else { c.arc(ex, 62, 8.5, 0, 7); c.fill(); c.fillStyle = C.wine; c.beginPath(); c.arc(ex - 2, 63, 4.5, 0, 7); c.fill(); } }
    if (name) { font(40, 'hk', 700); const w = c.measureText(name).width + 48; keep(() => { c.translate(72 + (o.lag || 0), 112); box(0, 0, w, 64, 32, C.hot); put(name, w / 2, 34, 40, { f: 'hk', w: 700, a: 'center', b: 'middle', c: C.white }); }); } }); }
function stamp(s, x, y, size, at, col, rot = -.09) { const t = B - at; if (t < -.25) return; const k = clamp((t + .25) / .25), z = mix(2.6, 1, inn(k)) * (1 + .05 * bump(at, .8)); keep(() => { c.globalAlpha *= clamp(k * 2); c.translate(x, y); c.rotate(rot); c.scale(z, z); font(size); const w = c.measureText(s).width + size * .7, h = size * 1.35; box(-w / 2, -h / 2, w, h, size * .22, col); put(s, 0, size * .04, size, { a: 'center', b: 'middle', c: col === C.sun ? C.wine : C.pale }); }); }
/** a skill: a thick tab with its name */
function skill(s, x, y, w, h, o = {}) { keep(() => { c.translate(x, y); c.rotate(o.rot || 0); c.scale(o.s || 1, o.s || 1); box(-w / 2, -h / 2 + 12, w, h, 30, blend(C.deep, '#38202C', o.dim || 0)); box(-w / 2, -h / 2, w, h, 30, blend(C.hot, '#6B4858', o.dim || 0), .8); put(s, 0, 4, o.size || 66, { f: 'mono', a: 'center', b: 'middle', c: C.white }); }); }


// ---------- scenes ----------
/** T('name', b): b beats after the start of that scene */
const AT = {}; { let t = 0; for (const [n, d] of Object.entries(PLAN)) { AT[n] = t; t += d; } }
const T = (name, b = 0) => AT[name] + b;
const ramp = list => { let i = 0; while (i < list.length - 1 && B >= list[i + 1][0]) i++; if (i === list.length - 1) return list[i][1]; const [a, x] = list[i], [b, y] = list[i + 1], k = io(seg(a, b)); return typeof x === 'number' ? mix(x, y, k) : blend(x, y, k); };
/** is the ground dark right now? SKY = [[beat, colour], ...] stands in film.js */
const dusk = () => { const [r, g, b] = rgb(ramp(SKY)); return clamp((148 - (r * 2 + g * 5 + b) / 8) / 36); }, dark = () => dusk() > .5;
/** two lines of words, top left: the only place where the film speaks */
function say(at, out, a, b, o = {}) { if (B < at - .1 || B > out + .1) return; const d = dusk(), z = o.size || 112; words(a, 80, 178, z, { at, step: .1, out, c: blend(C.wine, C.pale, d) }); if (b) words(b, 80, 178 + z * 1.05, z, { at: at + .4, step: .1, out, c: blend(C.deep, C.sun, d) }); if (o.small) words(o.small, 84, 178 + z * 1.05 + 76, 64, { at: at + (o.late || 1), step: .04, out, f: 'hk', c: blend(C.wine, C.pale, d) }); }
const bubble = (s, x, y, at, out, col, ink, o = {}) => { if (B < at || B > out + .3) return; const k = sp(at, 16, .65) * (1 - inn(seg(out, out + .3))), z = o.size || 78; keep(() => { c.translate(x, y); c.scale(k, k); font(z); const w = c.measureText(s).width + z * 1.1, h = z * 1.7; box(-w / 2, -h, w, h, z * .56, col, 1); c.fillStyle = col; c.beginPath(); c.moveTo((o.tail || 0) - z * .33, -8); c.lineTo((o.tail || 0) + (o.lean || 0), z * .6); c.lineTo((o.tail || 0) + z * .38, -8); c.fill(); put(s, 0, -h / 2 + 4, z, { a: 'center', b: 'middle', c: ink }); }); };
/** a thing that is there from beat a to beat z */
const prop = (a, z, f) => { if (B < a || B > z + .5) return; const k = sp(a, 15, .75) * (1 - inn(seg(z, z + .5))); keep(() => { c.translate(0, (1 - k) * 260); c.globalAlpha *= clamp(k * 2); f(); }); };

// ---------- the same in every film of the series ----------
/** the name plate: drops in at beat a, is gone at beat z */
const fitted = (s, size, wide, f, w = 800) => { font(size, f, w); return Math.min(size, size * wide / c.measureText(s).width); }; // long names and lines get smaller by themselves
function namePlate(a, z, name, line = 'What it is, in one line') { if (B < a || B > z) return; const k = sp(a, 16, .7), o = inn(seg(z - .5, z)); keep(() => { c.translate(960, 480 - o * 900 - (1 - k) * 700); c.rotate(-.02); box(-790, -230, 1580, 470, 80, C.wine, 1.4); put(name, 0, 45, fitted(name, 262, 1440), { a: 'center', c: C.pink }); put(line, 0, 170, fitted(line, 100, 1440, 'hk', 700), { f: 'hk', w: 700, a: 'center', c: C.pale }); }); }
/** the end card comes down at beat e and stays */
const ADDRESS = 'example.com/product', SYSTEMS = 'Windows, Linux, macOS', SMALL_PRINT = ''; // another product: change these three (empty = leave out)
function endCard(e, name, line = 'What it is, in one line') { const k = io(seg(e, e + 1.4)); if (k <= 0) return; keep(() => { c.translate(0, (1 - k) * -1150); const push = 1 + .02 * io(seg(e + 1, e + 12)); c.translate(960, 540); c.scale(push, push); c.translate(-960, -540); box(-120, -260, 2160, 1380, 80, C.wine, 1.5); words(name, 130, 305, fitted(name, 310, 1660), { at: e + .8, step: .25, c: C.pink }); words(line, 130, 440, fitted(line, 108, 1660, 'hk', 600), { at: e + 1.4, step: .15, f: 'hk', c: C.pale }); words('Get it here:', 130, 562, 80, { at: e + 2.3, step: .12, f: 'hk', c: C.pink }); box(130, 590, 1660, 200, 95, C.white, 1);
  const s = ADDRESS.slice(0, Math.max(0, Math.floor((B - e - 2.8) * 10) + 1)); font(82, 'mono', 700); const w = c.measureText(s).width; put(s, 195, 694, 82, { f: 'mono', b: 'middle' }); if (B < e + 6.2 || Math.floor(B) % 2) box(205 + w, 644, 10, 94, 5, C.hot);
  if (SYSTEMS) words(SYSTEMS, 130, 905, 84, { at: e + 5, step: .15, f: 'hk', c: C.pale }); keep(() => { c.globalAlpha *= seg(e + 5.4, e + 5.9); put(SMALL_PRINT, 130, 1015, 58, { f: 'hk', w: 500, c: C.pale }); }); }); }
