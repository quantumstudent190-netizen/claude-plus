"""Measures how usable a web page is:  python -u check.py URL_OR_HTML_FILE [--sizes 1440x900,390x844,320x640]
FAIL = measured, with the element. CAN'T TELL = a person or another tool must look; never a pass. NOTE = worth a thought, not a fault.
Exit 0 = no FAIL, 1 = FAIL, 2 = the page could not be checked. HTML only. Reads the page: it fills in nothing and presses only Tab."""
import argparse, sys
from pathlib import Path
try: from playwright.sync_api import sync_playwright
except ImportError: print("NOT CHECKED, Playwright is missing. Once: pip install playwright, then python -m playwright install chromium"); sys.exit(2)

HERE = Path(__file__).resolve().parent
TABS = 250
HELP = r"""() => { window.__dp = (() => {
  const name = e => { const t = (e.getAttribute('aria-label') || e.innerText || e.value || e.placeholder || e.title || '').trim().replace(/\s+/g, ' ').slice(0, 40);
    const c = typeof e.className === 'string' && e.className.trim() ? '.' + e.className.trim().split(/\s+/)[0] : ''; return e.tagName.toLowerCase() + (e.id ? '#' + e.id : c) + (t ? ` "${t}"` : ''); };
  const seen = e => e.checkVisibility({ opacityProperty: true, visibilityProperty: true }) && !e.closest('[inert]') && (r => r.width > 1 && r.height > 1)(e.getBoundingClientRect());
  const ACT = 'a[href], button, input:not([type=hidden]), select, textarea, summary, [role=button], [role=link], [role=tab], [role=checkbox], [role=switch], [role=menuitem], [contenteditable=true]';
  const acts = () => [...document.querySelectorAll(ACT)].filter(e => seen(e) && !e.matches(':disabled, [aria-disabled=true]'));
  return { name, seen, acts, ACT }; })(); }"""
COVERED = r"""async () => { const { name, acts } = __dp, out = [], y0 = scrollY, tick = () => new Promise(r => setTimeout(r, 0));
  for (const e of acts()) { e.scrollIntoView({ block: 'center', inline: 'center', behavior: 'instant' }); await tick(); const own = [e, ...(e.labels || [])];
    const spots = () => own.flatMap(x => [...x.getClientRects()]).filter(r => r.width > 1 && r.height > 1).map(r => [r.left + r.width / 2, r.top + r.height / 2]).filter(([x, y]) => x >= 0 && y >= 0 && x < innerWidth && y < innerHeight);
    if (!spots().length) continue; let top; const look = () => spots().some(([x, y]) => { const t = document.elementFromPoint(x, y); if (t && own.some(o => o.contains(t) || t.contains(o) && getComputedStyle(o).display === 'contents')) return true; top = t; return false; });
    let hit = look(); if (!hit) { await new Promise(r => setTimeout(r, 900)); hit = look(); }   // it may still be fading in
    for (const part of [-.3, .3, -.15, .15]) { if (hit) break; const at = scrollY; scrollTo({ top: at + part * innerHeight, behavior: 'instant' }); if (scrollY !== at) { await new Promise(r => setTimeout(r, 900)); hit = look(); } scrollTo({ top: at, behavior: 'instant' }); }   // a page driven by scrolling switches it on a little before or after the middle
    if (!hit) out.push(`${name(e)} is under ${top ? name(top) : 'nothing (takes no clicks)'}`); }
  scrollTo({ top: y0, behavior: 'instant' }); return out; }"""
WIDE = r"""() => { const w = document.documentElement.clientWidth, over = document.documentElement.scrollWidth - w; if (over <= 1) return []; const { name, seen } = __dp;
  const all = [...document.body.querySelectorAll('*')].filter(e => seen(e) && e.getBoundingClientRect().right + scrollX > w + 1), ends = all.filter(e => !all.some(x => x !== e && e.contains(x)));
  return [`${over}px too wide: ` + ends.slice(0, 4).map(name).join(', ')]; }"""
MOUSE = r"""() => { const { name, seen, ACT } = __dp, p = e => getComputedStyle(e).cursor === 'pointer';
  return [...document.body.querySelectorAll('*')].filter(e => p(e) && !p(e.parentElement) && seen(e) && !e.closest(ACT + ', label, option') && !e.querySelector(ACT) && e.tabIndex < 0).map(name); }"""
