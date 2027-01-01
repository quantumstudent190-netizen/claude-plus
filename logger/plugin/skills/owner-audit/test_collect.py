"""python test_collect.py : one thing is planted in every place that knows about a project; the collector must find each, invent none, and say what it cannot read."""
import copy, json, os, re, sqlite3, subprocess, sys, tempfile
from pathlib import Path
from unittest import mock
sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, str(Path(__file__).resolve().parent))
import build, collect
fails = []


def ok(name, good, more=''):
    print('ok  ' if good else 'FAIL', name, '' if good else str(more)[:600])
    if not good:
        fails.append(name)


def write(p, text):
    p = collect.far(p); p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding='utf-8')


KEY = 'ghp_' + 'a1' * 20
KEPT = [KEY, 'nvapi-' + 'b2' * 20, 'gsk_' + 'c3' * 15, 'hooks.slack.com/services/T1/B2/d4d4', 'e5' * 12, 'hunter2hunter2', 'f6' * 9, 'onlyletters', 'z9z9z9z9z9', 'y8y8y8y8y8', '123456789:' + 'Ab_' * 11 + 'xy', 'urlsecretword']
TOLD = f'{KEPT[0]} {KEPT[1]} {KEPT[2]} https://{KEPT[3]} Authorization: Bearer {KEPT[4]} password={KEPT[5]} DB_PASSWORD={KEPT[7]} NVIDIA_API_KEY={KEPT[8]} GITHUB_TOKEN={KEPT[9]} {KEPT[10]} https://me:{KEPT[11]}@host/x "api_key": "{KEPT[6]}" token: short'
SID, OTHER = 'aaaaaaaa-1', 'bbbbbbbb-2'
with tempfile.TemporaryDirectory(**{"ignore_cleanup_errors": True} if sys.version_info >= (3, 10) else {}) as tmp:
    home, pro = Path(tmp) / 'u/.claude', Path(tmp) / 'Lamp Shop'
    # every plant is one word that stands nowhere else
    write(pro / 'app.py', '"""PLANTfiles"""\nif cmd == "PLANTabilities": pass\n')
    write(pro / '.env', f'SECRET={KEY}')
    git = lambda *a: subprocess.run(['git', '-C', str(pro), '-c', 'user.name=x', '-c', 'user.email=x@example.com', *a], capture_output=True, text=True, check=True)
    subprocess.run(['git', 'init', '-q', '-b', 'main', str(pro)], check=True)
    git('add', 'app.py'); git('commit', '-qm', 'PLANTsaves for goal 7'); git('branch', 'PLANTbranches'); git('remote', 'add', 'origin', 'https://github.com/me/lampshop.git')
    write(pro / 'old name.txt', 'moved ' * 40); git('add', 'old name.txt'); git('commit', '-qm', 'old'); git('mv', 'old name.txt', 'new \u00f6.txt'); git('commit', '-qm', 'renamed')
    for n in (1, 2):
        write(pro / 'app.py', f'"""PLANTfiles"""\nif cmd == "PLANTabilities": pass\n# {n}\n'); git('stash', 'push', '-qm', f'ASIDE{n}')
    write(pro / f'{KEY}.txt', 'x'); write(pro / 'PLANTunsaved \u4f60.txt', 'x')
    (home / 'logger').mkdir(parents=True); (home / 'hooks').mkdir(); (home / 'jobs').mkdir()
    db = sqlite3.connect(home / 'logger/logger.db')
    db.executescript('CREATE TABLE goals (id INTEGER PRIMARY KEY, at REAL, session TEXT, project TEXT, words TEXT, meaning TEXT, done REAL, by TEXT); CREATE TABLE logs (id INTEGER PRIMARY KEY, at REAL, session TEXT, project TEXT, title TEXT, body TEXT, tags TEXT, folded INTEGER);'
                     'CREATE TABLE state (kind TEXT, key TEXT, value TEXT, at REAL, session TEXT, account TEXT); CREATE TABLE calls (id INTEGER PRIMARY KEY, at REAL, session TEXT, account TEXT, project TEXT, tool TEXT, summary TEXT, ok INTEGER); CREATE TABLE folders (path TEXT PRIMARY KEY, owner TEXT, goal INTEGER, at REAL, safe TEXT, safe_at REAL); CREATE TABLE sessions (session TEXT PRIMARY KEY, first REAL, last REAL, project TEXT, cwd TEXT, doing TEXT, files TEXT); CREATE TABLE tasks (id INTEGER PRIMARY KEY, session TEXT, project TEXT, title TEXT, started REAL, ended REAL, outcome TEXT); CREATE TABLE folds (id INTEGER PRIMARY KEY, at REAL, session TEXT, project TEXT, title TEXT, summary TEXT, first REAL, last REAL, n INTEGER, active INTEGER)')
    db.executemany('INSERT INTO goals VALUES (?,9,?,?,?,?,NULL,NULL)', [(7, SID, str(pro).upper() if os.name == 'nt' else str(pro), 'PLANTgoals', 'm'), (8, OTHER, str(Path(tmp) / 'Lamp Shop 2'), 'STRANGER', 'm'), (9, SID, str(Path(tmp) / 'Radio Tower'), 'a second work', 'm')])
    db.executemany('INSERT INTO logs VALUES (?,9,?,?,?,?,NULL,0)', [(1, SID, 'elsewhere', 'PLANTnotes', f'the key is {TOLD}'), (2, OTHER, 'elsewhere', 'by name', 'NAMED the lamp shop is fine'), (3, OTHER, 'elsewhere', 'STRANGER', 'the lamp shopping list'), (4, OTHER, str(Path(tmp) / 'Lamp Shop 2'), 'STRANGER', 'x'), (5, 'eeeeeeee-5', 'Radio', 'STRANGER', 'a name, no folder'), (6, 'ffffffff-6', 'lampshop', 'BYITSNAME', 'x')])
    db.executemany('INSERT INTO state VALUES (?,?,?,9,NULL,NULL)', [('todo', 'goal 7/1-a', 'PLANTsteps'), ('todo', 'goal 8/1-a', 'STRANGER'), ('fact', 'x', 'PLANTstanding of lampshop'), ('timer', 't1', f'PLANTtimers {SID}'), ('schedule', 's1', 'NAMED2 lampshop'), ('fact', 'y', 'STRANGER')])
    db.executemany('INSERT INTO calls VALUES (NULL,9,?,NULL,NULL,?,NULL,?)', [(SID, 'PLANTactions', 1), (SID, 'PLANTactions', 0), (OTHER, 'STRANGER', 1)])
    db.execute('INSERT INTO folds VALUES (1,9,NULL,?,?,?,1,2,3,1)', (str(pro), 'day', 'PLANTsummaries')); db.execute('INSERT INTO folders VALUES (?,?,7,9,NULL,NULL)', (str(pro), 'KEEPERCHAT')); db.execute('INSERT INTO sessions VALUES (?,1,2,NULL,NULL,?,NULL)', (SID, 'ISDOING')); db.execute('INSERT INTO tasks VALUES (1,?,NULL,?,1,2,NULL)', (SID, 'OLDTASK')); db.execute('INSERT INTO tasks VALUES (2,?,NULL,?,1,2,NULL)', (OTHER, 'STRANGER')); db.commit(); db.close()
    talk = home / 'projects' / ('p' * 230)                  # longer than Windows shows by itself
    user = lambda t: json.dumps({'type': 'user', 'timestamp': '2026-05-01T10:00:00Z', 'message': {'role': 'user', 'content': t}}, separators=(',', ':'))
    mapped = 'My comments on the status "Lamp":\n\n<!-- attach: Door > Bell -->\n> PLANTcomment\n> second'
    write(talk / f'{SID}.jsonl', '\n'.join([json.dumps({'type': 'ai-title', 'aiTitle': 'PLANTchats'}, separators=(',', ':')), user('PLANTwords'), user('<!-- reply 1 -->\n> CLAUDESAID\n\nyes'), user(mapped), user('<task-notification>MACHINE'), '{"type":"user", broken', '{"half', '{"type":"user","message":"text"}', json.dumps({'type': 'assistant', 'timestamp': '2026-05-01T10:01:00Z', 'message': {'role': 'assistant', 'content': [{'type': 'text', 'text': 'PLANTreplies'}]}}, separators=(',', ':'))]) + '\n')
    spot = home / 'projects' / re.sub('[^A-Za-z0-9]', '-', os.path.realpath(pro))
    write(spot / 'cccccccc-3.jsonl', json.dumps({'type': 'user', 'cwd': os.path.realpath(pro), 'timestamp': '2026-05-02T10:00:00Z', 'message': {'role': 'user', 'content': 'NONOTEBOOK'}}, separators=(',', ':')) + '\n')
    write(Path(str(spot) + '-2') / 'dddddddd-4.jsonl', json.dumps({'type': 'user', 'cwd': os.path.realpath(pro) + ' 2', 'message': {'role': 'user', 'content': 'STRANGER'}}, separators=(',', ':')) + '\n')
    write(talk / f'{OTHER}.jsonl', user('STRANGER') + '\n')
    write(talk / SID / 'subagents/agent-1.jsonl', '{}'); write(talk / SID / 'subagents/agent-1.meta.json', '{"agentType": "worker", "description": "PLANThelpers"}')
    write(home / 'projects/p2/memory/lamp.md', 'PLANTmemory about the Lamp Shop'); write(home / 'projects/p2/memory/other.md', 'STRANGER'); write(home / 'projects/p2/memory/PERMANENT.md', f'lampshop KEYSECRET {KEY}')
    write(home / 'CLAUDE.md', 'STRANGER\nPLANTrules for lampshop\n'); write(home / 'PERMANENT.md', 'lampshop KEYSECRET')
    write(home / 'jobs/registry.json', json.dumps({'PLANTjobs': {'cmd': 'x', 'cwd': '/', 'goal': 7, 'started': 'now'}, 'STRANGER': {'cmd': 'x', 'cwd': '/', 'goal': 8}}))
    write(home / 'scheduled-tasks/PLANTschedules/SKILL.md', 'look after the lamp shop'); write(home / 'scheduled-tasks/STRANGER/SKILL.md', 'other')
    HUB = {'run': [{'databaseId': 1, 'name': 'PLANTrobots', 'conclusion': 'success', 'status': 'completed', 'headSha': 'abcdefabc', 'headBranch': 'main', 'createdAt': '2026-05-01T10:00:00Z'}], 'release': [{'tagName': 'v1', 'name': 'PLANTreleases', 'publishedAt': None, 'isDraft': True}],
           'issue': [{'number': 1, 'title': 'PLANTissues', 'state': 'OPEN', 'body': None, 'createdAt': None, 'comments': [{'body': 'ANSWERED'}]}], 'pr': []}
    real, asked = collect.run, []

    def hub(*cmd, **k):
        if cmd[0] != 'gh':
            return real(*cmd, **k)
        asked.append(cmd)
        return json.dumps(HUB[cmd[1]])

    before = {str(p): p.stat().st_mtime_ns for p in Path(('\\\\?\\' if os.name == 'nt' else '') + os.path.abspath(tmp)).rglob('*') if p.is_file() and '.git' not in p.parts}
    with mock.patch.object(collect, 'run', hub):
        was = os.getcwd(); os.chdir(pro)                                     # run from inside the project: a bare name in the notebook is still no folder of it
        facts = collect.collect([str(pro)], names=['Lamp Shop'], home=home)
        os.chdir(was)
    ok('nothing is changed', before == {str(p): p.stat().st_mtime_ns for p in Path(('\\\\?\\' if os.name == 'nt' else '') + os.path.abspath(tmp)).rglob('*') if p.is_file() and '.git' not in p.parts})
    P, whole = facts['places'], json.dumps(facts, ensure_ascii=False)
    for k in collect.PLACES:
        hit = [i for i in P[k]['items'] if f'PLANT{k}'.lower() in f"{i['title']} {i['text']}".lower()]
        ok(f'found: {k}', P[k]['state'] == 'read' and hit, P[k])
    ok('nothing of other projects', 'STRANGER' not in whole, re.findall(r'.{60}STRANGER.{40}', whole))
    ok('found by its name too', 'BYITSNAME' in whole and 'NAMED ' in whole and 'NAMED2' in whole)
    ok('no key and no key file', not [k for k in KEPT if k in whole] and 'token: short' in whole and 'KEYSECRET' not in whole and any(i['id'] == '.env' for i in P['files']['items']))
    ok('two equal actions are counted', P['actions']['items'][0]['text'] == '2 times, 1 of them failed')
    ok('your words: typed ones and comments from a map, not quotes, not machines', [i['text'] for i in P['words']['items']] == ['PLANTwords', 'yes', 'My comments on the status "Lamp":\n\nDoor > Bell:\nPLANTcomment\nsecond', 'NONOTEBOOK'], P['words'])
    ok('what stands beside the notes', all(w in whole for w in ('KEEPERCHAT', 'ISDOING', 'OLDTASK', 'ANSWERED', 'ASIDE1', 'ASIDE2')))
    ok('both names of a renamed file, with their real letters', 'old name.txt' in whole and 'new \u00f6.txt' in whole and any('Changed: new \u00f6.txt, old name.txt' in i['text'] for i in P['saves']['items']), [i['text'] for i in P['saves']['items']])
    ok('every line that cannot be read is named', '3 lines' in P['chats']['why'] and all(f'line {n}' in P['chats']['why'] for n in (6, 7, 8)), P['chats']['why'])
    ok('a chat with a second project says so', 'It also worked on: Radio Tower.' in next(i['text'] for i in P['chats']['items'] if i['id'] == SID), P['chats'])
    ok('things know their goal', any(i.get('goals') == [7] for i in P['saves']['items']) and P['jobs']['items'][0]['goals'] == [7])
    ok('the right house is asked', {c[c.index('-R') + 1] for c in asked} == {'me/lampshop'})
    ok('all of it is whole', collect.check(facts) == [], collect.check(facts))

    # one taken away: no page, and it is named
    data = {'name': 'P', 'parts': [{'name': 'A', 'does': 'B', 'steps': []}]}
    page = os.path.join(tmp, 'x.html')

    def refused(f, word):
        said = []
        with mock.patch('builtins.print', lambda *a, **k: said.append(' '.join(map(str, a)))):
            try:
                build.make('status', copy.deepcopy(data), page, f)
            except SystemExit as e:
                return 'REFUSED' in str(e) and any(word in s for s in said) and not os.path.exists(page)
    for k in collect.PLACES:
        less = copy.deepcopy(facts); gone = less['places'][k]['items'].pop()
        ok(f'refused, by name, without one of: {k}', refused(less, f"{k}/{gone['id']}"))
        none = copy.deepcopy(facts); del none['places'][k]
        ok(f'refused without the place: {k}', refused(none, f'PLACE missing: {k}'))
    made_up = copy.deepcopy(facts); made_up['places']['notes']['items'].append({'id': '99', 'title': 'x', 'text': '', 'when': ''}); ok('refused: shown but never found', refused(made_up, 'notes/99'))
    made_up = copy.deepcopy(facts); made_up['left']['notes/98'] = 'r'; ok('refused: left out what is not there', refused(made_up, 'notes/98'))
    ok('refused: no facts at all', refused({}, 'not one of collect.py'))

    kept = os.path.join(tmp, 'f.json'); collect.save(facts, kept)
    call = lambda *a: subprocess.run([sys.executable, collect.__file__, *a], capture_output=True, text=True, encoding='utf-8')
    ok('left out needs a reason', call('leave', kept, 'notes/1', ' ').returncode == 1 and call('leave', kept, 'notes/77', 'x').returncode == 1)
    ok('left out with one', call('leave', kept, 'notes/1', 'told elsewhere').returncode == 0)
    build.make('status', data, page, collect.load(kept)); text = Path(page).read_text(encoding='utf-8')
    n = collect.count(facts)[0]
    ok('the page holds every one of them', text.count('<article>') == n and f'{n} things' in text and f'{n - 1} are shown here, 1 are left out' in text and 'told elsewhere' in text and 'PLANTwords' in text, (n, text.count('<article>')))
    ok('show reads one place', 'PLANTwords' in call('show', kept, 'words').stdout and 'PLANTsaves' not in call('show', kept, 'words').stdout and call('show', kept, 'nope').returncode == 1)

    # places that fail are named, the rest is still found
    (home / 'logger/logger.db').write_bytes(b'broken' * 200); write(home / 'jobs/registry.json', '[]')

    def silent(*cmd, **k):
        if cmd[0] == 'gh':
            raise collect.Unread('gh did not answer')
        return real(*cmd, **k)
    with mock.patch.object(collect, 'run', silent):
        dark = collect.collect([str(pro)], [SID], home=home)
    ok('what cannot be read is named', {k for k, p in dark['places'].items() if p['state'] == 'not read'} == {'goals', 'steps', 'notes', 'summaries', 'standing', 'timers', 'actions', 'jobs', 'schedules', 'robots', 'releases', 'issues'}, {k: p['why'] for k, p in dark['places'].items() if p['state'] == 'not read'})
    ok('and all with a reason, the rest is there', collect.check(dark) == [] and dark['places']['words']['items'] and dark['places']['saves']['items'])
    lost = collect.collect([], home=home); ok('a torn notebook is never "no such place"', all(lost['places'][k]['state'] == 'not read' and lost['places'][k]['why'] for k in ('goals', 'notes', 'chats', 'words', 'replies', 'helpers')), {k: p['state'] for k, p in lost['places'].items()})
    write(pro / 'part/x.txt', 'x'); git('add', 'part'); git('commit', '-qm', 'INPART')
    with mock.patch.object(collect, 'run', silent):
        part = collect.collect([str(pro / 'part')], home=Path(tmp) / 'nobody')
    ok('a folder inside a bigger house: its own saves only', [i['title'] for i in part['places']['saves']['items']] == ['INPART'], part['places']['saves'])
    ok('and nothing of the bigger house: no name, branch, aside, robot', part['names'] == ['part'] and all(part['places'][k]['state'] == 'none' for k in ('branches', 'robots', 'releases', 'issues')) and 'ASIDE' not in json.dumps(part['places']['unsaved']), {k: part['places'][k]['found'] for k in ('branches', 'robots', 'unsaved')})
    empty = collect.collect([], home=Path(tmp) / 'nobody'); ok('nothing at all: no place, no invention', all(p['state'] == 'none' and p['why'] for p in empty['places'].values()) and collect.check(empty) == [], empty)
    ok('the home folder is no project', collect.collect([Path.home()], home=Path(tmp) / 'nobody')['places']['files']['state'] == 'not read')
    sys.path[:0] = [str(Path(collect.__file__).parents[3] / d) for d in ('hooks', 'logger')]; import logger, wake
    ok('a path is made long only once', all(str(f(f(str(home)))) == str(f(str(home))) for f in (collect.far, logger.far, wake.far)))
    # paths over 259 letters, usage without a reset time, a key in the words of a goal
    import datetime, scan
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'pstatus')); import status
    root = Path(('\\\\?\\' if os.name == 'nt' else '') + os.path.abspath(Path(tmp) / 'deep')); write(root / ('a' * 100) / ('b' * 100) / ('c' * 90 + '.py'), '"""PLANTdeep"""'); write(root / 'a.py', 'x = 1')
    far = scan.scan(os.path.join(tmp, 'deep')); ok('a very long path is seen and read', [f['about'] for f in far['files'] if 'ccc' in f['path']] == ['PLANTdeep'] and '?' not in far['root'], far)
    g = Path(tmp) / 'kept out'; [(g / d).mkdir(parents=True) for d in ('src/data é', 'data é', 'src/made/deep')]
    subprocess.run(['git', 'init', '-q', str(g)], check=True); (g / '.gitignore').write_text('/data é/\nmade/\n*.log\n', encoding='utf-8')
    for p in ('data é/1', 'data é/2', 'src/data é/keep.md', 'src/made/deep/x', 'src/a.log', 'new.md'): (g / p).write_text('x', encoding='utf-8')
    inv = scan.scan(str(g)); seen = {x['path'] for x in inv['files']}
    ok('whole folders Git ignores are counted, not walked; all else is listed', inv['skipped'] == {'.git': inv['skipped'].get('.git'), 'data é': 2, 'src/made': 1} and seen == {'.gitignore', 'src/data é/keep.md', 'src/a.log', 'new.md'}, (inv['skipped'], seen))
    write(Path(tmp) / 'usage.json', json.dumps({'A': {'hourly': {'percent': 5, 'resets_at': None, 'seen': '2026-01-01T00:00:00'}}, 'B': {'weekly': {'percent': 7, 'resets_at': '2099-01-01T00:00', 'seen': '2026-01-01T00:00:00'}}}))
    use = status.usage(Path(tmp) / 'usage.json', datetime.datetime.now()); ok('one meter without a reset time hides no account', [(u['name'], u['percent'], u['resets']) for u in use] == [('A, 5 hours', 5, 'not known'), ('B, week', 7, '2099-01-01 00:00')], use)
    ok('a key in the words of a goal is hidden', KEY not in json.dumps(status.hidden([{'words': f'use {KEY} now', 'n': 3, 't': (KEY, None)}])))
print('ALL OK' if not fails else f'{len(fails)} FAILED')
sys.exit(bool(fails))
