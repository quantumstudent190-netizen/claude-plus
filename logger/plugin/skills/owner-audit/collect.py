"""Everything that is known about a project, from every place that knows something. Reads only; a place that cannot be read is named, never skipped.
python collect.py PROJECT FACTS.json [--name NAME]...    PROJECT = its folder; NAME = other names it goes by. Prints how much each place holds
python collect.py show FACTS.json [PLACE] [WORD]         reads it, one line each; with a PLACE the whole text
python collect.py leave FACTS.json PLACE/ID "REASON"     this one is not shown on the page: it is named there with the reason
The pages of build.py show all of it below the map. They refuse, by name, while one found thing is neither shown nor left out with a reason."""
import collections, datetime, html, json, os, re, sqlite3, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import scan

HOME = next((p for p in HERE.parents if (p / 'logger/logger.py').exists()), Path.home() / '.claude-plus')      # the folder that holds the notebook
sys.path.insert(1, str(HOME / 'hooks'))
try:
    import say as language
except ImportError:
    language = None      # the skill alone, without Claude+: English


def spoken():
    """the texts of ours in the person's language; nothing for English"""
    return language.words(language.lang(os.environ.get('CLAUDEPLUS_CWD', ''))) if language else {}


def T(text, *x):
    """one text of ours in the person's language; {0} {1} are filled in"""
    return re.sub(r'\{(\d)\}', lambda m: str(x[int(m[1])]) if int(m[1]) < len(x) else m[0], spoken().get(text) or text)


PLACES = {'files': 'Files', 'abilities': 'Commands, buttons and other signs', 'saves': 'Saves (git)', 'branches': 'Branches and versions', 'unsaved': 'Changes not saved',
          'goals': 'Goals', 'steps': 'Open steps', 'notes': 'Notes in the notebook', 'summaries': 'Day summaries', 'standing': 'Standing facts, plans and accounts', 'timers': 'Timers',
          'chats': 'Chats', 'words': 'Your words', 'replies': 'What Claude wrote to you', 'helpers': 'Helpers', 'actions': 'Actions, by tool', 'memory': 'Memory notes', 'rules': 'Rules that name it',
          'jobs': 'Jobs', 'schedules': 'Schedules', 'robots': 'Robots (test machines)', 'releases': 'Releases', 'issues': 'Issues and change requests'}
KEYS = re.compile(r"-----BEGIN (?:[A-Z]+ )*PRIVATE KEY-----[^-]*|\b(?:sk-(?:ant-|proj-)?[A-Za-z0-9_-]{20,}|gh[pousr]_[A-Za-z0-9]{30,}|github_pat_\w{30,}|glpat-[\w-]{18,}|xox[abprs]-[\w-]{12,}|AKIA[0-9A-Z]{16}|AIza[\w-]{35}|ya29\.[\w-]{20,}|KGAT_\w{16,}|hf_[A-Za-z0-9]{30,}|npm_[A-Za-z0-9]{36}|[sr]k_live_\w{16,}|eyJ[\w-]{15,}\.eyJ[\w-]{15,}\.[\w-]{10,}|nvapi-[\w-]{20,}|gsk_\w{20,}|xai-\w{20,})"
                  r"|https://(?:hooks\.slack\.com/services|discord(?:app)?\.com/api/webhooks)/\S+|(?i:\bbearer\s+)(?=\S*\d)[\w.~+/=-]{16,}"
                  r"|\b\d{8,10}:[\w-]{35}(?![\w-])|(?<=://)[^/\s:@\"'<>]{1,80}:[^/\s@\"'<>]{1,200}(?=@)"
                  r"|(?i:\b[\w-]{0,40}(?:password|passwd|passphrase|secret)[\w-]{0,20}[\"']?\s{0,3}[:=]\s{0,3})(?:[\"'][^\"'\n]{6,}[\"']|[^\s\"'(){}<>$,;]{6,})"
                  r"|(?i:\b[\w-]{0,40}(?:api_?key|token|cookie)[\"']?\s{0,3}[:=]\s{0,3})(?:[\"'][^\"'\s]{8,}[\"']|(?=[^\s\"']{0,200}\d)(?=[^\s\"']{0,200}[A-Za-z])[^\s\"'(){}<>$,;]{8,})")
