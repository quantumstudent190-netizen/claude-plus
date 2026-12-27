"""python test_page.py [PAGE.html] : checks the scanner, the checks, status.py and the page in its three uses (hidden browser, numbers only). PAGE = an audit map."""
import copy, datetime, json, os, shutil, sqlite3, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
try:
    from playwright.sync_api import sync_playwright
except ImportError:
    print('left out: playwright is not installed here')
    sys.exit()

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.stdout.reconfigure(encoding='utf-8')
import build, collect, scan
fails = []
FACTS = {'names': ['P'], 'folders': [], 'made': 'now', 'left': {'notes/2': 'told <b>twice</b>'}, 'places': {k: {'about': v, 'state': 'none', 'why': 'nothing', 'found': [], 'items': []} for k, v in collect.PLACES.items()}}
FACTS['places']['notes'] = {'about': 'Notes', 'state': 'read', 'why': '', 'found': ['1', '2', '3'], 'items': [{'id': '1', 'title': 'A </script><img src=x onerror="BOOM=1">', 'text': '</section></body><img src=x onerror="BOOM=1"> pineapple', 'when': 'now', 'goals': [1]}, {'id': '3', 'title': 'Three', 'text': 'w' * 900, 'when': ''}]}
FACTS['places']['robots'] |= {'state': 'not read', 'why': 'no net'}


def ok(name, good, more=''):
    print('ok  ' if good else 'FAIL', name, '' if good else more)
    if not good:
        fails.append(name)


FILES = {
    'app.py': '"""Hello </script><img src=x onerror=boom()> \u00e9\u4f60"""\nimport argparse\np = argparse.ArgumentParser()\ns = p.add_subparsers()\na = s.add_parser("grab", help="gets it")\na.add_argument("--deep", help="more")\nif cmd == "wipe": pass\n',
    'broken.py': 'def (:\n', '.env': 'KEY=supersecret123', 'token.txt': 'supersecret123', 'pic.png': b'\x89PNG\0\0', 'empty.txt': '',
    'lib.min.js': 'case "hidden":', 'main.rs': 'match x {\n    "melt" => 1,\n}\n', 'web.js': 'app.get("/users", f); const b = `<button>Buy ${x}</button><button>Pay</button>`',
    'bad.json': '{oops', 'package.json': '{"scripts": {"serve": "x"}}', 'node_modules/z/i.js': 'x', 'wide.ps1': 'Write "x"'.encode('utf-16'),
    'sub/\u00fcber name.md': '---\nname: helper\ndescription: does it\n---\n', 'settings.json': '{"hooks": {"Stop": [{"hooks": [{"command": "python app.py"}]}]}}'}
MAP = '''project: T </script>
about: A test.
ignore: *.txt = text
ignore: .env = secret
ignore: *.json = data
ignore: broken.py = broken
ignore: lib.min.js = library
ignore: pic.png = picture
ignore: wide.ps1 = script
# One
First.
## Alpha
Does </script> a.
from: app.py, settings.json
link: Beta = feeds it
- Get: Gets it. Command: grab.
- Wipe: Command: wipe.
## Beta
Does b.
from: main.rs, web.js, package.json, sub/*
- Melt: Command: melt.
- Pages: Page: /users. Button: Pay. Command: serve. Command: helper. Name: helper.
'''
with tempfile.TemporaryDirectory() as d:
    for p, t in FILES.items():
        os.makedirs(os.path.dirname(os.path.join(d, p)), exist_ok=True)
        with open(os.path.join(d, p), 'wb') as f:
            f.write(t if isinstance(t, bytes) else t.encode())
    before = sorted((e.path, os.stat(e.path).st_mtime_ns) for e in os.scandir(d))
    inv = scan.scan(d)
    ok('scan changes nothing', before == sorted((e.path, os.stat(e.path).st_mtime_ns) for e in os.scandir(d)))
    by = {f['path']: f for f in inv['files']}
    ok('every file has a state', set(by) == {p for p in FILES if 'node_modules' not in p}, by.keys())
    ok('left out folder is counted', inv['skipped'] == {'node_modules': 1}, inv['skipped'])
    ok('secrets are not opened', by['.env']['status'] == by['token.txt']['status'] == 'secret' and 'supersecret' not in json.dumps(inv))
    ok('broken files are named', by['broken.py']['status'] == by['bad.json']['status'] == 'failed')
    ok('packed and picture', by['lib.min.js']['status'] == 'packed' and by['pic.png']['status'] == 'named')
    names = {(s['kind'], s['name']) for f in inv['files'] for s in f['signs']}
    want = {('command', 'grab'), ('option of grab', '--deep'), ('command', 'wipe'), ('command', 'melt'), ('page', '/users'), ('button', 'Pay'), ('command', 'serve'), ('skill' if 0 else 'command', 'helper'), ('hook', 'Stop: app.py')}
    ok('signs found', want <= names, want - names)

    def refused(text, word):
        m, bad = build.parse(text)
        return any(word in b for b in bad + build.check(inv, m)[0])
    m, bad = build.parse(MAP)
    ok('a full map passes', not bad + build.check(inv, m)[0], bad + build.check(inv, build.parse(MAP)[0])[0])
    for name, a, b, word in [('missing file', 'ignore: pic.png = picture\n', '', 'pic.png'), ('missing command', 'Command: grab.', '', '"grab"'), ('wrong link', 'link: Beta', 'link: Gamma', 'Gamma'),
                             ('wrong proof', 'from: main.rs', 'from: nope.rs, main.rs', 'nope.rs'), ('no function', '- Melt: Command: melt.\n- Pages: Page: /users. Button: Pay. Command: serve. Command: helper. Name: helper.\n', '', 'no functions'),
                             ('same name twice', '## Beta', '## Alpha', 'two features'), ('strange line', 'First.', 'First.\nSecond.', 'not understood'), ('dead ignore', 'ignore: *.txt', 'ignore: *.xyz = q\nignore: *.txt', 'fits nothing')]:
        assert a in MAP
        ok('refuses: ' + name, refused(MAP.replace(a, b), word))
    with tempfile.TemporaryDirectory() as e:
        r = subprocess.run([sys.executable, os.path.join(HERE, 'scan.py'), e, os.path.join(d, 'x.json')], capture_output=True, text=True)
        ok('empty folder is refused', r.returncode == 1 and 'empty' in r.stderr)
    small = os.path.join(tempfile.gettempdir(), f'oa-{os.getpid()}.html')
    with open(os.path.join(d, 'i.json'), 'w', encoding='utf-8') as f:
        json.dump(inv, f)
    with open(os.path.join(d, 'm.md'), 'w', encoding='utf-8') as f:
        f.write(MAP)
    build.main(os.path.join(d, 'i.json'), os.path.join(d, 'm.md'), small, FACTS)