FORM = r"""() => { const { name, seen } = __dp; return [...document.querySelectorAll('input:not([type=hidden], [type=submit], [type=button], [type=reset], [type=image]), textarea')]
  .filter(e => seen(e) && e.placeholder && !e.labels?.length && !e.hasAttribute('aria-label') && !e.hasAttribute('aria-labelledby') && !e.title).map(name); }"""
NOTES = r"""() => { const { name, seen, acts } = __dp, out = [], vague = /^(click here|here|learn more|read more|more|submit|ok|go|link|details)\W*$/i;
  for (const e of acts()) if (vague.test((e.getAttribute('aria-label') || e.innerText || e.value || '').trim())) out.push('says nothing on its own: ' + name(e));
  const small = [], long = []; for (const e of document.querySelectorAll('p, li, dd, td, label')) { if (!seen(e) || !e.innerText?.trim()) continue; const f = parseFloat(getComputedStyle(e).fontSize); if (f < 12) small.push(name(e));
    if (e.tagName === 'P' && e.innerText.length > 120) { const r = document.createRange(); r.selectNodeContents(e); const n = new Set([...r.getClientRects()].map(b => Math.round(b.top))).size, c = Math.round(e.innerText.length / Math.max(n, 1)); if (n > 1 && c > 90) long.push(`${name(e)} about ${c} letters a line`); } }
  if (small.length) out.push(`${small.length} texts under 12px: ` + small.slice(0, 3).join(', ')); if (long.length) out.push('long lines: ' + long.slice(0, 3).join(', '));
  const h = [...document.querySelectorAll('h1')].filter(seen), first = acts().filter(e => { const r = e.getBoundingClientRect(); return r.top + scrollY < innerHeight && !e.closest('nav, header, [role=navigation]'); });
  out.push('first screen says: ' + (h.filter(e => e.getBoundingClientRect().top + scrollY < innerHeight).map(name).join(', ') || 'no main heading') + ' | can do: ' + (first.slice(0, 4).map(name).join(', ') || 'nothing outside the menu')); return out; }"""
BLIND = r"""() => { const n = document.querySelectorAll('iframe').length, c = [...document.querySelectorAll('canvas')].filter(__dp.seen).length, s = [...document.querySelectorAll('*')].filter(e => e.shadowRoot).length;
  return [n && `${n} embedded pages: not looked into`, s && `${s} sealed parts (shadow DOM): only axe looked into them`, c && `${c} drawn pictures (canvas): words on them and what they show are not measured`].filter(Boolean); }"""
LOOK = r"""e => { const s = x => { if (!x) return ''; const c = getComputedStyle(x); return [c.outlineStyle === 'none' ? '' : c.outlineStyle + c.outlineWidth + c.outlineColor, c.boxShadow, c.borderColor, c.borderWidth, c.backgroundColor, c.color, c.textDecorationLine, c.opacity, c.transform].join('|'); };
  return [e, e.parentElement, e.nextElementSibling, e.previousElementSibling, ...(e.labels || [])].map(s).join('#'); }"""
MARK = "() => { const a = __dp.acts().filter(e => e.tabIndex >= 0); a.forEach((e, i) => e.setAttribute('data-dp', i)); window.__dpLook = a.map(%s); return a.map((e, i) => [__dp.name(e), e.type === 'radio' ? 'r:' + e.name : e.getAttribute('role') === 'tab' ? 't:' + [...document.querySelectorAll('[role=tablist]')].indexOf(e.closest('[role=tablist]')) : 'i' + i]); }" % LOOK
NOW = "() => { let e = document.activeElement; if (!e || e === document.body || e === document.documentElement) return null; const i = e.getAttribute('data-dp'), r = e.getBoundingClientRect(); const x = r.left + r.width / 2, y = r.top + r.height / 2, t = r.width > 1 && x >= 0 && y >= 0 && x < innerWidth && y < innerHeight ? document.elementFromPoint(x, y) : e; return { i: i === null ? -1 : +i, name: __dp.name(e), same: i !== null && window.__dpLook[+i] === (%s)(e), hid: !!t && !e.contains(t) && !t.contains(e) && !(e.labels && [...e.labels].some(l => l.contains(t))) }; }" % LOOK