CLOSED = re.compile(r'(^|[/\\])PERMANENT\.md$', re.I)                       # names where keys lie: never opened, like scan.SECRET
hide = lambda x: KEYS.sub('(a key stood here)', str(x or ''))
norm = lambda p: os.path.normcase(os.path.realpath(os.path.expanduser(str(p)))).replace('\\', '/').rstrip('/')
day = lambda t: datetime.datetime.fromtimestamp(t).strftime('%Y-%m-%d %H:%M') if t else ''


class Unread(Exception):
    """This place could not be read; the text says why."""


def run(*cmd, cwd=None):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=60, cwd=cwd, stdin=subprocess.DEVNULL, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    except (OSError, subprocess.TimeoutExpired) as e:
        raise Unread(T('{0} did not answer: {1}', cmd[0], type(e).__name__))
    if r.returncode:
        raise Unread(T('{0} said', cmd[0]) + ': ' + ' '.join((r.stderr or r.stdout).split())[:160])
    return r.stdout


def read(path):
    with open(path, encoding='utf-8', errors='replace') as f:
        return f.read()


def collect(folders, sessions=(), names=(), home=HOME):
    """{place: {about, state, why, found: [ids], items: [{id, title, text, when, goals}]}}. state: read, none (there is no such place here), not read."""
    home = Path(home)
    claude = home.with_name('.claude') if home.name == '.claude-plus' else home
    roots = list(dict.fromkeys(norm(f) for f in folders if f))
    live = [r for r in roots if os.path.isdir(r)]
    # a folder of the project, or just its name; a name alone is never taken as a folder of the place this runs in
    inside = lambda p: bool(p) and (any(norm(p) == r or norm(p).startswith(r + '/') for r in roots) if os.path.isabs(os.path.expanduser(str(p))) else bool(called.fullmatch(str(p).strip())))
    git = lambda r, *a: run('git', '--no-optional-locks', '-c', 'core.quotepath=off', '-C', r, *a)
    own, only = [], {}                                                       # folders that git keeps; one inside a bigger house: only what touches it
    for r in live:
        try:
            only[r] = () if norm(git(r, 'rev-parse', '--show-toplevel').strip()) == r else ('--', '.')
            own.append(r)
        except Unread:
            pass
    tops, repos = [r for r in own if not only[r]], {}                         # names, branches and robots of a bigger house belong to that house
    for r in tops:
        try:
            m = re.search(r'github\.com[:/]([\w.-]+/[\w.-]+?)(?:\.git)?/?$', git(r, 'remote', 'get-url', 'origin').strip())
            if m:
                repos[r] = m[1]
        except Unread:
            pass
    names = list(dict.fromkeys(n for n in [*names, *(os.path.basename(r) for r in roots), *(x.split('/')[1] for x in repos.values())] if len(n) > 2))
    called = re.compile(r'(?<!\w)(?:' + '|'.join(map(re.escape, names)) + r')(?!\w)', re.I) if names else re.compile(r'(?!)')
    said = set(sessions)
    book, out = home / 'logger/logger.db', {}

    def ask(sql, *a, db=book):
        if not db.exists():
            raise FileNotFoundError
        try:
            c = sqlite3.connect(f'{db.as_uri()}?mode=ro', uri=True, timeout=10)
            try:
                return c.execute(sql, a).fetchall()
            finally:
                c.close()
        except sqlite3.Error as e:
            raise Unread(T('the notebook') + f': {e}')

    def put(place, rows):
        """Every row gets its own id; two of the same name are told apart by a number, never dropped."""
        items, seen = [], collections.Counter()
        for id_, title, text, when, *more in rows:
            id_ = hide(id_); seen[id_] += 1
            one = {'id': id_ if seen[id_] == 1 else f'{id_} ({seen[id_]})', 'title': ' '.join(hide(title).split())[:300] or id_, 'text': hide(text).strip(), 'when': when or ''}
            goals = sorted({*map(int, more[0] if more else ()), *map(int, re.findall(r'\bgoals? #?(\d{1,6})\b', f'{title}\n{text}', re.I))})
            if goals:
                one['goals'] = goals
            if len(more) > 1 and more[1]:
                one['files'] = [hide(x) for x in more[1]]
            items.append(one)
        out[place] = {'about': PLACES[place], 'state': 'read' if items else 'none', 'why': '' if items else 'looked, there is nothing', 'found': [i['id'] for i in items], 'items': items}

    def place(name, f):
        try:
            put(name, f())
        except FileNotFoundError:
            out[name] = {'about': PLACES[name], 'state': 'none', 'why': 'there is no such place here', 'found': [], 'items': []}
        except Exception as e:                                               # whatever it is: this place is named as not read, the others go on
            out[name] = {'about': PLACES[name], 'state': 'not read', 'why': hide(e if isinstance(e, Unread) else f'{type(e).__name__}: {e}'), 'found': [], 'items': []}

    many = len(live) > 1
    at = lambda r, p: (os.path.basename(r) + '/' if many else '') + p
    scans = {}

    def files():
        if not live:
            raise FileNotFoundError
        if big := [r for r in live if (norm(Path.home()) + '/').startswith(r + '/')]:
            raise Unread(T('{0} is the whole home folder, not one project', big[0]))
        scans.update({r: scan.scan(r) for r in live})
        return [(at(r, f['path']), at(r, f['path']), f['about'] or f['why'], '') for r in live for f in scans[r]['files']] + [(at(r, p) + '/', at(r, p) + '/', T('{0} files made by programs or kept by git: counted, not listed', n), '') for r in live for p, n in scans[r]['skipped'].items()]

    def saves():
        if not own:
            raise FileNotFoundError
        rows = []
        for r in own:
            for x in git(r, 'log', '--all', '--no-renames', '--date=format:%Y-%m-%d %H:%M', '--name-only', '--format=%x1e%h%x1f%cd%x1f%s%x1f%b%x1f', *only[r]).split('\x1e')[1:]:
                h, when, title, body, names_ = x.split('\x1f')
                changed = [n for n in names_.strip().splitlines() if n]
                rows.append((h, title, body.strip() + ('\n' if body.strip() else '') + 'Changed: ' + (', '.join(changed) or 'nothing (a joining of two lines of work)'), when, (), changed))
        return rows

    def every(f, need=own):
        def g():
            if not need:
                raise FileNotFoundError
            return [x for r in need for x in f(r)]
        return g

    place('files', files)
    place('abilities', lambda: not scans and files() or [(f"{at(r, f['path'])}#{s['name']}", f"{s['kind']}: {s['name']}", f"{at(r, f['path'])}, line {s['line']}. {s['text']}", '') for r in live for f in scans[r]['files'] for s in f['signs']])
    place('saves', saves)
    place('branches', every(lambda r: [(a, a, c, b) for a, b, c in (x.split('\x1f') for x in git(r, 'for-each-ref', '--format=%(refname:short)%1f%(creatordate:format:%Y-%m-%d %H:%M)%1f%(subject)').splitlines())], tops))

    def unsaved(r):
        rows, parts = [], iter(git(r, 'status', '--porcelain', '-z', *only[r]).split('\0'))
        for x in parts:
            if x:
                was = ', ' + T('it was called {0}', next(parts)) if x[0] in 'RC' else ''
                rows.append((x[3:], x[3:], ('new, never saved' if x[:2] == '??' else 'changed since the last save') + was, ''))
        return rows + [(a, T('Put aside') + ': ' + c, git(r, 'stash', 'show', '--name-only', a).strip(), b[:16]) for a, b, c in (x.split('\x1f') for x in git(r, 'stash', 'list', '--format=%gd%x1f%ci%x1f%s').splitlines() if r in tops)]

    place('unsaved', every(unsaved))

    # the notebook: what was done in this project, by the chats that worked on it, or what names it
    goals, notes, torn = [], [], ''
    try:
        goals = [g for g in ask('SELECT id, at, session, project, words, meaning, done, by FROM goals ORDER BY id') if inside(g[3]) or g[2] in said]
        said |= {g[2] for g in goals if g[2]}
        notes = [n for n in ask('SELECT id, at, session, project, title, body, tags FROM logs ORDER BY id') if inside(n[3]) or n[2] in said or called.search(f'{n[4]}\n{n[5]}')]
        said |= {n[2] for n in notes if n[2] and inside(n[3])}
    except FileNotFoundError:
        pass
    except Unread as e:
        torn = str(e)                                                        # so nobody knows which chats belong to it
    mine = {str(g[0]) for g in goals}
    place('goals', lambda: ask('SELECT count(*) FROM sqlite_master') and [(g[0], g[4] or '?', f"Means: {g[5] or '?'}\n" + (f'Closed {day(g[6])}' if g[6] else 'Open'), day(g[1]), (g[0],)) for g in goals])
    state = lambda: ask('SELECT kind, key, value, at FROM state ORDER BY kind, key')
    table = lambda name, cols: ask(f'SELECT {cols} FROM {name}') if ask('SELECT 1 FROM sqlite_master WHERE type=? AND name=?', 'table', name) else []
    place('steps', lambda: [(k, k, v, day(t), (m[1],)) for kind, k, v, t in state() if kind == 'todo' and (m := re.match(r'goal (\d+)/', k)) and m[1] in mine])
    place('notes', lambda: ask('SELECT count(*) FROM sqlite_master') and [(n[0], n[4], n[5], day(n[1])) for n in notes])
    place('summaries', lambda: [(i, t, s, day(a)) for i, a, p, t, s in ask('SELECT id, at, project, title, summary FROM folds ORDER BY id') if inside(p) or called.search(f'{t}\n{s}')])
    place('standing', lambda: [(f'{kind} {k}', f'{kind}: {k}', v, day(t)) for kind, k, v, t in state()
                               if kind not in ('todo', 'timer', 'schedule') and (called.search(f'{k}\n{v}') or (m := re.match(r'goal (\d+)\b', k)) and m[1] in mine)]
          + [(f'folder {p}', T('Folder {0}', p), T('Kept by chat {0}, for goal {1}. Last safe copy: {2}', o, g, f'{s} {day(t)}'), day(a)) for p, o, g, a, s, t in table('folders', 'path, owner, goal, at, safe, safe_at') if inside(p)]
          + [(f'chat {s[:8]} is doing', T('What chat {0} said it does', s[:8]), f'{d}\n{f}', day(t)) for s, d, f, t, p in table('sessions', 'session, doing, files, last, project') if s in said or inside(p)]
          + [(f'task {i}', t, T('Ended {0}', day(e)) + f': {o}' if e else T('Not ended'), day(a)) for i, s, p, t, a, e, o in table('tasks', 'id, session, project, title, started, ended, outcome') if s in said or inside(p)])
    place('timers', lambda: [(k, k, v, day(t)) for kind, k, v, t in state() if kind == 'timer' and (called.search(f'{k}\n{v}') or any(s in v for s in said))])

    # the chats themselves
    elsewhere = {}
    try:
        for sid, p in ask('SELECT DISTINCT session, project FROM goals'):
            if p and not inside(p):
                elsewhere.setdefault(sid, set()).add(p)
    except (FileNotFoundError, Unread):
        pass
    def home_of(p):
        """The folder a chat was opened in, as its own lines say."""
        with open(p, encoding='utf-8', errors='replace') as f:
            for _, x in zip(range(200), f):
                if m := re.search(r'"cwd": ?("(?:[^"\\]|\\.)*")', x):
                    return json.loads(m[1])

    talk = {}
    if (claude / 'projects').is_dir():
        starts = tuple(re.sub(r'[^a-z0-9]', '-', r.lower()) for r in roots)
        for p in far(claude / 'projects').glob('*/*.jsonl'):
            if p.stem in said or starts and p.parent.name.lower().startswith(starts) and inside(home_of(p)):
                talk[p.stem] = p
        said |= set(talk)
    typed, wrote, unread = [], [], []

    def chats():
        if not talk:
            raise Unread(T('{0}; so nobody can say which chats belong here', torn)) if torn else FileNotFoundError
        sys.path.insert(0, str(HOME / 'logger'))
        import logger
        rows = []
        for sid, p in sorted(talk.items()):
            n, first, last, title = 0, '', '', ''
            with open(p, 'rb') as f:
                for raw in f:
                    n += 1
                    if raw.rstrip().endswith(b'}') and b'"type":"user"' not in raw and b'"queued_command"' not in raw and b'-title"' not in raw and not (b'"type":"assistant"' in raw and b'"type":"text"' in raw) and n > 1:
                        continue
                    try:
                        m = json.loads(raw)
                        words = logger._owner_text(m)
                        own_ = '\n'.join(b['text'] for b in m['message']['content'] if b.get('type') == 'text').strip() if m.get('type') == 'assistant' else ''
                    except (ValueError, AttributeError, KeyError, TypeError):
                        if raw.strip():
                            unread.append(T('{0} line {1}', sid[:8], n))
                        continue
                    title = m.get('customTitle') or m.get('aiTitle') or title
                    last = str(m.get('timestamp') or last)
                    first = first or last
                    if own_:
                        wrote.append((f'{sid[:8]}:{n}', own_.splitlines()[0], own_, last[:16].replace('T', ' ')))
                    if words:
                        typed.append((f'{sid[:8]}:{n}', words.splitlines()[0], words, last[:16].replace('T', ' ')))
            also = sorted({os.path.basename(str(g).rstrip('/\\')) for g in elsewhere.get(sid, ())})
            rows.append((sid, title or T('A chat without a title'), T('{0} lines, from {1} to {2} (world time)', n, first[:16], last[:16]) + ('. ' + T('It also worked on: {0}. No program can tell which words meant which, so all of them are here', ', '.join(also)) if also else ''), last[:16].replace('T', ' ')))
        return rows

    place('chats', chats)
    if torn and talk:
        out['chats']['why'] = T('Perhaps not all') + f': {torn}'
    elif out['chats']['state'] == 'read' and (lost := said - set(talk)):
        out['chats']['why'] = T('{0} more chats are in the notebook, but their text is no longer on this PC', len(lost))
    if unread:
        out['chats']['why'] = (out['chats']['why'] + '. ' if out['chats']['why'] else '') + T('{0} lines could not be read', len(unread)) + ': ' + ', '.join(unread[:9])

    def after_chats():
        if out['chats']['state'] == 'not read':
            raise Unread(out['chats']['why'])
        if not talk:
            raise FileNotFoundError

    def helpers():
        after_chats()
        rows = []
        for sid, p in sorted(talk.items()):
            for f in sorted((p.parent / sid / 'subagents').glob('**/*.jsonl')):
                about = f.with_suffix('.meta.json')
                m = json.loads(read(about)) if about.exists() else {}
                rows.append((f.stem, m.get('description') or m.get('name') or f.stem, f"Kind: {m.get('agentType', 'not noted')}. Chat {sid[:8]}", day(f.stat().st_mtime)))
        return rows

    place('words', lambda: after_chats() or typed)
    place('replies', lambda: after_chats() or wrote)
    place('helpers', helpers)
    place('actions', lambda: [(t, t, T('{0} times, {1} of them failed', n, bad), day(last)) for t, n, bad, last in ask('SELECT tool, COUNT(*), SUM(ok=0), MAX(at) FROM calls WHERE session IN (SELECT value FROM json_each(?)) GROUP BY tool ORDER BY 2 DESC', json.dumps(sorted(said)))])

    # texts kept for Claude
    def memory():
        rows = []
        for p in sorted(far(claude / 'projects').glob('*/memory/**/*.md')):
            t = '' if CLOSED.search(str(p)) or scan.SECRET.search(p.name) else read(p)
            if p.name == 'MEMORY.md':                                        # an index: only its lines that name the project
                t = '\n'.join(x for x in t.splitlines() if called.search(x))
            if called.search(f'{p.stem}\n{t}') and t:
                rows.append((f'{p.parent.parent.name}/{p.name}', p.stem, t, day(p.stat().st_mtime)))
        return rows

    def rules():
        rows = []
        for p in [*(Path(r) / n for r in live for n in ('CLAUDE.md', 'CLAUDE.local.md', 'AGENTS.md')), claude / 'CLAUDE.md', claude / 'MEMORY-MAP.md', *sorted((claude / 'rules-on-demand').glob('*.md')), *sorted((claude / 'claude-plus').glob('*.md')), *sorted((home / 'own').glob('*.md'))]:
            if p.is_file() and not CLOSED.search(str(p)):
                lines = [T('line {0}', i) + f': {x.strip()}' for i, x in enumerate(read(p).splitlines(), 1) if x.strip() and (called.search(x) or inside(p.parent))]
                if lines:
                    rows.append((str(p).replace('\\', '/'), p.name, '\n'.join(lines), day(p.stat().st_mtime)))
        return rows

    def jobs():
        return [(n, n, f"{j.get('cmd', '')}\nin {j.get('cwd', '')}", j.get('started', ''), (j['goal'],) if str(j.get('goal', '')).isdigit() else ()) for n, j in json.loads(read(home / 'jobs/registry.json')).items()
                if str(j.get('goal')) in mine or inside(j.get('cwd')) or called.search(str(j.get('cmd')))]

    def schedules():
        rows = [(f'notebook {k}', k, v, day(t)) for kind, k, v, t in state() if kind == 'schedule' and called.search(f'{k}\n{v}')] if book.exists() else []
        for p in sorted((claude / 'scheduled-tasks').glob('*/SKILL.md')):
            if called.search(t := read(p)):
                rows.append((p.parent.name, p.parent.name, t, day(p.stat().st_mtime)))
        return rows

    def hub(kind, fields, row):
        def f(r):
            got = json.loads(run('gh', kind, 'list', '-R', repos[r], '-L', '1000', *(('--state', 'all') if kind in ('issue', 'pr') else ()), '--json', fields))
            return [row(x) for x in got]
        return f

    stamp = lambda t: str(t or '')[:16].replace('T', ' ')
    place('memory', memory)
    place('rules', rules)
    place('jobs', jobs)
    place('schedules', schedules)
    place('robots', every(hub('run', 'databaseId,name,conclusion,status,headSha,headBranch,createdAt', lambda x: (x['databaseId'], f"{x['name']}: {x['conclusion'] or x['status']}", f"On {x['headBranch']}, save {x['headSha'][:7]}", stamp(x['createdAt']))), repos))
    place('releases', every(hub('release', 'tagName,name,publishedAt,isDraft', lambda x: (x['tagName'], x['name'] or x['tagName'], 'A draft, not public' if x['isDraft'] else 'Public', stamp(x['publishedAt']))), repos))
    line = lambda what: lambda x: (f"{what} {x['number']}", x['title'], '\n'.join([x['state'], x['body'] or '', *('Answer: ' + c['body'] for c in x.get('comments') or [])]), stamp(x['createdAt']))
    place('issues', every(lambda r: hub('issue', 'number,title,state,body,createdAt,comments', line('issue'))(r) + hub('pr', 'number,title,state,body,createdAt,comments', line('change request'))(r), repos))
    return {'folders': live, 'names': names, 'made': datetime.datetime.now().strftime('%Y-%m-%d %H:%M'), 'places': {k: out[k] for k in PLACES}, 'left': {}}


