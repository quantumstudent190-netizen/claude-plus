"""python test.py : checks the report in a hidden browser, by numbers only."""
import json, sys
from pathlib import Path
from playwright.sync_api import sync_playwright
H = Path(__file__).parent; W = (H / "widget.html").read_text(encoding="utf8"); ex = json.loads((H / "example.json").read_text(encoding="utf8")); bad = []
V = {"light": dict(bg="#fff", p="rgba(0,0,0,.9)", s="rgba(0,0,0,.6)", s1="#f7f7f5", n="rgba(0,0,0,.06)", g="#1d6b3a", b="#1c5fb0", y="#7a5200", r="#b3261e", l="rgba(0,0,0,.2)"),
     "dark": dict(bg="#1f1f1f", p="rgba(255,255,255,.93)", s="rgba(255,255,255,.57)", s1="#191919", n="rgba(255,255,255,.08)", g="#7fd39b", b="#8ab8f5", y="#e8c26a", r="#f59a93", l="rgba(255,255,255,.2)")}
def page_html(mode, data, w=W):
    v = V[mode]; root = f"--text-primary:{v['p']};--text-secondary:{v['s']};--surface-1:{v['s1']};--bg-neutral:{v['n']};--text-success:{v['g']};--text-accent:{v['b']};--text-warning:{v['y']};--text-danger:{v['r']};--border-strong:{v['l']};--border-stronger:{v['l']}"
    return f"<!doctype html><meta name=viewport content='width=device-width'><style>:root{{{root}}}body{{margin:0;background:{v['bg']}}}.sr-only{{position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%)}}</style><script>window.said=[];sendPrompt=t=>said.push(t)</script>" + w.replace("DATA", json.dumps(data).replace("</", "<\\/"))
def say(ok, what):
    if not ok: bad.append(what); print("FAIL", what, flush=True)
P = lambda **k: {**ex, **k}
perfect = json.loads(json.dumps(ex)); perfect["answer"]["pct"] = 100
for f in perfect["faces"]: f["s"] = "p"
for g in perfect["plan"]["goals"]:
    g["s"] = "p"
    for t in g["todos"]: t["s"] = "p"
nasty = '<img src=x onerror="window.hacked=1">\' "&'; long = "Donaudampfschifffahrtsgesellschaft" * 4
big = P(name=nasty + long, faces=[{**ex["faces"][i % 2], "n": f"{nasty} {i}", "s": "pwobnq?"[i % 7], "icon": '"><b>'} for i in range(23)], plan={"goals": [{"n": long, "todos": [{"n": f"{nasty}{i}", "s": "pwobn"[i % 5], "d": long} for i in range(40)]}]}, problems=[{"n": long, "why": nasty}] * 9, jobs=[{"n": f"j{i}", "s": "wp"[i % 2]} for i in range(12)], next=[{"n": nasty}])
CONTRAST = """() => { const rgb = c => { const m = c.match(/[\\d.]+/g).map(Number); return [m[0], m[1], m[2], m[3] ?? 1]; }, mix = (a, b) => [0,1,2].map(i => a[i]*a[3] + b[i]*(1-a[3]));
 const back = e => { const l = []; for (; e; e = e.parentElement) l.push(rgb(getComputedStyle(e).backgroundColor)); return l.reverse().reduce((b, c) => mix(c, b), [255,255,255]); };
 const lum = c => c.map(v => (v /= 255) <= .03928 ? v/12.92 : ((v+.055)/1.055)**2.4).reduce((s, v, i) => s + v*[.2126,.7152,.0722][i], 0);
 const out = []; for (const e of document.querySelectorAll('#ps *')) { if (!e.checkVisibility() || e.closest('.sr-only') || ![...e.childNodes].some(n => n.nodeType === 3 && n.data.trim())) continue; const c = getComputedStyle(e), b = back(e), f = mix(rgb(c.color), b), [x, y] = [lum(f), lum(b)].sort((p, q) => q - p), r = (x+.05)/(y+.05), size = parseFloat(c.fontSize);
 if (r < (size >= 24 ? 3 : 4.5)) out.push([e.className || e.tagName, e.textContent.slice(0, 20), +r.toFixed(2)]); if (size < 13) out.push(['small', e.textContent.slice(0, 20), size]); } return out; }"""