# strands may not cross, pieces may not touch, and no strand may run through a piece: measured on the drawn curves
LAYOUT = """(() => { const v = OA.all.filter(o => o.v), r = v.map(o => { const b = OA.big(o); return { o, w: b ? o.w : 11, h: b ? o.h : 11 }; });
  const touch = [], cross = [], through = [];
  for (let i = 0; i < r.length; i++) for (let j = i + 1; j < r.length; j++) { const A = r[i], B = r[j], gx = Math.abs(A.o.x - B.o.x) - (A.w + B.w) / 2, gy = Math.abs(A.o.y - B.o.y) - (A.h + B.h) / 2, dots = !OA.big(A.o) || !OA.big(B.o); if (Math.max(gx, gy) < (dots ? 1 : 8)) touch.push(A.o.n + ' / ' + B.o.n); }
  const c = v.filter(o => o.p).map(o => { const n = OA.big(o) ? 24 : 1, L = o.p.getTotalLength(), pts = []; for (let i = 0; i <= n; i++) { const q = o.p.getPointAtLength(L * i / n); pts.push([q.x, q.y]); } return { o, pts, a: Math.min(...pts.map(q => q[0])), b: Math.max(...pts.map(q => q[0])), c: Math.min(...pts.map(q => q[1])), d: Math.max(...pts.map(q => q[1])) }; });
  const side = (p, q, s) => (q[0] - p[0]) * (s[1] - p[1]) - (q[1] - p[1]) * (s[0] - p[0]);
  for (let i = 0; i < c.length; i++) { const A = c[i];
    for (let j = i + 1; j < c.length; j++) { const B = c[j]; if (A.a > B.b || B.a > A.b || A.c > B.d || B.c > A.d) continue; const first = A.o.up === B.o.up ? 6 : 0;
      for (let k = first; k + 1 < A.pts.length; k++) for (let m = first; m + 1 < B.pts.length; m++) { const [p, q, s, t] = [A.pts[k], A.pts[k + 1], B.pts[m], B.pts[m + 1]]; if (side(p, q, s) * side(p, q, t) < -1e-6 && side(s, t, p) * side(s, t, q) < -1e-6) cross.push(A.o.n + ' x ' + B.o.n); } }
    for (const { o, w, h } of r) if (o !== A.o && o !== A.o.up && A.pts.some(q => Math.abs(q[0] - o.x) < w / 2 && Math.abs(q[1] - o.y) < h / 2)) through.push(A.o.n + ' through ' + o.n); }
  return { touch: touch.slice(0, 5), cross: [...new Set(cross)].slice(0, 5), through: through.slice(0, 5) }; })()"""


# no scroll bar and nothing that sticks out: every element inside is looked at
TIGHT = """(() => { const box = document.getElementById('oa'), B = box.getBoundingClientRect(), bad = [], d = document.documentElement; if (d.scrollWidth > innerWidth) bad.push('page is wider than the window');
  for (const e of box.querySelectorAll('*')) { const s = getComputedStyle(e), n = e.tagName + '.' + e.className; if (!e.getClientRects().length || !e.matches('details, summary') && e.closest('details:not([open])')) continue;
    if (e.closest('.talk')) continue;
    if (/auto|scroll/.test(s.overflowX + s.overflowY)) bad.push('scrolls: ' + n);
    if (e.tagName === 'TEXTAREA' && e.scrollHeight > e.clientHeight + 1) bad.push('text is cut: ' + n);
    if (e.closest('.info')) { const r = e.getBoundingClientRect(), i = document.querySelector('.info').getBoundingClientRect(); if (r.left < i.left - 1 || r.right > i.right + 1 || r.bottom > i.bottom + 1 || i.right > B.right + 1) bad.push('sticks out: ' + n + ' ' + e.textContent.slice(0, 30)); if (e.scrollWidth > e.clientWidth + 1 && s.display !== 'inline') bad.push('too wide: ' + n + ' ' + e.textContent.slice(0, 30)); } }
  return [...new Set(bad)].slice(0, 5); })()"""
CONTRAST = """keys => { const s = getComputedStyle(document.getElementById('oa')), l = c => { const v = [1, 3, 5].map(i => parseInt(c.slice(i, i + 2), 16) / 255).map(x => x <= .04045 ? x / 12.92 : ((x + .055) / 1.055) ** 2.4); return .2126 * v[0] + .7152 * v[1] + .0722 * v[2]; }, q = (a, b) => { const [x, y] = [l(a), l(b)].sort((m, n) => n - m); return (x + .05) / (y + .05); }, g = k => s.getPropertyValue(k).trim(); return Math.min(...keys.map(k => q(g(k), g('--bg')))); }"""


