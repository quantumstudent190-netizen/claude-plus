"""Claude desktop account switcher. One app, one sign-in at a time: swaps the
files that hold the sign-in while Claude is closed. Values are moved, never read.
Usage: switch.py list | current | save NAME | switch NAME | add NAME | remove NAME
       [--no-restart]  (skip closing/reopening Claude; for tests and manual use)"""
import json, os, re, shutil, subprocess, sys, time
from pathlib import Path

def _find_data():
    """Claude desktop keeps its data in one of these places, depending on how it was installed."""
    if os.environ.get('CLAUDE_SWITCH_DATA'): return Path(os.environ['CLAUDE_SWITCH_DATA'])
    local, roaming = Path(os.environ.get('LOCALAPPDATA', '')), Path(os.environ.get('APPDATA', ''))
    for p in [local / 'Claude-Data' / 'claude_pzs8sxrjxfjjc', roaming / 'Claude']:
        if (p / 'config.json').exists(): return p
    return local / 'Claude-Data' / 'claude_pzs8sxrjxfjjc'
DATA = _find_data()
HOME = Path(os.environ.get('CLAUDE_SWITCH_HOME') or Path.home() / '.claude' / 'claude-switch')
FILES = ['Network/Cookies', 'Network/Cookies-journal']          # claude.ai session cookie
KEYS = ['oauth:tokenCache', 'oauth:tokenCacheV2', 'lastKnownAccountUuid', 'lastActiveOrgUuid']
APP = 'shell:AppsFolder\\Claude_pzs8sxrjxfjjc!Claude'
NO_WIN = 0x08000000

class Fail(Exception): pass

def state():
    p = HOME / 'state.json'
    return json.loads(p.read_text()) if p.exists() else {'current': None}

def put_state(s):
    HOME.mkdir(parents=True, exist_ok=True)
    tmp = HOME / 'state.json.tmp'; tmp.write_text(json.dumps(s)); os.replace(tmp, HOME / 'state.json')

def accounts():
    d = HOME / 'accounts'
    return sorted(p.name for p in d.iterdir() if (p / 'auth.json').exists()) if d.exists() else []

def check_name(n):
    if not n or n.strip() != n or any(c in n for c in '\\/:*?"<>|') or n in ('.', '..'):
        raise Fail(f'bad account name: {n!r}')

def read_config():
    p = DATA / 'config.json'
    if not p.exists(): raise Fail(f'Claude data not found: {p}')
    return json.loads(p.read_text(encoding='utf-8'))

def write_config(cfg):
    p = DATA / 'config.json'; tmp = p.with_suffix('.json.switchtmp')
    tmp.write_text(json.dumps(cfg, indent=2), encoding='utf-8'); os.replace(tmp, p)

def save(name):
    check_name(name)
    cfg = read_config()
    if not any(k in cfg for k in KEYS[:2]): raise Fail('Claude is not signed in: nothing to save')
    dst = HOME / 'accounts' / name; tmp = dst.with_name(name + '.tmp')
    shutil.rmtree(tmp, ignore_errors=True); (tmp / 'Network').mkdir(parents=True)
    try:
        for f in FILES:
            if (DATA / f).exists(): shutil.copy2(DATA / f, tmp / f)
    except OSError:
        shutil.rmtree(tmp, ignore_errors=True); raise
    (tmp / 'auth.json').write_text(json.dumps({k: cfg[k] for k in KEYS if k in cfg}))
    old = dst.with_name(name + '.old'); shutil.rmtree(old, ignore_errors=True)
    if dst.exists(): os.replace(dst, old)
    os.replace(tmp, dst); shutil.rmtree(old, ignore_errors=True)
    s = state(); s['current'] = name; put_state(s)

