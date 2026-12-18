"""Each Claude account gets its own profile in your own browser (same program, same install):
signed in to claude.ai and the Claude extension once. Switching opens a tab in that profile.
Your main profile is never touched; nothing is read, swapped or restarted."""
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

STORE = f'https://chromewebstore.google.com/detail/{EXT_ID}'

def find():
    """(label, browser program, its user-data folder) for the first browser that has the extension, or None."""
    for sub, exe, label, paths in BROWSERS:
        ud = root() / sub
        if not ud.is_dir() or not any(ud.glob(f'*/Extensions/{EXT_ID}')): continue
        prog = next((os.path.expandvars(p) for p in paths if os.path.exists(os.path.expandvars(p))), None)
        if prog: return label, prog, ud
    return None

def names():
    f = find(); return [f[0]] if f else []

def profile(name):
    return 'Claude ' + ''.join(c if c.isalnum() or c in ' -_.' else '_' for c in name)

def open_for(name, first=False):
    """Open a claude.ai tab in this account's profile; the first time also the extension's store page."""
    f = find()
    if not f: return ''
    label, prog, ud = f
    prof = profile(name)
    ready = (ud / prof / 'Extensions' / EXT_ID).is_dir()
    urls = ['https://claude.ai/new'] if ready else [STORE, 'https://claude.ai/login']
    subprocess.Popen([prog, f'--profile-directory={prof}'] + urls, creationflags=0x00000008 | 0x00000200)
    return (f'opened {name} in {label}' if ready else
            f'opened {label} profile "{prof}": add the Claude extension and sign in to claude.ai once')

def forget(name):
    f = find()
    if f: shutil.rmtree(f[2] / profile(name), ignore_errors=True)   # if the browser holds it, it stays (harmless)
