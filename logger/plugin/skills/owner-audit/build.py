"""One page engine (map.html), three uses. Wrong data is refused, by name. Each use writes OUT.html and the small OUT-chat.html (for show_widget).
FACTS.json = everything known about the project (collect.py). The page shows all of it below the map, and is refused while one thing is missing.
python build.py INVENTORY.json MAP.md OUT.html FACTS.json      the audit map, checked against the scan
python build.py INVENTORY.json MAP.md --report      the start of the status data, made from the same map
python build.py status DATA.json OUT.html FACTS.json           how far a project is (skill pstatus; data shape: STATUS below)
python build.py plan DATA.json OUT.html FACTS.json             a plan to look at (skill planmode; data shape: PLAN below)"""
import html, json, os, re, shutil, subprocess, sys, tempfile
from fnmatch import fnmatchcase

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import collect
sys.path.insert(1, str(collect.HOME / 'hooks'))
try:
    import say
except ImportError:
    say = None      # the skill alone, without Claude+: English
NAMED = re.compile(r'(?:Commands?|Options?|Skills?|Names?|Buttons?|Tools?|Pages?|Kind|Answers|Hooks?)\s*:\s*(.+?)(?:\.\s|\.?$|\))', re.I)
MUST = {'command', 'option', 'skill', 'agent', 'tool', 'page', 'robot', 'button'}
FIELDS = ('use', 'when', 'limit', 'state')


def parse(text):
    m = {'project': '', 'about': '', 'version': '', 'ignore': [], 'parts': []}
    part = feat = None
    bad = []
    for no, raw in enumerate(text.lstrip('\ufeff').splitlines(), 1):
        s = raw.strip()
        if not s:
            continue
        key, _, val = s.partition(':')
        key, val = key.strip().lower(), val.strip()
        if s.startswith('## '):
            if part is None:
                bad.append(f'line {no}: a feature before the first part')
                continue
            feat = {'n': s[3:].strip(), 'd': '', 'from': [], 'link': [], 'fn': [], 'use': '', 'when': '', 'limit': '', 'state': '', 'line': no}
            part['f'].append(feat)
        elif s.startswith('# '):
            part, feat = {'n': s[2:].strip(), 'd': '', 'f': []}, None
            m['parts'].append(part)
        elif s.startswith('- ') and feat is not None:
            n, sep, d = s[2:].partition(':')
            if not sep or not d.strip():
                bad.append(f'line {no}: a function needs "- name: what it does"')
            feat['fn'].append({'n': n.strip(), 'd': d.strip()})
        elif part is None and key in ('project', 'about', 'version'):
            m[key] = val
        elif part is None and key == 'ignore':
            glob, sep, why = val.partition(' = ')
            if not sep:
                bad.append(f'line {no}: ignore needs "file = reason"')
            m['ignore'].append((glob.strip(), why.strip()))
        elif feat is not None and key == 'from':
            feat['from'] += [x.strip() for x in val.split(',') if x.strip()]
        elif feat is not None and key == 'link':
            to, sep, why = val.partition(' = ')
            if not sep:
                bad.append(f'line {no}: link needs "feature = why"')
            feat['link'].append([to.strip(), why.strip()])
        elif feat is not None and key in FIELDS and val:
            feat[key] = val
        elif feat is not None and not feat['d']:
            feat['d'] = s
        elif part is not None and feat is None and not part['d']:
            part['d'] = s
        else:
            bad.append(f'line {no}: not understood: {s[:70]}')
    return m, bad


def match(path, glob):
    return fnmatchcase(path, glob) or (glob.startswith('*/') and fnmatchcase(path, glob[2:]))


def words(feat):
    """The names a feature says out loud, after "Command:", "Skill:" and so on; and its whole text for longer names."""
    text = ' '.join([feat['d'], *(feat[k] for k in FIELDS), *(f"{x['n']}: {x['d']}" for x in feat['fn'])])
    said = ' '.join(NAMED.findall(text)) + ' ' + ' '.join(re.findall(r'[\w-]+\.\w+ [\w -]+', text))
    return text, said


