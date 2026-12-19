"""Read-only view of the Claude+ logger for the logger window: open goals (numbered inside their own session), their
todos, sessions alive now, latest notes. Never writes: goals and todos are changed only by the logger-keeper."""
import os, re, sqlite3, time
from pathlib import Path

DB = Path(os.environ.get('LOGGER_DB') or Path.home() / '.claude' / 'logger' / 'logger.db')
ALIVE_MIN = 15
TODO_KEY = re.compile(r'goal\s*#?(\d+)\s*/\s*(.*)')


def split_todo(v):
    """'step text; waits: JOB' -> ('step text', 'JOB')"""
    w = re.search(r'waits:\s*([^;)]+)', v or '')
    return re.sub(r';?\s*\(?waits:.*$', '', v or '').strip(), (w.group(1).strip() if w else '')


def focus_session(c):
    """The session the owner is looking at: the one with the newest tool call (hooks log every call with its session)."""
    r = c.execute("select session from calls where session is not null and session not like 'pid-%' order by id desc limit 1").fetchone()
    return r[0] if r else ''


def snapshot(notes=40, session=None):
    """Session side, never global: only the goals, steps and notes of one session (default: the one in front)."""
    if not DB.exists(): return {'error': f'No logger notebook at {DB}', 'goals': [], 'notes': [], 'loose': [], 'alive': 0, 'session': ''}
    c = sqlite3.connect(f'file:{DB}?mode=ro', uri=True, timeout=10)
    try: sid = session if session is not None else focus_session(c)
    except sqlite3.Error: sid = session or ''
    now = time.time()
    sess = {r[0]: {'last': r[1] or 0, 'doing': r[2] or ''} for r in c.execute('select session, last, doing from sessions')}
    rows = list(c.execute('select id, session, project, words, meaning, at, done, by from goals order by id'))
    seen, num = {}, {}
    for r in rows:
        seen[r[1]] = seen.get(r[1], 0) + 1
        num[r[0]] = seen[r[1]]
    todos = list(c.execute("select key, value from state where kind='todo' order by key"))
    goals, used = [], set()
    for r in reversed([r for r in rows if r[6] is None]):   # every session's open goals; the page groups them per session, this one first
        mine = []
        for k, v in todos:
            m = TODO_KEY.match(k or '')
            if m and int(m.group(1)) == r[0]:
                used.add(k)
                what, waits = split_todo(v)
                mine.append({'step': m.group(2), 'what': what, 'waits': waits})
        s = sess.get(r[1])
        goals.append({'id': r[0], 'n': num[r[0]], 'session': r[1] or '', 'current': r[1] == sid, 'alive': bool(s) and now - s['last'] < ALIVE_MIN * 60,
                      'doing': s['doing'] if s else '', 'project': os.path.basename((r[2] or '').rstrip('\\/')) or (r[2] or ''),
                      'words': r[3] or '', 'meaning': r[4] or '', 'at': time.strftime('%b %d %H:%M', time.localtime(r[5] or 0)),
                      'other': bool(r[7]), 'todos': mine})
    loose = []   # steps of other sessions' goals are not this session's: never shown here
    ns = [{'at': time.strftime('%H:%M', time.localtime(r[0] or 0)), 'day': time.strftime('%b %d', time.localtime(r[0] or 0)),
           'title': r[1] or '', 'body': (r[2] or '')[:600], 'project': os.path.basename((r[3] or '').rstrip('\\/'))}
          for r in c.execute('select at, title, body, project from logs order by id desc limit ?', (int(notes) * 4,))]
    alive = 1 if sid in sess and now - sess[sid]['last'] < ALIVE_MIN * 60 else 0
    c.close()
    return {'error': '' if sid else 'No session found yet: the logger has no tool calls with a session.', 'goals': goals, 'loose': loose, 'notes': ns, 'alive': alive,
            'session': sid, 'doing': sess.get(sid, {}).get('doing', '')}


def open_todos():
    """Count shown on the bar button: todos of open goals (0 when the notebook is missing)."""
    try:
        d = snapshot(notes=0)
        return sum(len(g['todos']) for g in d['goals'])
    except Exception:
        return 0