def page_test(job):
    path, view, chat = job
    out, errs, tag = [], [], f"{os.path.basename(path)} {view[0]}"
    say = lambda n, g, more='': out.append((f'{tag}: {n}', bool(g), more))
    clean = lambda n: (lambda r: say(n, not any(r.values()), r))(pg.evaluate(LAYOUT))
    with sync_playwright() as pw:
        br = pw.chromium.launch()
        pg = br.new_page(viewport={'width': view[0], 'height': view[1]})
        pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.on('console', lambda c: errs.append(c.text) if c.type == 'error' else None)
        pg.on('request', lambda r: errs.append('asks the net: ' + r.url) if not r.url.startswith(('file:', 'data:')) else None)
        J = pg.evaluate
        if chat:
            with open(path, encoding='utf-8') as f:
                pg.set_content('<!DOCTYPE html><body style="margin:0">' + f.read().replace('*/(function', '*/window.OA=(function'))
        else:
            pg.goto('file:///' + path.replace('\\', '/'))
        rest = lambda: (pg.wait_for_function('!OA.busy', timeout=15000), pg.wait_for_timeout(300))
        spot = lambda o: J(f'(() => {{ const r = {o}.e.getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; }})()')
        press = lambda t: pg.click(f'.bar button:text-is("{t}")')
        inside = """list => { const m = document.querySelector('.map').getBoundingClientRect(), b = document.querySelector('.bar').getBoundingClientRect(); return list.every(o => { const r = o.e.getBoundingClientRect(); return r.left >= m.left && r.right <= m.right && r.top >= m.top && r.bottom <= b.top; }); }"""
        rest()
        say('first view shows everything, clear of the buttons', J(f'({inside})(OA.all.filter(o => o.v))'))
        size = J('15 * OA.cam.s')
        say('first view can be read', size >= (11 if view[0] >= 640 else 6), size)
        clean('first view: nothing crosses or touches')
        J('window.P = OA.root.kids.reduce((a, b) => a.kids.length >= b.kids.length ? a : b); window.F = P.kids.reduce((a, b) => a.con.length + a.kids.length >= b.con.length + b.kids.length ? a : b)')
        pg.mouse.click(*spot('P')); rest()
        clean('a part open: nothing crosses or touches')
        say('it is not too close', J('OA.cam.s') <= 1.001 and J(f'({inside})(OA.all.filter(o => o.v && (o === P || o.up === P)))'), J('OA.cam.s'))
        say('details open beside it', pg.inner_text('.info h2') == J('P.n'))
        pg.mouse.click(*spot('F')); rest()
        clean('a feature open: nothing crosses or touches')
        say('its functions and partners show', J('F.kids.every(k => k.v)') and J('OA.cam.s') <= 1.001)
        say('partners are dashed, the way home is marked', J('F.con.length === 0 || getComputedStyle(F.kids[F.kids.length - 1].p).strokeDasharray !== "none"') and J('F.p.classList.contains("on") && P.p.classList.contains("on")'))
        J('window.N = F.kids[0]'); x, y = spot('N'); pg.mouse.move(x - 3, y); pg.mouse.move(x, y); pg.wait_for_timeout(260)
        say('hover shows the card, on the map', J('(() => { const t = document.querySelector(".tip"), r = t.getBoundingClientRect(), m = document.querySelector(".map").getBoundingClientRect(); return t.classList.contains("on") && t.textContent.includes(N.d) && r.left >= m.left && r.right <= m.right && r.top >= m.top; })()'))
        other, title = J('F.x'), pg.inner_text('.info h2')
        pg.mouse.down(); pg.mouse.move(x + 20, y + 10, steps=4); pg.mouse.move(x + 50, y + 24, steps=4); pg.mouse.up(); rest(); x2, y2 = spot('N')
        say('a function can be dragged and stays', abs(x2 - x - 50) < 2 and abs(y2 - y - 24) < 2 and J('F.x') == other, (x, y, x2, y2))
        say('dragging is not a click', pg.inner_text('.info h2') == title)
        old = J('OA.all.filter(o => o.v && o !== P).map(o => { let m = o; while (m && m !== P) m = m.up; return m ? [o.x - P.x, o.y - P.y] : [o.x, o.y]; }).flat()')
        x, y = spot('P'); pg.mouse.move(x, y); pg.mouse.down(); pg.mouse.move(x + 15, y + 30, steps=4)
        lag = J('Math.abs(F.x - P.x - F.sx - F.dx) + Math.abs(F.y - P.y - F.sy - F.dy)'); pg.mouse.up(); rest()
        new = J('OA.all.filter(o => o.v && o !== P).map(o => { let m = o; while (m && m !== P) m = m.up; return m ? [o.x - P.x, o.y - P.y] : [o.x, o.y]; }).flat()')
        say('a part takes its branch along', max(abs(a - b) for a, b in zip(old, new)) < 1)
        say('and the branch swings after it', lag > .5, lag)
        press('Whole map'); rest(); press('Tidy up'); rest()
        say('tidy up puts all back', J('OA.all.every(o => !o.dx && !o.dy)') and J(f'({inside})(OA.all.filter(o => o.v))'))
        press('Open all'); rest(); clean('all open: nothing crosses or touches')
        say('all open: every function is there', J('OA.all.filter(o => o.t === "fn").every(o => o.v)'))
        press('Whole map'); rest()
        # every feature, one after the other: words are there, and its open branch is clean
        bad = J("""async tight => { const bad = [], t = document.querySelector('.info'); for (const o of OA.all) { if (o.t === 'link') continue; OA.pick(o); const s = t.textContent; if (!s.includes(o.n) || !s.includes(o.d) || /undefined|NaN|\\[object/.test(s) || eval(tight).length) bad.push(o.n); } return bad; }""", TIGHT)
        say('every item opens with its words', not bad, bad[:5])
        bad = J("""layout => { const bad = []; for (const F of OA.feats) { OA.pick(OA.root); OA.pick(F); OA.all.forEach(o => { if (o.v && o.up) [o.x, o.y] = OA.end(o); }); OA.paint(); const r = eval(layout); if (r.touch.length + r.cross.length + r.through.length) bad.push([F.n, r]); } return bad; }""", LAYOUT)
        say('every feature open: nothing crosses or touches', not bad, str(bad)[:300]); rest()
        word = J('N.n'); pg.fill('.bar input', word); pg.press('.bar input', 'Enter'); rest()
        say('search opens it', pg.inner_text('.info h2') == word and J('N.v'), pg.inner_text('.info h2'))
        pg.fill('.bar input', 'zzqqx'); say('no result says so', 'Nothing found' in pg.inner_text('.info')); pg.press('.bar input', 'Escape')
        say('escape closes', not pg.is_visible('.info'))
        s = J('OA.cam.s'); pg.click('.map', position={'x': 5, 'y': 5}); pg.mouse.wheel(0, -200); rest()
        say('the wheel zooms, in the chat too', J('OA.cam.s') > s, (s, J('OA.cam.s')))
        s = J('OA.cam.s'); pg.click('[aria-label="Zoom in"]'); rest(); say('so does the button', J('OA.cam.s') > s or s >= 2.2)
        pg.fill('.talk textarea', 'a map comment'); say('a comment line is on every map', J('OA.all.filter(o => o.c).length === 1 && document.querySelectorAll(".n.c").length === 1'))
        J('window.SENT = []; window.sendPrompt = t => SENT.push(t); 0'); pg.press('.talk textarea', 'Enter'); got = J('SENT.at(-1)') or (pg.input_value('.out textarea') if pg.query_selector('.out textarea') else '')
        say('a comment on a map goes out', 'a map comment' in got, got[:300])
        for scheme in ('light', 'dark'):
            pg.emulate_media(color_scheme=scheme)
            low = J(CONTRAST, ['--ink', '--soft', '--acc'])
            say(f'words stand out ({scheme})', low >= 4.5, low)
        say('no errors, no net', not errs, errs)
        br.close()
    return out


