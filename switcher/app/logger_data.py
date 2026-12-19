"""Read-only view of the Claude+ logger for the logger window, organised by session: every session that wrote a goal,
a step or a note, each with ALL its goals (open and done), their steps, and ALL its notes. Never writes: goals and
steps are changed only by the logger-keeper."""
import os, re, sqlite3, time
from pathlib import Path

DB = Path(os.environ.get('LOGGER_DB') or Path.home() / '.claude' / 'logger' / 'logger.db')
ALIVE_MIN = 15
TODO_KEY = re.compile(r'goal\s*#?(\d+)\s*/\s*(.*)')


def split_todo(v):
    """'step text; waits: JOB' -> ('step text', 'JOB')"""
    w = re.search(r'waits:\s*([^;)]+)', v or '')
    return re.sub(r';?\s*\(?waits:.*$', '', v or '').strip(), (w.group(1).strip() if w else '')


def group_of(session, project):
    """Notes written from a plain command line carry a made-up 'pid-…' session: one group per project instead."""
    s = session or ''
    if not s or s.startswith('pid-'):
        return 'cli:' + os.path.basename((project or '').rstrip('\\/'))
    return s


def _open():
    if not DB.exists(): raise FileNotFoundError(f'No logger notebook at {DB}')
    return sqlite3.connect(f'file:{DB}?mode=ro', uri=True, timeout=10)


def focus_session(c):
    """The session the owner is looking at: the one with the newest tool call."""
    try:
        r = c.execute("select session from calls where session is not null and session not like 'pid-%' order by id desc limit 1").fetchone()
    except sqlite3.Error:
        return ''
    return r[0] if r else ''


def _todos_by_goal(c):
    out = {}
    for k, v in c.execute("select key, value from state where kind='todo' order by key"):
        m = TODO_KEY.match(k or '')
        if m:
            what, waits = split_todo(v)
            out.setdefault(int(m.group(1)), []).append({'step': m.group(2), 'what': what, 'waits': waits})
    return out


def sessions():
    """Every session with anything in the logger, newest activity first; the one in front is marked current."""
    try: c = _open()
    except FileNotFoundError as e: return {'error': str(e), 'sessions': [], 'current': ''}
    now = time.time(); cur = focus_session(c)
    live = {r[0]: {'last': r[1] or 0, 'doing': r[2] or ''} for r in c.execute('select session, last, doing from sessions')}
    try:                                                          # every tool call is logged: the surest sign of life
        for sid, at in c.execute("select session, max(at) from calls where at > ? and session not like 'pid-%' group by session", (now - ALIVE_MIN * 60,)):
            l = live.setdefault(sid, {'last': 0, 'doing': ''}); l['last'] = max(l['last'], at or 0)
    except sqlite3.Error: pass
    todos = _todos_by_goal(c); S = {}
    def get(key, project):
        return S.setdefault(key, {'id': key, 'project': os.path.basename((project or '').rstrip('\\/')), 'open': 0, 'done': 0,
                                  'steps': 0, 'notes': 0, 'last': 0, 'goal_title': '', 'note_title': ''})
    for gid, at, sess, project, words, done in c.execute('select id, at, session, project, words, done from goals order by id'):
        s = get(group_of(sess, project), project); s['last'] = max(s['last'], at or 0, done or 0)
        if done: s['done'] += 1
        else: s['open'] += 1; s['steps'] += len(todos.get(gid, [])); s['goal_title'] = words or s['goal_title']
    for sess, project, n, last, title in c.execute(
            'select session, project, count(*), max(at), (select title from logs l2 where l2.session is l.session order by id desc limit 1) '
            'from logs l group by session, project'):
        s = get(group_of(sess, project), project); s['notes'] += n; s['last'] = max(s['last'], last or 0); s['note_title'] = s['note_title'] or (title or '')
    for k, s in S.items():
        l = live.get(k, {})
        s['alive'] = bool(l) and now - l['last'] < ALIVE_MIN * 60
        s['last'] = max(s['last'], l.get('last', 0))
        s['current'] = k == cur
        s['cli'] = k.startswith('cli:')
        s['title'] = ('Command line · ' + (s['project'] or 'no folder')) if s['cli'] else \
            (l.get('doing') or s['goal_title'] or s['note_title'] or 'Session ' + k[:8])
        s['when'] = time.strftime('%b %d %H:%M', time.localtime(s['last'])) if s['last'] else ''
        del s['goal_title'], s['note_title']
    c.close()
    order = sorted(S.values(), key=lambda s: (not s['current'], not s['alive'], -s['last']))
    return {'error': '', 'sessions': order, 'current': cur}


def session(key, notes=400):
    """One session in full: all its goals (open first, newest first) with steps, and its notes, newest first."""
    try: c = _open()
    except FileNotFoundError as e: return {'error': str(e), 'goals': [], 'notes': []}
    todos = _todos_by_goal(c); rows = list(c.execute('select id, at, session, project, words, meaning, done, by from goals order by id'))
    seen, num = {}, {}
    for r in rows: seen[r[2]] = seen.get(r[2], 0) + 1; num[r[0]] = seen[r[2]]
    fmt = lambda t: time.strftime('%b %d %H:%M', time.localtime(t)) if t else ''
    goals = [{'id': r[0], 'n': num[r[0]], 'words': r[4] or '', 'meaning': r[5] or '', 'at': fmt(r[1]), 'done': fmt(r[6]),
              'other': bool(r[7]), 'todos': todos.get(r[0], [])} for r in rows if group_of(r[2], r[3]) == key]
    goals.sort(key=lambda g: (bool(g['done']), -g['id']))
    if key.startswith('cli:'):
        q = "select at, title, body, tags, session, project from logs where (session is null or session like 'pid-%') order by id desc"
        ns = [r for r in c.execute(q) if group_of(r[4], r[5]) == key][:int(notes)]
    else:
        ns = list(c.execute('select at, title, body, tags, session, project from logs where session=? order by id desc limit ?', (key, int(notes))))
    c.close()
    return {'error': '', 'id': key, 'goals': goals,
            'notes': [{'at': time.strftime('%H:%M', time.localtime(r[0] or 0)), 'day': time.strftime('%a %b %d', time.localtime(r[0] or 0)),
                       'title': r[1] or '', 'body': r[2] or '', 'tags': r[3] or ''} for r in ns]}


def search(q, limit=200):
    """Sessions whose goals, steps or notes mention q (any case), with how many hits each."""
    q = (q or '').strip().lower()
    if not q: return {}
    try: c = _open()
    except FileNotFoundError: return {}
    like = f'%{q}%'; hits = {}; goal_key = {}
    for gid, sess, project, words, meaning in c.execute('select id, session, project, words, meaning from goals'):
        k = group_of(sess, project); goal_key[gid] = k
        if q in f'{words} {meaning}'.lower(): hits[k] = hits.get(k, 0) + 1
    for k, v in c.execute("select key, value from state where kind='todo'"):
        m = TODO_KEY.match(k or '')
        if m and int(m.group(1)) in goal_key and q in f'{k} {v}'.lower():
            g = goal_key[int(m.group(1))]; hits[g] = hits.get(g, 0) + 1
    for sess, project in c.execute('select session, project from logs where lower(title) like ? or lower(body) like ? limit ?', (like, like, int(limit) * 20)):
        k = group_of(sess, project); hits[k] = hits.get(k, 0) + 1
    c.close()
    return hits


def open_todos():
    """Count shown on the bar button: steps of every open goal (0 when the notebook is missing)."""
    try:
        return sum(s['steps'] for s in sessions()['sessions'])
    except Exception:
        return 0
