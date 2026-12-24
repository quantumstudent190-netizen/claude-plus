// The /pstatus report. Source: change this file, then run: python build.py
// One call: pstatus(data). The rope is in world.src.js; without 3D a drawn rope stays. Every text is escaped; a missing section says "not checked".
globalThis.pstatus = D => {
  const root = document.getElementById("ps"), $ = (s, e = root) => e.querySelector(s), $$ = (s, e = root) => [...e.querySelectorAll(s)];
  const E = t => String(t ?? "").replace(/[&<>"']/g, c => "&#" + c.charCodeAt() + ";"), L = x => Array.isArray(x) ? x : x == null || x === "" ? [] : [x];
  const S = { p: ["Perfect", "success"], w: ["Working on it", "accent"], o: ["Waiting", "warning"], b: ["Broken", "danger"], n: ["Not started", ""], q: ["Not checked", ""] };
  const st = s => S[s] ? s : "q", chip = s => `<span class="chip ${S[st(s)][1]}">${S[st(s)][0]}</span>`;
  const num = v => { const n = parseFloat(String(v ?? "").replace("~", "")); return isNaN(n) ? null : Math.max(0, Math.min(100, n)); };
  const pct = v => num(v) == null ? "?" : v + "%";
  const ask = (label, text, c = "") => `<button class="btn ${c}" data-ask="${E(text)}">${E(label)}</button>`;
  const none = v => `<p class="soft">${v == null ? "? Not checked" : "None"}</p>`;
  const list = (a, f) => !L(a).length ? none(a) : L(a).map((x, i) => `<div class="row${i > 6 ? " more" : ""}">${f(x)}</div>`).join("") + (L(a).length > 7 ? `<button class="btn line" data-more>Show ${L(a).length - 7} more</button>` : "");
  const count = a => a == null ? "?" : L(a).length || "None";
  const line = x => `<div class="grow"><strong>${E(x.n)}</strong><p>${E(x.d ?? x.why ?? "")}</p>${x.t ? `<small>${E(x.t)}</small>` : ""}</div>${x.s ? chip(x.s) : ""}`;
  const A = D.answer || {}, F = L(D.faces), G = L((D.plan || {}).goals), T = G.flatMap(g => L(g.todos)), C = D.accounts || {};
  // The done rule: "Yes" only when every part, every step and the number say so, and nothing is broken or unchecked.
  const done = F.length > 0 && T.length > 0 && [...F, ...T, ...G.filter(g => g.s)].every(x => x.s === "p") && Array.isArray(D.problems) && !D.problems.length && String(A.pct) === "100";
  // one line of a list: name left, state or number right; its detail opens right under it
  const item = (name, note, attr, i, c = "") => `<button class="item${i > 6 ? " more" : ""}" ${attr} aria-expanded="false"><b>${E(name)}</b><span class="${c}">${E(note)}</span></button>`;
  const items = (a, f) => `<div class="items">${L(a).map(f).join("")}${L(a).length > 7 ? `<button class="btn line" data-more>Show ${L(a).length - 7} more</button>` : ""}</div>`;
  const fact = (name, v) => `<div class="row"><div class="grow"><strong>${E(name)}</strong></div><span>${E(v)}</span></div>`;
  const tiles = [["Problems now", count(D.problems), list(D.problems, x => line({ s: "b", ...x }))],
    ["Work running", count(D.jobs), (L(D.jobs).length ? `<p class="pick"><button class="btn line" aria-pressed="true" data-f="">All</button>${[...new Set(L(D.jobs).map(j => st(j.s)))].map(s => `<button class="btn line" aria-pressed="false" data-f="${s}">${S[s][0]}</button>`).join("")}</p>` : "") + `<div class="jobs">${!L(D.jobs).length ? none(D.jobs) : L(D.jobs).map(j => `<div class="row" data-s="${st(j.s)}">${line(j)}</div>`).join("")}</div>`],
    ["Checks and robots", count(D.checks), list(D.checks, line)],
    ["Code and copies", count(D.repo), list(D.repo, line)],
    ["People, money, accounts", C.you == null ? "?" : L(C.you).length || "None", (L(C.use).length ? L(C.use).map(u => fact(u.n, pct(u.p) + " used" + (u.reset ? ", resets " + u.reset : ""))).join("") : none()) + `<p>Money spent: ${E(C.money ?? "?")}</p><p>Visual jobs go to Opus</p>` + (C.you == null ? `<p>Waits on you: ?</p>` : `<p>Waits on you: ${L(C.you).length || "nothing"}</p>` + (L(C.you).length ? list(C.you, x => line(x.n ? x : { n: x, s: "o" })) : ""))],
    ["Risks", count(D.risks), list(D.risks, x => line(x.n ? x : { n: x }))]];
  root.innerHTML = `<h2 class="sr-only">${E(D.name)}: ${done ? "done" : "not done yet"}, ${E(pct(A.pct))} to perfect</h2>
<div class="top"><p class="name">${E(D.name)}</p><div class="ans"><p class="big">${done ? "Yes, done" : "Not yet"}</p><p class="big">${E(pct(A.pct))}</p></div><p class="why">${E(A.why)}</p>
<section><h3>The goal</h3>${D.goal ? `<blockquote>${E(D.goal.words)}</blockquote><p>${E(D.goal.meaning)}</p>` : none()}</section>
<section><h3>The parts</h3>${F.length ? `<div class="stage"><svg viewBox="0 0 640 92" role="img" aria-label="Rope: ${E(pct(A.pct))} twisted"></svg>${F.map(f => `<span class="tag" aria-hidden="true">${E(f.n)}</span>`).join("")}</div>
<p class="pick"><button class="btn line" data-trip>Travel the rope</button><button class="btn line" data-whole aria-pressed="false" hidden>Whole rope</button></p>${items(F, (f, i) => item(f.n, S[st(f.s)][0] + ", " + pct(f.pct), `data-i="${i}"`, i))}<p class="key">Tight rope: perfect. Loose: not started. Brass clamps: waiting. Torn thread: broken.</p>` : none()}</section></div>
<section><h3>In short</h3>${fact("Speed", A.pace || "?")}${fact("Steps done", T.length ? `${T.filter(x => x.s === "p").length} of ${T.length}` : "?")}${fact("Size", A.size || "not set yet")}</section>
<section><h3>The plan</h3><p class="soft">${E((D.plan || {}).frozen || "? Frozen or not: not checked")}</p>${G.length ? G.map((g, k) => `<div class="goal"><p><strong>${E(g.n)}</strong> <span class="soft">${L(g.todos).filter(x => x.s === "p").length} of ${L(g.todos).length} done</span></p>${L(g.todos).length ? items(g.todos, (x, i) => item(x.n, S[st(x.s)][0], `data-t="${k}.${i}"`, i, S[st(x.s)][1])) : none()}</div>`).join("") : none()}</section>
<section><h3>Everything else</h3><div class="items">${tiles.map(([n, c, body], k) => item(n, c, `data-tile="${k}" aria-controls="ps${k}"`, 0) + `<div class="card" id="ps${k}" hidden>${body}</div>`).join("")}</div></section>
<section><h3>Next steps</h3>${list(D.next, x => `<div class="grow"><strong>${E(x.n)}</strong><p>${E(x.d)}</p></div>${ask("Do this", x.ask || x.n)}`)}</section>
<section><h3>Your verdict</h3><p class="pick">${ask("I like it, proceed", "I like it, proceed")}${ask("Keeper, update it", "Keeper, update the plan: ", "line")}</p></section>`;

  // no 3D: three drawn threads, tight as far as the work is done
  const rope = to => { const end = 14 + 612 * to, lay = [[], [], []]; let ph = 0;
    for (let x = 14; x < 626; x += 4) { const u = Math.min(1, Math.max(0, (x - end) / 90)), a = 11 + 22 * u, next = ph + .34 - .27 * u;
      for (let k = 0; k < 3; k++) { const y = p => (46 + a * Math.sin(p + k * 2.0944)).toFixed(1), z = Math.cos(ph + k * 2.0944); lay[z < -.33 ? 0 : z < .33 ? 1 : 2].push(`<path class="s${k}" d="M${x} ${y(ph)}L${x + 4} ${y(next)}"/>`); } ph = next; }
    $(".stage svg").innerHTML = lay.flat().join(""); };
  let timer, trip, now = 0; const halt = () => { clearInterval(timer); timer = 0; }, press = (all, b) => all.forEach(x => x.setAttribute("aria-pressed", x === b));
  const under = (b, html) => { const box = b.parentNode; shut(box); b.setAttribute("aria-expanded", "true"); if (b.classList.contains("more")) $("[data-more]", box)?.click(); b.insertAdjacentHTML("afterend", `<div class="card detail">${html}</div>`); };
  const shut = box => { $$(".detail", box).forEach(x => x.replaceWith()); $$(".item", box).forEach(x => x.setAttribute("aria-expanded", "false")); };
  const show = i => { const f = F[i]; now = i; trip?.go(i);
    const part = (name, v) => `<div><small>${name}</small>${L(v).length ? L(v).map(x => `<p>${E(x)}</p>`).join("") : "<p>?</p>"}</div>`;
    under($$("[data-i]")[i], `<p>${E(f.d)}</p><div class="four">${part("Perfect means", f.perfect)}${part("Proved", f.proved)}${part("Left", f.left)}${part("Waits on", f.waits)}</div>${ask("Work on this next", `Work on "${f.n}" next.`)}`); };
  const step = b => { const [k, i] = b.dataset.t.split("."), x = L(G[k].todos)[i];
    under(b, `<p>${E(x.d)}</p><small>Finished when: ${E(x.done || "?")}</small>${x.waits ? `<small>Waits on: ${E(x.waits)}</small>` : ""}<p class="pick">${ask("Keep", `Keep the step "${x.n}" as it is.`, "line")}${ask("Change", `Keeper, I want to change the step "${x.n}": `, "line")}</p>`); };
  const open = (k, on) => $$("[data-tile]").forEach((t, i) => { const y = i === k && on; t.setAttribute("aria-expanded", y); $("#ps" + i).hidden = !y; });
  if (L(D.problems).length) open(0, true);
  if (F.length) { const w = F.findIndex(f => f.s !== "p"); show(w < 0 ? 0 : w); rope((num(A.pct) ?? 0) / 100);
    const flat = () => { trip = null; $(".stage").classList.remove("on"); $("[data-whole]").hidden = true; };
    globalThis.pstatus.ready = (globalThis.pstatus3 ? Promise.resolve(globalThis.pstatus3) : import("https://cdn.jsdelivr.net/npm/three@0.188.0/+esm")).then(T => { $(".stage").classList.add("on"); trip = world(T, $(".stage"), F.map(f => st(f.s)), i => { halt(); show(i); }, flat); $("[data-whole]").hidden = F.length < 2; trip.go(now); return true; }).catch(e => { console.warn("No 3D here, the drawn rope stays:", e); $$(".stage canvas").forEach(c => c.remove()); flat(); return false; }); }
  root.onclick = e => { const b = e.target.closest("button"); if (!b) return; const d = b.dataset;
    if (d.ask != null) { if (typeof sendPrompt === "function") sendPrompt(d.ask); }
    else if (d.i != null) { halt(); show(+d.i); }
    else if (d.t != null) b.getAttribute("aria-expanded") === "true" ? shut(b.parentNode) : step(b);
    else if (d.tile != null) open(+d.tile, b.getAttribute("aria-expanded") !== "true");
    else if (d.whole != null) { const on = b.getAttribute("aria-pressed") !== "true"; b.setAttribute("aria-pressed", on); trip?.whole(on); }
    else if (d.trip != null) { if (timer) return halt(); let i = 0; show(0); timer = setInterval(() => ++i < F.length ? show(i) : halt(), 2200); }
    else if (d.more != null) { $$(".more", b.parentNode).forEach(x => x.classList.remove("more")); b.remove(); }
    else if (d.f != null) { press($$("[data-f]"), b); $$(".jobs .row").forEach(r => r.hidden = d.f && r.dataset.s !== d.f); } };
  globalThis.pstatus.frames = () => world.frames;
};