def use_test(job):
    """The status and the plan, as page and in the chat, at one width."""
    use, name, path, width, chat = job
    out, errs, tag = [], [], f'{use} {name} {"chat" if chat else "page"} {width}'
    say = lambda n, g, more='': out.append((f'{tag}: {n}', bool(g), more))
    with sync_playwright() as pw:
        br = pw.chromium.launch()
        pg = br.new_page(viewport={'width': width, 'height': 800})
        pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.on('console', lambda c: errs.append(c.text) if c.type == 'error' else None)
        pg.on('request', lambda r: errs.append('asks the net: ' + r.url) if not r.url.startswith(('file:', 'data:')) else None)
        J = pg.evaluate
        if chat:
            pg.add_init_script('window.SENT = []; window.sendPrompt = t => SENT.push(t);')
            pg.goto('about:blank')
            with open(path[:-5] + '-chat.html', encoding='utf-8') as f:
                pg.set_content('<!DOCTYPE html><body style="margin:0">' + f.read().replace('*/(function', '*/window.OA=(function'))
            J('window.SENT = window.SENT || []; window.sendPrompt = window.sendPrompt || (t => SENT.push(t)); 0')
        else:
            pg.goto('file:///' + path.replace('\\', '/'))
        rest = lambda: (pg.wait_for_function('!OA.busy', timeout=20000), pg.wait_for_timeout(120))
        rest()
        say('no text ran as code', J('window.BOOM === undefined') and not J('document.querySelector("#oa img, #oa script")'))
        if not chat:
            say('everything known stands below the map', J('document.querySelectorAll("#every details").length') == len(collect.PLACES) and J('document.querySelectorAll("#every article").length') == 3 and 'NOT READ: Robots' in pg.inner_text('#every-count') and '3 things' in pg.inner_text('#every-count'), pg.inner_text('#every-count'))
            pg.fill('#every input', 'PINEapple')
            try: pg.wait_for_function('document.querySelector("#every [role=status]").innerText === "1 found"', timeout=20000)
            except Exception: pass                                                                        # the next line says what stands there
            say('and can be searched', pg.inner_text('#every [role=status]') == '1 found' and J('[...document.querySelectorAll("#every article")].filter(a => a.checkVisibility()).length') == 1); pg.fill('#every input', ''); pg.wait_for_timeout(350); J('scrollTo(0, 0)')      # the map is under the mouse again
        say('answer is there from the start', J('document.querySelector(".info h2").textContent === OA.root.n && !document.querySelector(".info").hidden'))
        say('the comment line is in sight and names the whole', J('(() => { const t = document.querySelector(".talk").getBoundingClientRect(), m = document.querySelector(".map").getBoundingClientRect(); return t.top >= m.top && t.bottom <= m.bottom; })()') and pg.inner_text('.talk b').startswith('Your comment on: The whole '), pg.inner_text('.talk b'))
        J('OA.root.e.click()'); rest()
        s = J('OA.cam.s'); pg.mouse.move(40, 40); pg.mouse.wheel(0, 200); rest(); say('the wheel zooms, in the chat too', J('OA.cam.s') < s, (s, J('OA.cam.s'))); pg.click('.bar button:text-is("Whole map")'); rest()
        for t in J('[...document.querySelectorAll(".tabs button")].map(b => b.textContent)'):
            pg.click(f'.tabs button:text-is("{t}")'); say(f'group "{t}": it alone is open, no scroll bar', not J(TIGHT) and J('t => [...document.querySelectorAll(".info [data-g]")].every(e => e.hidden === (e.dataset.g !== t)) && !!document.querySelector(".info [data-g]:not([hidden])")', t), J(TIGHT))
        J('document.querySelectorAll(".tabs button")[0].click()'); say('the groups hold everything', J('document.querySelectorAll(".tabs button").length >= 3'))
        say('overview: no scroll bar', not J(TIGHT), J(TIGHT))
        r = J(LAYOUT)
        say('first view: nothing crosses or touches', not any(r.values()), r)
        say('first view shows all boxes', J("""(() => { const m = document.querySelector('.map').getBoundingClientRect(), b = document.querySelector('.bar').getBoundingClientRect(); return OA.all.filter(o => o.v).every(o => { const r = o.e.getBoundingClientRect(); return r.left >= m.left && r.right <= m.right && r.top >= m.top && r.bottom <= b.top; }); })()"""))
        bad = J("""async tight => { const bad = [], t = document.querySelector('.info'); for (const o of OA.all) { OA.pick(o); await new Promise(r => setTimeout(r)); const s = t.textContent, b = eval(tight); if (!s.includes(o.n) || o.t !== 'fn' && !s.includes(o.d) || o.t === 'fn' && !o.facts[0].slice(1).every(x => s.includes(x)) || /undefined|NaN|\\[object/.test(s.replaceAll('[object Object]</b>', '')) || b.length) bad.push([o.n, b]); t.querySelectorAll('details').forEach(d => d.open = true); const c = eval(tight); if (c.length) bad.push([o.n, 'unfolded', c]); } return bad.slice(0, 4); }""", TIGHT)
        say('every piece opens with its words, no scroll bar', not bad, bad)
        bad = J("""layout => { const bad = []; for (const F of OA.feats) { OA.pick(OA.root); OA.pick(F); OA.all.forEach(o => { if (o.v && o.up) [o.x, o.y] = OA.end(o); }); OA.paint(); const r = eval(layout); if (r.touch.length + r.cross.length + r.through.length) bad.push([F.n, r]); } return bad.slice(0, 3); }""", LAYOUT)
        say('every step open: nothing crosses or touches', not bad, bad); rest()
        J('document.querySelector(".info .close").click()'); rest()
        say('close goes back to the answer', J('document.querySelector(".info h2").textContent === OA.root.n'))
        if use == 'status':
            W = ['complete', 'on work', 'incomplete', 'missing', 'not checked']
            say('every box says its state', J('W => OA.all.filter(o => typeof o.s === "number").every(o => o.e.querySelector("small").textContent === W[o.s] && o.e.getAttribute("aria-label").includes(W[o.s]))', W))
            looks = J('() => Object.fromEntries(OA.all.filter(o => typeof o.s === "number").map(o => { const c = getComputedStyle(o.e.querySelector("i") || o.e), e = getComputedStyle(o.e), x = s => s.replace(/rgba?\\([^)]*\\)/g, "C"); return [o.s, [x(c.backgroundImage), ["rgba(0, 0, 0, 0)", getComputedStyle(document.getElementById("oa")).backgroundColor].includes(c.backgroundColor), c.borderStyle, e.borderStyle].join()]; }))')
            say('every state has its own shape, colour aside', len(set(looks.values())) == len(looks) and (name != 'full' or len(looks) == 5), looks)
            J('window.P = OA.root.kids.find(p => p.kids.length > 1); OA.pick(OA.root)'); rest()
            dots = J('P ? P.kids.map(o => [o.s, (c => [c.backgroundImage.replace(/rgba?\\([^)]*\\)/g, "C"), ["rgba(0, 0, 0, 0)", getComputedStyle(document.getElementById("oa")).backgroundColor].includes(c.backgroundColor), c.borderStyle, c.width].join())(getComputedStyle(o.e))]) : []')
            say('the dots of a closed part have the shapes too', len({x for _, x in dots}) == len({s for s, _ in dots}) and all(x.endswith('11px') for _, x in dots), dots)
            text = J('document.querySelector(".info").textContent')
            say('nothing of the old report is missing', all(w in text for w in ('Problems right now', 'Waits on you', 'Next steps', 'The goal, in your words', 'What it means', 'In numbers', 'Size and speed', 'The plan', 'Work running', 'Checks and robots', 'Code and copies', 'Accounts', 'Money spent', 'Risks', 'Your verdict')))
            pg.click('.go:text-is("I like it, proceed")')
            say('a button puts its words in the chat box' if chat else 'a file shows the words to copy', J('SENT.at(-1)') == 'I like it, proceed.' if chat else J('document.querySelector(".out textarea").value') == 'I like it, proceed.')
            J('OA.pick(OA.root)'); pg.fill('.talk textarea', 'make the sky darker'); pg.press('.talk textarea', 'Enter'); got = J('SENT.at(-1)') if chat else pg.input_value('.out textarea')
            say('a comment on a status goes out with the name of its box', 'make the sky darker' in got and J('OA.root.n') in got, got[:300])
        else:
            shut, word = J('document.querySelectorAll(".talk .go").length'), 'Send to chat' if chat else 'Copy for the chat'
            say('two buttons, no comment yet', shut == 2 and pg.inner_text('.go >> nth=0') == word, pg.inner_text('.go >> nth=0'))
            pg.click('.go >> nth=0'); say('no comment: nothing is sent', not J('document.querySelector(".out")') and (not chat or not J('SENT.length')))
            J('window.G = OA.root.kids[0]; window.F = G.kids[0]; window.N = F.kids[0]')
            for o, words in (('OA.root', 'whole'), ('G', 'first line\nsecond </script><img src=x onerror="BOOM=1"> line'), ('F', 'x' * 700 + ' long ' * 4000), ('N', 'on a detail')):
                J(f'OA.pick({o})'); pg.fill('.talk textarea', words); say('a comment of any length stays on the map', not J(TIGHT) and J('(() => { const t = document.querySelector(".talk").getBoundingClientRect(), m = document.querySelector(".map").getBoundingClientRect(); return t.top >= m.top && t.bottom <= m.bottom; })()'), J(TIGHT))
            J('OA.pick(G)'); pg.fill('.talk textarea', '   '); say('an emptied comment does not count', '(3)' in pg.inner_text('.go >> nth=0')); pg.fill('.talk textarea', 'first line\nsecond </script><img src=x onerror="BOOM=1"> line')
            pg.press('.talk textarea', 'Escape'); pg.click('.bar button:text-is("Whole map")'); rest()
            say('comments stay when the branch closes, and are counted', '(4)' in pg.inner_text('.go >> nth=0') and J('[OA.root, G, F, N].every(o => o.c) && document.querySelectorAll(".n.c").length === 4'))
            J('OA.pick(F)'); say('and stand in their box again', pg.input_value('.talk textarea').startswith('xxx'))
            pg.click('.go >> nth=0'); say('after sending: no scroll bar', not J(TIGHT), J(TIGHT))
            got = J('SENT.at(-1)') if chat else pg.input_value('.out textarea'); say('it says what to do next', 'the chat' in pg.inner_text('.talk small'), pg.inner_text('.talk small'))
            want = J('[OA.root, G, F, N].map((o, i) => (i + 1) + ". " + ["The whole plan", G.n, G.n + " > " + F.n, G.n + " > " + F.n + " > " + N.n][i] + ": " + o.c.trim().replace(/\\n/g, "\\n   "))')
            if chat: want = J('[OA.root, G, F, N].map((o, i) => "<!-- attach: " + ["The whole plan", G.n, G.n + " > " + F.n, G.n + " > " + F.n + " > " + N.n][i].replace(/\\s+/g, " ").replace(/\\||-->/g, " ") + " -->\\n> " + o.c.trim().replace(/\\n/g, "\\n> "))')      # each comment an attached quote, as the app writes one
            say('one text holds every piece name with its comment', all(w in got for w in want) and J('OA.root.n') in got, got[:300])
            if chat:
                was = J('G.c'); J('OA.pick(G)'); pg.fill('.talk textarea', 'one\n\n \n\n\ntwo --> | <!-- attach -->'); pg.press('.talk textarea', 'Enter'); one = J('SENT.at(-1)')
                say('empty lines are drawn together, and a mark in a comment ends no quote', '\n> one\n> \n> two --> | <!-- attach -->\n' in one and one.count('\n<!-- attach: ') == 4 and '\n\n\n' not in one, one[:400])
                pg.fill('.talk textarea', was)
            pg.click('.go:text-is("I approve this plan")'); got = J('SENT.at(-1)') if chat else pg.input_value('.out textarea')
            say('approve says so, tells what is open and takes the comments along', got.startswith('I approve this plan: "' + J('OA.root.n') + '".') and ('open point' in got) == ('open point' in J('OA.root.s')) and want[3] in got, got[:200])
            if not chat:
                say('the text is selected, so it can be copied', J('(a => a.readOnly && a.selectionEnd - a.selectionStart === a.value.length)(document.querySelector(".out textarea"))'))
                pg.wait_for_timeout(500); pg.reload(); rest(); say('comments are still there after opening it again', '(4)' in pg.inner_text('.go >> nth=0'))
            say('still no text ran as code', J('window.BOOM === undefined'))
        for scheme in ('light', 'dark'):
            pg.emulate_media(color_scheme=scheme); low = J(CONTRAST, ['--ink', '--soft', '--acc', '--ok', '--part', '--no'])
            say(f'words and shapes stand out ({scheme})', low >= 4.5, low)
        say('no errors, no net', not errs, errs[:3])
        br.close()
    return out


