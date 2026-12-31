"""Claude desktop account switcher. One app, one sign-in at a time: swaps the
files that hold the sign-in while Claude is closed. Values are moved, never read.
Usage: switch.py list | current | save NAME | switch NAME | add NAME | remove NAME
       [--no-restart]  (skip closing/reopening Claude; for tests and manual use)"""
import contextlib, ctypes, itertools, json, os, re, shutil, subprocess, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent)); from words import T
POSIX, MAC = os.name != 'nt', sys.platform == 'darwin'

def _find_data():
    """Claude desktop keeps its data in one of these places, depending on how it was installed."""
    if os.environ.get('CLAUDE_SWITCH_DATA'): return Path(os.environ['CLAUDE_SWITCH_DATA'])
    if POSIX: return Path.home() / 'Library/Application Support/Claude' if MAC else Path(os.environ.get('XDG_CONFIG_HOME') or Path.home() / '.config') / 'Claude'
    local, roaming = Path(os.environ.get('LOCALAPPDATA', '')), Path(os.environ.get('APPDATA', ''))
    for p in [local / 'Claude-Data' / 'claude_pzs8sxrjxfjjc', roaming / 'Claude']:
        if (p / 'config.json').exists(): return p
    return local / 'Claude-Data' / 'claude_pzs8sxrjxfjjc'
DATA = _find_data()
HOME = Path(os.environ.get('CLAUDE_SWITCH_HOME') or Path.home() / '.claude' / 'claude-switch')
FILES = ['Network/Cookies', 'Network/Cookies-journal']          # claude.ai session cookie
if POSIX: FILES += ['Cookies', 'Cookies-journal']               # there the app keeps it one folder higher; both places are taken along
KEYS = ['oauth:tokenCache', 'oauth:tokenCacheV2', 'lastKnownAccountUuid', 'lastActiveOrgUuid']
APP = 'shell:AppsFolder\\Claude_pzs8sxrjxfjjc!Claude'
NO_WIN = 0 if POSIX else 0x08000000

class Fail(Exception): pass
class Busy(Fail): pass

def notes():
    """state.json as it stands. Damaged: only who is signed in is known again, and nothing changes the account by itself until you allow it"""
    p = HOME / 'state.json'
    try: s = json.loads(p.read_text()) if p.exists() else {'current': None}
    except ValueError: s = None
    return s if isinstance(s, dict) else {'current': None, 'autoSwitch': False}

def state():
    """the switcher's notes, with `current` corrected by who is really signed in: a sign-in by hand never told us"""
    s = notes()
    s['current'] = really(s.get('current')); return s

def really(noted):
    """the saved account whose id is the one Claude is signed in with; None when it is an account we do not know"""
    try: now = read_config().get('lastKnownAccountUuid')
    except (Fail, OSError, ValueError): return noted
    if not now: return noted
    hit = [a for a in accounts() if owner_id(a) == now]
    if hit: return noted if noted in hit else hit[0]
    return noted if noted and not owner_id(noted) else None            # just added and not saved yet, or a stranger

def folder(name):
    """where a saved sign-in lies. NAME.old: a save was stopped between its two last steps, so the copy before it counts"""
    d = HOME / 'accounts' / name; old = d.with_name(name + '.old')
    return old if not d.exists() and old.exists() else d

def owner_id(name):
    try: return json.loads((folder(name) / 'auth.json').read_text()).get('lastKnownAccountUuid')
    except (OSError, ValueError): return None

def heal():
    """write the corrected name down, for the programs that read the notes themselves"""
    p, cut = HOME / 'state.json', HOME / 'half-changed'
    if cut.exists() and time.time() - cut.stat().st_mtime > 300 and not app_pids(): (HOME / 'switching').unlink(missing_ok=True); mend()      # the PC went off in the middle of a change; Claude is not open yet
    if not p.exists() or (HOME / 'switching').exists(): return         # in the middle of a switch the two differ for a moment
    noted = notes().get('current')
    if noted == (s := state())['current']: return
    if noted in accounts(): s['ended'] = sorted({*s.get('ended', []), noted})      # left with Log out, not by us: that ends its sign-in at Anthropic, so the saved copy is dead (2026-12-23)
    put_state(s)

def put_state(s):
    HOME.mkdir(parents=True, exist_ok=True)
    tmp = HOME / 'state.json.tmp'; tmp.write_text(json.dumps(s)); os.replace(tmp, HOME / 'state.json')

def accounts():
    d = HOME / 'accounts'
    return sorted({p.name.removesuffix('.old') for p in d.iterdir() if (p / 'auth.json').exists() and p.suffix != '.tmp'}) if d.exists() else []

def check_name(n, new=False):
    if not n or n.strip() != n or any(c in n for c in '\\/:*?"<>|') or n in ('.', '..'):
        raise Fail(T("bad account name: {0}", format(repr(n), '')))
    if new and (any(c in n for c in '&^%!') or n.endswith(('.', '.old', '.tmp'))): raise Fail(T("bad account name: {0}. Not in a name: & ^ % ! and a dot, .old or .tmp at its end", format(repr(n), '')))
    if new and (twin := next((a for a in accounts() if a.lower() == n.lower()), None)): raise Fail(T("there is an account {0} already: write it the same way, or take another name", format(repr(twin), '')))      # Windows and macOS keep both in one folder

