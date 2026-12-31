"""The status report in one command. A program gathers, no model is asked, nothing is changed but the files it writes.
python status.py OUT.html                      goals, steps, jobs, usage and code copies of this chat
python status.py OUT.html MORE.json            the same, plus what only Claude knows ("-" = read it from the input). Its shape is in SKILL.md
python status.py OUT.html MORE.json --session ID
Writes OUT.html (the page), OUT-chat.html (small, for show_widget) and OUT.json (the data; the next run takes names and proved steps from it)."""
import datetime, json, os, re, sqlite3, subprocess, sys
from pathlib import Path

HOME = next((p for p in Path(__file__).resolve().parents if (p / 'logger/logger.py').exists()), Path.home() / '.claude-plus')      # the folder that holds the notebook
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'owner-audit'))
import build, collect
from collect import T

KEY = r'\d+/[\w.-]+'
CLOSED = re.compile(rf'keeper closed (?:goal )?({KEY}(?:(?:, | and )(?:goal )?{KEY})*)(?![\w/.-])', re.I)      # the title the keeper gives its closing notes
EXTRA = {k: v for k, v in build.STATUS.items() if k.rstrip('!') not in ('name', 'parts', 'accounts', 'made', 'session')} | {
    'name': build.NAME, 'you': [build.ITEM], 'money': build.NAME, 'parts': build.STATUS['parts!'],
    'goals': None, 'steps': None}
GOAL = {k.rstrip('!'): v for k, v in build.STATUS['parts!'][0].items() if k not in ('steps!', 'key', 'words')}
STEP = {k.rstrip('!'): v for k, v in build.STEP.items() if k not in ('key', 'note')}
WINDOW = {'creationflags': getattr(subprocess, 'CREATE_NO_WINDOW', 0)}
day = lambda t: datetime.datetime.fromtimestamp(t).strftime('%d %b, %H:%M').lstrip('0')


def count(n, one, many): return collect.T(one if n == 1 else many, n)


def run(*cmd):
    """The words a command says, or None when it failed."""
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=30, stdin=subprocess.DEVNULL, **WINDOW)
        return r.stdout if r.returncode == 0 else None
    except (OSError, subprocess.TimeoutExpired):
        return None


def notebook(session, db):
    """Goals, steps, plan notes and closing notes of one chat; None when the notebook cannot be read."""
    try:
        c = sqlite3.connect(f'{db.as_uri()}?mode=ro', uri=True, timeout=10)
        try:
            goals = c.execute('SELECT id, project, words, meaning, done FROM goals WHERE session=? ORDER BY id', (session,)).fetchall()
            state = {k: dict(c.execute('SELECT key, value FROM state WHERE kind=?', (k,))) for k in ('todo', 'plan', 'final')}
            notes = c.execute("SELECT id, at, title FROM logs WHERE title LIKE 'keeper closed%' ORDER BY id").fetchall()
        finally:
            c.close()
    except (sqlite3.Error, OSError):
        return None
    shut = {}
    for no, at, title in notes:
        m = CLOSED.match(title)
        for key in re.findall(KEY, m[1]) if m else ():
            shut[key] = collect.T('The keeper checked and closed it on {0} (note {1})', day(at), no)
    return goals, state, shut


def jobs(text):
    """The job list as [name, state, goal, start]; None when it is not readable."""
    if text is None:
        return None
    rows = [re.match(r'(\S+)\s+(.+?)\s+goal (\S+)\s+started (\S+ \S+)', x) for x in text.splitlines() if x.strip()]
    return [list(m.groups()) for m in rows] if all(rows) else None


def usage(path, now):
    try:
        with open(path, encoding='utf-8') as f:
            all_ = json.load(f)
        out = []
        for who, u in all_.items():
            for k, name in (('hourly', '5 hours'), ('weekly', 'week')):
                w = u.get(k)
                if not w:
                    continue
                one = {'name': f'{who}, {name}'}
                if w.get('resets_at') and w['resets_at'] <= now.isoformat():                    # the limit began again since it was read: the old number is no news
                    one['seen'] = 'before its last reset'
                else:
                    one |= {'percent': w['percent'], 'resets': (w.get('resets_at') or 'not known').replace('T', ' '), 'seen': w['seen'][:16].replace('T', ' ')}
                out.append(one)
        return out
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return None


