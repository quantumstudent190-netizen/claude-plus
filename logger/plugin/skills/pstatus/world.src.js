// The 3D rope of the report: one stretch per part, its state is its shape. Draws only when something changes;
// on a PC that draws slowly (three pictures in a row over 0.15 s) it jumps instead of moving.
const world = (T, box, parts, pick, lost) => {
  const SEG = 6, N = parts.length, R = .3, TAIL = 9, NEAR = 9.2, from = -TAIL, to = N * SEG + TAIL, at = i => (i + .5) * SEG;
  const FORM = { p: [.35, 1.9], w: [.56, 1.1], o: [.37, 1.6], b: [.5, 1], n: [1, .3], q: [.8, .55] };   // how wide apart, how strongly twisted
  const gl = new T.WebGLRenderer({ alpha: true, antialias: true, powerPreference: "low-power" }), cv = gl.domElement, scene = new T.Scene(), cam = new T.PerspectiveCamera(34, 1, .5, 400);
  gl.setPixelRatio(Math.min(devicePixelRatio || 1, 2)); gl.toneMapping = T.NeutralToneMapping; gl.shadowMap.enabled = true; gl.shadowMap.type = T.PCFShadowMap; cv.setAttribute("aria-hidden", "true"); box.append(cv);
  const room = new T.Scene(); room.background = new T.Color(.2, .13, .15);
  for (const [x, y, z, w, h, k] of [[-6, 7, 5, 7, 4, 9], [7, 5, 3, 2.5, 7, 5], [0, 9, -5, 10, 2, 7], [0, 1, 10, 12, 1, 1.5]]) { const m = new T.Mesh(new T.PlaneGeometry(w, h), new T.MeshBasicMaterial({ color: new T.Color(k, k * .95, k * .9), side: T.DoubleSide })); m.position.set(x, y, z); m.lookAt(0, 0, 0); room.add(m); }
  const pm = new T.PMREMGenerator(gl); scene.environment = pm.fromScene(room, .03).texture; scene.environmentIntensity = .55; pm.dispose();
  const sun = new T.DirectionalLight(0xfff1e6, 2.6); sun.castShadow = true; sun.shadow.mapSize.set(1024, 1024); sun.shadow.radius = 5; Object.assign(sun.shadow.camera, { left: -13, right: 13, top: 9, bottom: -9, near: 1, far: 40 }); sun.shadow.normalBias = .04; scene.add(sun, sun.target);
  const floor = new T.Mesh(new T.PlaneGeometry(to - from + 300, 120), new T.ShadowMaterial({ color: 0x4a0a26, opacity: .34 })); floor.rotation.x = -Math.PI / 2; floor.position.set((from + to) / 2, -1.75, 0); floor.receiveShadow = true; scene.add(floor);
  // braided threads, drawn once in code
  const px = 64, pic = new Uint8Array(px * px * 4); for (let y = 0; y < px; y++) for (let x = 0; x < px; x++) { const u = x / px * 2 * Math.PI, v = y / px * 2 * Math.PI, h = Math.max(Math.sin(u + v), Math.sin(u - v)) * .5 + .5, o = (y * px + x) * 4; pic[o] = pic[o + 1] = pic[o + 2] = 90 + 165 * h; pic[o + 3] = 255; }
  const braid = new T.DataTexture(pic, px, px); braid.wrapS = braid.wrapT = T.RepeatWrapping; braid.magFilter = T.LinearFilter; braid.minFilter = T.LinearMipmapLinearFilter; braid.generateMipmaps = true; braid.anisotropy = 4; braid.needsUpdate = true;
  const per = Math.max(24, Math.min(44, Math.floor(1000 / (N + 3)))), rows = Math.round((to - from) / SEG * per), S = 12, step = (to - from) / rows;
  const form = Array.from({ length: rows + 2 }, (_, r) => { const s = Math.max(0, Math.min(N - 1, (from + r * step) / SEG - .5)), i = Math.floor(s), t = s - i, e = t * t * (3 - 2 * t), A = FORM[parts[i]], B = FORM[parts[Math.min(N - 1, i + 1)]]; return [A[0] + (B[0] - A[0]) * e, A[1] + (B[1] - A[1]) * e]; });
  const near = Array.from({ length: rows + 2 }, (_, r) => parts.reduce((m, s, i) => s === "b" ? Math.min(m, Math.abs(from + r * step - at(i))) : m, 9));   // how far to the next break
  const strands = [[.8, .045, .22], [.9, .74, .6], [.006, .135, .16]].map((c, k) => { const g = new T.BufferGeometry(), n = (rows + 1) * (S + 1), idx = [], uv = new Float32Array(n * 2);
    for (let r = 0; r <= rows; r++) for (let j = 0; j <= S; j++) { const o = r * (S + 1) + j; uv[o * 2] = r * step * 2.2; uv[o * 2 + 1] = j / S * 5; if (r < rows && j < S) idx.push(o, o + 1, o + S + 1, o + 1, o + S + 2, o + S + 1); }
    g.setAttribute("position", new T.BufferAttribute(new Float32Array(n * 3), 3)); g.setAttribute("normal", new T.BufferAttribute(new Float32Array(n * 3), 3)); g.setAttribute("uv", new T.BufferAttribute(uv, 2)); g.setIndex(idx);
    const m = new T.Mesh(g, new T.MeshStandardMaterial({ color: new T.Color(...c), roughness: .78, bumpMap: braid, bumpScale: 2.2, map: braid, side: T.DoubleSide })); m.castShadow = m.receiveShadow = true; m.frustumCulled = false; scene.add(m); return g; });
  const mid = x => [Math.sin(x * .33) * .28, Math.sin(x * .21 + 1) * .5];
  const lay = tight => { let turn = 0; const ang = form.map(f => { const v = turn; turn += (.25 + (f[1] - .25) * tight) * step; return v; });
    strands.forEach((g, k) => { const P = g.attributes.position.array, M = g.attributes.normal.array, c = r => { const x = from + r * step, a = 1.05 + (form[r][0] - 1.05) * tight, f = ang[r] + k * 2.0944, [y, z] = mid(x), open = k === 1 ? 1 + 2.2 * Math.max(0, 1 - near[r] / 2) ** 2 : 1; return [x, y + a * open * Math.cos(f), z + a * open * Math.sin(f), f]; }; let o = 0;
      for (let r = 0; r <= rows; r++) { const p = c(r), q = c(r + 1), t = [q[0] - p[0], q[1] - p[1], q[2] - p[2]], l = Math.hypot(...t); t[0] /= l; t[1] /= l; t[2] /= l; let n = [0, Math.cos(p[3]), Math.sin(p[3])]; const d = n[1] * t[1] + n[2] * t[2]; n = [-t[0] * d, n[1] - t[1] * d, n[2] - t[2] * d]; const h = Math.hypot(...n); n = n.map(v => v / h);
        const b = [t[1] * n[2] - t[2] * n[1], t[2] * n[0] - t[0] * n[2], t[0] * n[1] - t[1] * n[0]], rad = R * (k === 1 ? Math.min(1, Math.max(0, (near[r] - .55) / .5)) ** .5 : 1);
        for (let j = 0; j <= S; j++, o += 3) { const u = Math.cos(j / S * 2 * Math.PI), v = Math.sin(j / S * 2 * Math.PI); for (let e = 0; e < 3; e++) { const w = n[e] * u + b[e] * v; M[o + e] = w; P[o + e] = p[e] + w * rad; } } }
      g.attributes.position.needsUpdate = g.attributes.normal.needsUpdate = true; }); };
  const brass = new T.MeshStandardMaterial({ color: new T.Color(.85, .52, .16), metalness: 1, roughness: .24 }), hoop = (r, t, x) => { const m = new T.Mesh(new T.TorusGeometry(r, t, 20, 64), brass), [y, z] = mid(x); m.rotation.y = Math.PI / 2; m.position.set(x, y, z); m.castShadow = true; scene.add(m); return m; };
  parts.forEach((s, i) => { if (s === "o") { hoop(.72, .13, at(i) - .5); hoop(.72, .13, at(i) + .5); } });
  const ring = hoop(1.3, .07, at(0)), names = [...box.querySelectorAll(".tag")]; let wide = names.map(e => e.offsetWidth);
  let W = 1, H = 1, x = at(0), far = 1, goX = x, goFar = 1, sel = 0, tight = 0, t0 = 0, last = 0, busy = 0, dead = false, all = false, slow = 0;
  const v = new T.Vector3(), span = d => 2 * d * Math.tan(17 * Math.PI / 180) * cam.aspect, project = i => { const [y, z] = mid(at(i)); v.set(at(i), y + 1.75, z).project(cam); return [(v.x + 1) / 2 * W, (1 - v.y) / 2 * H]; };
  const wantFar = () => all ? Math.max(NEAR, (N * SEG + 5) / (.6115 * cam.aspect)) : NEAR;
  const paint = now => { busy = 0; if (dead) return; const gap = last ? (now - last) / 1000 : .016, dt = Math.min(.1, gap); last = now; slow = gap > .15 ? slow + 1 : slow > 2 ? slow : 0; const jump = still || slow > 2, k = jump ? 1 : 1 - Math.exp(-dt * 6);
    x += (goX - x) * k; far += (goFar - far) * k; const rx = at(sel), [ry, rz] = mid(ring.position.x); ring.position.x += (rx - ring.position.x) * k; ring.position.y = ry; ring.position.z = rz;
    if (tight < 1) { t0 ||= now; const u = jump ? 1 : Math.min(1, (now - t0) / 1500); tight = 1 - (1 - u) ** 4; if (u === 1) tight = 1; lay(tight); }
    cam.position.set(x - far * .22, far * .34, far * .92); cam.lookAt(x, -.1, 0); sun.position.set(x - 7, 13, 7); sun.target.position.set(x, 0, 0); gl.render(scene, cam); world.frames++;
    const main = project(sel), taken = []; [sel, ...names.keys()].forEach((i, n) => { if (n && i === sel) return; const [a, b] = i === sel ? main : project(i), w = wide[i], l = Math.max(4, Math.min(W - w - 4, a - w / 2)), seen = a > 0 && a < W && !taken.some(([p, q]) => l < q + 8 && l + w > p - 8); names[i].style.transform = `translate(${l}px,${Math.max(4, b - 34)}px)`; names[i].style.visibility = seen ? "visible" : "hidden"; if (seen) taken.push([l, l + w]); });
    if (tight < 1 || Math.abs(goX - x) > .004 || Math.abs(goFar - far) > .01 || Math.abs(rx - ring.position.x) > .004) wake(); else last = 0; };
  const wake = () => { if (!busy && !dead) busy = requestAnimationFrame(paint); };
  const size = () => { W = box.clientWidth; H = box.clientHeight; if (!W || !H) return; gl.setSize(W, H); cam.aspect = W / H; cam.updateProjectionMatrix(); goFar = wantFar(); wake(); };
  let grab = null; cv.onpointerdown = e => { grab = { x: e.clientX, at: goX, moved: 0 }; cv.setPointerCapture(e.pointerId); };
  cv.onpointermove = e => { if (!grab) return; const d = e.clientX - grab.x; grab.moved = Math.max(grab.moved, Math.abs(d)); if (grab.moved > 5 && !all) { goX = Math.max(at(0), Math.min(at(N - 1), grab.at - d / W * span(NEAR))); wake(); } };
  cv.onpointercancel = () => { if (grab) pick(sel); grab = null; };
  cv.onpointerup = e => { if (!grab) return; const tap = grab.moved <= 5, l = cv.getBoundingClientRect().left; grab = null; const best = f => parts.reduce((m, _, i) => f(i) < f(m) ? i : m, 0); pick(tap ? best(i => Math.abs(project(i)[0] - (e.clientX - l))) : best(i => Math.abs(at(i) - goX))); };
  cv.addEventListener("webglcontextlost", e => { e.preventDefault(); dead = true; cancelAnimationFrame(busy); cv.remove(); lost(); });
  size(); far = goFar; lay(0); new ResizeObserver(size).observe(box); document.fonts.ready.then(() => { wide = names.map(e => e.offsetWidth); wake(); });
  return { go(i) { sel = i; if (!all) goX = at(i); wake(); }, whole(on) { all = on; goX = on ? N * SEG / 2 : at(sel); goFar = wantFar(); wake(); } };
};
world.frames = 0; const still = document.documentElement.hasAttribute("data-reduce-motion") || matchMedia("(prefers-reduced-motion: reduce)").matches;
