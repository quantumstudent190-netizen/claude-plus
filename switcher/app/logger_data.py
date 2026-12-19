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


def snapshot(notes=40):
    if not DB.exists(): return {'error': f'No logger notebook at {DB}', 'goals': [], 'notes': [], 'loose': [], 'alive': 0}
    c = sqlite3.connect(f'file:{DB}?mode=ro', uri=True, timeout=10)
    now = time.time()
    sess = {r[0]: {'last': r[1] or 0, 'doing': r[2] or ''} for r in c.execute('select session, last, doing from sessions')}
    rows = list(c.execute('select id, session, project, words, meaning, at, done, by from goals order by id'))
    seen, num = {}, {}
    for r in rows:
        seen[r[1]] = seen.get(r[1], 0) + 1
        num[r[0]] = seen[r[1]]
    todos = list(c.execute("select key, value from state where kind='todo' order by key"))
    goals, used = [], set()
    for r in reversed([r for r in rows if r[6] is None]):
        mine = []
        for k, v in todos:
            m = TODO_KEY.match(k or '')
            if m and int(m.group(1)) == r[0]:
                used.add(k)
                what, waits = split_todo(v)
                mine.append({'step': m.group(2), 'what': what, 'waits': waits})
        s = sess.get(r[1])
        goals.append({'id': r[0], 'n': num[r[0]], 'session': r[1] or '', 'alive': bool(s) and now - s['last'] < ALIVE_MIN * 60,
                      'doing': s['doing'] if s else '', 'project': os.path.basename((r[2] or '').rstrip('\\/')) or (r[2] or ''),
                      'words': r[3] or '', 'meaning': r[4] or '', 'at': time.strftime('%b %d %H:%M', time.localtime(r[5] or 0)),
                      'other': bool(r[7]), 'todos': mine})
    loose = [{'key': k or '', 'what': v or ''} for k, v in todos if k not in used]
    ns = [{'at': time.strftime('%H:%M', time.localtime(r[0] or 0)), 'day': time.strftime('%b %d', time.localtime(r[0] or 0)),
           'title': r[1] or '', 'body': (r[2] or '')[:600], 'project': os.path.basename((r[3] or '').rstrip('\\/'))}
          for r in c.execute('select at, title, body, project from logs order by id desc limit ?', (int(notes),))]
    alive = sum(1 for s in sess.values() if now - s['last'] < ALIVE_MIN * 60)
    c.close()
    return {'error': '', 'goals': goals, 'loose': loose, 'notes': ns, 'alive': alive}


def open_todos():
    """Count shown on the bar button: todos of open goals (0 when the notebook is missing)."""
    try:
        d = snapshot(notes=0)
        return sum(len(g['todos']) for g in d['goals'])
    except Exception:
        return 0