def copies(folders):
    """Each project folder with its own git: what is not saved, what is not uploaded. Only reads, asks no server."""
    out = []
    for p in dict.fromkeys(os.path.normpath(f) for f in folders if f):
        git = lambda *a: run('git', '--no-optional-locks', '-C', p, *a)
        top = git('rev-parse', '--show-toplevel') if os.path.isdir(p) else None
        if not top or os.path.normcase(os.path.normpath(top.strip())) != os.path.normcase(p):
            out.append({'name': os.path.basename(p) or p, 'state': 'not checked', 'about': collect.T('It has no version store of its own')})
            continue
        dirty, ahead, last = git('status', '--porcelain'), git('rev-list', '--count', '@{u}..'), git('log', '-1', '--format=%cd', '--date=format:%d %b, %H:%M')
        branch = (git('branch', '--show-current') or '').strip() or 'no branch'
        out.append({'name': build.cut(f'{os.path.basename(p)}, {branch}', 60), 'about': '. '.join([
            collect.T('Changes not saved') + ': ' + (collect.T('not checked') if dirty is None else count(len(dirty.splitlines()), '1 file', '{0} files') if dirty else collect.T('none')),
            collect.T('Not uploaded') + ': ' + (collect.T('not checked, no online copy is linked') if ahead is None else count(int(ahead), '1 save', '{0} saves') if ahead.strip() != '0' else collect.T('nothing')),
            collect.T('Last save') + ': ' + (last.strip() if last else collect.T('none'))])})
    return out


def step(key, text, running):
    """One open step: "what; done when: proof; waits: name" as the keeper writes it."""
    text = re.sub(r'(?i)(?:^|\s*[;|])\s*skills:[^;|]*', '', text).lstrip('; ')      # which skills Claude loads for it says nothing to the person
    what, _, rest = re.split(r'(?i)([;.|(]\s*done when:?\s)', text, maxsplit=1) if re.search(r'(?i)[;.|(]\s*done when:?\s', text) else (text, '', '')
    done = re.split(r'(?i)[;.|]\s*waits:|\s\|\s', rest)[0]
    waits = re.match(r'[\w.-]*', text.rsplit('waits:', 1)[1].strip())[0].strip('.') if 'waits:' in text else ''
    name = re.sub(r'^\d+[a-z]?-', '', key.split('/', 1)[1]).replace('-', ' ')
    s = {'key': key, 'name': build.cut(name[:1].upper() + name[1:], build.NAME), 'does': build.cut(what, 200) or name, 'state': 'on work' if waits in running else 'incomplete', 'note': text[:build.LONG]}
    if done.strip():
        s['done'] = build.cut(done, 200)
    if waits and waits != 'none':
        s['waits'] = {'owner': collect.T('You')}.get(waits, collect.T('The job {0} stands in the queue' if running[waits].startswith('queued') else 'The job {0} is running', waits) if waits in running else waits)
    return s


def hidden(x):
    """the same data without keys and passwords: goals hold the person's own words, and those may hold one"""
    if isinstance(x, str):
        return collect.hide(x)
    if isinstance(x, dict):
        return {k: hidden(v) for k, v in x.items()}
    return type(x)(hidden(v) for v in x) if isinstance(x, (list, tuple)) else x


