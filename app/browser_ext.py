"""Switch the Claude browser extension along with Claude.

The extension keeps its own sign-in in its settings folder of each browser profile
(<User Data>/<profile>/Local Extension Settings/<id>). With the browser closed, that
folder is moved to the account being left and the target account's copy is put back,
the same way Claude's own files are switched. The data is moved, never read."""
import os, shutil, subprocess, time
from pathlib import Path

EXT_ID = 'fcoeoabgfenejglbffodgkkbkcdhcgfn'
STORE = Path('Local Extension Settings') / EXT_ID
BROWSERS = [                              # Chromium browsers: user-data folder under %LOCALAPPDATA%, program, name
    (r'Google\Chrome\User Data', 'chrome.exe', 'Chrome'),
    (r'Perplexity\Comet\User Data', 'comet.exe', 'Comet'),
    (r'Microsoft\Edge\User Data', 'msedge.exe', 'Edge'),
    (r'BraveSoftware\Brave-Browser\User Data', 'brave.exe', 'Brave'),
    (r'Vivaldi\User Data', 'vivaldi.exe', 'Vivaldi'),
    (r'Chromium\User Data', 'chrome.exe', 'Chromium'),
]

def root():
    return Path(os.environ.get('CLAUDE_SWITCH_BROWSERS') or os.path.expandvars('%LOCALAPPDATA%'))

def profiles():
    """[(browser name, program, profile folder)] for every profile that has the Claude extension."""
    out = []
    for sub, exe, label in BROWSERS:
        ud = root() / sub
        if not ud.is_dir(): continue
        for p in sorted(ud.iterdir()):
            if (p / 'Extensions' / EXT_ID).is_dir(): out.append((label, exe, p))
    return out

def names():
    return sorted({p[0] for p in profiles()})

def _pids(exe):
    try:
        import psutil
        return [p for p in psutil.process_iter(['name', 'exe']) if (p.info['name'] or '').lower() == exe]
    except Exception: return []

def close_browsers(exes):
    """Close the browsers politely (like clicking X), then force what is left. Returns {exe: path to reopen}."""
    import ctypes, ctypes.wintypes as W, psutil
    u = ctypes.windll.user32; reopen = {}
    for exe in exes:
        procs = _pids(exe)
        if not procs: continue
        try: reopen[exe] = procs[0].info['exe']
        except Exception: pass
        pids = {p.pid for p in procs}
        @ctypes.WINFUNCTYPE(W.BOOL, W.HWND, W.LPARAM)
        def each(h, _):
            pid = W.DWORD(); u.GetWindowThreadProcessId(h, ctypes.byref(pid))
            if pid.value in pids and u.IsWindowVisible(h): u.PostMessageW(h, 0x0010, 0, 0)   # WM_CLOSE
            return True
        u.EnumWindows(each, 0)
    end = time.time() + 8
    while time.time() < end and any(_pids(e) for e in reopen): time.sleep(0.2)
    for e in reopen:
        for p in _pids(e):
            try: p.kill()
            except Exception: pass
    end = time.time() + 3
    while time.time() < end and any(_pids(e) for e in reopen): time.sleep(0.1)
    return reopen

def reopen(paths):
    for exe in paths.values():
        try: subprocess.Popen([exe, '--restore-last-session'], creationflags=0x00000008 | 0x00000200)
        except Exception: pass

def _key(label, prof):
    return Path(label) / prof.name

def keep(acct_dir, profs):
    """Copy each profile's extension sign-in into this account (replacing its older copy)."""
    for label, _, prof in profs:
        live = prof / STORE; dest = Path(acct_dir) / 'browser' / _key(label, prof)
        if dest.exists(): shutil.rmtree(dest)
        if live.is_dir():
            tmp = dest.with_name(dest.name + '.tmp')
            if tmp.exists(): shutil.rmtree(tmp)
            shutil.copytree(live, tmp); os.replace(tmp, dest)

def put_back(acct_dir, profs):
    """Give each profile this account's extension sign-in; none saved yet = the extension starts signed out."""
    for label, _, prof in profs:
        live = prof / STORE; saved = Path(acct_dir) / 'browser' / _key(label, prof)
        if live.exists(): shutil.rmtree(live)
        if saved.is_dir(): shutil.copytree(saved, live)

def switch(leaving_dir, target_dir):
    """Close the browsers that have the extension, move its sign-in, reopen them. Returns the browser names done."""
    profs = profiles()
    if not profs: return []
    was_open = close_browsers({p[1] for p in profs})
    try:
        if leaving_dir: keep(leaving_dir, profs)
        put_back(target_dir, profs)
    finally:
        reopen(was_open)
    return sorted({p[0] for p in profs})