with sync_playwright() as pw:
    br = pw.chromium.launch(); errs = []
    def open_(mode, data, w=680, widget=W, **ctx):
        p = br.new_context(viewport={"width": w, "height": 800}, **ctx).new_page(); p.on("pageerror", lambda e: errs.append(str(e))); p.set_content(page_html(mode, data, widget)); p.wait_for_timeout(200); return p
    for mode in V:
        for w in (300, 680, 1000):
            for label, d in (("example", ex), ("empty", {}), ("big", big)):
                p = open_(mode, d, w); tag = f"{mode} {w} {label}"
                p.evaluate("document.querySelectorAll('details').forEach(d => d.open = true)")
                say(p.evaluate("document.documentElement.scrollWidth") <= w, tag + ": wider than the screen")
                out = p.evaluate("[...document.querySelectorAll('#ps button,#ps p,#ps strong,#ps b')].filter(e => { const r = e.getBoundingClientRect(); return e.checkVisibility() && (r.right > innerWidth + 1 || r.left < -1 || e.scrollWidth > e.clientWidth + 2 && getComputedStyle(e).display !== 'inline'); }).map(e => e.className + e.textContent.slice(0, 20)).slice(0, 4)")
                say(not out, f"{tag}: sticks out {out}"); c = p.evaluate(CONTRAST); say(not c, f"{tag}: contrast or size {c[:5]}")
                names = p.evaluate("[...document.querySelectorAll('#ps > details > summary b')].map(b => b.textContent)")
                say(names == ["The goal", "The parts", "The plan", "Problems now", "Work running", "Checks and robots", "Code and copies", "People, money, accounts", "Risks", "Next steps", "Your verdict"] and p.locator(".top").count() == 1, tag + f": sections {names}")
                say(not p.evaluate("window.hacked") and p.locator("#ps img").count() == 0, tag + ": text ran as code"); p.context.close()
    big_word = lambda d: (lambda p: (p.locator(".big").all_inner_texts(), p.context.close())[0])(open_("light", d))
    say(big_word(perfect) == ["Yes, done", "100%"], "all perfect must say yes")
    for why, d in {"one step open": {**perfect, "plan": ex["plan"]}, "one part open": {**perfect, "faces": ex["faces"]}, "a problem": {**perfect, "problems": ["x"]}, "problems not checked": {k: v for k, v in perfect.items() if k != "problems"}, "only about 100": {**perfect, "answer": {"pct": "~100"}}, "no parts": {**perfect, "faces": []}, "says ok itself": P(answer={"ok": True, "pct": 100})}.items():
        say(big_word(d)[0] == "Not yet", f"said yes although: {why}")
    say(big_word({}) == ["Not yet", "?"], "empty must say not yet, ?")
    p = open_("light", big); say(p.locator(".in > .goal .row:visible, .goal .row:visible").count() == 0, "goal should start closed")
    p.locator(".goal > summary").click(); say(p.locator(".goal .row:visible").count() == 7, "7 steps first"); p.locator(".goal [data-more]").click(); say(p.locator(".goal .row:visible").count() == 40, "all 40 steps after More")
    p.locator(".goal [data-ask]").nth(1).click(); say(p.evaluate("said") == [f'Keeper, I want to change the step "{nasty}0": '], "Change button text")
    p.evaluate("document.querySelectorAll('details').forEach(d => d.open = true)"); p.locator("[data-f=w]").click(); say(p.locator(".jobs .row:visible").count() == 6, "job filter")
    p.locator(".stop").nth(20).click(); p.wait_for_timeout(900); gap = p.evaluate("(() => { const a = document.querySelector('.ship').getBoundingClientRect(), b = document.querySelectorAll('.stop')[20].getBoundingClientRect(); return Math.hypot(a.x - b.x, a.y - b.y); })()"); say(gap < 1.5, f"ring beside its stop: {gap}"); p.context.close()
    p = open_("light", ex); p.locator("[data-trip]").click(); say(p.locator(".head strong").inner_text() == "Search", "trip starts at 1"); p.wait_for_timeout(2000); say(p.locator(".head strong").inner_text() == "Sharing", "trip goes on"); p.context.close()
    TWIST = "[...document.querySelectorAll('svg path')].filter(p => +p.getAttribute('d').slice(1).split(' ')[0] > 500).map(p => +p.getAttribute('d').split(' ')[1].split('L')[0]).reduce((m, y) => Math.max(m, Math.abs(y - 46)), 0)"
    wide = {}
    for v in ("0", "~60", "100"):
        p = open_("light", P(answer={"pct": v}), reduced_motion="reduce"); wide[v] = p.evaluate(TWIST); say(p.locator("svg path").count() == 459, "rope pieces"); p.context.close()
    say(wide["100"] < 12 < 25 < wide["0"], f"rope must be tight at 100 and loose at 0: {wide}")
    # the short version: same engine from an address, checked by its fingerprint
    link = (H / "link.html").read_text(encoding="utf8").replace("ADDRESS", "https://cdn.test"); same = (H / "report.js").read_bytes()
    for body, ok in ((same, True), (same + b"//", False)):
        c = br.new_context(); p = c.new_page(); c.route("https://cdn.test/**", (lambda b: lambda r: r.fulfill(body=b, content_type="text/javascript", headers={"access-control-allow-origin": "*"}))(body)); p.set_content(page_html("light", ex, link)); p.wait_for_timeout(400)
        say((p.locator(".top").count() == 1) == ok, f"short version, right file: {ok}"); c.close()
    say(not errs, f"page errors {errs[:3]}"); br.close()
print("ALL OK" if not bad else f"{len(bad)} faults"); sys.exit(bool(bad))