def check(facts):
    """Every reason why these facts are not whole, by name."""
    if not isinstance(facts, dict) or not isinstance(facts.get('places'), dict) or not isinstance(facts.get('left'), dict):
        return ['the facts file is not one of collect.py']
    bad = [f'PLACE missing: {k} ({v})' for k, v in PLACES.items() if k not in facts['places']]
    known = set()
    for k, p in facts['places'].items():
        if p['state'] == 'not read' and not p['why']:
            bad.append(f'PLACE not read, without a reason: {k}')
        shown = {i['id'] for i in p['items']}
        known |= {f'{k}/{i}' for i in p['found']}
        bad += [f'NOT SHOWN, and no reason given: {k}/{i}' for i in p['found'] if i not in shown and not facts['left'].get(f'{k}/{i}')]
        bad += [f'SHOWN, but not found by the collector: {k}/{i}' for i in sorted(shown - set(p['found']))]
    return bad + [f'LEFT OUT, but there is no such thing: {k}' for k in facts['left'] if k not in known] + [f'LEFT OUT without a reason: {k}' for k, why in facts['left'].items() if not str(why).strip()]


def count(facts):
    p = facts['places']
    return sum(len(x['found']) for x in p.values()), len(facts['left']), [k for k in p if p[k]['state'] == 'not read']