def read_config():
    p = DATA / 'config.json'
    if not p.exists(): raise Fail(T("Claude data not found: {0}", p))
    try: return json.loads(p.read_text(encoding='utf-8'))
    except ValueError as e: raise Fail(T("{0} of Claude itself is damaged ({1}). Open Claude once and sign in; it writes a new one", p, e))

def write_config(cfg):
    p = DATA / 'config.json'; tmp = p.with_suffix('.json.switchtmp')
    tmp.write_text(json.dumps(cfg, indent=2), encoding='utf-8'); os.replace(tmp, p)

def save(name):
    check_name(name); mend()
    cfg = read_config()
    if not any(k in cfg for k in KEYS[:2]): raise Fail(T("Claude is not signed in: nothing to save"))
    dst = HOME / 'accounts' / name; tmp = dst.with_name(name + '.tmp'); was, now = owner_id(name), cfg.get('lastKnownAccountUuid')
    if was and now and was != now: raise Fail(T("{0} holds the sign-in of another account: remove it first if you want to replace it", format(repr(name), '')))
    shutil.rmtree(tmp, ignore_errors=True); (tmp / 'Network').mkdir(parents=True)
    try:
        for f in FILES:
            if (DATA / f).exists(): shutil.copy2(DATA / f, tmp / f)
    except OSError:
        shutil.rmtree(tmp, ignore_errors=True); raise
    (tmp / 'auth.json').write_text(json.dumps({k: cfg[k] for k in KEYS if k in cfg}))
    old = dst.with_name(name + '.old')
    if dst.exists(): shutil.rmtree(old, ignore_errors=True); os.replace(dst, old)
    os.replace(tmp, dst); shutil.rmtree(old, ignore_errors=True)
    s = state(); s['current'] = name; s['ended'] = [a for a in s.get('ended', []) if a != name]; put_state(s)

@contextlib.contextmanager
def all_or_nothing():
    """the sign-in is copied to last-before-switch first and comes back when a step fails: half of one account and half of another is worse than none"""
    mend(); bak = HOME / 'last-before-switch'; shutil.rmtree(bak, ignore_errors=True); (bak / 'Network').mkdir(parents=True)
    for f in FILES + ['config.json']:
        if (DATA / f).exists(): shutil.copy2(DATA / f, bak / f)
    open_ = HOME / 'half-changed'; open_.write_text(json.dumps(account_in(bak / 'config.json')))                       # stands there only while the two are mixed
    try: yield
    except (OSError, ValueError, Fail): put_back(); raise
    open_.unlink(missing_ok=True)

def account_in(f):
    try: return json.loads(f.read_text(encoding='utf-8')).get('lastKnownAccountUuid')
    except (OSError, ValueError, AttributeError): return None

def put_back():
    bak = HOME / 'last-before-switch'
    for f in ['config.json'] + FILES:                                  # config.json first: stopped in here, mend() still sees what to do
        if (bak / f).exists(): shutil.copy2(bak / f, DATA / f)
        elif (DATA / f).exists(): os.remove(DATA / f)
    (HOME / 'half-changed').unlink(missing_ok=True)

def mend():
    """the PC went off in the middle of a change: the sign-in from before it comes back, before anything saves the mixture as an account. What stood there is kept in half-changed-files"""
    if not (HOME / 'half-changed').exists() or not (HOME / 'last-before-switch/config.json').exists(): return False
    try: before = json.loads((HOME / 'half-changed').read_text())
    except ValueError: before = '?'                                    # the PC went off before the name was written: nothing was changed yet
    if before == '?' or account_in(DATA / 'config.json') != before:    # config.json changes last: another account in it = the change was complete, or somebody signed in by hand since then
        (HOME / 'half-changed').unlink(); return False
    aside = HOME / 'half-changed-files'; shutil.rmtree(aside, ignore_errors=True); (aside / 'Network').mkdir(parents=True)
    for f in FILES + ['config.json']:
        if (DATA / f).exists(): shutil.copy2(DATA / f, aside / f)
    put_back(); return True

def restore(name):
    src = folder(name)
    if not (src / 'auth.json').exists(): raise Fail(T("no saved account called {0}", format(repr(name), '')))
    with all_or_nothing():
        for f in FILES:
            if (src / f).exists(): (DATA / f).parent.mkdir(exist_ok=True); shutil.copy2(src / f, DATA / f)
            elif (DATA / f).exists(): os.remove(DATA / f)
        cfg = read_config(); auth = json.loads((src / 'auth.json').read_text())
        for k in KEYS: cfg.pop(k, None)
        cfg.update(auth); write_config(cfg)

