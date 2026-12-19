"""Tests for the Claude+ additions: logger data, the live usage feed, the bar button text, the add-account button CSS,
and that the logger window page is wired to its API. Throwaway notebook and usage file: the real ones are never touched.
Run: python -u test_plus.py"""
import time, datetime as D, json, os, re, sqlite3, sys, tempfile, time, unittest
from pathlib import Path
HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
TMP = Path(tempfile.mkdtemp())
os.environ['LOGGER_DB'] = str(TMP / 'logger.db')
import logger_data, usage_store, usage_feed
usage_store.USAGE = TMP / 'usage.json'

SCHEMA = """CREATE TABLE logs (id INTEGER PRIMARY KEY, at REAL, session TEXT, project TEXT, title TEXT, body TEXT, tags TEXT);
CREATE TABLE sessions (session TEXT PRIMARY KEY, first REAL, last REAL, project TEXT, cwd TEXT, doing TEXT, files TEXT);
CREATE TABLE goals (id INTEGER PRIMARY KEY, at REAL, session TEXT, project TEXT, words TEXT, meaning TEXT, done REAL, by TEXT);
CREATE TABLE calls (id INTEGER PRIMARY KEY, at REAL, session TEXT, account TEXT, project TEXT, tool TEXT, summary TEXT, ok INTEGER);
CREATE TABLE state (kind TEXT, key TEXT, value TEXT, at REAL, session TEXT, account TEXT, PRIMARY KEY (kind, key));"""


def notebook(rows=()):
    p = Path(os.environ['LOGGER_DB'])
    if p.exists(): p.unlink()
    c = sqlite3.connect(p); c.executescript(SCHEMA)
    for sql, args in rows: c.execute(sql, args)
    c.commit(); c.close()


G = 'INSERT INTO goals (id, at, session, project, words, meaning, done, by) VALUES (?,?,?,?,?,?,?,?)'
T = "INSERT INTO state (kind, key, value, at) VALUES ('todo',?,?,0)"