# ---- the data of a status and of a plan: what is wrong is refused by name
NASTY = '</script><img src=x onerror="BOOM=1"> | /*DATA*/null /*MORE*/null \\n ${BOOM=1} <!-- \u2028 \u4f60\u597d \U0001f600'
def one_step(n, state, **k):
    return {'name': n, 'does': 'Does ' + n + '.', 'state': state, **k}
S_FULL = {'name': 'Project ' + NASTY[:40], 'answer': {'pct': '~60', 'why': NASTY, 'size': 'medium', 'pace': 'Gain 3%'}, 'goal': {'words': NASTY, 'meaning': 'All.'}, 'frozen': '1 May', 'problems': ['It broke ' + NASTY], 'jobs': [{'name': f'job{i}', 'state': 'running', 'when': 'started 14:00'} for i in range(12)],
          'checks': [], 'copies': ['Main: safe'], 'risks': ['w' * 110], 'next': [{'name': 'Test', 'about': '30 min', 'ask': 'Test it ' + NASTY}], 'accounts': {'use': [{'name': 'A', 'percent': 35, 'resets': '18:00'}, {'name': 'B'}], 'money': '0', 'you': ['Look at it']},
          'parts': [{'name': 'Search', 'does': NASTY, 'pct': 40, 'perfect': 'Finds all', 'left': ['One thing'], 'waits': 'You', 'words': NASTY * 9, 'steps': [one_step('a ' + NASTY[:40], 'complete', proof='200 of 200'), one_step('b', 'on work', waits='You', done='It works'), one_step('c', 'incomplete', left=['x', 'y'], note='long ' * 900), one_step('d', 'missing'), one_step('e', 'not checked')]},
                    {'name': 'Alone', 'does': 'No steps.', 'state': 'complete', 'proof': ['seen'], 'steps': []}, {'name': 'Later', 'does': 'Not begun.', 'state': 'missing', 'steps': []}, {'name': 'Half', 'does': 'Half.', 'steps': [one_step('f', 'complete', proof='seen')]}]}
