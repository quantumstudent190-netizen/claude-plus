"""python test_rehearsal.py    the whole account switch with a pretend Claude, about a minute. The app is real programs that lock their files, renew their sign-in,
have a child and do not close when asked; the server is a file that knows which sign-ins still count; the wake-up runs as in real life. Nothing here
sees the real Claude: the switcher is told the pretend app's process numbers, and every folder is a new temporary one."""
import json, os, subprocess, sys, tempfile, time
from pathlib import Path
T = Path(tempfile.mkdtemp()); HOME = T / 'user'; BIN = T / 'bin'
for d in (HOME / '.claude/projects/x', HOME / '.claude/sessions', BIN, T / 'data/Network'): d.mkdir(parents=True)
os.environ.update(CLAUDE_SWITCH_DATA=str(T / 'data'), CLAUDE_SWITCH_HOME=str(HOME / '.claude/claude-switch'), USERPROFILE=str(HOME), PATH=str(BIN) + os.pathsep + os.environ['PATH'])
sys.path.insert(0, str(Path(__file__).resolve().parent)); import switch as S, badge as B
assert str(S.DATA).startswith(str(T)) and str(S.HOME).startswith(str(T)) and str(Path.home()) == str(HOME), 'not in the temporary folders'

(T / 'app.py').write_text('''
import ctypes, json, os, subprocess, sys, time
T = sys.argv[1]; data = T + "/data/"
if len(sys.argv) > 2: time.sleep(300); sys.exit()
subprocess.Popen([sys.executable, __file__, T, "child"], creationflags=0x08000000)
key = open(data + "Network/Cookies").read() if os.path.exists(data + "Network/Cookies") else ""
cfg = json.load(open(data + "config.json")); good = json.load(open(T + "/server.json")); who = good.get(key)
ok = bool(who) and cfg.get("lastKnownAccountUuid") == who
if ok: cfg["oauth:tokenCacheV2"] = "renewed %s" % time.time(); json.dump(cfg, open(data + "config.json", "w"))
if key: k = ctypes.WinDLL("kernel32"); k.CreateFileW(data + "Network/Cookies", 0x80000000, 0, None, 3, 0, None)      # as Claude does: nobody else may read it now
open(T + "/screen", "w").write("home of " + who if ok else "login page")
time.sleep(300)
''')
(T / 'cli.py').write_text('import sys, os; open(os.path.join(os.path.dirname(__file__), "woken", sys.argv[sys.argv.index("--resume") + 1] + ".%d" % os.getpid()), "w"); print("done")')
(T / 'woken').mkdir()      # one file for each wake-up: three programs that add to one file at the same moment lose lines on Windows
(BIN / 'claude.cmd').write_text(f'@"{sys.executable}" "{T / "cli.py"}" %*\n')


def pids():
    import psutil
    out = []
    for p in psutil.process_iter(['cmdline']):
        if str(T / 'app.py') in (p.info['cmdline'] or []): out.append(p.pid)
    return out


def opened():
    (T / 'screen').unlink(missing_ok=True); subprocess.Popen([sys.executable, str(T / 'app.py'), str(T)], creationflags=0x08000000)
    for _ in range(100):
        if (T / 'screen').exists() and (t := (T / 'screen').read_text()): return t
        time.sleep(.1)
    raise AssertionError('the pretend Claude did not open')


def server(change=None):
    f = T / 'server.json'; d = json.loads(f.read_text()) if f.exists() else {}
    if change: change(d); f.write_text(json.dumps(d))
    return d


n = [0]
def sign_in(who):
    """by hand, on the login page: the server gives a new key"""
    S.close_app(); n[0] += 1; key = f'key{n[0]}'; server(lambda d: d.update({key: who})); (T / 'data/Network/Cookies').write_text(key)
    (T / 'data/config.json').write_text(json.dumps({'oauth:tokenCache': 't' + key, 'oauth:tokenCacheV2': 'v' + key, 'lastKnownAccountUuid': who, 'lastActiveOrgUuid': 'o' + who})); assert opened() == 'home of ' + who