def lines(facts):
    """One line for each place: how much it holds, or why nothing."""
    return [[T(p['about']), (T('{0} found', len(p['found'])) if p['found'] else '') + ('. ' if p['found'] and p['why'] else '') + ((T('NOT READ') + ': ' if p['state'] == 'not read' else '') + p['why'] if p['why'] else '')] for p in facts['places'].values()]


def page(facts):
    """All of it as the lower part of a page: a list for each place, a field to search in."""
    e, (n, left, dark) = html.escape, count(facts)
    row = lambda k, i: f"<article><h4>{e(i['title'])}</h4><small>{e(' '.join(x for x in (i['when'], '' if i['title'] == i['id'] else i['id']) if x))}</small>" + (f"<p>{e(i['text'])}</p>" if i['text'] else '') + (f"<p><b>{e(T('Left out of the page: {0}', facts['left'][k + '/' + i['id']]))}</b></p>" if k + '/' + i['id'] in facts['left'] else '') + '</article>'
    say = T('{0} things were found in {1} places on {2}. {3} are shown here, {4} are left out with a reason.', n, len(facts['places']) - len(dark), facts['made'], n - left, left) + ' ' + (T('NOT READ') + f": {', '.join(T(facts['places'][k]['about']) for k in dark)}." if dark else T('Every place could be read.'))
    known, find = e(T('Everything that is known')), e(T('Find in everything'))
    out = ['<style>#every{max-width:1100px;margin:48px auto;padding:0 20px 80px;font:15px/1.55 system-ui,sans-serif}#every h4{margin:0;font-size:15px}#every article{padding:12px 0;content-visibility:auto;contain-intrinsic-size:auto 90px}#every p{margin:4px 0 0;white-space:pre-wrap;overflow-wrap:anywhere;max-width:80ch}#every small{opacity:.75}#every details{padding:10px 0}#every summary{cursor:pointer;font-weight:600;padding:6px 0}#every input{font:inherit;width:100%;max-width:420px;padding:10px 14px;box-sizing:border-box}</style>',
           f'<section id="every"><h2>{known}</h2><p id="every-count">{e(say)}</p><p><input type="search" aria-label="{find}" placeholder="{find}"></p><p role="status"></p>']
    for k, p in facts['places'].items():
        gone = [i for i in p['found'] if i not in {x['id'] for x in p['items']}]
        out.append(f'<details data-place="{k}"><summary>{e(T(p["about"]))}: {len(p["found"])}</summary>' + (f'<p>{e(p["why"])}</p>' if p['why'] else '') + ''.join(row(k, i) for i in p['items'])
                   + ''.join(f"<article><h4>{e(i)}</h4><p><b>{e(T('Left out of the page: {0}', facts['left'][k + '/' + i]))}</b></p></article>" for i in gone) + '</details>')
    found = json.dumps(T('{0} found')).replace('<', '\\u003c')
    return '\n'.join(out) + """<script>{const q=document.querySelector('#every input'),s=document.querySelector('#every [role=status]');let t;q.oninput=()=>{clearTimeout(t);t=setTimeout(()=>{const w=q.value.trim().toLowerCase();let n=0;for(const d of document.querySelectorAll('#every details')){let k=0;for(const a of d.querySelectorAll('article')){const y=!w||a.textContent.toLowerCase().includes(w);a.hidden=!y;k+=y}d.hidden=!!w&&!k;d.open=!!w&&k>0&&k<200;n+=k}s.textContent=w?FOUND.replace('{0}',n):''},200)}}</script></section>
""".replace('FOUND', found, 1)


