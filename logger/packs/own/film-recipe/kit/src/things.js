// One shape that can be a ball, a pill, a card or a tile (w, h, d, corner R, edge e), and words that lie in the same space.
import { THREE, clamp } from './core.js';
// 1 = the picture is a flat drawing (no light, no shadow), 0 = real depth. One number for the whole film, moved by the film.
export const flat = { value: 1 };
// everything that is drawn stands here, so that overlap.mjs can measure it: solid, word, ring
export const ALL = []; const reg = (g, kind, name) => { g.kind = kind; g.called = name; ALL.push(g); return g; };
export const step = (t, w = 9, z = .82) => { if (t <= 0) return 0; if (z >= 1) return 1 - Math.exp(-w * t) * (1 + w * t); const d = w * Math.sqrt(1 - z * z); return 1 - Math.exp(-z * w * t) * (Math.cos(d * t) + z * w / d * Math.sin(d * t)); };
// a value with changes: tr(start, [beat, target, speed, damping], ...) ; every change is one spring, they add up
export const tr = (v0, ...ev) => { let c = v0; const E = ev.map(([t, v, w, z]) => { const d = v - c; c = v; return [t, d, w, z]; }); return b => E.reduce((s, [t, d, w, z]) => s + d * step(b - t, w, z), v0); };
export const bump = (b, at, k = 5) => b < at ? 0 : Math.exp(-(b - at) * k) * Math.cos((b - at) * 9);
const geo = (() => {
  const N = 14, M = 10, d = [], s = [], q = [], c = [], idx = [], ring = [];
  const push = (dx, dy, sx, sy, qx, qz, cc) => { d.push(dx, dy); s.push(sx, sy); q.push(qx, qz); c.push(cc); return c.length - 1; };
  const out = []; for (const [k, sx, sy] of [[0, 1, 1], [1, -1, 1], [2, -1, -1], [3, 1, -1]]) for (let i = 0; i <= N; i++) { const a = (k + i / N) * Math.PI / 2; out.push([Math.cos(a), Math.sin(a), sx, sy]); }
  for (let j = 0; j <= 2 * M + 1; j++) { const back = j > M, a = back ? -(j - M - 1) / M * Math.PI / 2 : (1 - j / M) * Math.PI / 2; ring.push(out.map(o => push(...o, Math.cos(a), back ? Math.sin(a) - 1e-6 : Math.sin(a) + 1e-6, 1))); }
  const L = out.length; for (let j = 0; j < ring.length - 1; j++) for (let i = 0; i < L; i++) { const a = ring[j][i], b = ring[j][(i + 1) % L], e = ring[j + 1][i], f = ring[j + 1][(i + 1) % L]; idx.push(a, e, b, b, e, f); }
  const fr = push(0, 0, 0, 0, 0, 1, 0), ba = push(0, 0, 0, 0, 0, -1, 0); for (let i = 0; i < L; i++) { idx.push(fr, ring[0][i], ring[0][(i + 1) % L]); idx.push(ba, ring.at(-1)[(i + 1) % L], ring.at(-1)[i]); }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(new Float32Array(c.length * 3), 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(new Float32Array(c.length * 3), 3));
  g.setAttribute('aD', new THREE.Float32BufferAttribute(d, 2)); g.setAttribute('aS', new THREE.Float32BufferAttribute(s, 2)); g.setAttribute('aQ', new THREE.Float32BufferAttribute(q, 2)); g.setAttribute('aC', new THREE.Float32BufferAttribute(c, 1)); g.setIndex(idx); return g; })();
const HEAD = 'attribute vec2 aD,aS,aQ;attribute float aC;uniform vec3 uH;uniform vec2 uR;\n', POS = 'transformed=vec3(aS*(uH.xy-uR.x)+aD*(uR.x-uR.y+uR.y*aQ.x)*aC,sign(aQ.y)*(uH.z-uR.y)+uR.y*aQ.y);';
const patch = (m, u) => { m.onBeforeCompile = s => { Object.assign(s.uniforms, u, { uF: flat }); s.fragmentShader = 'uniform float uF;\n' + s.fragmentShader.replace('#include <opaque_fragment>', 'outgoingLight=mix(outgoingLight,diffuseColor.rgb,uF);\n#include <opaque_fragment>'); s.vertexShader = HEAD + s.vertexShader.replace('#include <beginnormal_vertex>', 'vec3 objectNormal=normalize(vec3(aD*aQ.x,aQ.y));').replace('#include <begin_vertex>', 'vec3 transformed;' + POS); }; m.customProgramCacheKey = () => 'rb'; return m; };
export function solid(color, parent) {
  const u = { uH: { value: new THREE.Vector3(1, 1, 1) }, uR: { value: new THREE.Vector2(1, 1) } }, m = new THREE.Mesh(geo, patch(new THREE.MeshPhongMaterial({ color, specular: '#ffffff', shininess: 38 }), u)); m.material.specular.setScalar(.055);
  m.customDepthMaterial = patch(new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking }), u); m.frustumCulled = false; m.castShadow = m.receiveShadow = true;
  const g = new THREE.Group(); g.add(m); parent.add(g); g.mesh = m; reg(g, 'solid', ''); g.half = u.uH.value; g.corner = u.uR.value;
  g.shape = (w, h, d, R, e) => { w = Math.max(w, .01); h = Math.max(h, .01); d = Math.max(d, .01); R = clamp(R, .001, Math.min(w, h) / 2); u.uH.value.set(w / 2, h / 2, d / 2); u.uR.value.set(R, clamp(e, .001, Math.min(R, d / 2))); g.front = d / 2; g.visible = w > .5 && h > .5; return g; };
  g.ball = r => g.shape(2 * r, 2 * r, 2 * r, r, r); g.paint = (a, b, k) => { m.material.color.set(a).lerp(new THREE.Color(b), clamp(k)); return g; }; return g; }