class LoggerData(unittest.TestCase):
    def test_missing_notebook_named(self):
        p = Path(os.environ['LOGGER_DB'])
        if p.exists(): p.unlink()
        self.assertIn('No logger notebook', logger_data.sessions()['error'])
        self.assertIn('No logger notebook', logger_data.session('A')['error'])
        self.assertEqual(logger_data.search('x'), {}); self.assertEqual(logger_data.open_todos(), 0)

    def test_every_session_every_goal_every_note(self):
        now = time.time(); L = "INSERT INTO logs (at, session, project, title, body) VALUES (?,?,?,?,?)"
        C = "INSERT INTO calls (at, session, tool) VALUES (?,?,?)"
        notebook([(G, (1, now - 99, 'A', r'C:\\p\\Proj', 'first', 'm1', None, None)), (G, (2, now - 50, 'B', 'P2', 'other', '', None, 'x')),
                  (G, (3, now - 10, 'A', r'C:\\p\\Proj', 'second', 'm3', now - 5, None)),       # done goals are kept, never hidden
                  (T, ('goal 1/build', 'do it; waits: owner')), (T, ('goal 2/run', 'go')), (T, ('goal 3/old', 'x')),
                  (L, (now - 3, 'A', 'Proj', 'hello \U0001F600', 'body text')), (L, (now - 2, 'pid-77', r'C:\\p\\Proj', 'from cli', '')),
                  (L, (now - 1, 'pid-88', r'C:\\p\\Proj', 'cli two', '')), (L, (now - 400, 'C', 'Q', 'only notes', '')),
                  (C, (now - 30, 'B', 'Bash')), (C, (now - 20, 'A', 'Read')), (C, (now - 10, 'pid-9', 'Bash'))])
        d = logger_data.sessions(); ids = [s['id'] for s in d['sessions']]
        self.assertEqual(d['current'], 'A'); self.assertEqual(ids[0], 'A')                     # the session in front first
        self.assertEqual(set(ids), {'A', 'B', 'C', 'cli:Proj'})                                 # pid- notes grouped per project, none lost
        S = {s['id']: s for s in d['sessions']}
        self.assertEqual((S['A']['open'], S['A']['done'], S['A']['steps'], S['A']['notes']), (1, 1, 1, 1))
        self.assertEqual(S['cli:Proj']['notes'], 2); self.assertTrue(S['cli:Proj']['title'].startswith('Command line'))
        self.assertTrue(S['A']['alive'] and S['B']['alive']); self.assertFalse(S['C']['alive'])   # alive from the call record
        self.assertEqual(sum(s['open'] + s['done'] for s in d['sessions']), 3)
        a = logger_data.session('A')
        self.assertEqual([(g['id'], g['n'], bool(g['done'])) for g in a['goals']], [(1, 1, False), (3, 2, True)])   # open first
        self.assertEqual(a['goals'][0]['todos'], [{'step': 'build', 'what': 'do it', 'waits': 'owner'}])
        self.assertEqual([n['title'] for n in a['notes']], ['hello \U0001F600'])
        self.assertEqual([n['title'] for n in logger_data.session('cli:Proj')['notes']], ['cli two', 'from cli'])
        self.assertEqual(logger_data.session('nobody')['goals'], [])
        self.assertEqual(logger_data.search('BUILD'), {'A': 1}); self.assertEqual(logger_data.search('cli'), {'cli:Proj': 2})
        self.assertEqual(logger_data.search('  '), {}); self.assertEqual(logger_data.open_todos(), 2)

    def test_nasty_text_and_nulls(self):
        nasty = "'; DROP TABLE goals; -- <script>x</script> \u4e2d" + 'z' * 100000
        notebook([(G, (1, None, 'S', None, nasty, None, None, None)), (T, ('goal 1/s', None)), (T, ('junk key', 'x'))])
        d = logger_data.sessions(); self.assertEqual(d['sessions'][0]['id'], 'S')
        g = logger_data.session('S')['goals'][0]; self.assertEqual(g['words'], nasty); self.assertEqual(g['todos'][0]['what'], '')
        self.assertEqual(logger_data.search("'; drop"), {'S': 1})

    def test_top_bar_gap(self):
        import badge
        W = (-8, -8, 1928, 1088); btn = lambda n, l, r, t=8, b=36: (n, l, t, r, b)
        live = [btn('Menu', 12, 40), btn('Back', 74, 102), btn('Title', 325, 563), btn('More', 560, 589),
                btn('Activity', 1675, 1703), btn('Show side panel', 1739, 1767), btn('Close', 1874, 1920, 0, 44), btn('Env', 1840, 1920, 56, 80)]
        self.assertEqual(badge.top_gap(live, W), (601, 8, 1663, 36))                    # measured on the owner's screen
        self.assertEqual(badge.top_gap(live[:4], W), (601, 8, 1916, 36))            # nothing right of centre: up to the edge
        self.assertIsNone(badge.top_gap([], W))                                          # no bar found
        self.assertIsNone(badge.top_gap([btn('Wide', 0, 950), btn('Right', 960, 1000)], W))   # no room left
        self.assertEqual(badge.top_gap([btn('Env', 10, 50, 56, 80)], W), None)          # rows below the bar never count

    def test_read_only(self):
        notebook([(G, (1, 0, 'A', '', 'w', '', None, None))])
        before = Path(os.environ['LOGGER_DB']).read_bytes()
        logger_data.sessions(); logger_data.session('A'); logger_data.search('w')
        self.assertEqual(before, Path(os.environ['LOGGER_DB']).read_bytes())