def says(sign, feat):
    text, said = words(feat)
    name = sign['name']
    where = text if len(name) > 8 or sign['kind'] in ('button', 'robot') else said
    return bool(re.search(r'(?<![\w-])' + re.escape(name) + r'(?![\w-])', where, re.I))


def check(inv, m):
    bad, files = [], {f['path']: f for f in inv['files']}
    feats = [f for p in m['parts'] for f in p['f']]
    names = [f['n'].lower() for f in feats]
    if not feats:
        bad.append('the map has no feature')
    if not m['project']:
        bad.append('the map has no "project:" line')
    bad += [f'two features are called "{n}"' for n in sorted({n for n in names if names.count(n) > 1})]
    claimed, claimed_signs = {}, set()
    for p in m['parts']:
        if not p['f']:
            bad.append(f'part "{p["n"]}" has no feature')
        for f in p['f']:
            at = f'"{f["n"]}" (line {f["line"]})'
            if not f['d']:
                bad.append(f'{at}: no sentence that says what it does')
            if not f['fn']:
                bad.append(f'{at}: no functions')
            if not f['from']:
                bad.append(f'{at}: no proof, add a "from:" line')
            seen = [x['n'].lower() for x in f['fn']]
            bad += [f'{at}: function "{n}" is there twice' for n in sorted({n for n in seen if seen.count(n) > 1})]
            for to, _ in f['link']:
                if to.lower() not in names or to.lower() == f['n'].lower():
                    bad.append(f'{at}: link to "{to}", which is no other feature')
            f['files'] = []
            for src in f['from']:
                glob, _, sign = src.partition('#')
                hits = [x for x in files if match(x, glob)]
                if not hits:
                    bad.append(f'{at}: proof "{glob}" does not exist in the project')
                for h in hits:
                    if glob != h and any(match(h, g) for g, _ in m['ignore']):
                        continue            # a file named by itself beats an ignore line, a pattern does not
                    claimed.setdefault(h, []).append(f)
                    if h not in f['files']:
                        f['files'].append(h)
                    if sign and sign not in [s['name'] for s in files[h]['signs']]:
                        bad.append(f'{at}: "{sign}" was not found in {h}')
                    if sign:
                        claimed_signs.add((h, sign))
    ignored = {}
    for glob, why in m['ignore']:
        g, _, sign = glob.partition('#')
        hits = [x for x in files if match(x, g) and (not sign or sign in [s['name'] for s in files[x]['signs']])]
        if not hits:
            bad.append(f'ignore "{glob}" fits nothing')
        for h in hits:
            if sign:
                claimed_signs.add((h, sign))
            elif h not in claimed:
                ignored[h] = why
    base = {os.path.basename(p): p for p in claimed}
    for p, f in files.items():              # a hook belongs to the feature that owns its program
        for s in f['signs'] if p not in ignored else ():
            if s['kind'] == 'hook':
                home = base.get(s['name'].split(': ', 1)[-1])
                if home:
                    for o in claimed[home]:
                        o.setdefault('hooks', []).append([s['name'].split(':')[0], s['text']])
                else:
                    bad.append(f'HOOK of no feature: {s["name"]} in {p}')
    bad += [f'FILE without a place: {p}' for p in files if p not in claimed and p not in ignored]
    count = 0
    for p, owners in claimed.items():
        for s in files[p]['signs']:
            if s['kind'] in MUST:
                count += 1
                if (p, s['name']) not in claimed_signs and not any(says(s, f) for f in owners):
                    bad.append(f'ABILITY not named: {s["kind"]} "{s["name"]}" in {p}:{s["line"]} {s["text"][:80]}')
    return bad, ignored, count