def far(p):
    """the same folder, also for long paths: Windows hides every file with more than 259 letters in its path unless it is asked this way"""
    return Path('\\\\?\\' + os.path.abspath(p)) if os.name == 'nt' and not str(p).startswith('\\\\') else Path(p)


def load(path):
    try:
        with open(path, encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError) as e:
        sys.exit(T("REFUSED: the facts file cannot be read: {0}. Make it: python collect.py PROJECT FACTS.json", e))


def save(facts, path):
    with open(path + '.part', 'w', encoding='utf-8', newline='\n') as f:
        json.dump(facts, f, ensure_ascii=False)
    os.replace(path + '.part', path)


def main(a):
    if a and a[0] == 'show' and 2 <= len(a) <= 4:
        facts = load(a[1])
        if len(a) > 2 and a[2] not in facts['places']:
            sys.exit(T("REFUSED: no place \"{0}\". Known: {1}", a[2], ", ".join(facts["places"])))
        for k, p in facts['places'].items():
            if len(a) > 2 and k != a[2]:
                continue
            print(f"== {k}: {p['about']}, {len(p['found'])}. {p['why']}")
            for i in p['items'] if len(a) > 2 else ():
                if len(a) < 4 or a[3].lower() in f"{i['title']}\n{i['text']}".lower():
                    print(f"{i['id']} | {i['when']} | {i['title']}" + (f"\n    {i['text']}".replace('\n', '\n    ') if i['text'] and i['text'] != i['title'] else ''))
    elif len(a) == 4 and a[0] == 'leave':
        facts = load(a[1])
        k, _, i = a[2].partition('/')
        if i not in facts['places'].get(k, {'found': []})['found'] or not a[3].strip():
            sys.exit(T("REFUSED: \"{0}\" was not found, or the reason is empty", a[2]))
        facts['left'][a[2]] = a[3]
        facts['places'][k]['items'] = [x for x in facts['places'][k]['items'] if x['id'] != i]
        save(facts, a[1])
        print(T("Left out, with its reason:"), a[2])
    elif len(a) >= 2 and a[0] not in ('show', 'leave') and len(a) % 2 == 0 and all(x == '--name' for x in a[2::2]):
        if not os.path.isdir(a[0]):
            sys.exit(T("REFUSED: there is no folder {0}", a[0]))
        facts = collect([a[0]], names=a[3::2])
        save(facts, a[1])
        for name, text in lines(facts):
            print(f'{name}: {text}')
        n, _, dark = count(facts)
        print((T("{0} things in {1} places, known by the names {2}.", n, len(PLACES) - len(dark), ", ".join(facts["names"])) + " ") + ((T("NOT READ:") + " ") + ', '.join(dark) if dark else T("Every place could be read.")))
    else:
        sys.exit(__doc__)


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    main(sys.argv[1:])