def restore(name):
    src = HOME / 'accounts' / name
    if not (src / 'auth.json').exists(): raise Fail(f'no saved account called {name!r}')
    bak = HOME / 'last-before-switch'; shutil.rmtree(bak, ignore_errors=True); (bak / 'Network').mkdir(parents=True)
    for f in FILES + ['config.json']:
        if (DATA / f).exists(): shutil.copy2(DATA / f, bak / f)
    for f in FILES:
        if (src / f).exists(): shutil.copy2(src / f, DATA / f)
        elif (DATA / f).exists(): os.remove(DATA / f)
    cfg = read_config(); auth = json.loads((src / 'auth.json').read_text())
    for k in KEYS: cfg.pop(k, None)
    cfg.update(auth); write_config(cfg)

def sign_out_locally():
    """Empty sign-in for adding a new account, without /logout (which can revoke the saved token)."""
    for f in FILES:
        if (DATA / f).exists(): os.remove(DATA / f)
    cfg = read_config()
    for k in KEYS: cfg.pop(k, None)
    write_config(cfg)

def app_pids():
    """Claude desktop's own processes (not the Claude Code command line, which is also claude.exe)."""
    import psutil
    out = []
    for p in psutil.process_iter(['name', 'exe']):
        exe = (p.info['exe'] or '')
        if (p.info['name'] or '').lower() == 'claude.exe' and ('\\WindowsApps\\Claude_' in exe or '\\AnthropicClaude\\' in exe):
            out.append(p.pid)
    return out

def close_app():
    """Ask Claude to close, give it 1.5 s to save, then end what is left. Files are touched only after."""
    import psutil
    pids = app_pids()
    if not pids: return
    subprocess.run(['taskkill'] + sum([['/PID', str(p)] for p in pids], []), capture_output=True, creationflags=NO_WIN)
    procs = [psutil.Process(p) for p in pids if psutil.pid_exists(p)]
    _, alive = psutil.wait_procs(procs, timeout=1.5)
    for p in alive:
        try: p.kill()
        except psutil.NoSuchProcess: pass
    psutil.wait_procs(alive, timeout=3)
    if app_pids(): raise Fail('Claude would not close; nothing was changed')

def open_app():
    squirrel = Path(os.environ.get('LOCALAPPDATA', '')) / 'AnthropicClaude' / 'claude.exe'
    target = str(squirrel) if 'WindowsApps' not in str(DATA) and squirrel.exists() and DATA.name == 'Claude' else APP
    subprocess.Popen(['explorer.exe', target], creationflags=NO_WIN)

def usage():
    p = HOME / 'usage.json'
    try: return json.loads(p.read_text('utf-8'))
    except Exception: return {}

def session_info(sid):
    """(id, folder, permission mode) of a Claude Code session by id, or None."""
    files = list((Path.home() / '.claude' / 'projects').glob(f'*/{sid}.jsonl'))
    return _read_session(files[0]) if files else None

def _read_session(f):
    import re
    with open(f, 'rb') as h:
        h.seek(max(0, h.seek(0, 2) - 400000)); tail = h.read().decode('utf-8', 'ignore')
    m = re.findall(r'"cwd":\s*"((?:[^"\\]|\\.)*)"', tail); cwd = json.loads('"' + m[-1] + '"') if m else None
    m = re.findall(r'"permissionMode":\s*"(\w+)"', tail); mode = m[-1] if m else None
    return f.stem, cwd, mode

OUTBOX = HOME / 'outbox.json'
def tell(sid, text):
    """Queue a message for a session; it is sent (claude -p --resume) when Claude has usage free."""
    box = json.loads(OUTBOX.read_text('utf-8')) if OUTBOX.exists() else []
    box.append({'session': sid, 'text': text}); tmp = OUTBOX.with_suffix('.tmp'); tmp.write_text(json.dumps(box)); os.replace(tmp, OUTBOX)
    return f'queued for {sid}'

def flush_outbox():
    if not OUTBOX.exists(): return
    box = json.loads(OUTBOX.read_text('utf-8')); OUTBOX.unlink()
    for m in box:
        info = session_info(m['session'])
        if info: resume(info, m['text'])

