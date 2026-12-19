"""Tests for the Claude+ additions: logger data, the live usage feed, the bar button text, the add-account button CSS,
and that the logger window page is wired to its API. Throwaway notebook and usage file: the real ones are never touched.
Run: python -u test_plus.py"""
import datetime as D, json, os, re, sqlite3, sys, tempfile, time, unittest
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
        d = logger_data.snapshot()
        self.assertIn('No logger notebook', d['error']); self.assertEqual(d['goals'], [])
        self.assertEqual(logger_data.open_todos(), 0)

    def test_numbers_todos_waits_alive(self):
        now = time.time()
        notebook([(G, (1, now, 'A', r'C:\x\Proj', 'a1', 'm', None, None)), (G, (2, now, 'B', '', 'b1', '', None, 'A')),
                  (G, (3, now, 'A', r'C:\x\Proj\\', 'a2', 'm2', None, None)), (G, (4, now, 'A', '', 'a3 done', '', now, None)),
                  (T, ('goal 3/build', 'do it; waits: owner')), (T, ('goal #3 / test', 'run tests (waits: ci-job)')),
                  (T, ('goal 2/x', '')), (T, ('goal 4/old', 'done goal')), (T, ('loose', 'no goal')), (T, ('goal 99/ghost', 'gone')),
                  ("INSERT INTO sessions VALUES (?,?,?,?,?,?,?)", ('A', now, now, '', '', 'writing tests', '')),
                  ("INSERT INTO sessions VALUES (?,?,?,?,?,?,?)", ('B', now - 9999, now - 9999, '', '', 'old', '')),
                  ("INSERT INTO logs (at, session, title, body, project) VALUES (?,?,?,?,?)", (now, 'A', 'hi \U0001F600', 'body', r'C:\p\Q')),
                  ("INSERT INTO logs (at, session, title, body, project) VALUES (?,?,?,?,?)", (now, 'B', 'not mine', '', '')),
                  ("INSERT INTO calls (session, tool) VALUES (?,?)", ('B', 'Bash')), ("INSERT INTO calls (session, tool) VALUES (?,?)", ('A', 'Read')),
                  ("INSERT INTO calls (session, tool) VALUES (?,?)", ('pid-9', 'Bash'))])
        d = logger_data.snapshot()                                   # session side: the one with the newest call (A), never pid- ones
        self.assertEqual(d['session'], 'A')
        self.assertEqual([(g['id'], g['n']) for g in d['goals']], [(3, 2), (1, 1)])   # newest first, done and other sessions hidden
        self.assertEqual([g['id'] for g in logger_data.snapshot(session='B')['goals']], [2])
        self.assertEqual(logger_data.snapshot(session='nobody')['goals'], [])
        g3 = d['goals'][0]
        self.assertEqual(g3['project'], 'Proj'); self.assertTrue(g3['alive']); self.assertEqual(g3['doing'], 'writing tests')
        self.assertEqual(sorted((t['step'], t['what'], t['waits']) for t in g3['todos']), [('build', 'do it', 'owner'), ('test', 'run tests', 'ci-job')])
        b = logger_data.snapshot(session='B')['goals'][0]; self.assertFalse(b['alive']); self.assertTrue(b['other'])
        self.assertEqual(d['loose'], [])                              # other sessions' steps never leak in
        self.assertEqual([n['title'] for n in d['notes']], ['hi \U0001F600']); self.assertEqual(d['notes'][0]['project'], 'Q')
        self.assertEqual(d['alive'], 1); self.assertEqual(logger_data.open_todos(), 2)

    def test_nasty_text_and_nulls(self):
        nasty = "'; DROP TABLE goals; -- <script>x</script> \u4e2d" + 'z' * 100000
        notebook([(G, (1, None, 'S', None, nasty, None, None, None)), (T, ('goal 1/s', None))])
        d = logger_data.snapshot(session='S')
        self.assertEqual(d['goals'][0]['words'], nasty); self.assertEqual(d['goals'][0]['meaning'], '')
        self.assertEqual(d['goals'][0]['todos'], [{'step': 's', 'what': '', 'waits': ''}])

    def test_no_calls_named(self):
        notebook([(G, (1, 0, 'A', '', 'w', '', None, None))])
        self.assertIn('No session found', logger_data.snapshot()['error'])

    def test_read_only(self):
        notebook([(G, (1, 0, 'A', '', 'w', '', None, None))])
        before = Path(os.environ['LOGGER_DB']).read_bytes(); logger_data.snapshot()
        self.assertEqual(Path(os.environ['LOGGER_DB']).read_bytes(), before)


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

    def test_gap_on_every_layout(self):
        import badge
        chip = lambda l, r, t=500: ('Add', l, t, r, t + 28); model = lambda l, t=500, n='Model: Opus': (n, l, t, l + 90, t + 28)
        self.assertEqual(badge.gap_in([chip(10, 40), model(400)]), (40, 500, 400, 528))                  # chat, bar at the bottom
        self.assertEqual(badge.gap_in([chip(310, 340, 300), model(700, 300)]), (340, 300, 700, 328))     # home, bar in the middle, sidebar open
        self.assertEqual(badge.gap_in([chip(10, 40), chip(45, 80), model(400)]), (80, 500, 400, 528))     # nearest chip on the left
        self.assertIsNone(badge.gap_in([model(400)]))                                                     # no chip: no gap
        self.assertIsNone(badge.gap_in([chip(10, 40)]))                                                   # no model button (settings)
        self.assertIsNone(badge.gap_in([chip(10, 40, 100), model(400)]))                                  # chip on another row
        hidden = model(400, 900); shown = model(400, 500)                                                 # two screens kept: the visible one
        self.assertEqual(badge.gap_in([chip(10, 40), shown, chip(10, 40, 900), hidden], lambda b: b[2] != 900), (40, 500, 400, 528))
        self.assertIsNone(badge.gap_in([chip(10, 40, 900), hidden, model(400, 500)], lambda b: False))

    def test_add_button_has_no_square_hover(self):
        css = (HERE / 'ui.html').read_text('utf-8')
        self.assertNotRegex(css, r'(?<![\w.-])\.add:hover\{')               # the old square hover rule is gone
        self.assertIn('.addin{', css); self.assertIn('border-radius:inherit', css.split('.addin{')[1].split('}')[0])
        self.assertIn('box-shadow:none', css.split('.addin{')[1].split('}')[0])
        self.assertNotIn("'button.add'", css); self.assertNotIn('button.add)', css)

    def test_logger_page_wired(self):
        html = (HERE / 'logger.html').read_text('utf-8')
        for name in ('api().logger()', 'api().copy(', 'api().close()', 'function draw', 'pywebviewready'): self.assertIn(name, html)
        self.assertNotIn('linear', re.sub(r'linear-gradient', '', html))       # no linear motion
        self.assertNotIn('innerHTML=g.', html); self.assertNotIn('innerHTML=n.', html)   # data only via textContent

    def test_ui_api_has_logger_and_pages(self):
        src = (HERE / 'ui.py').read_text('utf-8')
        for name in ("'logger': 'Claude+ logger'", 'def logger(self)', 'def copy(self', "'logger': 'logger.html'"): self.assertIn(name, src)
        cl = (HERE / 'claude_look.py').read_text('utf-8')
        self.assertIn("'logger': 'Claude+ logger'", cl)


if __name__ == '__main__':
    unittest.main(verbosity=1)
