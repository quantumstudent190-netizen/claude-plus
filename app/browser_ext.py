"""After a switch, open the Claude extension's own page in every browser that has it,
so it can be signed in to the same account. No browser restart, nothing of it is read."""
import os, subprocess
from pathlib import Path

EXT_ID = 'fcoeoabgfenejglbffodgkkbkcdhcgfn'
PAGE = f'chrome-extension://{EXT_ID}/options.html'
BROWSERS = [                              # Chromium browsers: user-data folder under %LOCALAPPDATA%, program, name
    (r'Google\Chrome\User Data', 'chrome.exe', 'Chrome'),
    (r'Perplexity\Comet\User Data', 'comet.exe', 'Comet'),
    (r'Microsoft\Edge\User Data', 'msedge.exe', 'Edge'),
    (r'BraveSoftware\Brave-Browser\User Data', 'brave.exe', 'Brave'),
    (r'Vivaldi\User Data', 'vivaldi.exe', 'Vivaldi'),
]

def root():
    return Path(os.environ.get('CLAUDE_SWITCH_BROWSERS') or os.path.expandvars('%LOCALAPPDATA%'))

def profiles():
    """[(browser name, program, profile folder)] for every profile that has the Claude extension."""
    out = []
    for sub, exe, label in BROWSERS:
        ud = root() / sub
        if ud.is_dir():
            out += [(label, exe, p) for p in sorted(ud.iterdir()) if (p / 'Extensions' / EXT_ID).is_dir()]
    return out

def names():
    return sorted({p[0] for p in profiles()})

def _running(exe):
    try:
        import psutil
        return next((p.info['exe'] for p in psutil.process_iter(['name', 'exe']) if (p.info['name'] or '').lower() == exe), None)
    except Exception: return None

def open_signin():
    """Open the extension page in each running browser that has it (a new tab). Returns the browser names."""
    done = []
    for label, exe, prof in profiles():
        path = _running(exe)
        if not path: continue
        subprocess.Popen([path, f'--profile-directory={prof.name}', PAGE], creationflags=0x00000008)
        done.append(label)
    return sorted(set(done))