const plane = new THREE.PlaneGeometry(1, 1);
function picture(w, h, draw, parent, color, depth = 0, side = '#000') {
  const k = 2, c = document.createElement('canvas'); c.width = Math.ceil(w * k); c.height = Math.ceil(h * k); const g = c.getContext('2d'); g.scale(k, k); draw(g);
  const t = new THREE.CanvasTexture(c); t.anisotropy = 16; t.generateMipmaps = true; t.minFilter = THREE.LinearMipmapLinearFilter;
  const u = { m: { value: t }, c: { value: new THREE.Color(color) }, o: { value: 1 }, a: { value: 0 }, z: { value: 1 }, bl: { value: 0 } };
  const m = new THREE.Mesh(plane, new THREE.ShaderMaterial({ transparent: true, depthWrite: false, uniforms: u, vertexShader: 'varying vec2 v;void main(){v=uv;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}', fragmentShader: 'uniform sampler2D m;uniform vec3 c;uniform float o,a,z,bl;varying vec2 v;void main(){float s=0.;if(bl>.01){for(int i=-3;i<=3;i++)for(int j=-3;j<=3;j++)s+=texture2D(m,v+vec2(float(i),float(j)*2.)*bl*.004).a;s/=49.;}else s=texture2D(m,v).a;float r=smoothstep(a-.012,a,v.x)*(1.-smoothstep(z,z+.012,v.x));gl_FragColor=vec4(c,s*o*r);}' }));
  m.scale.set(w, h, 1); m.renderOrder = 6; const G = new THREE.Group(); G.add(m); parent.add(G); G.back = [];
  if (depth) { const bm = m.material.clone(); bm.uniforms = { ...u, c: { value: new THREE.Color(side) } }; for (let j = 0; j < 14; j++) { const q = new THREE.Mesh(plane, bm); q.scale.copy(m.scale); q.renderOrder = 5; G.add(q); G.back.push(q); } G.deep = k => G.back.forEach((q, j) => { q.position.set(m.position.x, m.position.y, -(j + 1) / 14 * depth * k); q.visible = k > .01; }); } G.u = u; G.w = w;
  G.show = (o, bl = 0) => { u.o.value = clamp(o); u.bl.value = bl; G.visible = o > .004; return G; }; return G; }
const pen = document.createElement('canvas').getContext('2d');
export function words(str, px, color, parent, o = {}) {
  const f = `${o.w || 800} ${px}px "${o.f || 'National Park'}"`, ls = (o.tr ?? -.02) * px + 'px'; pen.font = f; pen.letterSpacing = ls; const tw = pen.measureText(str).width, pad = px * .12;
  const G = picture(tw + pad * 2, px * 1.4, g => { g.font = f; g.letterSpacing = ls; g.textBaseline = 'alphabetic'; g.fillText(str, pad, px * 1.0); }, parent, color, o.depth, o.side); G.tw = tw; G.pad = pad; G.children[0].position.set(o.left ? tw / 2 : 0, px * .02, 0); 
  reg(G, 'word', str); G.px = px; G.mid = o.left ? tw / 2 : 0;
  G.upto = x => { G.u.z.value = (x + pad) / (tw + 2 * pad); return G; }; G.chars = n => { pen.font = f; pen.letterSpacing = ls; const w = pen.measureText(str.slice(0, Math.max(0, Math.floor(n)))).width; G.upto(n >= str.length ? tw + pad : w - 1); return w; }; return G; }
export const tick = (s, color, parent) => { const G = picture(s, s, g => { g.lineWidth = s * .15; g.lineCap = g.lineJoin = 'round'; g.beginPath(); g.moveTo(s * .24, s * .53); g.lineTo(s * .43, s * .7); g.lineTo(s * .76, s * .32); g.stroke(); }, parent, color); return G; };
// words come in: a little lower and soft, then sharp; they leave short and early
export const vis = (b, a, z = 1e9) => { const e = step(b - a, 13, 1), x = clamp((b - z) / .3); return { o: e * (1 - x * x), bl: (1 - e) * 1.2 + x * 1.2, y: (e - 1) * 34 + x * 22 }; };

