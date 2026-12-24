// The /pstatus report. Source: change this file, then run: python build.py
// One call: pstatus(data). Every text is escaped; a missing section says "not checked".
globalThis.pstatus = D => {
  const root = document.getElementById("ps"), $ = (s, e = root) => e.querySelector(s), $$ = (s, e = root) => [...e.querySelectorAll(s)];
  const E = t => String(t ?? "").replace(/[&<>"']/g, c => "&#" + c.charCodeAt() + ";"), L = x => Array.isArray(x) ? x : x == null || x === "" ? [] : [x];
  const S = { p: ["Perfect", "circle-check", "success"], w: ["Working on it", "progress", "accent"], o: ["Waiting", "clock", "warning"], b: ["Broken", "alert-triangle", "danger"], n: ["Not started", "circle-dashed", ""], q: ["Not checked", "help-circle", ""] };
  const st = s => S[s] ? s : "q", ic = (n, c = "") => `<i class="ti ti-${E(n)} ${c}" aria-hidden="true"></i>`;
  const chip = s => `<span class="chip ${S[st(s)][2]}">${ic(S[st(s)][1])}${S[st(s)][0]}</span>`;
  const num = v => { const n = parseFloat(String(v ?? "").replace("~", "")); return isNaN(n) ? null : Math.max(0, Math.min(100, n)); };
  const pct = v => num(v) == null ? "?" : E(v) + "%";
  const bar = v => `<span class="bar" role="img" aria-label="${pct(v)}"><i style="--p:${num(v) ?? 0}%"></i></span>`;
  const ask = (label, text, c = "") => `<button class="btn ${c}" data-ask="${E(text)}">${E(label)}</button>`;
  const none = v => `<p class="soft">${v == null ? "? Not checked" : "None"}</p>`;
  const list = (a, f) => !L(a).length ? none(a) : L(a).map((x, i) => `<div class="row${i > 6 ? " more" : ""}">${f(x)}</div>`).join("") + (L(a).length > 7 ? `<button class="btn line" data-more>Show ${L(a).length - 7} more</button>` : "");
  const sec = (n, name, note, body, open) => `<details${open ? " open" : ""}><summary><b>${name}</b><span>${note}</span></summary><div class="in">${body}</div></details>`;
  const count = a => a == null ? "?" : L(a).length || "None";
  const line = x => `<div class="grow"><strong>${E(x.n)}</strong><p>${E(x.d ?? x.why ?? "")}</p>${x.t ? `<small>${E(x.t)}</small>` : ""}</div>${x.s ? chip(x.s) : ""}`;
  const A = D.answer || {}, F = L(D.faces), G = L((D.plan || {}).goals), T = G.flatMap(g => L(g.todos)), C = D.accounts || {};
  // The done rule: "Yes" only when every part, every step and the number say so, and nothing is broken or unchecked.
  const done = F.length > 0 && T.length > 0 && [...F, ...T, ...G.filter(g => g.s)].every(x => x.s === "p") && Array.isArray(D.problems) && !D.problems.length && String(A.pct) === "100";
  const goalRow = g => { const t = L(g.todos), ok = t.filter(x => x.s === "p").length;
    return `<details class="goal"><summary><b>${E(g.n)}</b><span>${ok} of ${t.length} done</span></summary><p class="dots">${t.map(x => `<span class="${S[st(x.s)][2]}" title="${E(x.n)}: ${S[st(x.s)][0]}">${ic(S[st(x.s)][1])}</span>`).join("")}</p>` +
      list(g.todos, x => `<div class="grow"><strong>${E(x.n)}</strong><p>${E(x.d)}</p><small>Finished when: ${E(x.done || "?")}</small>${x.waits ? `<small>Waits on: ${E(x.waits)}</small>` : ""}</div><div class="act">${chip(x.s)}${ask("Keep", `Keep the step "${x.n}" as it is.`, "line")}${ask("Change", `Keeper, I want to change the step "${x.n}": `, "line")}</div>`) + "</details>"; };
  root.innerHTML = `<h2 class="sr-only">${E(D.name)}: ${done ? "done" : "not done yet"}, ${pct(A.pct)} to perfect</h2>
<div class="top"><p class="name">${E(D.name)}</p><div class="ans"><p class="big">${done ? "Yes, done" : "Not yet"}</p><p class="big">${pct(A.pct)}</p></div><svg viewBox="0 0 640 92" role="img" aria-label="Rope: ${pct(A.pct)} twisted"></svg><p class="why">${E(A.why)}</p><p class="facts"><span>Size: ${E(A.size || "not set yet")}</span><span>Pace: ${E(A.pace || "?")}</span></p></div>` +
  sec(2, "The goal", "", D.goal ? `<blockquote>${E(D.goal.words)}</blockquote><p>${E(D.goal.meaning)}</p><p class="soft">Done means: every part is finished and perfect.</p>` : none(), 1) +
  sec(3, "The parts", F.length || "?", F.length ? `<div class="stops"><span class="ship"></span>${F.map((f, i) => `<button class="stop ${S[st(f.s)][2]}" data-i="${i}" aria-label="${E(f.n)}: ${S[st(f.s)][0]}">${ic(f.icon || S[st(f.s)][1])}</button>`).join("")}</div><button class="btn line" data-trip>${ic("player-play")}Show me all</button><div class="card" aria-live="polite"></div>` : none(), 1) +
  sec(4, "The plan", T.length ? `${T.filter(x => x.s === "p").length} of ${T.length} steps` : "?", `<p class="soft">${E((D.plan || {}).frozen || "? Frozen or not: not checked")}</p>` + (G.length ? G.map(goalRow).join("") : none()), 1) +
  sec(5, "Problems now", count(D.problems), list(D.problems, x => line({ s: "b", ...x })), L(D.problems).length) +
  sec(6, "Work running", count(D.jobs), (L(D.jobs).length ? `<p class="pick"><button class="btn line" aria-pressed="true" data-f="">All</button>${[...new Set(L(D.jobs).map(j => st(j.s)))].map(s => `<button class="btn line" aria-pressed="false" data-f="${s}">${S[s][0]}</button>`).join("")}</p>` : "") + `<div class="jobs">${!L(D.jobs).length ? none(D.jobs) : L(D.jobs).map(j => `<div class="row" data-s="${st(j.s)}">${line(j)}</div>`).join("")}</div>`) +
  sec(7, "Checks and robots", count(D.checks), list(D.checks, line)) +
  sec(8, "Code and copies", count(D.repo), list(D.repo, line)) +
  sec(9, "People, money, accounts", "", (L(C.use).map(u => `<div class="row"><div class="grow"><strong>${E(u.n)}</strong>${bar(u.p)}<small>${pct(u.p)} used${u.reset ? ", resets " + E(u.reset) : ""}</small></div></div>`).join("") || none()) + `<p>Money spent: ${E(C.money ?? "?")}</p><p>Visual jobs go to Opus</p>` + (C.you == null ? `<p>Waits on you: ?</p>` : `<p>Waits on you: ${L(C.you).length || "nothing"}</p>` + (L(C.you).length ? list(C.you, x => line(x.n ? x : { n: x, s: "o" })) : ""))) +
  sec(10, "Risks", count(D.risks), list(D.risks, x => line(x.n ? x : { n: x }))) +
  sec(11, "Next steps", count(D.next), list(D.next, x => `<div class="grow"><strong>${E(x.n)}</strong><p>${E(x.d)}</p></div>${ask("Do this", x.ask || x.n)}`), 1) +
  sec(12, "Your verdict", "", `<p class="pick">${ask("I like it, proceed", "I like it, proceed")}${ask("Keeper, update it", "Keeper, update the plan: ", "line")}</p>`, 1);

  const calm = document.documentElement.hasAttribute("data-reduce-motion") || matchMedia("(prefers-reduced-motion: reduce)").matches, goal = (num(A.pct) ?? 0) / 100;
  // three strands: tight where the work is done, loose where it is not; the strand behind is drawn first
  const rope = to => { const end = 14 + 612 * to, lay = [[], [], []]; let ph = 0;
    for (let x = 14; x < 626; x += 4) { const u = Math.min(1, Math.max(0, (x - end) / 90)), a = 11 + 22 * u, next = ph + .34 - .27 * u;
      for (let k = 0; k < 3; k++) { const y = p => (46 + a * Math.sin(p + k * 2.0944)).toFixed(1), z = Math.cos(ph + k * 2.0944); lay[z < -.33 ? 0 : z < .33 ? 1 : 2].push(`<path class="s${k}" d="M${x} ${y(ph)}L${x + 4} ${y(next)}"/>`); } ph = next; }
    $("svg").innerHTML = lay.flat().join(""); };
  if (calm) rope(goal); else { let t0; const f = t => { t0 ??= t; const u = Math.min(1, (t - t0) / 1400); rope(goal * (1 - (1 - u) ** 4)); if (u < 1) requestAnimationFrame(f); }; rope(0); requestAnimationFrame(f); }

  let timer; const halt = () => { clearInterval(timer); timer = 0; };
  const show = i => { const f = F[i], b = $$(".stop")[i], ship = $(".ship"); $$(".stop").forEach(x => x.setAttribute("aria-pressed", x === b)); ship.style.transform = `translate(${b.offsetLeft}px,${b.offsetTop}px)`;
    const part = (name, v) => `<div><small>${name}</small>${L(v).length ? L(v).map(x => `<p>${E(x)}</p>`).join("") : "<p>?</p>"}</div>`;
    $(".card").innerHTML = `<div class="head"><strong>${E(f.n)}</strong>${chip(f.s)}</div><p>${E(f.d)}</p>${bar(f.pct)}<small>${pct(f.pct)} of the way to perfect</small><div class="four">${part("Perfect means", f.perfect)}${part("Proved", f.proved)}${part("Left", f.left)}${part("Waits on", f.waits)}</div>${ask("Work on this next", `Work on "${f.n}" next.`)}`; };
  if (F.length) { const w = F.findIndex(f => f.s !== "p"); show(w < 0 ? 0 : w); addEventListener("resize", () => { const i = $$(".stop").findIndex(x => x.getAttribute("aria-pressed") === "true"); if (i >= 0) show(i); }); }
  root.onclick = e => { const b = e.target.closest("button"); if (!b) return; const d = b.dataset;
    if (d.ask != null) { if (typeof sendPrompt === "function") sendPrompt(d.ask); }
    else if (d.i != null) { halt(); show(+d.i); }
    else if (d.trip != null) { if (timer) return halt(); let i = 0; show(0); timer = setInterval(() => ++i < F.length ? show(i) : halt(), 1800); }
    else if (d.more != null) { $$(".more", b.parentNode).forEach(x => x.classList.remove("more")); b.remove(); }
    else if (d.f != null) { $$("[data-f]").forEach(x => x.setAttribute("aria-pressed", x === b)); $$(".jobs .row").forEach(r => r.hidden = d.f && r.dataset.s !== d.f); } };
};