S_MIN = {'name': 'P', 'parts': [{'name': 'A', 'does': 'B', 'steps': []}]}
S_DONE = {'name': 'P', 'answer': {'pct': 100}, 'problems': [], 'parts': [{'name': 'A', 'does': 'B', 'pct': 100, 'steps': [one_step('s', 'complete', proof='seen')]}]}
S_HUGE = {'name': 'Huge', 'parts': [{'name': f'Part {i} ' + 'n' * 45, 'does': 'It. ' * 60, 'steps': [one_step(f'Step {i}.{j}', build.STATES[j % 5], proof='seen ' * 40, note='n ' * 5000) for j in range(13)]} for i in range(15)]}
def p_step(n, **k):
    return {'name': n, 'does': 'Does it. ' + NASTY, 'files': ['src/a.py', 'w' * 200], 'interfaces': ['run(name) > number'], 'data': [], 'fails': ['No net: it waits ' + NASTY], 'test': 'python test_page.py', 'done': 'ALL OK', 'open': [], 'chosen': []} | k
P_FULL = {'name': 'Plan ' + NASTY[:40], 'about': NASTY, 'goal': {'words': NASTY, 'meaning': 'All.'}, 'goals': [{'name': 'G1 ' + NASTY[:40], 'does': 'One. ' + NASTY, 'done': 'seen', 'steps': [p_step('s1 ' + NASTY[:30], open=['Which colour?'], chosen=['Blue']), p_step('s2')]}, {'name': 'G2', 'does': 'Two', 'steps': [p_step('s3')]}]}
P_MIN = {'name': 'P', 'about': 'A', 'goal': {'words': 'w', 'meaning': 'm'}, 'goals': [{'name': 'G', 'does': 'd', 'steps': [p_step('s')]}]}
P_HUGE = P_MIN | {'goals': [{'name': f'Goal {i}', 'does': 'It. ' * 60, 'steps': [p_step(f'Step {i}.{j}', files=[f'src/file{k}.py' for k in range(20)], open=['Which? ' * 30]) for j in range(12)]} for i in range(12)]}
tmp = tempfile.mkdtemp(prefix='oa-')


def answers(use, d, name='x.html'):
    try:
        return build.make(use, copy.deepcopy(d), os.path.join(tmp, name), FACTS)
    except SystemExit as e:
        return e


def refuses(use, d, word):
    said = []
    real, build.print = getattr(build, 'print', print), lambda *a: said.append(' '.join(map(str, a)))
    try:
        r = answers(use, d)
    finally:
        build.print = real
    return isinstance(r, SystemExit) and 'REFUSED' in str(r) and word in ' '.join(said) + str(r), said


def with_(d, path, v):
    d = copy.deepcopy(d); at = d
    for k in path[:-1]:
        at = at[k]
    if v is KeyError:
        del at[path[-1]]
    else:
        at[path[-1]] = v
    return d


