"""Each Claude account gets its own separate browser window (own data folder), with the
Claude extension loaded, signed in once. Switching closes the other account's window and
opens this one: the main browser is never touched, nothing of it is read or swapped."""
import os, shutil, subprocess, sys
from pathlib import Path

EXT_ID = 'fcoeoabgfenejglbffodgkkbkcdhcgfn'
BROWSERS = [   # user-data folder under %LOCALAPPDATA%, program name, label, usual program paths
    (r'Perplexity\Comet\User Data', 'comet.exe', 'Comet', [r'%ProgramFiles%\Perplexity\Comet\Application\comet.exe', r'%LOCALAPPDATA%\Perplexity\Comet\Application\comet.exe']),
    (r'Google\Chrome\User Data', 'chrome.exe', 'Chrome', [r'%ProgramFiles%\Google\Chrome\Application\chrome.exe', r'%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe']),
    (r'Microsoft\Edge\User Data', 'msedge.exe', 'Edge', [r'%ProgramFiles(x86)%\Microsoft\Edge\Application\msedge.exe']),
    (r'BraveSoftware\Brave-Browser\User Data', 'brave.exe', 'Brave', [r'%ProgramFiles%\BraveSoftware\Brave-Browser\Application\brave.exe']),
]

def home():
    return Path(os.environ.get('CLAUDE_SWITCH_HOME') or Path.home() / '.claude' / 'claude-switch') / 'browser'

def root():
    return Path(os.environ.get('CLAUDE_SWITCH_BROWSERS') or os.path.expandvars('%LOCALAPPDATA%'))

def find():
    """(label, browser program, newest installed extension folder) for the first browser that has it, or None."""
    for sub, exe, label, paths in BROWSERS:
        ud = root() / sub
        if not ud.is_dir(): continue
        vers = sorted(ud.glob(f'*/Extensions/{EXT_ID}/*/manifest.json'), key=lambda p: p.stat().st_mtime)
        prog = next((os.path.expandvars(p) for p in paths if os.path.exists(os.path.expandvars(p))), None)
        if vers and prog: return label, prog, vers[-1].parent
    return None

def names():
    f = find(); return [f[0]] if f else []

def data_dir(name):
    return home() / ''.join(c if c.isalnum() or c in ' -_.' else '_' for c in name)

def instances():
    """{data folder: [processes]} of the browser windows this tool started."""
    out = {}
    try:
        import psutil
        base = str(home()).lower()
        for p in psutil.process_iter(['cmdline']):
            for a in p.info['cmdline'] or []:
                if a.lower().startswith('--user-data-dir=') and a[16:].strip('"').lower().startswith(base):
                    out.setdefault(a[16:].strip('"').lower(), []).append(p)
    except Exception: pass
    return out

def close_others(keep=None):
    keep = str(keep).lower() if keep else None
    for d, procs in instances().items():
        if d != keep:
            for p in procs:
                try: p.kill()
                except Exception: pass

def open_for(name, first=False):
    """Open (or keep) this account's browser window; close the other accounts' ones. Returns a short note."""
    f = find()
    if not f: return ''
    label, prog, ext = f
    copy = home() / '_extension'                          # a stable copy, refreshed when the extension updates
    if not (copy / 'manifest.json').exists() or (copy / 'manifest.json').read_bytes() != (ext / 'manifest.json').read_bytes():
        if copy.exists(): shutil.rmtree(copy)
        shutil.copytree(ext, copy, ignore=shutil.ignore_patterns('_metadata'))
    d = data_dir(name); close_others(keep=d)
    if str(d).lower() in instances(): return f'{label} window for {name} already open'
    new = not d.exists()
    d.mkdir(parents=True, exist_ok=True)
    subprocess.Popen([prog, f'--user-data-dir={d}', f'--load-extension={copy}', '--disable-features=DisableLoadExtensionCommandLineSwitch', '--no-first-run', '--no-default-browser-check',
                      'https://claude.ai/login' if new or first else 'https://claude.ai/'], creationflags=0x00000008 | 0x00000200)
    return (f'{label} window for {name} opened: sign in to claude.ai and the Claude extension once' if new
            else f'{label} window for {name} opened')

def forget(name):
    import time
    d = data_dir(name)
    for p in instances().get(str(d).lower(), []):
        try: p.kill()
        except Exception: pass
    for _ in range(30):                                   # the window lets go of its files a moment after closing
        shutil.rmtree(d, ignore_errors=True)
        if not d.exists(): return
        time.sleep(0.2)