def latest_session():
    """(session id, folder, permission mode) of the Claude Code session written to last."""
    files = sorted((Path.home() / '.claude' / 'projects').glob('*/*.jsonl'), key=lambda p: p.stat().st_mtime)
    return _read_session(files[-1]) if files else None

def resume(session, text):
    """Continue a Claude Code session after a switch or reset: a detached helper waits 3 min (limits can lag),
    then sends the message, and retries every 5 min (up to 12 h) while Claude still answers with a usage limit."""
    if not session or not shutil.which('claude'): return 'no session resumed'
    detach(['_resume', json.dumps({'session': list(session), 'text': text})]); return f'will resume session {session[0]} in 3 min'

def _resume_loop(job):
    sid, cwd, mode = job['session']; exe = shutil.which('claude')
    cmd = [exe, '-p', '--resume', sid, job['text']] + (['--permission-mode', mode] if mode in ('bypassPermissions', 'acceptEdits') else [])
    time.sleep(180)
    with open(HOME / 'resume.log', 'a', encoding='utf-8') as log:
        for n in range(144):
            f = next((Path.home() / '.claude' / 'projects').glob(f'*/{sid}.jsonl'), None)
            if f and time.time() - f.stat().st_mtime < 120:      # it is already working again: leave it alone
                log.write(f'{time.strftime("%H:%M")} {sid}: already running, no message sent\n'); return
            r = subprocess.run(cmd, cwd=cwd if cwd and os.path.isdir(cwd) else None, stdin=subprocess.DEVNULL,
                               capture_output=True, text=True, encoding='utf-8', errors='replace', creationflags=NO_WIN)
            out = (r.stdout + r.stderr)[-2000:]
            log.write(f'{time.strftime("%H:%M")} {sid} try {n + 1}: {out.strip()[-300:]}\n'); log.flush()
            if not re.search(r"hit your .*limit|usage limit|rate limit", out, re.I): return
            time.sleep(300)

def _browsers():
    try:
        import browser_ext; return browser_ext.names()
    except Exception: return []

def run_checks(cmd, name):
    check_name(name)
    if cmd == 'save':
        if not any(k in read_config() for k in KEYS[:2]): raise Fail('Claude is not signed in: nothing to save')
        return
    if cmd == 'switch' and name not in accounts(): raise Fail(f'no saved account called {name!r}')
    if cmd == 'add' and name in accounts(): raise Fail(f'{name!r} already exists')
    if cmd == 'switch' and name == state()['current']: raise Fail(f'already on {name}')
    if not state()['current'] and any(k in read_config() for k in KEYS[:2]):
        raise Fail('the account signed in now has no name yet: run save NAME first, or it would be lost')