def data(inv, m, ignored, count, facts):
    top = os.path.basename(inv['root']) + '/'
    saves = [([*(x.get('files') or [])], x['when'], x['title']) for x in facts['places']['saves']['items']]
    files, out = {f['path']: f for f in inv['files']}, []
    index = {f['n'].lower(): (i, j) for i, p in enumerate(m['parts']) for j, f in enumerate(p['f'])}
    for p in m['parts']:
        fs = []
        for f in p['f']:
            fns = []
            for x in f['fn']:
                one = {'d': '', 'fn': [x], **{k: '' for k in FIELDS}}
                proof = [[s['kind'], s['name'], h, s['line'], s['text']] for h in f['files'] for s in files[h]['signs'] if s['kind'] in MUST and says(s, one)]
                named = {(x[2], x[1]) for x in proof if x[0] == 'command'}
                extra = [[s['name'], s['text']] for h in f['files'] for s in files[h]['signs'] if s['kind'].startswith('option of ') and (h, s['kind'][10:]) in named]
                fns.append({'n': x['n'], 'd': x['d'], 'proof': proof[:12], 'extra': extra})
            seen = sorted({(a, b) for a, b in f.get('hooks', [])})
            fs.append({k: f[k] for k in ('n', 'd', *FIELDS)} | {'fn': fns, 'hooks': seen, 'files': [[h, files[h]['about'], files[h]['status']] for h in f['files']],
                      'saves': [[t, w] for fl, w, t in saves if {x.removeprefix(top) for x in fl} & set(f['files'])],
                      'link': [[*index[t.lower()], why] for t, why in f['link']]})
        out.append({'n': p['n'], 'd': p['d'], 'f': fs})
    return {'project': m['project'], 'about': m['about'], 'version': m['version'], 'parts': out, 'files': len(files), 'signs': count,
            'ignored': sorted(ignored.items()), 'skipped': sorted(inv['skipped'].items()),
            'closed': [[f['path'], f['why']] for f in inv['files'] if f['status'] in ('secret', 'failed', 'packed')]}


def cut(x, most):
    x = ' '.join(str(x).split())
    return x if len(x) <= most else x[:most - 1].rsplit(' ', 1)[0].rstrip(' ,;:.') + '…'


def report(d):
    """The status data that an audit can prove. Every step stays "not checked" until somebody looked at it."""
    return {'name': cut(d['project'], NAME), 'goal': {'meaning': cut(d['about'], TEXT)}, 'parts': [
        {'name': cut(p['n'], NAME), 'does': cut(p['d'] or p['n'], TEXT), 'steps': [
            {'name': cut(f['n'], NAME), 'does': cut(f['d'], TEXT), 'state': 'not checked', 'left': [cut(f['limit'], TEXT)] if f['limit'] else []} for f in p['f']]} for p in d['parts']]}


# ---- status and plan: the shape of the data. "!" = must be there. A key left out of a status = "Not checked", an empty list = "None".
NAME, TEXT, LONG, CHAT = 60, 300, 20000, 20000
STATES = ['complete', 'on work', 'incomplete', 'missing', 'not checked']
ITEM = {'name!': NAME * 2, 'about': TEXT, 'state': NAME, 'when': NAME, 'ask': TEXT, 'button': NAME}
STEP = {'name!': NAME, 'does!': TEXT, 'state!': STATES, 'proof': [TEXT], 'done': TEXT, 'left': [TEXT], 'waits': TEXT, 'note': LONG, 'key': NAME * 2}
STATUS = {'name!': NAME, 'answer': {'pct': 'pct', 'why': TEXT, 'size': NAME, 'pace': TEXT}, 'goal': {'words': LONG, 'meaning': TEXT},
          'parts!': [{'name!': NAME, 'does!': TEXT, 'words': LONG, 'state': STATES, 'pct': 'pct', 'perfect': TEXT, 'proof': [TEXT], 'left': [TEXT], 'waits': TEXT, 'steps!': [STEP], 'key': NAME}],
          'frozen': TEXT, 'problems': [ITEM], 'jobs': [ITEM], 'checks': [ITEM], 'copies': [ITEM], 'risks': [ITEM], 'next': [ITEM], 'closed': [ITEM],
          'accounts': {'use': [{'name!': NAME, 'percent': 'pct', 'resets': NAME, 'seen': NAME}], 'money': NAME, 'you': [ITEM]}, 'made': TEXT, 'session': NAME}