def log_out():
    S.close_app(); key = (T / 'data/Network/Cookies').read_text(); server(lambda d: d.pop(key)); (T / 'data/Network/Cookies').unlink()


def switch(to): assert S.main(['switch', to, '--here']) == 0, 'the switch to ' + to + ' failed'; return (T / 'screen').read_text()


def chat(sid, *more, error=None, status=None):
    at = time.strftime('%Y-%m-%dT%H:%M:%S.000Z', time.gmtime(time.time() - 60))
    lines = [{'type': 'user', 'message': {'content': 'hello'}, 'cwd': str(T), 'permissionMode': 'default', 'timestamp': at}, {'type': 'assistant', 'message': {'model': '<synthetic>' if error else 'm', 'content': []}, 'error': error, 'timestamp': at}, *more]
    (HOME / f'.claude/projects/x/{sid}.jsonl').write_text('\n'.join(map(json.dumps, lines)) + '\n')
    if status: (HOME / f'.claude/sessions/{sid}.json').write_text(json.dumps({'pid': os.getpid(), 'sessionId': sid, 'status': status}))


S.app_pids, S.open_app, S.sync_chats = pids, opened, lambda: ''
resume, asked = S.resume, []
S.resume = lambda s, t: (asked.append(s[0]), 'noted')[1]
try:
    sign_in('U-A'); S.main(['save', 'Ablit', '--no-restart']) if not pids() else (S.close_app(), S.main(['save', 'Ablit', '--no-restart']), opened())
    assert S.main(['add', 'Quantum', '--here']) == 0 and (T / 'screen').read_text() == 'login page'; sign_in('U-B')
    assert switch('Ablit') == 'home of U-A' and switch('Quantum') == 'home of U-B' and switch('Ablit') == 'home of U-A'; print('switching to and fro: no login page')
    try: (T / 'data/Network/Cookies').read_bytes(); raise AssertionError('the pretend app does not lock its file')
    except PermissionError: pass

    notice = {'type': 'user', 'message': {'content': '<task-notification>a helper failed</task-notification>'}}
    chat('limit'), chat('limit-then-notice', notice, error='rate_limit'), chat('limit', error='rate_limit'), chat('busy', status='busy'), chat('quiet', status='idle'), chat('saved', status='idle'); (S.HOME / 'primed').mkdir(); (S.HOME / 'primed/saved.stopped').touch()      # 'saved' stopped for the switch at 95%
    S.resume = resume; assert switch('Quantum') == 'home of U-B'; S.resume = lambda s, t: 'noted'; assert not (S.HOME / 'primed').exists(); (HOME / '.claude/sessions/busy.json').unlink(); began = time.time()

    assert switch('Ablit') == 'home of U-A'; log_out(); sign_in('U-B'); S.heal(); told = json.loads(S.run('json', '', False)); assert told['ended'] == ['Ablit'] and told['current'] == 'Quantum', told
    went = []; keep = S.detach; S.detach = went.append; B.busy = lambda quiet=90: False; B.WAIT = S.HOME / 'waiting.json'; B.auto_switch('Quantum', {'Quantum': {'percent': 100}, 'Ablit': {'percent': 0}}); S.detach = keep; assert went == []; print('logged out by hand: noticed, and no switch to it by itself')
    assert switch('Ablit') == 'login page'; sign_in('U-A'); S.heal(); assert switch('Quantum') == 'home of U-B' and switch('Ablit') == 'home of U-A' and json.loads(S.run('json', '', False))['ended'] == []; print('one sign-in later: switching works again')

    awake = lambda: sorted(f.stem for f in (T / 'woken').iterdir())
    while time.time() - began < 90 and len(awake()) < 4: time.sleep(1)
    time.sleep(4); woken = awake()
    assert woken == ['busy', 'limit', 'limit-then-notice', 'saved'], woken; print('woken, once each:', *woken); print('ok')
finally:
    import psutil
    for p in pids(): psutil.Process(p).kill()