def run(cmd, name, restart):
    s = state()
    if cmd == 'list': return '\n'.join(('* ' if a == s['current'] else '  ') + a for a in accounts()) or '(no accounts saved)'
    if cmd == 'current': return s['current'] or '(unknown)'
    if cmd == 'json': return json.dumps({'accounts': accounts(), 'current': s['current'], 'signedIn': any(k in read_config() for k in KEYS[:2]),
                                         'theme': read_config().get('userThemeMode', 'system'),
                                         'syncBrowser': bool(s.get('syncBrowser')), 'browsers': _browsers(),
                                         'autoSwitch': s.get('autoSwitch', True), 'usage': usage()})
    if cmd == 'auto':
        if name not in ('on', 'off'): raise Fail('auto takes on or off')
        s['autoSwitch'] = name == 'on'; put_state(s); return 'auto switch ' + name
    if cmd == '_resume': _resume_loop(json.loads(name)); return ''
    if cmd == 'tell':                            # tell SESSION_ID "text": sent once usage is free
        sid, _, text = name.partition(' '); return tell(sid, text or 'Continue the work.')
    if cmd == 'browser':                         # open the current account's browser window (used by a hook)
        import browser_ext; return browser_ext.open_for(s['current'] or 'default') or 'no browser with the Claude extension'
    if cmd == 'sync':
        if name not in ('on', 'off'): raise Fail('sync takes on or off')
        s['syncBrowser'] = name == 'on'; put_state(s)
        return 'browser extension sync ' + name
    if cmd == 'remove':
        check_name(name)
        if name not in accounts(): raise Fail(f'no saved account called {name!r}')
        shutil.rmtree(HOME / 'accounts' / name)
        try: import browser_ext; browser_ext.forget(name)
        except Exception: pass
        if s['current'] == name: s['current'] = None; put_state(s)
        return f'removed {name}'
    run_checks(cmd, name)
    if cmd == 'save':
        if restart: close_app()
        save(name)
        if restart: open_app()
        return f'saved current sign-in as {name}'
    if restart: close_app()
    leaving = s['current']
    if s['current'] and s['current'] != name and any(k in read_config() for k in KEYS[:2]):
        save(s['current'])                       # tokens refresh: keep the leaving account's newest copy
    if cmd == 'switch': restore(name); s = state(); s['current'] = name
    elif cmd == 'add': sign_out_locally(); s = state(); s['current'] = name
    else: raise Fail(f'unknown command {cmd!r}')
    put_state(s)
    note = ''
    if s.get('syncBrowser'):                     # this account's own browser window, with the Claude extension
        try:
            import browser_ext; m = browser_ext.open_for(name, first=cmd == 'add')
            if m: note = '; ' + m
        except Exception as e: note = f'; browser window not opened: {e}'
    if restart: open_app()
    return f'{cmd} {name}: done' + note + ('; sign in now (it is saved automatically on the next switch)' if cmd == 'add' else '')

def detach(args):
    """Run this command again outside Claude's process tree, so closing Claude does not stop it."""
    HOME.mkdir(parents=True, exist_ok=True)
    log = open(HOME / 'switch.log', 'a', encoding='utf-8')
    log.write(time.strftime('%Y-%m-%d %H:%M:%S ') + ' '.join(args) + '\n'); log.flush()
    cmd = [sys.executable, '-u', __file__, '--here'] + args
    flags = 0x00000008 | 0x00000200 | NO_WIN                 # detached, own process group, no window
    try:   # leave any job object too, so closing Claude cannot stop it
        subprocess.Popen(cmd, stdout=log, stderr=log, stdin=subprocess.DEVNULL, creationflags=flags | 0x01000000, close_fds=True)
    except OSError:    # the job forbids leaving it: start inside it (still detached from Claude's own tree)
        subprocess.Popen(cmd, stdout=log, stderr=log, stdin=subprocess.DEVNULL, creationflags=flags, close_fds=True)

def main(argv):
    restart = '--no-restart' not in argv
    want = '--resume-latest' in argv
    args = [a for a in argv if a not in ('--no-restart', '--here', '--resume-latest')]
    if not args: print(__doc__); return 2
    if restart and '--here' not in argv and args[0] in ('switch', 'add', 'save'):
        try: run_checks(args[0], args[1] if len(args) > 1 else '')
        except Fail as e: print('error:', e, file=sys.stderr); return 1
        detach(args + (['--resume-latest'] if want else [])); print(f'{args[0]} {args[1]}: Claude will close and reopen in a few seconds'); return 0
    try:
        session = latest_session() if want and '--here' in argv else None   # read before Claude closes
        print(run(args[0], ' '.join(args[1:]) if args[0] == 'tell' else (args[1] if len(args) > 1 else ''), restart))
        if session: print(resume(session, f'Claude account switched to {args[1]} (usage limit reached on the other one). Continue the work where you left off.'))
        if '--here' in argv and args[0] == 'switch': flush_outbox()
        return 0
    except OSError as e:
        print('error: file problem, nothing half-done is kept:', e, file=sys.stderr)
        if restart and '--here' in argv and not app_pids(): open_app()
        return 1
    except Fail as e:
        print('error:', e, file=sys.stderr); return 1

if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