def main():
    a = argparse.ArgumentParser(); a.add_argument("page"); a.add_argument("--sizes", default="1440x900,390x844,320x640"); a = a.parse_args()
    url = a.page if "://" in a.page else Path(a.page).resolve().as_uri(); found = {}
    def say(kind, what, items, size):
        for i in items: found.setdefault((kind, what, i), []).append(size)
    with sync_playwright() as pw:
        args = ["--ignore-gpu-blocklist"] + (["--use-angle=d3d11"] if sys.platform == "win32" else [])   # 3D pages need the graphics card
        try: br = pw.chromium.launch(args=args)      # only the small Chrome without windows: a hidden Edge puts its pages into Alt+Tab
        except Exception as e: print(f"No browser: {str(e).splitlines()[0]}\nRun once: python -m playwright install chromium-headless-shell"); sys.exit(2)
        for n, size in enumerate(a.sizes.split(",")):
            w, h = map(int, size.split("x")); ctx = br.new_context(viewport={"width": w, "height": h}, bypass_csp=True); pg = ctx.new_page(); pg.set_default_timeout(60000); errs = []
            pg.on("pageerror", lambda e: errs.append(str(e)[:140]))
            pg.add_init_script("window.__cls = 0; new PerformanceObserver(l => { for (const e of l.getEntries()) if (!e.hadRecentInput) __cls += e.value; }).observe({ type: 'layout-shift', buffered: true });")
            r = pg.goto(url)
            if r and r.status >= 400: print(f"could not check: {url} answered {r.status}"); br.close(); return 2
            pg.wait_for_timeout(1500); pg.evaluate("async () => { for (let y = 0, n = 0; y < document.documentElement.scrollHeight && n < 40; y += innerHeight * .8, n++) { scrollTo({ top: y, behavior: 'instant' }); await new Promise(r => setTimeout(r, 60)); } scrollTo({ top: 0, behavior: 'instant' }); }"); pg.wait_for_timeout(500)
            if not pg.evaluate("document.body && document.body.innerText.trim().length"): print("could not check: the page shows no words"); br.close(); return 2
            pg.evaluate(HELP)
            shift = pg.evaluate("__cls"); say("FAIL", "the page jumps while it loads (over 0.1)", [f"shift {shift:.2f}"] if shift > .1 else [], size)
            say("FAIL", "sideways scroll", pg.evaluate(WIDE), size); say("FAIL", "something lies over it", pg.evaluate(COVERED), size); say("FAIL", "program error", errs, size)
            pg.evaluate((HERE / "axe.min.js").read_text(encoding="utf8"))
            ax = pg.evaluate(r"""async () => { const r = await axe.run(document, { runOnly: ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa'], rules: { 'target-size': { enabled: true } }, resultTypes: ['violations', 'incomplete'] }); const drawn = [...document.querySelectorAll('canvas, video, img')].map(d => { let rides = false; if (d.tagName !== 'IMG') for (let x = d; x; x = x.parentElement) rides ||= /fixed|sticky/.test(getComputedStyle(x).position); return [d, d.getBoundingClientRect(), rides]; });   // rides: it moves along with the page and lies behind other words later
              const card = (e, d) => { for (let x = e; x && x !== document.body && !x.contains(d); x = x.parentElement) { const c = getComputedStyle(x).backgroundColor.match(/[\d.]+/g); if (c && (c.length < 4 || +c[3] === 1)) return true; } return false; };   // a solid card between the words and the picture
              const on = n => { const e = document.querySelector(n.target.flat().at(-1)); if (!e) return false; const r = e.getBoundingClientRect(); return drawn.some(([d, b, rides]) => !d.contains(e) && b.width > 1 && !card(e, d) && (rides || b.left < r.right && b.right > r.left && b.top < r.bottom && b.bottom > r.top)); };
              const bad = r.violations.find(v => v.id === 'color-contrast'), over = bad ? bad.nodes.filter(on) : []; if (over.length) { bad.nodes = bad.nodes.filter(n => !over.includes(n)); if (!bad.nodes.length) r.violations = r.violations.filter(v => v !== bad); r.incomplete.push({ id: 'color-contrast', help: 'Words over a drawn picture: measure the picture itself', nodes: over }); }   // axe cannot see what a canvas shows
              const f = l => l.map(v => [v.id, v.help, v.nodes.map(n => n.target.flat().join(' ') + (n.any[0]?.data?.contrastRatio ? ` ${n.any[0].data.contrastRatio}:1` : ''))]); return { bad: f(r.violations), dim: f(r.incomplete), target: [...r.passes, ...r.violations, ...r.incomplete, ...r.inapplicable].some(x => x.id === 'target-size') }; }""")
            if not ax["target"]: print("could not check: the button size rule did not run"); br.close(); return 2
            for i, help_, nodes in ax["bad"]: say("FAIL", f"{help_} ({i})", nodes, size)
            for i, help_, nodes in ax["dim"]: say("CAN'T TELL", f"{help_} ({i})", nodes, size)
            if not n:                                                # once is enough: the same at every size
                say("FAIL", "works with a mouse only, not with the keyboard", pg.evaluate(MOUSE), size); say("FAIL", "the hint inside the field is its only label", pg.evaluate(FORM), size)
                say("NOTE", "look at", pg.evaluate(NOTES), size); say("CAN'T TELL", "outside this check", pg.evaluate(BLIND), size)
                all_ = pg.evaluate(MARK); got, blind, hid, last, stuck, new = set(), [], [], None, 0, 0; pg.evaluate("document.activeElement?.blur()")
                for press in range(TABS):      # more stops may come with scrolling: the walk ends at the end of the page, or when it is stuck
                    pg.keyboard.press("Tab"); pg.wait_for_timeout(20); e = pg.evaluate(NOW)
                    if e is None: 
                        if got: break
                        continue
                    stuck = stuck + 1 if e["name"] == last and e["i"] in got else 0; last = e["name"]
                    if stuck > 2: say("FAIL", "the keyboard gets stuck", [last], size); break
                    if e["i"] in got: continue
                    if e["i"] >= 0:
                        got.add(e["i"]); new = press
                        if e["same"]:                                # a slow change may still come
                            pg.wait_for_timeout(350); e = pg.evaluate(NOW) or e
                        if e["same"]: blind.append(e["name"])
                    if e["hid"]: hid.append(e["name"])
                say("FAIL", "no visible sign when the keyboard is on it", blind, size); say("FAIL", "covered when the keyboard is on it", hid, size); groups = {all_[i][1] for i in got}
                there = set(pg.evaluate("__dp.acts().map(e => e.getAttribute('data-dp')).filter(x => x !== null).map(Number)")); miss = [(i, nm) for i, (nm, g) in enumerate(all_) if g not in groups]
                say("CAN'T TELL" if TABS - new <= 8 else "FAIL", "the keyboard does not reach it", [nm for i, nm in miss if i in there], size); say("CAN'T TELL", "comes and goes with scrolling, not reached by keyboard: is there another way to it?", [nm for i, nm in miss if i not in there], size)
                still = br.new_context(viewport={"width": w, "height": h}, reduced_motion="reduce", bypass_csp=True).new_page(); still.goto(url); still.wait_for_timeout(1500); still.evaluate(HELP)
                say("FAIL", "still moves when the person asked for less motion", still.evaluate("document.getAnimations().filter(a => a.playState === 'running' && a.effect?.getComputedTiming().iterations === Infinity && a.effect.getKeyframes().some(k => ['transform', 'translate', 'scale', 'rotate', 'left', 'top'].some(p => p in k))).map(a => __dp.name(a.effect.target))"), size); still.context.close()
            ctx.close()
        br.close()
    for kind in ("FAIL", "CAN'T TELL", "NOTE"):
        groups = {}
        for (k, what, item), sizes in found.items():
            if k == kind: groups.setdefault(what, []).append(item + ("" if len(sizes) == len(a.sizes.split(",")) or kind == "NOTE" else f" [{', '.join(sizes)}]"))
        for what, items in groups.items(): print(f"{kind}: {what} ({len(items)})"); [print("   ", i) for i in items[:8]]; len(items) > 8 and print(f"    and {len(items) - 8} more")
    bad = sum(k == "FAIL" for k, *_ in found); print(f"{bad} FAIL, {sum(k[0][0] == 'C' for k in found)} can't tell. Not measured: whether people understand it, like it or manage the task."); return int(bool(bad))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf8", errors="replace")
    try: sys.exit(main())
    except Exception as e: print("could not check:", str(e)[:300]); sys.exit(2)