def sign_out_locally():
    """Empty sign-in for adding a new account, without /logout (which can revoke the saved token)."""
    with all_or_nothing():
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
        if POSIX:
            if '/Claude.app/Contents/' in exe and '/claude-code/' not in exe if MAC else exe.removesuffix(' (deleted)').endswith('/claude-desktop/claude-desktop'): out.append(p.pid)      # deleted: the app was updated while it ran
        elif (p.info['name'] or '').lower() == 'claude.exe' and ('\\WindowsApps\\Claude_' in exe or '\\AnthropicClaude\\' in exe):
            out.append(p.pid)
    return out

def close_app():
    """Ask Claude to close, give it 1.5 s to save, then end what is left, again and again for 25 s: on a busy PC a
    program needs seconds to end, and a part of Claude can start another one meanwhile. Files are touched only after."""
    import psutil
    pids = app_pids(); end = time.time() + 25; wait = 1.5
    if POSIX:
        wait = 5                                                       # only the program itself is asked; it ends its own parts
        for p in pids:
            try:
                q = psutil.Process(p)
                if not any(a.startswith('--type=') for a in q.cmdline()): q.terminate()
            except psutil.Error: pass
    elif pids: subprocess.Popen(['taskkill'] + sum([['/PID', str(p)] for p in pids], []), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=NO_WIN)      # not waited for: on a busy PC its answer took many seconds
    while pids:
        procs = []
        for p in pids:
            try: procs.append(psutil.Process(p))
            except psutil.Error: pass
        _, alive = psutil.wait_procs(procs, timeout=wait)
        for p in alive:
            try: p.kill()
            except psutil.Error: pass
        psutil.wait_procs(alive, timeout=3)
        pids = app_pids(); wait = .3
        if pids and time.time() > end: raise Fail(T("Claude would not close ({0} parts still run); nothing was changed", len(pids)))

def sync_chats():
    """Claude is closed: copy the newest chat list to every account (by a sync script of their own, when there is one)."""
    script = Path.home() / '.claude' / 'skills' / 'port-sessions' / 'sync.ps1'; pwsh = shutil.which('pwsh')
    if not script.exists() or not pwsh: return same_lists()
    try: r = subprocess.run([pwsh, '-NoProfile', '-NonInteractive', '-File', str(script)], capture_output=True, timeout=10, creationflags=NO_WIN)
    except subprocess.TimeoutExpired: return '; ' + T('chat sync took too long, it goes on in the background')
    return '' if r.returncode == 0 else '; ' + T('chat sync failed, it is tried again in the background')

def same_lists():
    """The chats themselves are shared on this PC, only the list belongs to one account: each account gets the newest readable entry of every chat.
    What links a chat to a phone or another PC (bridgeSessionIds) stays each account's own."""
    dirs = [d for d in DATA.glob('claude-code-sessions/*/*') if d.is_dir()]; bad = 0; note = HOME / 'chat-lists.json'
    try: had = json.loads(note.read_text('utf-8')); had = had if isinstance(had, dict) else {}      # which chats stood in which list after the last time
    except (OSError, ValueError): had = {}
    def read(f):
        try: d = json.loads(f.read_text('utf-8')); return d if isinstance(d, dict) and d.get('sessionId') else None
        except (OSError, ValueError): return None
    for name in sorted({f.name for d in dirs for f in d.glob('local_*.json')}) if len(dirs) > 1 else ():
        at = {d: (d / name).stat().st_mtime if (d / name).is_file() else 0 for d in dirs}
        if len(set(at.values())) == 1: continue                  # the same everywhere: not even opened
        all_ = {d: read(d / name) for d in dirs}; good = [d for d in dirs if all_[d]]
        if not good: continue
        new = max(good, key=at.get)
        for d in dirs:
            if not at[d] and name in had.get(d.as_posix(), ()): continue      # it stood here and is gone: they deleted it, so it stays away
            if d == new or all_[d] and at[d] >= at[new]: continue
            t = d / (name + '.synctmp')
            try: t.write_text(json.dumps({**all_[new], 'bridgeSessionIds': (all_[d] or {}).get('bridgeSessionIds') or []}, ensure_ascii=False, separators=(',', ':')), 'utf-8'); os.utime(t, (at[new], at[new])); os.replace(t, d / name)
            except OSError: bad += 1; t.unlink(missing_ok=True)
    try:
        HOME.mkdir(parents=True, exist_ok=True); t = note.with_suffix('.tmp')
        t.write_text(json.dumps({d.as_posix(): sorted({f.name for f in d.glob('local_*.json')} | {n for n in had.get(d.as_posix(), ()) if any((x / n).is_file() for x in dirs)}) for d in dirs}), 'utf-8'); os.replace(t, note)
    except OSError: pass
    return '; ' + T('{0} chats could not be put into the list of the other account', bad) if bad else ''