// a line of single letters: each one jumps in on its own spring and leaves on its own, they overlap
export function letters(str, px, color, parent, o = {}) {
  const G = new THREE.Group(); parent.add(G); const f = `800 ${px}px "National Park"`, ls = -.02 * px + 'px', wd = s => { pen.font = f; pen.letterSpacing = ls; return pen.measureText(s).width; }, W = wd(str); G.tw = W;
  G.L = [...str].map((c, i) => { if (c === ' ') return null; const g = new THREE.Group(); G.add(g); const w = words(c, px, color, g, o), x = wd(str.slice(0, i + 1)) - wd(c) / 2 - W / 2; g.w = w; g.x = x; return g; });
  // at: first letter, gap: beats between letters, out: leaves, mode of the way in: 0 from below, 1 falls, 2 turns in like a door
  G.play = (b, at, gap, out = 1e9, mode = 0, wave = 1e9) => { let any = false; G.L.forEach((g, i) => { if (!g) return; const T = b - at - i * gap, e = step(T, 12, .56), x = clamp((b - out - i * gap * .6) / .55), k = x * x, s = i % 2 ? 1 : -1, hop = Math.max(0, Math.sin(clamp((b - wave - i * .13) / .8) * Math.PI)) * px * .22;
    g.visible = T > 0 && x < 1; any ||= g.visible; if (!g.visible) return; g.position.set(g.x, (mode === 1 ? 1 - e : e - 1) * px * (G.drop ?? .8) * (mode === 2 ? 0 : 1) + hop - k * px * .9, 0); g.rotation.set(mode === 2 ? (1 - e) * 1.9 : 0, 0, (1 - e) * .45 * s * (mode === 2 ? 0 : 1) - k * .5 * s); g.scale.setScalar((mode === 2 ? 1 : .35 + .65 * e) * (1 - k * .5)); g.w.show(clamp(T * 7) * (1 - k)); if (g.w.deep) g.w.deep(1 - flat.value); }); G.visible = any; return G; };
  return G; }
// a flat ring, a loader or a wave: radius, thickness, start and length of the arc in turns
export function arc(color, parent, o = {}) {
  const u = { r: { value: 100 }, w: { value: 20 }, a: { value: 0 }, l: { value: 1 }, S: { value: 400 }, o: { value: 1 }, c: { value: new THREE.Color(color) } };
  const m = new THREE.Mesh(plane, new THREE.ShaderMaterial({ transparent: true, depthWrite: false, uniforms: u, vertexShader: 'varying vec2 v;void main(){v=uv-.5;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}', fragmentShader: 'uniform float r,w,a,l,S,o;uniform vec3 c;varying vec2 v;void main(){vec2 p=v*S;float d=abs(length(p)-r)-w*.5;if(l<.999){float t=fract(atan(p.y,p.x)/6.2831853-a);if(t>l){vec2 e=r*vec2(cos(a*6.2831853),sin(a*6.2831853)),f=r*vec2(cos((a+l)*6.2831853),sin((a+l)*6.2831853));d=min(length(p-e),length(p-f))-w*.5;}}float q=fwidth(length(p))+.01;gl_FragColor=vec4(c,o*(1.-smoothstep(-q,q,d)));}' })); m.renderOrder = o.order ?? 5; parent.add(m); reg(m, 'ring', '');
  m.ring = (r, w, op = 1, a = 0, l = 1) => { u.r.value = r; u.w.value = w; u.o.value = clamp(op); u.a.value = a; u.l.value = l; u.S.value = 2 * (r + w) + 8; m.scale.set(u.S.value, u.S.value, 1); m.visible = op > .004 && w > .3; return m; }; m.color = c => { u.c.value.set(c); return m; }; return m; }
// a wave that runs out from a hit
export const wave = (m, b, at, R, w = 26, len = 1.6) => { const k = clamp((b - at) / len), e = 1 - (1 - k) ** 3; return m.ring(20 + R * e, w * (1 - e), b >= at && k < 1 ? 1 : 0); };
export const pointer = (s, parent) => { const mk = (c, k) => picture(s, s * 1.3, g => { g.lineJoin = 'round'; g.lineWidth = k; const P = new Path2D(`M${s * .2} ${s * .14}L${s * .2} ${s * .98}L${s * .4} ${s * .8}L${s * .54} ${s * 1.12}L${s * .68} ${s * 1.06}L${s * .54} ${s * .75}L${s * .82} ${s * .74}Z`); g.stroke(P); if (k < 8) g.fill(P); }, parent, c); const G = new THREE.Group(); parent.add(G); const a = mk('#FFFFFF', s * .17), b = mk('#2B0A1B', s * .03); G.add(a, b); [a, b].forEach((q, i) => { q.position.set(s * .3, -s * .51, i); q.children[0].renderOrder = 8 + i; }); return G; };
