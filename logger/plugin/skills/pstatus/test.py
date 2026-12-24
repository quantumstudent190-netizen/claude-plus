"""python test.py : checks the report in a hidden browser, by numbers only. Its parts run side by side."""
import json, re, sys
from pathlib import Path
from playwright.sync_api import sync_playwright
H = Path(__file__).parent; PART = sys.argv[1] if len(sys.argv) > 1 else ''
if not PART:
    import subprocess
    runs = [subprocess.Popen([sys.executable, '-u', '-X', 'utf8', __file__, a], stdout=subprocess.PIPE, text=True, encoding='utf8') for a in ('light', 'dark', 'rules', '300', '680', '1000')]; outs = [r.communicate()[0] for r in runs]
    print(''.join(outs).replace('ALL OK\n', '')); good = all(r.returncode == 0 for r in runs); print('ALL OK' if good else 'FAULTS'); sys.exit(not good)
W = (H / "widget.html").read_text(encoding="utf8"); ex = json.loads((H / "example.json").read_text(encoding="utf8")); bad = []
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
NAMES = ["The goal", "The parts", "In short", "The plan", "Everything else", "Next steps", "Your verdict"]; LINES = ["Problems now", "Work running", "Checks and robots", "Code and copies", "People, money, accounts", "Risks"]
import urllib.request
LIB = "https://cdn.jsdelivr.net/npm/three@0.188.0/+esm"; lib = Path(__import__("tempfile").gettempdir()) / "three-0.188.0-esm.js"
if not lib.exists(): lib.write_bytes(urllib.request.urlopen(urllib.request.Request(LIB, headers={"User-Agent": "test"})).read())
# reads the 3D picture as numbers, in the same frame it is drawn
LOOK = """i => new Promise(done => { document.querySelectorAll('[data-i]')[i].click(); setTimeout(() => { document.querySelectorAll('[data-i]')[i].click(); dispatchEvent(new Event('x')); requestAnimationFrame(() => { const c = document.querySelector('.stage canvas'), k = document.createElement('canvas'); k.width = c.width; k.height = c.height; const g = k.getContext('2d'); g.drawImage(c, 0, 0); const d = g.getImageData(0, 0, k.width, k.height).data, W = k.width, H = k.height; let pink = 0, cream = 0, teal = 0, brass = 0, solid = 0, shade = 0, low = H, high = 0, white = 0; const cols = new Array(W).fill(0);
 for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) { const o = (y * W + x) * 4, a = d[o+3]; if (a < 250) { if (a > 12) shade++; continue; } solid++; cols[x]++; low = Math.min(low, y); high = Math.max(high, y); const [r, G, b] = [d[o], d[o+1], d[o+2]]; if (r > 250 && G > 250 && b > 250) white++; if (r > G * 1.9 && r > b * 1.25) pink++; else if (G > r * 1.3 && b > r * 1.3) teal++; else if (r > 120 && G > 90 && b > 70) cream++; }
 const n = W * H; done({ W, H, solid: solid / n, shade: shade / n, pink: pink / solid, cream: cream / solid, teal: teal / solid, white: white / solid, top: low / H, bottom: high / H, empty: cols.filter(v => !v).length / W }); }); }, 2600); })"""