def gather(session, old, now, named=(), home=HOME):
    """Everything a program can know. A closed goal is not a finished goal (it may be dropped or set aside), so a program never calls it complete;
    it only gets a box when Claude names it. Gives the data and the numbers of the closed goals in it."""
    book, listed = notebook(session, home / 'logger/logger.db'), jobs(run(sys.executable, str(home / 'jobs/jobs.py'), 'ls'))
    d = {'session': session, 'accounts': {'use': usage((home.with_name('.claude') if home.name == '.claude-plus' else home) / 'claude-switch/usage.json', now)}, 'parts': [],
         'made': collect.T('Made on {0} from the goal notebook, the job list, the usage file and git.', day(now.timestamp())) + (' ' + collect.T('The goal notebook could not be read.') if book is None else '')}
    book = hidden(book)
    goals, state, shut = book or ([], {'todo': {}, 'plan': {}, 'final': {}}, {})
    before = {p['key']: p for p in old.get('parts', []) if p.get('key')} if old.get('session') == session else {}
    running, mine = {j[0]: j[1] for j in listed or []}, {str(g[0]) for g in goals}
    fresh = [g for g in goals if g[4] is None or str(g[0]) in named] or goals[-1:]
    for no, project, words, meaning, closed in fresh:
        no = str(no)
        was = before.get(no, {})
        part = {'key': no, 'name': was.get('name') or build.cut(collect.T('Goal {0}', no) + f': {words}', 44), 'does': build.cut(meaning or words or '?', 200), 'words': (words or '?')[:build.LONG], 'steps': []}
        if was.get('perfect'):
            part['perfect'] = was['perfect']
        olds = {s['key']: s for s in was.get('steps', []) if s.get('key')}
        for k, text in state['todo'].items():
            if k.startswith(f'goal {no}/'):
                s = step(k[5:], text, running)
                part['steps'].append(s | ({'name': olds[k[5:]]['name']} if k[5:] in olds else {}))
        here = {s['key'] for s in part['steps']}
        for k in dict.fromkeys([k for k in shut if k.startswith(no + '/')] + list(olds)):      # steps that left the list: complete only with proof
            if k in here:
                continue
            s = {x: v for x, v in olds.get(k, step(k, collect.T('This step is closed.'), running)).items() if x in ('key', 'name', 'does', 'done')}
            if k in shut:
                s |= {'state': 'complete', 'proof': [shut[k]]}
            elif olds[k]['state'] == 'complete':
                s |= {'state': 'complete', 'proof': olds[k]['proof']}
            else:
                s |= {'state': 'not checked', 'left': [collect.T('It left the list since the last report. Finished or dropped?')]}
            part['steps'].append(s)
        if closed:
            part |= {'state': 'not checked', 'left': [collect.T('Closed in the notebook on {0}. Finished, dropped or set aside?', day(closed))]}
        elif all(s['state'] == 'complete' for s in part['steps']):
            part |= {'state': 'incomplete', 'left': [collect.T('The goal is still open in the notebook' if part['steps'] else 'The goal is still open in the notebook, and no step is written for it')]}
        seen = {}
        for s in part['steps']:                                                                  # two steps may not share a name
            seen[s['name'].lower()] = seen.get(s['name'].lower(), 0) + 1
            if seen[s['name'].lower()] > 1:
                s['name'] = build.cut(s['name'], 40) + ' ' + s['key'].split('/')[0] + '.' + str(seen[s['name'].lower()])
        part['steps'].sort(key=lambda s: build.STATES.index(s['state']) if s['state'] != 'complete' else 9)
        d['parts'].append(part)
    d['closed'] = [{'name': build.cut(collect.T('Goal {0}', g[0]) + f': {g[2]}', 60), 'about': build.cut(g[3] or '?', 100), 'when': collect.T('closed {0}', day(g[4]))} for g in goals if g not in fresh]
    d['name'] = old['name'] if before and old.get('name') else build.cut(os.path.basename(re.split(r'[\\/]+$', fresh[-1][1] or '')[0].replace('\\', '/')) if fresh else collect.T('This chat'), build.NAME) or collect.T('This chat')
    if len(fresh) == 1:
        d['goal'] = {'words': fresh[0][2] or '?', 'meaning': build.cut(state['final'].get(f'goal {fresh[0][0]}') or fresh[0][3] or '?', build.TEXT)}
    frozen = [(k.rsplit('/', 1)[0], v) for k, v in state['plan'].items() if k.endswith('/frozen') and (m := re.match(r'goals ([\d, ]+);', v)) and {str(g[0]) for g in fresh} & set(re.findall(r'\d+', m[1]))]
    if frozen:
        d['frozen'] = build.cut('. '.join(f'{k}: {v}' for k, v in frozen), 200)
        size = [state['plan'][k + '/category'] for k, _ in frozen if k + '/category' in state['plan']]
        if size:
            d['answer'] = {'size': build.cut(size[0], build.NAME)}
    if listed is not None:
        listed = [x for x in listed if x[1].startswith(('running', 'queued'))]     # ended jobs are no work
        d['jobs'] = [{'name': n[:120], 'state': build.cut(s, 60), 'about': collect.T('Goal {0}', g), 'when': collect.T('started {0}', t)} for n, s, g, t in listed if g in mine]
        if others := sum(g not in mine for _, _, g, _ in listed):
            d['jobs'].append(f'{others} more of other chats')
    if fresh:
        d['copies'] = copies(g[1] for g in fresh)
    return hidden(d), {str(g[0]) for g in fresh if g[4]}