class UsageFeed(unittest.TestCase):
    def setUp(self):
        if usage_store.USAGE.exists(): usage_store.USAGE.unlink()

    def test_both_meters_and_top(self):
        n = usage_feed.feed([{'kind': 'five_hour', 'percentUsed': 63, 'resetsAt': '2026-12-19T19:50:00Z'},
                             {'kind': 'seven_day', 'percentUsed': 87.4, 'resetsAt': '2026-12-23T09:00:00.000Z'},
                             {'kind': 'spend_limit', 'percentUsed': 5}, {'kind': 'five_hour'}], 'Q')
        self.assertEqual(n, 2)
        q = json.loads(usage_store.USAGE.read_text())['Q']
        self.assertEqual((q['hourly']['percent'], q['weekly']['percent'], q['percent']), (63, 87, 63))
        local = D.datetime.fromisoformat('2026-12-19T19:50:00+00:00').astimezone().replace(tzinfo=None)
        self.assertEqual(q['hourly']['resets_at'], local.isoformat(timespec='minutes'))
        self.assertEqual(q['weekly']['window'], 'weekly')
        self.assertEqual(usage_store.load()['Q'], q)                                      # read back through the store's own reader

    def test_full_weekly_blocks(self):
        usage_feed.feed([{'kind': 'five_hour', 'percentUsed': 10, 'resetsAt': '2026-12-19T19:50:00Z'},
                         {'kind': 'seven_day', 'percentUsed': 100, 'resetsAt': '2026-12-23T09:00:00Z'}], 'Q')
        self.assertEqual(json.loads(usage_store.USAGE.read_text())['Q']['percent'], 100)   # top = the meter that blocks

    def test_other_accounts_kept_and_no_reset(self):
        usage_store.USAGE.write_text(json.dumps({'A': {'percent': 97}}))
        usage_feed.feed([{'kind': 'five_hour', 'percentUsed': 1}], 'Q')
        d = json.loads(usage_store.USAGE.read_text())
        self.assertEqual(d['A'], {'percent': 97}); self.assertIsNone(d['Q']['resets'])

    def test_corrupt_file_recovers(self):
        usage_store.USAGE.write_text('{not json')
        usage_feed.feed([{'kind': 'five_hour', 'percentUsed': 5}], 'Q')
        self.assertEqual(json.loads(usage_store.USAGE.read_text())['Q']['percent'], 5)


class Page(unittest.TestCase):
    def test_badge_text(self):
        import badge
        self.assertEqual(badge.badge_text(0), '\u2713'); self.assertEqual(badge.badge_text(-1), '\u2713'); self.assertEqual(badge.badge_text(7), '\u2713 7')

    def test_fit_every_bar_width(self):
        import badge
        self.assertIs(badge.fit((30, 60), 200), True); self.assertIs(badge.fit((30, 60), 94), True)
        self.assertIs(badge.fit((30, 60), 93), False); self.assertIs(badge.fit((30, 60), 64), False)
        self.assertIsNone(badge.fit((30, 60), 63)); self.assertIsNone(badge.fit((30, 60), 0))

    def test_add_button_has_no_square_hover(self):
        css = (HERE / 'ui.html').read_text('utf-8')
        self.assertNotRegex(css, r'(?<![\w.-])\.add:hover\{')               # the old square hover rule is gone
        self.assertIn('.addin{', css); self.assertIn('border-radius:inherit', css.split('.addin{')[1].split('}')[0])
        self.assertIn('box-shadow:none', css.split('.addin{')[1].split('}')[0])
        self.assertNotIn("'button.add'", css); self.assertNotIn('button.add)', css)

    def test_logger_page_wired(self):
        html = (HERE / 'logger.html').read_text('utf-8')
        for name in ('api().logger()', 'api().session(', 'api().search(', 'api().keeper(', 'api().copy(', 'api().close()', 'function draw', 'pywebviewready'): self.assertIn(name, html)
        self.assertNotIn('linear', re.sub(r'linear-gradient', '', html))       # no linear motion
        self.assertNotIn('innerHTML=g.', html); self.assertNotIn('innerHTML=n.', html)   # data only via textContent

    def test_ui_api_has_logger_and_pages(self):
        src = (HERE / 'ui.py').read_text('utf-8')
        for name in ("'logger': 'Claude+ logger'", 'def logger(self)', 'def session(self', 'def search(self', 'def keeper(self', "'--agent', 'logger-keeper'", 'claude-haiku-5-5', 'def copy(self', "'logger': 'logger.html'"): self.assertIn(name, src)
        cl = (HERE / 'claude_look.py').read_text('utf-8')
        self.assertIn("'logger': 'Claude+ logger'", cl)


if __name__ == '__main__':
    unittest.main(verbosity=1)