with sync_playwright() as pw:
    br = pw.chromium.launch(args=["--use-angle=swiftshader", "--enable-unsafe-swiftshader"]); errs = []
    def open_(mode, data, w=680, widget=W, three=True, wait=200, **ctx):
        c = br.new_context(viewport={"width": w, "height": 800}, **ctx); c.route("https://fonts.g*/**", lambda r: r.abort()); p = c.new_page(); p.on("pageerror", lambda e: errs.append(str(e)))
        c.route(LIB, lambda r: r.fulfill(body=lib.read_bytes(), content_type="text/javascript", headers={"access-control-allow-origin": "*"}) if three else r.abort()); p.set_content(page_html(mode, data, widget)); p.wait_for_timeout(wait); return p
    for mode in [m for m in V if m == PART]:
        for w in (300, 680, 1000):
            for label, d in (("example", ex), ("empty", {}), ("big", big)):
                p = open_(mode, d, w, three=False); tag = f"{mode} {w} {label}"
                names = p.evaluate("[...document.querySelectorAll('#ps h3')].map(b => b.textContent)"); say(names == NAMES and p.evaluate("[...document.querySelectorAll('[data-tile] b')].map(b => b.textContent)") == LINES and p.locator('#ps i').count() == 0 and p.locator(".top").count() == 1, tag + f": sections {names}")
                for k in range(6):
                    if p.locator("[data-tile]").nth(k).get_attribute("aria-expanded") != "true": p.locator("[data-tile]").nth(k).click()
                    say(p.locator("[id^=ps]:not(#ps):visible").count() == 1, tag + ": one drawer at a time")
                    say(p.evaluate("document.documentElement.scrollWidth") <= w, tag + f": wider than the screen, drawer {k}")
                    out = p.evaluate("[...document.querySelectorAll('#ps button,#ps p,#ps strong,#ps b,#ps h3,#ps span:not(.tag)')].filter(e => { const r = e.getBoundingClientRect(); return e.checkVisibility() && (r.right > innerWidth + 1 || r.left < -1 || e.scrollWidth > e.clientWidth + 2 && getComputedStyle(e).display !== 'inline'); }).map(e => e.className + e.textContent.slice(0, 20)).slice(0, 4)")
                    say(not out, f"{tag}: sticks out {out}"); c = p.evaluate(CONTRAST); say(not c, f"{tag}: contrast or size {c[:5]}")
                say(not p.evaluate("window.hacked") and p.locator("#ps img").count() == 0, tag + ": text ran as code"); p.context.close()
    if PART == 'rules':
        big_word = lambda d: (lambda p: (p.locator(".big").all_inner_texts(), p.context.close())[0])(open_("light", d, three=False))
        say(big_word(perfect) == ["Yes, done", "100%"], "all perfect must say yes")
        for why, d in {"one step open": {**perfect, "plan": ex["plan"]}, "one part open": {**perfect, "faces": ex["faces"]}, "a problem": {**perfect, "problems": ["x"]}, "problems not checked": {k: v for k, v in perfect.items() if k != "problems"}, "only about 100": {**perfect, "answer": {"pct": "~100"}}, "no parts": {**perfect, "faces": []}, "says ok itself": P(answer={"ok": True, "pct": 100})}.items():
            say(big_word(d)[0] == "Not yet", f"said yes although: {why}")
        say(big_word({}) == ["Not yet", "?"], "empty must say not yet, ?")
        p = open_("light", big, three=False); say(p.locator("[data-t]").count() == 40, "all 40 steps"); say(p.locator("[data-t]:visible").count() == 7, "7 steps first"); p.locator(".goal [data-more]").click(); say(p.locator("[data-t]:visible").count() == 40, "40 after More"); p.locator("[data-t]").nth(39).click(); say(p.locator(".goal .detail").count() == 1 and p.evaluate("document.querySelectorAll('[data-t]')[39].nextElementSibling.classList.contains('detail')"), "step detail under its line"); p.locator("[data-t]").nth(39).click(); say(p.locator(".goal .detail").count() == 0, "second tap closes")
        p.locator("[data-t]").nth(0).click(); p.locator(".goal .detail [data-ask]").nth(1).click(); say(p.evaluate("said") == [f'Keeper, I want to change the step "{nasty}0": '], "Change button text")
        say(p.locator("#ps0 .row:visible").count() == 7, "problems open by themselves, 7 first"); p.locator("#ps0 [data-more]").click(); say(p.locator("#ps0 .row:visible").count() == 9, "all 9 after More")
        p.locator("[data-tile]").nth(1).click(); p.locator("[data-f=w]").click(); say(p.locator(".jobs .row:visible").count() == 6, "job filter"); p.locator("[data-tile]").nth(1).click(); say(p.locator("[id^=ps]:not(#ps):visible").count() == 0, "drawer closes"); p.context.close()
        p = open_("light", ex, three=False); p.locator("[data-trip]").click(); say("Search" in p.locator(".top .item[aria-expanded=true] b").inner_text(), "trip starts at 1"); p.wait_for_timeout(2500); say("Sharing" in p.locator(".top .item[aria-expanded=true] b").inner_text(), "trip goes on")
        say(p.evaluate("pstatus.ready") is False and p.locator(".stage svg path:visible").count() > 400 and p.locator("canvas").count() == 0 and not p.locator("[data-whole]").is_visible(), "3D blocked: drawn rope must stay"); p.context.close()
        # the short version: same engine from an address, checked by its fingerprint
        say(re.search(r'src="(ADDRESS/report\.js|https://cdn\.jsdelivr\.net/gh/[^"@]+@[0-9a-f]{40}/(?:(?!report\.js)[^"])*report\.js)" integrity="sha384-', (H / "link.html").read_text(encoding="utf8")), "short version: one whole address")
        link = re.sub(r'src="[^"]+"', 'src="https://cdn.test/report.js"', (H / "link.html").read_text(encoding="utf8")); same = (H / "report.js").read_bytes()
        for body, ok in ((same, True), (same + b"//", False)):
            c = br.new_context(viewport={"width": 680, "height": 800}); c.route("https://fonts.g*/**", lambda r: r.abort()); p = c.new_page(); c.route("https://cdn.jsdelivr.net/**", lambda r: r.abort()); c.route("https://cdn.test/**", (lambda b: lambda r: r.fulfill(body=b, content_type="text/javascript", headers={"access-control-allow-origin": "*"}))(body)); p.set_content(page_html("light", ex, link)); p.wait_for_timeout(900)
            say((p.locator(".top").count() == 1) == ok, f"short version, right file: {ok}"); say(not ok or p.evaluate("pstatus.ready") is True and p.locator(".stage canvas").count() == 1, "short version brings its own 3D"); c.close()
    if PART.isdigit():
        # 3D
        five = P(faces=[{**ex["faces"][0], "n": n, "s": s} for n, s in (("Tight", "p"), ("Working", "w"), ("Clamped", "o"), ("Torn", "b"), ("Loose", "n"))]); looks = {}
        for w in (int(PART),):
            p = open_("light", five, w); say(p.evaluate("pstatus.ready") is True and p.locator(".stage canvas").count() == 1 and p.locator(".stage svg path:visible").count() == 0, f"3D starts at {w}")
            for i in range(5): looks[w, i] = l = p.evaluate(LOOK, i); say(.03 < l["solid"] < .6 and l["pink"] > .08 and l["cream"] > .08 and l["teal"] > .05 and l["shade"] > .01 and l["white"] < .05 and l["top"] > .02 and l["bottom"] < .98 and l["empty"] < .02, f"3D picture {w} {i}: {l}")
            tag = p.evaluate("(() => { const s = document.querySelector('.stage').getBoundingClientRect(); return [...document.querySelectorAll('.tag')].filter(e => getComputedStyle(e).visibility === 'visible').map(e => { const r = e.getBoundingClientRect(); return [e.textContent, r.left - s.left, s.right - r.right, r.top - s.top, r.left, r.right]; }); })()")
            say(any(t[0] == "Loose" for t in tag) and all(min(t[1:4]) >= 0 for t in tag) and all(a[5] <= b[4] or b[5] <= a[4] for a in tag for b in tag if a is not b), f"labels {w}: {tag}")
            f = -1
            for _ in range(12):
                if f == (f := p.evaluate("pstatus.frames()")): break
                p.wait_for_timeout(400)
            p.wait_for_timeout(1200); say(p.evaluate("pstatus.frames()") == f, f"3D must rest when nothing moves ({f})")
            b = p.locator(".stage canvas").bounding_box(); p.mouse.move(b["x"] + 60, b["y"] + 160); p.mouse.down(); p.mouse.move(b["x"] + b["width"] - 20, b["y"] + 160, steps=6); p.mouse.up(); p.wait_for_timeout(300); say("Loose" not in p.locator(".top .item[aria-expanded=true] b").inner_text(), f"drag travels {w}")
            p.locator("[data-whole]").click(); p.wait_for_timeout(2500); say(p.evaluate("document.querySelectorAll('.tag').length") == 5 and p.evaluate("scrollX") == 0, "whole rope")
            p.evaluate("document.querySelector('.stage canvas').getContext('webgl2').getExtension('WEBGL_lose_context').loseContext()"); p.wait_for_timeout(400); say(p.locator("canvas").count() == 0 and p.locator(".stage svg path:visible").count() > 400, "3D lost: drawn rope back"); p.locator("[data-i]").nth(1).click(); say("Working" in p.locator(".top .item[aria-expanded=true] b").inner_text(), "still works after loss"); p.context.close()
            say(looks[w, 4]["solid"] > looks[w, 0]["solid"], f"loose must show more thread than tight {w}: {[round(looks[w, i]['solid'], 3) for i in range(5)]}")
        print(PART, 'visible thread per state', [round(v['solid'], 3) for v in looks.values()], 'height', [(round(v['top'], 2), round(v['bottom'], 2)) for v in looks.values()])
    if PART == '1000':
        for name, d in (("one part", P(faces=ex["faces"][:1])), ("23 parts", big)):
            p = open_("dark", d); say(p.evaluate("pstatus.ready") is True, name); l = p.evaluate(LOOK, 0 if name == "one part" else 20); say(.03 < l["solid"] < .6, f"{name}: {l}"); p.context.close()
        p = open_("light", five, reduced_motion="reduce", wait=1200); f = p.evaluate("pstatus.frames()"); p.locator("[data-i]").nth(4).click(); p.wait_for_timeout(400); say(p.evaluate("pstatus.frames()") - f <= 2, "calm mode jumps, no movement"); p.context.close()
    say(not errs, f"page errors {errs[:3]}"); br.close()
print("ALL OK" if not bad else f"{len(bad)} faults"); sys.exit(bool(bad))