st = ('parts', 0, 'steps', 0)
for word, d in [('is no state', with_(S_FULL, (*st, 'state'), 'perfect')), ('"state" is missing', with_(S_FULL, (*st, 'state'), KeyError)), ('complete without proof', with_(S_FULL, (*st, 'proof'), KeyError)), ('complete without proof', with_(S_FULL, (*st, 'proof'), ['?'])),
                ('complete without proof', with_(S_FULL, ('parts', 1, 'proof'), KeyError)), ('its step "b', with_(S_FULL, ('parts', 0, 'state'), 'complete')), ('"name" is missing', with_(S_FULL, (*st, 'name'), KeyError)), ('"name" is missing', with_(S_FULL, ('name',), '')),
                ('"does" is missing', with_(S_FULL, (*st, 'does'), None)), ('"parts" is missing', {'name': 'x'}), ('there is no part', {'name': 'x', 'parts': []}), ('must be a list', with_(S_FULL, ('parts',), {})), ('"stat" is not known', with_(S_FULL, (*st, 'stat'), 'x')),
                ('no percent', with_(S_FULL, ('answer', 'pct'), 140)), ('no percent', with_(S_FULL, ('answer', 'pct'), 'much')), ('no percent', with_(S_FULL, ('answer', 'pct'), True)), ('not every part', with_(S_FULL, ('answer', 'pct'), 100)), ('100 percent, but', with_(S_FULL, ('parts', 0, 'pct'), 100)),
                ('is there twice', with_(S_FULL, ('parts', 1, 'name'), 'search')), ('Say it shorter', with_(S_FULL, ('answer', 'why'), 'x' * 301)), ('must be text', with_(S_FULL, ('goal', 'words'), ['x'])), ('group with names', with_(S_FULL, ('goal',), 'x')), ('group with names', [])]:
    good, said = refuses('status', d, word); ok(f'status refuses: {word}', good, said)
for k in ('files', 'interfaces', 'data', 'fails', 'test', 'done', 'open', 'chosen', 'does', 'name'):
    good, said = refuses('plan', with_(P_FULL, ('goals', 0, 'steps', 0, k), KeyError), f'"{k}" is missing'); ok(f'plan refuses: no {k}', good, said)
for word, d in [('there is no goal', with_(P_FULL, ('goals',), [])), ('has no step', with_(P_FULL, ('goals', 0, 'steps'), [])), ('is empty', with_(P_FULL, ('goals', 0, 'steps', 0, 'files'), ['']))]:
    good, said = refuses('plan', d, word); ok(f'plan refuses: {word}', good, said)
ok('done only when all is proved', 'Yes, done, 100%' in str(answers('status', S_DONE)))
for name, d in [('problems not checked', with_(S_DONE, ('problems',), KeyError)), ('a problem', with_(S_DONE, ('problems',), ['x'])), ('no percent', with_(S_DONE, ('answer',), {})), ('99.9 percent', with_(S_DONE, ('answer', 'pct'), 99.9)), ('a guess', with_(S_DONE, ('answer', 'pct'), '~100'))]:
    ok('not done: ' + name, 'Not yet' in str(answers('status', d)), answers('status', d))

# ---- status.py on a made-up home: what the programs know, what is missing, what Claude adds
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'pstatus'))
import status
from pathlib import Path
home, now = Path(tmp) / 'home', datetime.datetime(2026, 5, 1, 12, 0)
d, closed = status.gather('S', {}, now, (), home)
ok('missing sources say not checked', d['parts'] == [] and d['accounts']['use'] is None and 'jobs' not in d and 'could not be read' in d['made'], d)
for x in ('logger', 'jobs', 'claude-switch'):
    (home / x).mkdir(parents=True)
(home / 'jobs/jobs.py').write_text('print("run1                     running                            goal 1    started 2026-05-01 11:00:00  x goal 9\\nrun2                     queued (PC 3% busy)                goal 7    started 2026-05-01 11:00:00  y\\nrun3                     lost (the PC was off, or its runner was ended) goal 1    started 2026-04-28 11:00:00  z\\nrun4                     done                               goal 7    started 2026-04-28 11:00:00  z")')
(home / 'claude-switch/usage.json').write_text(json.dumps({'A': {'hourly': {'percent': 100, 'resets_at': '2026-05-01T11:00', 'seen': '2026-05-01T10:00:00'}, 'weekly': {'percent': 40, 'resets_at': '2026-05-03T11:00', 'seen': '2026-05-01T11:50:00'}}}))
c = sqlite3.connect(home / 'logger/logger.db')
c.executescript('CREATE TABLE goals (id INTEGER PRIMARY KEY, at REAL, session TEXT, project TEXT, words TEXT, meaning TEXT, done REAL, by TEXT); CREATE TABLE state (kind TEXT, key TEXT, value TEXT, at REAL, session TEXT, account TEXT); CREATE TABLE logs (id INTEGER PRIMARY KEY, at REAL, session TEXT, project TEXT, title TEXT, body TEXT, tags TEXT, folded INTEGER);')
c.executemany('INSERT INTO goals VALUES (?,0,?,?,?,?,?,NULL)', [(1, 'S', str(home), 'make it "good" </script>', 'It is good', None), (2, 'S', str(home), 'old one', 'SET ASIDE, not reached', now.timestamp() - 9), (3, 'T', '', 'of another chat', 'm', None), (11, 'S', str(home), 'eleven', 'm', None)])
c.executemany('INSERT INTO state VALUES (?,?,?,0,NULL,NULL)', [('todo', 'goal 1/2-build-it', 'Build it; done when: test passes; waits: run1'), ('todo', 'goal 1/3-look', 'Look (x). Done when: seen | KEEPER note waits: a | waits: owner.'), ('todo', 'goal 11/1-z', 'Z; done when: q; waits: none'), ('todo', 'goal 3/x', 'no'), ('plan', 'P/frozen', 'goals 1,2; frozen 1 May'), ('plan', 'P/category', 'small')])
c.executemany('INSERT INTO logs VALUES (?,0,NULL,NULL,?,NULL,NULL,NULL)', [(5, 'Keeper closed goal 1/1-first and 11/0-a: note'), (6, 'Goal 1: closed 9-nine'), (7, 'Keeper closed goal 1/3-look')])
c.commit(); c.close()
d, closed = status.gather('S', {}, now, (), home)
steps = {s['key']: s for p in d['parts'] for s in p['steps']}
ok('goals and steps of this chat only', [p['key'] for p in d['parts']] == ['1', '11'] and set(steps) == {'1/1-first', '1/2-build-it', '1/3-look', '11/1-z', '11/0-a'}, steps.keys())
ok('states: job runs, open, closed with a note', [steps[k]['state'] for k in ('1/2-build-it', '1/3-look', '1/1-first', '11/1-z')] == ['on work', 'incomplete', 'complete', 'incomplete'])
ok('what, done when and waits are read', steps['1/2-build-it']['does'] == 'Build it' and steps['1/2-build-it']['done'] == 'test passes' and steps['1/3-look'].get('waits') == 'You' and steps['1/3-look']['done'] == 'seen' and 'waits' not in steps['11/1-z'], steps)
ok('a closed goal is not called complete', [x['name'] for x in d['closed']] == ['Goal 2: old one'] and 'SET ASIDE' in d['closed'][0]['about'])
ok('an old limit is not told as news', 'percent' not in d['accounts']['use'][0] and d['accounts']['use'][1]['percent'] == 40, d['accounts'])
ok('jobs: own ones named, others counted, ended ones left out', [x if isinstance(x, str) else x['name'] for x in d['jobs']] == ['run1', '1 more of other chats'], d['jobs'])
ok('size and frozen plan', d['answer']['size'] == 'small' and 'frozen 1 May' in d['frozen'])
def merged(more, old={}, db=True):
    named = {k for k in more.get('goals', {})}
    d, closed = status.gather('S', old, now, named, home); bad = []; status.merge(d, copy.deepcopy(more), closed, bad)
    return d, bad