FACTS = [('files', 'Files'), ('interfaces', 'Interfaces'), ('data', 'Data'), ('fails', 'What can go wrong'), ('test', 'Test'), ('done', 'Done when'), ('open', 'Open points'), ('chosen', 'Chosen for you')]
PLAN = {'name!': NAME, 'about!': TEXT, 'goal!': {'words!': LONG, 'meaning!': TEXT}, 'goals!': [{'name!': NAME, 'does!': TEXT, 'done': TEXT, 'steps!': [
    {'name!': NAME, 'does!': TEXT, 'files!': [TEXT], 'interfaces!': [TEXT], 'data!': [TEXT], 'fails!': [TEXT], 'test!': TEXT, 'done!': TEXT, 'open!': [TEXT], 'chosen!': [TEXT]}]}],
    'open': [TEXT], 'chosen': [TEXT]}


def fits(v, shape, at, bad):
    """Checks one value against its shape and gives it back clean; every fault is written down with its place."""
    if isinstance(shape, dict):
        if isinstance(v, str) and shape is ITEM:
            v = {'name': v}
        if not isinstance(v, dict):
            return bad.append(f'{at}: must be a group with names, like {{"name": ...}}') or {}
        keys = {k.rstrip('!'): k for k in shape}
        bad += [f'{at}: "{k}" is not known here (known: {", ".join(keys)})' for k in v if k not in keys]
        bad += [f'{at}: "{k}" is missing' for k, full in keys.items() if full != k and v.get(k) in (None, '')]
        name = lambda k: at + ' > ' + k if at else k
        return {k: fits(x, shape[keys[k]], name(k), bad) for k, x in v.items() if k in keys and x is not None}
    if shape is STATES:
        if v not in STATES:
            bad.append(f'{at}: "{v}" is no state (known: {", ".join(STATES)})')
        return v
    if isinstance(shape, list):
        v = [v] if isinstance(v, str) and v and shape == [TEXT] else v
        if not isinstance(v, list):
            return bad.append(f'{at}: must be a list') or []
        named = lambda i, x: f'{at} > {i + 1}' + (f' "{x["name"]}"' if isinstance(x, dict) and isinstance(x.get('name'), str) else '')
        out = [fits(x, shape[0], named(i, x), bad) for i, x in enumerate(v)]
        if isinstance(shape[0], dict) and shape[0] is not ITEM:
            seen = [str(x.get('name')).lower() for x in out if x.get('name')]
            bad += [f'{at}: "{n}" is there twice' for n in sorted({n for n in seen if seen.count(n) > 1})]
        return out
    if shape == 'pct':
        s = str(v).rstrip('%')
        if isinstance(v, bool) or not re.fullmatch(r'~?\d{1,3}(\.\d+)?', s) or float(s.strip('~')) > 100:
            bad.append(f'{at}: "{v}" is no percent from 0 to 100 (not known = leave it out)')
            return '0'
        near = float(s.strip('~'))
        return ('~' if '~' in s else '') + str(min(round(near), 99 if near < 100 else 100))
    if isinstance(v, bool) or not isinstance(v, (str, int, float)):
        return bad.append(f'{at}: must be text') or ''
    v = str(v).strip()
    if not v:
        bad.append(f'{at}: is empty (leave it out, or say what it is)')
    if len(v) > shape:
        bad.append(f'{at}: {len(v)} letters, at most {shape}. Say it shorter')
    return v


