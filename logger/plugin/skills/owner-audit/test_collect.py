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
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding='utf-8')


KEY = 'ghp_' + 'a1' * 20
SID, OTHER = 'aaaaaaaa-1', 'bbbbbbbb-2'
with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
    home, pro = Path(tmp) / 'u/.claude', Path(tmp) / 'Lamp Shop'
    # every plant is one word that stands nowhere else
    write(pro / 'app.py', '"""PLANTfiles"""\nif cmd == "PLANTabilities": pass\n')
    write(pro / '.env', f'SECRET={KEY}')
    git = lambda *a: subprocess.run(['git', '-C', str(pro), '-c', 'user.name=x', '-c', 'user.email=x@example.com', *a], capture_output=True, text=True, check=True)
    subprocess.run(['git', 'init', '-q', '-b', 'main', str(pro)], check=True)
    git('add', 'app.py'); git('commit', '-qm', 'PLANTsaves for goal 7'); git('branch', 'PLANTbranches'); git('remote', 'add', 'origin', 'https://github.com/me/lampshop.git')
    write(pro / 'PLANTunsaved \u4f60.txt', 'x')
    (home / 'logger').mkdir(parents=True); (home / 'hooks').mkdir(); (home / 'jobs').mkdir()
    db = sqlite3.connect(home / 'logger/logger.db')
    db.executescript('CREATE TABLE goals (id INTEGER PRIMARY KEY, at REAL, session TEXT, project TEXT, words TEXT, meaning TEXT, done REAL, by TEXT); CREATE TABLE logs (id INTEGER PRIMARY KEY, at REAL, session TEXT, project TEXT, title TEXT, body TEXT, tags TEXT, folded INTEGER);'
                     'CREATE TABLE state (kind TEXT, key TEXT, value TEXT, at REAL, session TEXT, account TEXT); CREATE TABLE calls (id INTEGER PRIMARY KEY, at REAL, session TEXT, account TEXT, project TEXT, tool TEXT, summary TEXT, ok INTEGER); CREATE TABLE folds (id INTEGER PRIMARY KEY, at REAL, session TEXT, project TEXT, title TEXT, summary TEXT, first REAL, last REAL, n INTEGER, active INTEGER)')
    db.executemany('INSERT INTO goals VALUES (?,9,?,?,?,?,NULL,NULL)', [(7, SID, str(pro).upper() if os.name == 'nt' else str(pro), 'PLANTgoals', 'm'), (8, OTHER, str(Path(tmp) / 'Lamp Shop 2'), 'STRANGER', 'm')])
    db.executemany('INSERT INTO logs VALUES (?,9,?,?,?,?,NULL,0)', [(1, SID, 'elsewhere', 'PLANTnotes', f'the key is {KEY}'), (2, OTHER, 'elsewhere', 'by name', 'NAMED the lamp shop is fine'), (3, OTHER, 'elsewhere', 'STRANGER', 'the lamp shopping list'), (4, OTHER, str(Path(tmp) / 'Lamp Shop 2'), 'STRANGER', 'x')])
    db.executemany('INSERT INTO state VALUES (?,?,?,9,NULL,NULL)', [('todo', 'goal 7/1-a', 'PLANTsteps'), ('todo', 'goal 8/1-a', 'STRANGER'), ('fact', 'x', 'PLANTstanding of lampshop'), ('timer', 't1', f'PLANTtimers {SID}'), ('schedule', 's1', 'NAMED2 lampshop'), ('fact', 'y', 'STRANGER')])
    db.executemany('INSERT INTO calls VALUES (NULL,9,?,NULL,NULL,?,NULL,?)', [(SID, 'PLANTactions', 1), (SID, 'PLANTactions', 0), (OTHER, 'STRANGER', 1)])
    db.execute('INSERT INTO folds VALUES (1,9,NULL,?,?,?,1,2,3,1)', (str(pro), 'day', 'PLANTsummaries')); db.commit(); db.close()
    door = sqlite3.connect(home / 'hooks/door.db'); door.execute('CREATE TABLE log (at REAL, sid TEXT, what TEXT, said TEXT)'); door.executemany('INSERT INTO log VALUES (9,?,?,?)', [(SID, 'PLANTdoor', 'yes'), (SID, 'PLANTdoor', 'yes'), (OTHER, 'STRANGER', 'yes')]); door.commit(); door.close()
    talk = home / 'projects/p1'
    user = lambda t: json.dumps({'type': 'user', 'timestamp': '2026-05-01T10:00:00Z', 'message': {'role': 'user', 'content': t}}, separators=(',', ':'))
    mapped = 'My comments on the status "Lamp":\n\n<!-- attach: Door > Bell -->\n> PLANTcomment\n> second'
    write(talk / f'{SID}.jsonl', '\n'.join([json.dumps({'type': 'ai-title', 'aiTitle': 'PLANTchats'}, separators=(',', ':')), user('PLANTwords'), user('<!-- reply 1 -->\n> CLAUDESAID\n\nyes'), user(mapped), user('<task-notification>MACHINE'), '{"type":"user", broken']) + '\n')
    write(talk / f'{OTHER}.jsonl', user('STRANGER') + '\n')
    write(talk / SID / 'subagents/agent-1.jsonl', '{}'); write(talk / SID / 'subagents/agent-1.meta.json', '{"agentType": "worker", "description": "PLANThelpers"}')
    write(home / 'projects/p2/memory/lamp.md', 'PLANTmemory about the Lamp Shop'); write(home / 'projects/p2/memory/other.md', 'STRANGER'); write(home / 'projects/p2/memory/PERMANENT.md', f'lampshop KEYSECRET {KEY}')
    write(home / 'CLAUDE.md', 'STRANGER\nPLANTrules for lampshop\n'); write(home / 'PERMANENT.md', 'lampshop KEYSECRET')
    write(home / 'jobs/registry.json', json.dumps({'PLANTjobs': {'cmd': 'x', 'cwd': '/', 'goal': 7, 'started': 'now'}, 'STRANGER': {'cmd': 'x', 'cwd': '/', 'goal': 8}}))
    write(home / 'scheduled-tasks/PLANTschedules/SKILL.md', 'look after the lamp shop'); write(home / 'scheduled-tasks/STRANGER/SKILL.md', 'other')
    HUB = {'run': [{'databaseId': 1, 'name': 'PLANTrobots', 'conclusion': 'success', 'status': 'completed', 'headSha': 'abcdefabc', 'headBranch': 'main', 'createdAt': '2026-05-01T10:00:00Z'}], 'release': [{'tagName': 'v1', 'name': 'PLANTreleases', 'publishedAt': None, 'isDraft': True}],
           'issue': [{'number': 1, 'title': 'PLANTissues', 'state': 'OPEN', 'body': None, 'createdAt': None}], 'pr': []}
    real, asked = collect.run, []

    def hub(*cmd, **k):
        if cmd[0] != 'gh':
            return real(*cmd, **k)
        asked.append(cmd)
        return json.dumps(HUB[cmd[1]])

    before = {str(p): p.stat().st_mtime_ns for p in Path(tmp).rglob('*') if p.is_file() and '.git' not in p.parts}
    with mock.patch.object(collect, 'run', hub):
        facts = collect.collect([str(pro)], names=['Lamp Shop'], home=home)
    ok('nothing is changed', before == {str(p): p.stat().st_mtime_ns for p in Path(tmp).rglob('*') if p.is_file() and '.git' not in p.parts})
    P, whole = facts['places'], json.dumps(facts, ensure_ascii=False)
    for k in collect.PLACES:
        hit = [i for i in P[k]['items'] if f'PLANT{k}'.lower() in f"{i['title']} {i['text']}".lower()]
        ok(f'found: {k}', P[k]['state'] == 'read' and hit, P[k])
    ok('nothing of other projects', 'STRANGER' not in whole, re.findall(r'.{60}STRANGER.{40}', whole))
    ok('found by its name too', 'NAMED ' in whole and 'NAMED2' in whole)
    ok('no key and no key file', KEY not in whole and 'KEYSECRET' not in whole and any(i['id'] == '.env' for i in P['files']['items']))
    ok('two equal things stay two', len(P['door']['items']) == 2 and len({i['id'] for i in P['door']['items']}) == 2 and P['actions']['items'][0]['text'] == '2 times, 1 of them failed')
    ok('your words: typed ones and comments from a map, not quotes, not machines', [i['text'] for i in P['words']['items']] == ['PLANTwords', 'yes', 'My comments on the status "Lamp":\n\nDoor > Bell:\nPLANTcomment\nsecond'], P['words'])
    ok('a line that cannot be read is named', 'line 6' in P['chats']['why'], P['chats']['why'])
    ok('things know their goal', P['saves']['items'][0]['goals'] == [7] and P['jobs']['items'][0]['goals'] == [7])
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
    (home / 'logger/logger.db').write_bytes(b'broken' * 200); write(home / 'jobs/registry.json', '{')

    def silent(*cmd, **k):
        if cmd[0] == 'gh':
            raise collect.Unread('gh did not answer')
        return real(*cmd, **k)
    with mock.patch.object(collect, 'run', silent):
        dark = collect.collect([str(pro)], [SID], home=home)
    ok('what cannot be read is named', {k for k, p in dark['places'].items() if p['state'] == 'not read'} == {'goals', 'steps', 'notes', 'summaries', 'standing', 'timers', 'actions', 'jobs', 'schedules', 'robots', 'releases', 'issues'}, {k: p['why'] for k, p in dark['places'].items() if p['state'] == 'not read'})
    ok('and all with a reason, the rest is there', collect.check(dark) == [] and dark['places']['words']['items'] and dark['places']['saves']['items'])
    empty = collect.collect([], home=Path(tmp) / 'nobody'); ok('nothing at all: no place, no invention', all(p['state'] == 'none' and p['why'] for p in empty['places'].values()) and collect.check(empty) == [], empty)
    ok('the home folder is no project', collect.collect([Path.home()], home=Path(tmp) / 'nobody')['places']['files']['state'] == 'not read')
print('ALL OK' if not fails else f'{len(fails)} FAILED')
sys.exit(bool(fails))
