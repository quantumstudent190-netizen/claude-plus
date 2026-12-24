"""python test_rehearsal.py    the whole account switch with a pretend Claude, half a minute. The app is real programs that lock their files, renew their sign-in,
have a child and do not close when asked; the server is a file that knows which sign-ins still count; the wake-up runs as in real life. Nothing here
sees the real Claude: the switcher is told the pretend app's process numbers, and every folder is a new temporary one."""
import json, os, subprocess, sys, tempfile, time
from pathlib import Path
T = Path(tempfile.mkdtemp()); HOME = T / 'user'
for d in (HOME / '.claude/projects/x', HOME / '.claude/sessions', T / 'data/Network'): d.mkdir(parents=True)
os.environ.update(CLAUDE_SWITCH_DATA=str(T / 'data'), CLAUDE_SWITCH_HOME=str(HOME / '.claude/claude-switch'), USERPROFILE=str(HOME))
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
resume, awake = S.resume, []
S.resume = lambda s, t: 'noted'; S.detach = lambda a: None
def link(sid):
    """the app opens the chat, and Claude Code runs the real start hook there: exit code 2 wakes it"""
    r = subprocess.run([sys.executable, str(Path(__file__).resolve().parents[2] / 'logger/hooks/wake.py')], input=json.dumps({'session_id': sid}), capture_output=True, text=True, env={**os.environ, 'CLAUDE_CODE_ENTRYPOINT': 'claude-desktop'})
    if r.returncode == 2 and 'account switcher' in r.stderr: awake.append(sid)
S.open_link = link
try:
    sign_in('U-A'); S.main(['save', 'Ablit', '--no-restart']) if not pids() else (S.close_app(), S.main(['save', 'Ablit', '--no-restart']), opened())
    assert S.main(['add', 'Quantum', '--here']) == 0 and (T / 'screen').read_text() == 'login page'; sign_in('U-B')
    assert switch('Ablit') == 'home of U-A' and switch('Quantum') == 'home of U-B' and switch('Ablit') == 'home of U-A'; print('switching to and fro: no login page')
    try: (T / 'data/Network/Cookies').read_bytes(); raise AssertionError('the pretend app does not lock its file')
    except PermissionError: pass

    notice = {'type': 'user', 'message': {'content': '<task-notification>a helper failed</task-notification>'}}
    chat('limit'), chat('limit-then-notice', notice, error='rate_limit'), chat('limit', error='rate_limit'), chat('busy', status='busy'), chat('quiet', status='idle'), chat('saved', status='idle'); (S.HOME / 'primed').mkdir(); (S.HOME / 'marks').mkdir(); (S.HOME / 'marks/saved.txt').write_text('on')      # 'saved' is idle and not done
    S.resume = resume; assert switch('Quantum') == 'home of U-B'; [(HOME / f'.claude/sessions/{x}.json').unlink() for x in ('busy', 'saved')]; S.wake_all(wait=2); assert sorted(awake) == ['busy', 'limit', 'limit-then-notice', 'saved'], awake; print('woken in the app, once each:', *awake); S.resume = lambda s, t: 'noted'; assert not (S.HOME / 'primed').exists()

    assert switch('Ablit') == 'home of U-A'; log_out(); sign_in('U-B'); S.heal(); told = json.loads(S.run('json', '', False)); assert told['ended'] == ['Ablit'] and told['current'] == 'Quantum', told
    went = []; keep = S.detach; S.detach = went.append; B.busy = lambda quiet=90: False; B.WAIT = S.HOME / 'waiting.json'; B.auto_switch('Quantum', {'Quantum': {'percent': 100}, 'Ablit': {'percent': 0}}); S.detach = keep; assert went == []; print('logged out by hand: noticed, and no switch to it by itself')
    assert switch('Ablit') == 'login page'; sign_in('U-A'); S.heal(); assert switch('Quantum') == 'home of U-B' and switch('Ablit') == 'home of U-A' and json.loads(S.run('json', '', False))['ended'] == []; print('one sign-in later: switching works again')
    assert len(awake) == 4, awake; print('ok')
finally:
    import psutil
    for p in pids(): psutil.Process(p).kill()