def merge(d, more, closed, bad):
    """Puts in what Claude knows. Unknown names are refused, nothing is dropped quietly."""
    if not isinstance(more, dict):
        return bad.append('MORE: must be a group with names')
    group = {k: more.get(k) or {} for k in ('goals', 'steps')}
    clean = build.fits({k: v for k, v in more.items() if k not in group}, {k: v for k, v in EXTRA.items() if k not in group}, '', bad)
    bad += [f'{k}: must be a group, like {{"82": {{...}}}}' for k, v in group.items() if not isinstance(v, dict)]
    if bad:
        return
    parts = {p['key']: p for p in d['parts']}
    for no, v in group['goals'].items():
        no = no.removeprefix('goal ')
        if no not in parts:
            bad.append(f'goals > {no}: no such goal in this report (known: {", ".join(parts) or "none"})')
            continue
        v = build.fits(v, GOAL, f'goals > {no}', bad)
        if v.get('state'):
            parts[no].pop('left', None)
        parts[no] |= v
        if no in closed and v.get('state') == 'complete' and v.get('proof'):                    # its steps left the list together with it
            for s in parts[no]['steps']:
                if s['state'] == 'not checked':
                    s.pop('left', None)
                    s |= {'state': 'complete', 'proof': v['proof']}
    for key, v in group['steps'].items():
        key = key.removeprefix('goal ')
        part = parts.get(key.split('/')[0])
        old = next((s for s in part['steps'] if s['key'] == key), None) if part else None
        if not part or not old and not (isinstance(v, dict) and v.get('does')):
            bad.append(f'steps > {key}: no such step in this report. A step that is not in the notebook needs "name", "does" and "state"')
            continue
        v = build.fits(v, STEP, f'steps > {key}', bad)
        if old:
            if v.get('state', old['state']) != old['state']:
                old.pop('left', None)
                old.pop('proof', None)
            old |= v
        else:
            part['steps'].append({'key': key} | v)
    d['parts'] += clean.pop('parts', [])
    d['accounts'] |= {k: clean.pop(k) for k in ('you', 'money') if k in clean}
    d['copies'] = d.get('copies', []) + clean.pop('copies') if 'copies' in clean else d.get('copies')
    for k in ('answer', 'goal'):
        d[k] = d.get(k, {}) | clean.pop(k, {})
    d |= clean


def main(args):
    session = os.environ.get('CLAUDE_CODE_SESSION_ID', '')
    if '--session' in args[:-1]:
        i = args.index('--session')
        session = args[i + 1]
        del args[i:i + 2]
    if not 1 <= len(args) <= 2 or not args[0].lower().endswith(('.html', '.htm')):
        sys.exit(__doc__)
    if not session:
        sys.exit(T("REFUSED: which chat? Add --session ID"))
    out = os.path.abspath(args[0])
    kept, bad, old = os.path.splitext(out)[0] + '.json', [], {}
    if os.path.exists(kept):
        try:
            with open(kept, encoding='utf-8') as f:
                old = json.load(f)
            bad_old = []
            build.fits(old, build.STATUS, '', bad_old)
            if bad_old:
                raise ValueError(bad_old[0])
        except (ValueError, OSError) as e:
            print(T("The last report could not be used ({0}): names and proofs start new.", e))
            old = {}
    more = {}
    if len(args) == 2:
        try:
            if args[1] == '-':
                more = json.loads(sys.stdin.buffer.read().decode('utf-8-sig'))
            else:
                with open(args[1], encoding='utf-8-sig') as f:
                    more = json.load(f)
        except (ValueError, OSError) as e:
            sys.exit(T("REFUSED: MORE cannot be read: {0}", e))
    named = more.get('goals') if isinstance(more, dict) else None
    d, closed = gather(session, old, datetime.datetime.now(), {str(k).removeprefix('goal ') for k in named} if isinstance(named, dict) else ())
    merge(d, more, closed, bad)
    if bad:
        print('\n'.join(bad))
        sys.exit(T("REFUSED: {0} things to repair in MORE. No page was made.", len(bad)))
    if not d['parts']:
        sys.exit(T("REFUSED: the notebook has no goal for this chat. Give the parts in MORE: {\"parts\": [{\"name\", \"does\", \"steps\": [{\"name\", \"does\", \"state\", \"proof\"}]}]}"))
    d = {k: v for k, v in d.items() if v is not None}
    shown, book = {p.get('key') for p in d['parts']}, notebook(session, HOME / 'logger/logger.db')
    called = re.sub(r'[\s,]+v?\d[\d.]*$', '', d['name'].split(', ')[0])
    facts = collect.collect([g[1] for g in book[0] if str(g[0]) in shown] if book else [], {session}, [called] if called != collect.T('This chat') else [])      # everything known about the project; the page shows all of it
    print(build.make('status', d, out, facts))
    n, _, dark = collect.count(facts)
    print(T("Shown below the map: {0} things from {1} places.", n, len(facts["places"]) - len(dark)) + ''.join(f' NOT READ: {k}, {facts["places"][k]["why"]}.' for k in dark))
    with open(kept, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(d, f, ensure_ascii=False, indent=1)
    for p in d['parts']:
        print(f'{p["key"] if p.get("key") else "-"} "{p["name"]}": ' + ', '.join(f'{s.get("key", s["name"]).split("/")[-1]} = {s["state"]}' for s in p['steps']))


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    main(sys.argv[1:])