MORE = {'answer': {'pct': 50}, 'problems': [], 'you': ['x'], 'money': '0', 'goals': {'1': {'name': 'First'}, '2': {'state': 'complete', 'proof': ['seen']}}, 'steps': {'1/2-build-it': {'name': 'Building', 'state': 'complete', 'proof': ['ran']}, '1/9-new': {'name': 'New', 'does': 'n', 'state': 'missing'}}, 'copies': ['c'], 'parts': [{'name': 'Extra', 'does': 'e', 'steps': []}]}
d, bad = merged(MORE)
ok('what Claude adds is put in', not bad and [p['name'] for p in d['parts']][:2] == ['First', 'Goal 2: old one'] and d['parts'][-1]['name'] == 'Extra' and d['answer'] == {'size': 'small', 'pct': '50'} and d['copies'][-1] == {'name': 'c'}, (bad, d))
good = {k: v for k, v in d.items() if v is not None}
ok('and builds', 'OK: Not yet, 50%' in str(answers('status', good)), answers('status', good))
for word, m in [('no such goal', {'goals': {'77': {}}}), ('no such step', {'steps': {'1/nope': {'state': 'complete'}}}), ('is no state', {'steps': {'1/3-look': {'state': 'done'}}}), ('not known', {'problem': []}), ('must be a group', {'steps': {'1/3-look': 'x'}})]:
    ok(f'more is refused: {word}', any(word in b for b in merged(m)[1]), merged(m)[1])
c = sqlite3.connect(home / 'logger/logger.db'); c.execute("DELETE FROM state WHERE key IN ('goal 1/2-build-it', 'goal 11/1-z')"); c.commit(); c.close()
d, bad = merged({}, good); steps = {s['key']: s for p in d['parts'] for s in p['steps'] if s.get('key')}
ok('a proved step stays when it leaves the notebook, its name too', steps['1/2-build-it']['state'] == 'complete' and steps['1/2-build-it']['proof'] == ['ran'] and steps['1/2-build-it']['name'] == 'Building' and d['parts'][0]['name'] == 'First')
ok('another one becomes not checked', steps['11/1-z']['state'] == 'not checked' and 'dropped' in steps['11/1-z']['left'][0])
r = subprocess.run([sys.executable, os.path.join(HERE, '..', 'pstatus', 'status.py'), os.path.join(tmp, 'none.html'), '--session', 'nobody'], capture_output=True, text=True, encoding='utf-8')
ok('a chat without a goal is told what to give', r.returncode and 'no goal' in r.stderr and not os.path.exists(os.path.join(tmp, 'none.html')), r.stderr)
r = subprocess.run([sys.executable, os.path.join(HERE, '..', 'pstatus', 'status.py'), os.path.join(tmp, 'given.html'), '-', '--session', 'nobody'], input=json.dumps(S_MIN | {'name': '\u4f60'}), capture_output=True, text=True, encoding='utf-8')
ok('or takes the parts it gets', r.returncode == 0 and os.path.exists(os.path.join(tmp, 'given-chat.html')), r.stderr + r.stdout)

uses = []
for use, name, d in [('status', 'full', S_FULL), ('status', 'min', S_MIN), ('status', 'done', S_DONE), ('status', 'huge', S_HUGE), ('plan', 'full', P_FULL), ('plan', 'min', P_MIN), ('plan', 'huge', P_HUGE)]:
    said = answers(use, d, f'{use}-{name}.html'); ok(f'{use} {name} is made', isinstance(said, str), said)
    if isinstance(said, str):
        path = os.path.join(tmp, f'{use}-{name}.html')
        uses += [(use, name, path, w, chat) for w in ((390, 680, 846, 1280) if name == 'full' else (390, 1280) if name != 'huge' else (846,)) for chat in (0, 1)]
small_chat = small[:-5] + '-chat.html'
jobs = [(small, (1280, 800), 0), (small_chat, (390, 780), 1)]
for p in map(os.path.abspath, sys.argv[1:]):
    jobs += [(p, v, 0) for v in ((1280, 800), (846, 935), (390, 780))] + [(p[:-5] + '-chat.html', (680, 900), 1)]
def guard(f):
    """A page that hangs or breaks is one named failure, not the end of the test."""
    def run(job):
        for again in (True, False):
            try:
                return f(job)
            except Exception as e:
                if again and 'Target crashed' in str(e):                  # the test browser itself broke down (seen three times on a full PC, never twice in a row): once more, and then it counts
                    print(f'{job}: the browser broke down, tried once more', flush=True)
                    continue
                return [(f'{job}: the test itself', False, str(e)[:600])]
    return run


with ThreadPoolExecutor(4) as pool:
    for out in [*pool.map(guard(page_test), jobs), *pool.map(guard(use_test), uses)]:
        for one in out:
            ok(*one)
shutil.rmtree(tmp)
os.remove(small_chat)
os.remove(small)
print('ALL OK' if not fails else f'{len(fails)} FAILED')
sys.exit(bool(fails))