def judge(d, bad):
    """The done rule. A part follows from its steps, and nothing is complete without proof."""
    empty = {'?', '-', 'none', 'nothing', 'not checked', 'unknown', 'todo', 'n/a'}
    proved = lambda x: any(p.strip(' .').lower() not in empty for p in x.get('proof', []))
    for p in d['parts']:
        at, st = f'part "{p.get("name")}"', [s.get('state') for s in p.get('steps', [])]
        for s in p.get('steps', []):
            if s.get('state') == 'complete' and not proved(s):
                bad.append(f'{at} > step "{s.get("name")}": complete without proof')
        if p.get('state') == 'complete':
            bad += [f'{at}: complete, but its step "{s.get("name")}" is {s.get("state")}' for s in p['steps'] if s.get('state') != 'complete']
            if not proved(p) and not st:
                bad.append(f'{at}: complete without proof')
        if 'state' not in p:
            p['state'] = ('not checked' if not st else st[0] if len(set(st)) == 1 else 'on work' if 'on work' in st else 'not checked' if set(st) <= {'complete', 'not checked'} else 'incomplete')
        if p['state'] != 'complete' and p.get('pct') in ('100', '~100'):
            bad.append(f'{at}: 100 percent, but it is {p["state"]}')
    if not d['parts']:
        bad.append('parts: there is no part')
    ready = bool(d['parts']) and all(p['state'] == 'complete' for p in d['parts'])
    pct = d.get('answer', {}).get('pct')
    if pct in ('100', '~100') and not ready:
        bad.append('answer > pct: 100 percent, but not every part is complete')
    return ready and pct == '100' and d.get('problems') == []


def line(x, button='Do this'):
    text = '. '.join(x[k].rstrip('.') for k in ('state', 'about', 'when') if x.get(k))
    return [x['name'], text, None, x['ask'], x.get('button', button)] if x.get('ask') else [x['name'], text] if text else x['name']


def tree(d, every, most=0):
    """Status data as the engine wants it. most = longest text (for the chat: shorter texts, no long notes; it says so)."""
    full = not most
    if most:
        short = lambda v: cut(v, most) if isinstance(v, str) else [short(x) for x in v] if isinstance(v, list) else {k: x if k in ('ask', 'note') else short(x) for k, x in v.items()} if isinstance(v, dict) else v
        less = short(d)
        d = less if less == d else less | {'made': (less.get('made', '') + ' Long texts are cut here, the page has everything.').strip()}
    known = lambda v, f=lambda x: x: ['Not checked'] if v is None else [f(x) for x in v] or ['None']
    one = lambda v, f=str: ['Not checked'] if v is None else [f(v)]
    a, g, acc = d.get('answer', {}), d.get('goal', {}), d.get('accounts', {})
    pct = lambda x: x['pct'] + '%' if x.get('pct') else ''
    steps = [s for p in d['parts'] for s in p['steps'] or [p]]
    count = {s: sum(x['state'] == s for x in steps) for s in STATES}
    facts = lambda s: [[t, *v] for t, v in (('Proof', s.get('proof')), ('Done when', [s['done']] if s.get('done') else None), ('Left to do', s.get('left')), ('Waits on', [s['waits']] if s.get('waits') else None),
                                            ('+Full note', [s['note']] if full and s.get('note') else None)) if v]
    told = [[i['title'], '. '.join(x for x in (collect.PLACES[k], i['when'], cut(i['text'], TEXT)) if x), i.get('goals', ())] for k, v in every['places'].items() if k not in ('goals', 'steps') for i in v['items']] if full else []
    def about(p):
        have = [(t, v) for t, v in (('How far', [pct(p)] if pct(p) else None), ('Perfect means', [p['perfect']] if p.get('perfect') else None), ('Proof', p.get('proof')), ('Left to do', p.get('left')),
                                    ('Waits on', [p['waits']] if p.get('waits') else None), ('Your words', [p['words']] if full and p.get('words') else None),
                                    ('+Everything that names this goal', [x[:2] for x in told if p.get('key', '').isdigit() and int(p['key']) in x[2]] or None))]
        unknown = [t for t, v in have if v is None and t != 'Your words' and t[0] != '+' and not (p['steps'] and t in ('Proof', 'Left to do'))]      # proof and work left are told by its steps
        return [[t, *(v or ['None'])] for t, v in have if v is not None] + ([['Not checked', ', '.join(unknown)]] if unknown else [])
    parts = [[p['name'], p['does'], STATES.index(p['state']), about(p), [[s['name'], s['does'], STATES.index(s['state']), facts(s)] for s in p['steps']]] for p in d['parts']]
    use = known(acc.get('use'), lambda u: [u['name'], ', '.join(x for x in (u['percent'] + '% used' if u.get('percent') else 'not checked', 'resets ' + u['resets'] if u.get('resets') else '', 'read ' + u['seen'] if u.get('seen') else '') if x)])
    x = [['For you|Problems right now', *known(d.get('problems'), line)], ['For you|Waits on you', *known(acc.get('you'), line)], ['For you|Next steps', *known(d.get('next'), line)],
         ['The goal|The goal, in your words', g.get('words') or ('Each part holds your words.' if any(p.get('words') for p in d['parts']) else 'Not checked')], ['The goal|What it means', *one(g.get('meaning'))],
         ['The goal|In numbers', *([f'{n} {s}', '', STATES.index(s)] for s, n in count.items() if n or s != 'not checked')],
         ['The goal|Size and speed', ['Size', a.get('size') or 'Not set yet'], ['Speed', a.get('pace') or 'Not checked']], ['The goal|The plan', *one(d.get('frozen'))],
         ['Work|Work running', *known(d.get('jobs'), line)], ['Work|Checks and robots', *known(d.get('checks'), line)], ['Work|Code and copies', *known(d.get('copies'), line)],
         ['Limits|Accounts', *use], ['Limits|Money spent', *one(acc.get('money'))], ['Limits|Risks', *known(d.get('risks'), line)]]
    if d.get('closed'):
        x.append(['More|Closed goals', *map(line, d['closed'])])
    x.insert(3, ['For you|Your verdict', ['', '', None, 'I like it, proceed.', 'I like it, proceed'], ['', '', None, 'Keeper, update the plan: ', 'Change the plan']])
    x.append(['Everything|Found and shown', *collect.lines(every)])
    if d.get('made'):
        x.append(['More|Where this comes from', d['made']])
    say = 'Yes, done' if d['done'] else 'Not yet'
    return {'n': d['name'], 'd': a.get('why') or f'{count["complete"]} of {len(steps)} steps are complete.', 's': say + (', ' + pct(a) if pct(a) else ', percent not checked'), 'u': ['part', 'step', 'detail'], 'x': x, 'p': parts}