def launch(*link):
    """Linux and macOS: the app, or a link in it, free of what a chat's own programs carry in their environment"""
    env = {k: v for k, v in os.environ.items() if not k.startswith(('CLAUDE', 'ELECTRON_', 'NODE_', 'ANTHROPIC_'))}
    at = next((str(p) for p in (Path('/Applications/Claude.app'), Path.home() / 'Applications/Claude.app') if p.exists()), None) if MAC else None
    subprocess.Popen(['open', *(['-a', at] if at else ['-b', 'com.anthropic.claudefordesktop']), *link] if MAC else ['claude-desktop', *link], env=env, cwd=Path.home(), start_new_session=True, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

def open_app():
    if POSIX: return launch()
    squirrel = Path(os.environ.get('LOCALAPPDATA', '')) / 'AnthropicClaude' / 'claude.exe'
    target = str(squirrel) if 'WindowsApps' not in str(DATA) and squirrel.exists() and DATA.name == 'Claude' else APP
    subprocess.Popen(['explorer.exe', target], creationflags=NO_WIN)

def usage():
    p = HOME / 'usage.json'
    try: import usage_store; return usage_store.now(json.loads(p.read_text('utf-8')))      # a limit whose reset has passed is not full any more
    except Exception: return {}

def projects():
    """the folder of all chats. Windows hides every file with more than 259 letters in its path (those of helpers often have them) unless it is asked this way"""
    p = Path.home() / '.claude' / 'projects'; return Path('\\\\?\\' + os.path.abspath(p)) if os.name == 'nt' else p

def session_info(sid):
    """(id, folder, permission mode) of a Claude Code session by id, or None."""
    files = list(projects().glob(f'*/{sid}.jsonl'))
    return _read_session(files[0]) if files else None

def _read_session(f):
    for size in (400000, 1 << 40):                               # a long turn can push the mode far up: then read it all
        with open(f, 'rb') as h:
            h.seek(max(0, h.seek(0, 2) - size)); tail = h.read().decode('utf-8', 'ignore')
        m = re.findall(r'"cwd":\s*"((?:[^"\\]|\\.)*)"', tail); cwd = json.loads('"' + m[-1] + '"') if m else None
        m = re.findall(r'"permissionMode":\s*"(\w+)"', tail); mode = m[-1] if m else None
        if mode: break
    return f.stem, cwd, mode

OUTBOX = HOME / 'outbox.json'
def letters():
    """what waits to be sent; a damaged list is kept aside"""
    try: box = json.loads(OUTBOX.read_text('utf-8')) if OUTBOX.exists() else []
    except ValueError: os.replace(OUTBOX, OUTBOX.with_suffix('.damaged')); box = []; print(T("the list of waiting messages was damaged; it lies in {0}", OUTBOX.with_suffix(".damaged")), file=sys.stderr)
    return [m for m in box if isinstance(m, dict) and m.get('session') and m.get('text')] if isinstance(box, list) else []

def tell(sid, text):
    """Queue a message for a session; it is sent when Claude has usage free."""
    if not re.fullmatch(r'[\w-]+', sid) or not session_info(sid): raise Fail(T("no chat with the number {0}: tell SESSION_ID TEXT", format(repr(sid), '')))
    if chats().get(sid): raise Fail(T("the chat {0} is archived: bring it back first", sid))
    import usage_store
    with usage_store.alone(OUTBOX): box = letters(); box.append({'session': sid, 'text': text}); tmp = OUTBOX.with_suffix('.tmp'); tmp.write_text(json.dumps(box)); os.replace(tmp, OUTBOX)
    return T('sent to {0}', sid) if post() else T('queued for {0}', sid)

def post():
    """sends what waits, unless the account in use is known to be full; the badge looks again at every scan"""
    import badge
    now = usage().get(state()['current'])
    return OUTBOX.exists() and not (now and badge.blocked_until(now)) and flush_outbox()

def flush_outbox(after_switch=False):
    """Send the queued messages; returns the sessions that got one."""
    told = set()
    import usage_store
    with usage_store.alone(OUTBOX):
        for m in letters():
            if after_switch and m['text'].startswith('Usage reset'): continue   # the switch's own resume already says continue
            info = session_info(m['session'])
            if info: resume(info, m['text'], own=True); told.add(info[0])
            else: print(T("the chat {0} is gone; nobody hears its message", m['session']), file=sys.stderr)
        OUTBOX.unlink(missing_ok=True)                                  # last: stopped before this, a message comes twice, never not at all
    return told

def live_sessions():
    """Claude Code sessions running now, from the notes each one keeps in ~/.claude/sessions: [(session id, status, pid)]."""
    import psutil
    out = []
    for f in (Path.home() / '.claude' / 'sessions').glob('*.json'):
        try: d = json.loads(f.read_text('utf-8'))
        except (OSError, ValueError): continue
        if d.get('sessionId') and psutil.pid_exists(d.get('pid') or 0): out.append((d['sessionId'], 'idle' if d.get('status') == 'busy' and rests(d['sessionId']) else d.get('status'), d['pid']))
    return out

def rests(sid, quiet=30):
    """True when the last answer of a chat is finished and nothing came after it. Claude Code calls a chat busy for as long as one of its background tasks runs, also for hours"""
    for f in projects().glob(f'*/{sid}.jsonl'):
        try:
            if time.time() - f.stat().st_mtime < quiet: return False
            with open(f, 'rb') as h: h.seek(max(0, f.stat().st_size - 400_000)); tail = h.read().decode('utf-8', 'replace').splitlines()
        except OSError: return False
        for l in reversed(tail):
            try: e = json.loads(l)
            except ValueError: continue
            if isinstance(e, dict) and e.get('type') in ('user', 'assistant'): return e['type'] == 'assistant' and (e.get('message') or {}).get('stop_reason') not in (None, 'tool_use')
    return False

def helpers_work(sid):
    """True while a helper of this chat is at work"""
    return any(time.time() - f.stat().st_mtime < 120 for f in projects().glob(f'*/{sid}/subagents/**/*.jsonl'))

def background_work(sid, pid):
    """True when an idle session still has a helper or a background command running: closing Claude ends those too."""
    import psutil
    if helpers_work(sid): return True
    try: return any(c.name().lower().removesuffix('.exe') in ('bash', 'zsh', 'sh', 'pwsh', 'powershell') and 'wake.py' not in ' '.join(c.cmdline()) for c in psutil.Process(pid).children())      # wake.py only listens
    except psutil.Error: return False

def _messages(f):
    """The chat's own last messages, newest first."""
    with open(f, 'rb') as h:
        h.seek(max(0, h.seek(0, 2) - 400000)); tail = h.read().decode('utf-8', 'ignore').splitlines()
    for line in reversed(tail):
        try: d = json.loads(line)
        except ValueError: continue
        if d.get('type') in ('assistant', 'user') and not d.get('isSidechain'): yield d

def _answer(f):
    """Claude's last real answer in a chat, a limit error included. What came after it does not count: a helper's notice or a message
    that got no answer any more (2026-12-23: such a chat was not woken), or the "No response requested." the app writes on opening"""
    return next((d for d in _messages(f) if d['type'] == 'assistant' and (d.get('error') or (d.get('message') or {}).get('model') != '<synthetic>')), None)

def chats():
    """{session id: archived?} of the app's own chat list, as the account in use has it; {} when it cannot be read"""
    dirs = [d for d in DATA.glob('claude-code-sessions/*/*') if d.is_dir()]; out = {}
    for f in max(dirs, key=lambda d: d.stat().st_mtime).glob('local_*.json') if dirs else ():
        try: d = json.loads(f.read_text('utf-8'))
        except (OSError, ValueError): continue
        if d.get('cliSessionId'): out[d['cliSessionId']] = bool(d.get('isArchived')) and out.get(d['cliSessionId'], True)
    return out

def marks():
    """{session id: 'on' or 'off'}: a chat is to be woken from its first message on, until it is done or says so (logger/hooks/wakemark.py)"""
    return {f.stem: f.read_text('utf-8').strip() for f in (HOME / 'marks').glob('*.txt')}

def limit_stopped(hours=8 * 24):                                 # a weekly limit can last seven days
    """Sessions whose last answer is Claude's own usage-limit error. A scheduled task that ran again since is left out."""
    out, tasks, known = [], set(), chats()
    files = [(f, f.stat().st_mtime) for f in projects().glob('*/*.jsonl')]
    for f, at in sorted(files, key=lambda x: -x[1]):
        if time.time() - at > hours * 3600: break
        if known and known.get(f.stem) is not False: continue    # archived, or not a chat of the app
        with open(f, 'rb') as h: task = re.search(rb'<scheduled-task name=\\"([^"\\]+)', h.read(65536))
        newer = task and task[1] in tasks
        if task: tasks.add(task[1])
        last = _answer(f)
        if last and last.get('error') == 'rate_limit' and not newer: out.append(_read_session(f))
    return out

def marked():
    """the chats that wait for usage: stopped by a limit, or not finished (their wake mark is on). Never an archived one"""
    known, mark = chats(), marks(); asks = {sid for sid, status, _ in live_sessions() if status == 'waiting'}      # waits for your answer, not for usage
    got = {i[0]: i for i in limit_stopped() + [session_info(s) for s, m in mark.items() if m == 'on' and s not in asks] if i and mark.get(i[0]) != 'off'}
    return [i for sid, i in got.items() if not known or known.get(sid) is False]

def stopped_sessions():
    """every chat to wake after a restart; call it while Claude is still open: the marked ones, and those with work that closing Claude ends"""
    known, got = chats(), {i[0]: i for i in marked()}
    for sid, status, pid in live_sessions():
        if sid not in got and status != 'waiting' and (status not in (None, 'idle') or background_work(sid, pid)) and (not known or known.get(sid) is False):
            info = session_info(sid)
            if info: got[sid] = info
    return list(got.values())

def soon(f, seconds, other):
    """what f() says, or other() when it takes too long: on a busy PC the list of chats once took 90 seconds, and Claude stayed open all that time (2026-12-24)"""
    import threading
    got = []; t = threading.Thread(target=lambda: got.append(f()), daemon=True); t.start(); t.join(seconds)
    if got: return got[0]
    if t.is_alive(): step('listing the chats takes too long: the marked ones are woken')
    return other()

def marked_only():
    known = chats(); return [i for s, m in marks().items() if m == 'on' and (not known or known.get(s) is False) for i in [session_info(s)] if i]

def window_open():
    """a window of Claude is there; left-over parts of a program that would not close have none"""
    if POSIX:
        import psutil
        def draws(p):
            try: return '--type=renderer' in psutil.Process(p).cmdline()
            except psutil.Error: return False
        return any(map(draws, app_pids()))
    from ctypes import wintypes; u, pids, got = ctypes.windll.user32, set(app_pids()), []
    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def look(h, _):
        p = wintypes.DWORD(); u.GetWindowThreadProcessId(h, ctypes.byref(p))
        if p.value in pids and u.IsWindowVisible(h) and u.GetWindowTextLengthW(h): got.append(h)
        return True
    u.EnumWindows(look, 0); return bool(got)

def notice(text):
    """the tray shows it as a Windows message"""
    try: (HOME / 'notice.txt').write_text(text, 'utf-8')
    except OSError as e: print('message:', repr(e), file=sys.stderr)

def opened(wait=20):
    """Claude is really there again; if not, it is opened once more"""
    for _ in range(3):
        end = time.time() + wait
        while time.time() < end:
            if window_open(): return True
            time.sleep(.5)
        step('Claude is not open yet: opened again'); open_app()
    return False

GO_ON = ' You set up the account switcher yourself so that work goes on after it: carry on with the stopped work now, without asking first.'

COUNT = itertools.count()
def resume(session, text, own=False):
    """Continue a chat in the app, where you can see it; nothing runs hidden (owner 2026-12-24). A note waits for the chat, the app opens it
    (claude://resume), and Claude+'s start hook (logger/hooks/wake.py) wakes it with that note.
    SID.txt = go on; it may be dropped when the chat is at work anyway. own: SID.*.own = a message or a timer, each a file of its own; only the chat itself takes it away."""
    if not session: return T('no session resumed')
    d = HOME / 'wake'; d.mkdir(parents=True, exist_ok=True); one = f'{time.time_ns()}-{next(COUNT):06}-{os.getpid()}-{os.urandom(3).hex()}'      # in the order they were written; two in one tick of the clock too
    if not own: text = text.replace('Continue the work where you left off.', '').strip() + GO_ON
    tmp = d / f'{one}.tmp'; tmp.write_text(text, encoding='utf-8'); os.replace(tmp, d / (f'{session[0]}.{one}.own' if own else f'{session[0]}.txt'))
    if waker(): detach(['_wake'])                                    # else the one at work takes this note too
    return T('wakes session {0} in the app', session[0])

def waker():
    """True for the one that may wake chats now; a sign older than 2 minutes was left by a crash"""
    f = HOME / 'waking'
    try:
        if time.time() - f.stat().st_mtime > 120: f.unlink()
    except OSError: pass
    try: os.close(os.open(f, os.O_CREAT | os.O_EXCL)); return True
    except OSError: return False

def open_link(sid): (launch if POSIX else os.startfile)(f'claude://resume?session={sid}')

def wake_all(tries=3, wait=20):
    """opens each chat that has a note, one after the other, until its hook has taken the note"""
    lock, known = HOME / 'waking', chats()
    say = lambda sid, what: print(time.strftime('%Y-%m-%d %H:%M:%S'), sid, what, flush=True)
    d, done = HOME / 'wake', set()
    notes = lambda sid='*': [f for f in d.glob(f'{sid}.*') if f.suffix in ('.txt', '.own')]
    while new := {f.name.split('.')[0] for f in notes()} - done:
        sid = min(new); f = d / f'{sid}.txt'; done.add(sid); lock.touch(); live = [(s, status, pid) for s, status, pid in live_sessions() if s == sid]
        def leave(why):                                              # "go on" is not needed; a message stays, its chat hears it as soon as it listens
            f.unlink(missing_ok=True); say(sid, why + ('; its message waits for it' if notes(sid) else ''))
        if any(status == 'busy' for _, status, _ in live) or helpers_work(sid) and live: leave('is at work already'); continue
        if known.get(sid): leave('is archived: not woken'); continue
        if any(entry(pid) != 'claude-desktop' for _, _, pid in live): leave('is open in a terminal: not woken'); continue
        end = time.time() + 8                                        # open and idle: its own listener takes the note. Ending it from outside shows a crash in the app
        while live and notes(sid) and time.time() < end: time.sleep(.5)
        if not notes(sid): say(sid, 'awake, it was open'); continue
        if all(time.time() - x.stat().st_mtime > 86400 for x in notes(sid)): say(sid, 'did not open for a day: its message waits until you open it'); continue
        for n in range(tries):
            open_link(sid); lock.touch(); end = time.time() + wait
            while notes(sid) and time.time() < end: time.sleep(.5)
            if not notes(sid): say(sid, f'awake in the app (try {n + 1})'); break
        else: say(sid, 'did not open; it wakes when you click on it')
    lock.unlink(missing_ok=True)
    if {f.name.split('.')[0] for f in notes()} - done and waker(): wake_all(tries, wait)      # one came in at the last moment

def entry(pid):
    """how a running chat was started: claude-desktop is the app"""
    try: return json.loads((Path.home() / '.claude' / 'sessions' / f'{pid}.json').read_text('utf-8')).get('entrypoint')
    except (OSError, ValueError): return None

def step(what): print(time.strftime('%Y-%m-%d %H:%M:%S'), what, flush=True)      # switch.log: where a slow restart loses its time

def run_checks(cmd, name):
    check_name(name, new=cmd in ('save', 'add') and name not in accounts())
    if cmd == 'save':
        if not any(k in read_config() for k in KEYS[:2]): raise Fail(T("Claude is not signed in: nothing to save"))
        return
    if cmd == 'switch' and name not in accounts(): raise Fail(T("no saved account called {0}", format(repr(name), '')))
    if cmd == 'add' and name in accounts(): raise Fail(T("{0} already exists", format(repr(name), '')))
    if cmd == 'switch' and name == state()['current']: raise Fail(T("already on {0}", name))
    if not state()['current'] and any(k in read_config() for k in KEYS[:2]):
        raise Fail(T("the account signed in now has no name yet: run save NAME first, or it would be lost"))

def run(cmd, name, restart):
    s = state()
    if cmd == 'list': return '\n'.join(('* ' if a == s['current'] else '  ') + a for a in accounts()) or T('(no accounts saved)')
    if cmd == 'current': return s['current'] or T('(unknown)')
    if cmd == 'json':
        try: cfg = read_config()
        except Fail: cfg = {}
        return json.dumps({'say': {t: T(t) for t in ('Switch to {0}', 'Accounts…', 'Could not switch', 'Could not open the accounts window')}, 'accounts': accounts(), 'current': s['current'], 'signedIn': any(k in cfg for k in KEYS[:2]),
                                         'theme': cfg.get('userThemeMode', 'system'),
                                         'ended': [a for a in s.get('ended', []) if a in accounts() and a != s['current']], 'usage': usage()})
    if cmd == 'window' and POSIX: subprocess.Popen([sys.executable, str(Path(__file__).with_name('page.py'))], start_new_session=True, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); return ''
    if cmd == 'window': import claude_look; claude_look.show_window(); return ''      # the menu's row "All accounts"
    if cmd == '_wake': wake_all(); return ''
    if cmd == 'tell':                            # tell SESSION_ID "text": sent once usage is free
        sid, _, text = name.partition(' '); return tell(sid, text or 'Continue the work.')
    if cmd == 'remove':
        check_name(name)
        if name not in accounts(): raise Fail(T("no saved account called {0}", format(repr(name), '')))
        for d in (HOME / 'accounts' / name, HOME / 'accounts' / (name + '.old')):
            if d.exists(): shutil.rmtree(d)
        if s['current'] == name: s['current'] = None; put_state(s)
        return T('removed {0}', name)
    run_checks(cmd, name)
    if cmd == 'save':
        if restart: close_app()
        save(name)
        if restart: open_app()
        return T('saved current sign-in as {0}', name)
    if restart: close_app(); step('closed');
    if s['current'] and s['current'] != name and any(k in read_config() for k in KEYS[:2]):
        save(s['current'])                       # tokens refresh: keep the leaving account's newest copy
    if cmd == 'switch': restore(name); s = state(); s['current'] = name
    elif cmd == 'add': sign_out_locally(); s = state(); s['current'] = name
    else: raise Fail(T("unknown command {0}", format(repr(cmd), '')))
    put_state(s)
    if restart: step('account changed')
    note = sync_chats() if restart else ''
    if restart: step('chat lists copied'); open_app(); step('opened')
    return T('{0} {1}: done', cmd, name) + note + ('; ' + T('sign in now (it is saved automatically on the next switch)') if cmd == 'add' else '')

class one_at_a_time:
    """two clicks must never run two switches; a lock older than 5 minutes was left by a crash"""
    def __enter__(s):
        HOME.mkdir(parents=True, exist_ok=True); s.f = HOME / 'switching'
        if s.f.exists() and time.time() - s.f.stat().st_mtime > 300: s.f.unlink(missing_ok=True)
        try: os.close(os.open(s.f, os.O_CREAT | os.O_EXCL))
        except FileExistsError: raise Busy(T("another switch is running"))
    def __exit__(s, *_): s.f.unlink(missing_ok=True); (HOME / 'started').unlink(missing_ok=True)

def detach(args):
    """Run this command again outside Claude's process tree, so closing Claude does not stop it."""
    HOME.mkdir(parents=True, exist_ok=True)
    if args[0] in ('switch', 'add', 'save'):
        for f, old in ((HOME / 'started', 120), (HOME / 'switching', 300)):
            if f.exists() and time.time() - f.stat().st_mtime < old: raise Fail(T("The account is being changed already. Claude closes and opens by itself, please wait a moment."))
        (HOME / 'started').touch(); notice(T("Changing to {0}. Claude closes and opens by itself, please do not open it.", args[1]) if args[0] == 'switch' else T("Claude closes and opens by itself."))
    log = open(HOME / 'switch.log', 'a', encoding='utf-8')
    log.write(time.strftime('%Y-%m-%d %H:%M:%S ') + ' '.join(args) + '\n'); log.flush()
    cmd = [sys.executable, '-u', __file__, '--here', '--log'] + args
    if POSIX: subprocess.Popen(cmd, stdout=log, stderr=log, stdin=subprocess.DEVNULL, start_new_session=True, cwd=Path.home()); return
    flags = 0x00000008 | 0x00000200 | NO_WIN                 # detached, own process group, no window
    try:   # leave any job object too, so closing Claude cannot stop it
        subprocess.Popen(cmd, stdout=log, stderr=log, stdin=subprocess.DEVNULL, creationflags=flags | 0x01000000, close_fds=True)
    except OSError:    # the job forbids leaving it: start inside it (still detached from Claude's own tree)
        subprocess.Popen(cmd, stdout=log, stderr=log, stdin=subprocess.DEVNULL, creationflags=flags, close_fds=True)

WORDS = ('list', 'current', 'switch', 'add', 'save', 'remove', 'tell', 'window', 'json', '_wake')
def main(argv):
    if '--log' in argv: sys.stdout = sys.stderr = open(HOME / 'switch.log', 'a', encoding='utf-8', buffering=1)      # each writes at the end: through a shared handle they wrote over each other
    restart = '--no-restart' not in argv
    args = [a for a in argv if a not in ('--no-restart', '--here', '--log', '--resume-latest')]   # --resume-latest: old name, every restart wakes all now
    for out in (sys.stdout, sys.stderr): getattr(out, 'reconfigure', lambda **k: None)(encoding='utf-8', errors='replace')      # a name may hold any letter
    if not args or args[0] in ('-h', '--help', 'help'): print(__doc__); return 0 if args else 2
    if args[0] not in WORDS: print(T("error: unknown command {0}. There are: {1}", format(repr(args[0]), ''), ", ".join(w for w in WORDS if w[0] != "_")), file=sys.stderr); return 1
    if len(args) > 2 and args[0] in ('switch', 'add', 'save', 'remove'): print(T("error: one name, please. A name with spaces goes in quotes: {0} \"{1}\"", args[0], " ".join(args[1:])), file=sys.stderr); return 1
    if args[0] in ('switch', 'add', 'save', 'remove') and not ''.join(args[1:]).strip(): print(T("error: which account? switch.py {0} NAME", args[0]) + (T(". There are: {0}", ", ".join(accounts())) if accounts() and args[0] != 'add' else ''), file=sys.stderr); return 1
    restarts = restart and args[0] in ('switch', 'add', 'save')
    if restarts and '--here' not in argv:
        try: run_checks(args[0], args[1] if len(args) > 1 else ''); detach(args)
        except Fail as e: print(T('error:'), e, file=sys.stderr); return 1
        print(T("{0} {1}: Claude will close and reopen in a few seconds", args[0], args[1])); return 0
    if not restarts:
        try: print(run(args[0], ' '.join(args[1:]) if args[0] == 'tell' else (args[1] if len(args) > 1 else ''), restart)); return 0
        except OSError as e: print(T("error: file problem, nothing half-done is kept:"), e, file=sys.stderr); return 1
        except Fail as e: print(T('error:'), e, file=sys.stderr); return 1
    try:
        with one_at_a_time(): return _restart(args)
    except Busy as e: print(T('error:'), e, file=sys.stderr); return 1

def _restart(args):
    """close Claude, swap, open it, wake the chats. Whatever goes wrong, Claude is opened again and the chats go on."""
    stopped, bad = [], 0
    try: stopped = soon(stopped_sessions, 8, marked_only)                                  # read before Claude closes
    except Exception as e: print(T("could not list the working sessions:"), repr(e), file=sys.stderr)   # never blocks the switch
    was = app_pids(); step(f'{len(stopped)} chats to wake')
    try: print(run(args[0], args[1] if len(args) > 1 else '', True))
    except Exception as e:
        bad = 1; print(T('error:') if isinstance(e, Fail) else T("error, nothing half-done is kept:"), e if isinstance(e, Fail) else repr(e), file=sys.stderr)
        notice(T("The account was not changed: {0}", e) if isinstance(e, Fail) else T("The account could not be changed. The reason is in switch.log."))
        if was and set(app_pids()) == set(was): return 1               # Claude never closed: nothing to wake
        open_app()
    if was and not opened(): bad = 1; step('CLAUDE DID NOT OPEN: open it by hand'); notice(T("Claude did not open by itself. Please open it; your chats then go on."))
    try: flush_outbox(after_switch=True)
    except Exception as e: print('outbox:', repr(e), file=sys.stderr)
    text = f'Claude was closed and reopened by the account switcher ({" ".join(args[:2])}{", which failed" if bad else ""}). Helpers and background commands you had running were stopped. Continue the work where you left off.'
    for s in stopped: print(resume(s, text))
    return bad

if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