def plan(d, facts):
    """Plan data as the engine wants it."""
    listed = lambda v: [v] if isinstance(v, str) else v or ['None']
    dots = lambda n: f'{n} open point' + ('' if n == 1 else 's') if n else 'ready'
    both = lambda k: [*d.get(k, []), *([s['name'], x] for g in d['goals'] for s in g['steps'] for x in s[k])]
    n = len(both('open'))
    return {'n': d['name'], 'd': d['about'], 's': dots(n), 'u': ['goal', 'step', 'detail'],
           'x': [['For you|Open points', *(both('open') or ['None'])], ['For you|Chosen for you', *(both('chosen') or ['None'])], ['The goal|The goal, in your words', d['goal']['words']], ['The goal|What it means', d['goal']['meaning']], ['Everything|What the plan knows of', *collect.lines(facts)]],
           'p': [[g['name'], g['does'], dots(sum(len(s['open']) for s in g['steps'])), [['Done when', g['done']]] if g.get('done') else [],
                  [[s['name'], s['does'], dots(len(s['open'])), [[t, *listed(s[k])] for k, t in FACTS]] for s in g['steps']]] for g in d['goals']]}


def safe(x):
    """Every "<" is written as \\u003c, so no text of a project can end the script."""
    return json.dumps(x, ensure_ascii=False, separators=(',', ':')).replace('<', '\\u003c').replace('\u2028', '\\u2028').replace('\u2029', '\\u2029')


def split(d):
    """What the map draws, as short as it can be (one text for each feature), and the proof that only the page holds."""
    t = lambda x: x.replace('|', '/')
    small = [[p['n'], p['d'], ['|'.join(map(t, [f['n'], f['d'], f['use'], f['when'], f['limit'], f['state'], ';'.join(f"{i}.{j} {why.replace(';', ',')}" for i, j, why in f['link']),
              *(f"{x['n']}: {x['d']}" for x in f['fn'])])) for f in p['f']]] for p in d['parts']]
    more = {'name': d['project'], **{k: d[k] for k in ('version', 'files', 'signs', 'ignored', 'closed', 'skipped')},
            'parts': [[{'hooks': f['hooks'], 'files': [x[:2] for x in f['files']], 'saves': f['saves'], 'fn': [{'proof': x['proof'], 'extra': x['extra']} for x in f['fn']]} for f in p['f']] for p in d['parts']]}
    return {'n': d['project'], 'd': d['about'], 'p': small}, more


def engine(mode, page):
    """Look and code of one use: what the others need is dropped, and bun makes the code small."""
    with open(os.path.join(HERE, 'map.html'), encoding='utf-8') as f:
        css, js = re.findall(r'/\*CHAT\*/\n(.*?)/\*END\*/', f.read(), re.S)
    css = ' '.join(re.sub(r'/\*@\d+\*/', '', x).strip() for x in css.splitlines() if str(mode) in re.findall(r'/\*@(\d+)\*/|$', x)[0] or '/*@' not in x)
    css = re.sub(r'\s*([{};,])\s*', r'\1', re.sub(r':\s+', ':', css)).replace(';}', '}')
    with tempfile.TemporaryDirectory() as d:
        src = os.path.join(d, 'engine.js')
        with open(src, 'w', encoding='utf-8') as f:
            f.write('globalThis.ENGINE=' + js)
        bun = shutil.which('bun')
        if not bun:                                                             # works the same, only the chat text is longer
            for name, value in (('MODE', str(mode)), ('PAGE', str(page).lower())):
                js = re.sub(rf'\b{name}\b', value, js)
            if '</' in js or '<!--' in js:
                sys.exit('REFUSED: map.html holds a text that would end the page too early')
            return css, js[js.index('function ownerAudit'):].strip().rstrip(';')
        r = subprocess.run([bun, 'build', '--minify-whitespace', '--minify-syntax', '--minify-identifiers', '--no-bundle', '--define', f'MODE={mode}', '--define', f'PAGE={str(page).lower()}', src],
                           capture_output=True, text=True, encoding='utf-8', timeout=60, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    js = r.stdout.strip().rstrip(';')
    if r.returncode or not js.startswith('globalThis.ENGINE=function') or '</' in js or '<!--' in js:
        sys.exit('REFUSED: bun could not make the code small: ' + r.stderr[-500:])
    return css, js.removeprefix('globalThis.ENGINE=')


def spoken():
    """the texts of ours in the person's language, for the page; nothing for English"""
    return say.words(say.lang(os.environ.get('CLAUDEPLUS_CWD', ''))) if say else {}


def write(mode, title, big, smalls, out, facts, more=None):
    """OUT.html = the whole page; OUT-chat.html = the first of the small ones that is short enough for the chat, else the last."""
    with open(os.path.join(HERE, 'map.html'), encoding='utf-8') as f:
        page = f.read()
    css, js = engine(mode, True)
    if w := spoken():      # only what this page can say
        used = [k for k in w if safe(k)[1:-1] in js + page + safe(big) or k[0] in '1{']
        big, smalls = big | {'w': {k: w[k] for k in used}}, [x | {'w': {k: w[k] for k in used}} for x in smalls]
    page = re.sub(r'/\*CHAT\*/.*?/\*END\*/', lambda m: css if m.start() < page.index('</style>') else f'const ownerAudit = {js};', page, flags=re.S)
    if mode:
        page = re.sub(r'/\*AUDIT\*/.*?/\*PAGE\*/', lambda m: 'const OA = ownerAudit(/*DATA*/null);', page, flags=re.S)
    fill = {'/*TITLE*/': html.escape(title), '/*MORE*/null': safe(more), '/*DATA*/null': safe(big)}
    page = re.sub('|'.join(map(re.escape, fill)), lambda m: fill[m[0]], page)      # in one go: data that looks like a mark stays data
    head, _, tail = page.rpartition('</body>')
    page = head + collect.page(facts) + '</body>' + tail
    css, js = engine(mode, False)
    for small in smalls:
        chat = f'<style>{css}</style><div id="oa"></div><script>/*{["audit", "pstatus", "plan"][mode]}*/({js})({safe(small)})</script>\n'
        if len(chat) <= CHAT:
            break
    name = re.sub(r'(\.html?)?$', '-chat.html', out, count=1)
    for path, text in ((out, page), (name, chat)):
        with open(path, 'w', encoding='utf-8', newline='\n') as f:
            f.write(text)
    return f'Page: {out} ({len(page)} letters). Chat text: {name} ({len(chat)} letters' + ').'


def whole(facts):
    """No page while one known thing would be missing on it."""
    bad = collect.check(facts)
    if bad:
        print('\n'.join(bad))
        sys.exit(f'REFUSED: {len(bad)} things about the project are missing on the page. No page was made.')


def make(use, d, out, facts):
    """Checks status or plan data and writes both files. Gives back the line to print."""
    whole(facts)
    bad = []
    if not isinstance(d, dict):
        sys.exit('REFUSED: the data must be a group with names')
    d = fits(d, {'status': STATUS, 'plan': PLAN}[use], '', bad)
    if use == 'status' and not bad:
        d['done'] = judge(d, bad)
    if use == 'plan' and not bad:
        bad += ['goals: there is no goal'] * (not d['goals']) + [f'goal "{g["name"]}": has no step' for g in d['goals'] if not g['steps']]
    if bad:
        print('\n'.join(bad))
        sys.exit(f'REFUSED: {len(bad)} things to repair in the {use} data. No page was made.')
    if use == 'plan':
        p = plan(d, facts)
        return f'OK: {len(d["goals"])} goals, {sum(len(g["steps"]) for g in d["goals"])} steps, {p["s"]}. ' + write(2, d['name'] + ', plan', p, [p], out, facts)
    t = tree(d, facts)
    return f'OK: {t["s"]}. {t["d"]} ' + write(1, d['name'] + ', status', t, (tree(d, facts, n) for n in (TEXT, 160, 90)), out, facts)


def main(inv_path, map_path, out, facts=None):
    if facts:
        whole(facts)
    for p in (inv_path, map_path):
        if not os.path.isfile(p):
            sys.exit(f'REFUSED: there is no file {p}')
    with open(inv_path, encoding='utf-8') as f:
        inv = json.load(f)
    with open(map_path, encoding='utf-8') as f:
        m, bad = parse(f.read())
    more, ignored, count = check(inv, m)
    bad += more
    if bad:
        print('\n'.join(bad))
        sys.exit(f'REFUSED: {len(bad)} things to repair in the map. No page was made.')
    d = data(inv, m, ignored, count, facts or {'places': {'saves': {'items': []}}})
    if out == '--report':
        print(json.dumps(report(d), ensure_ascii=False))
        return
    small, more = split(d)
    said = write(0, d['project'] + ' map', small, [small], out, facts, more)
    feats = [f for p in d['parts'] for f in p['f']]
    print(f"OK: {len(d['parts'])} parts, {len(feats)} features, {sum(len(f['fn']) for f in feats)} functions, {sum(len(f['link']) for f in feats)} strands. "
          f"All {d['files']} files have a place, all {count} signs are named. {said}")


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    if len(sys.argv) != (4 if sys.argv[-1] == '--report' else 5):
        sys.exit(__doc__)
    if sys.argv[1] in ('status', 'plan'):
        if not os.path.isfile(sys.argv[2]):
            sys.exit(f'REFUSED: there is no file {sys.argv[2]}')
        with open(sys.argv[2], encoding='utf-8-sig') as f:
            try:
                data = json.load(f)
            except ValueError as e:
                sys.exit(f'REFUSED: {sys.argv[2]} is no JSON: {e}')
        print(make(sys.argv[1], data, sys.argv[3], collect.load(sys.argv[4])))
    else:
        main(*sys.argv[1:4], *(collect.load(x) for x in sys.argv[4:]))
