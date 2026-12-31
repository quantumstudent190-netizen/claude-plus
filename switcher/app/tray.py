"""Tray icon: click to open the Accounts window; right-click to switch straight away."""
import ctypes, subprocess, sys, threading
from pathlib import Path
if sys.stdout is None or sys.stderr is None:      # pythonw has no console: keep output in a log, never crash on a print
    (Path.home() / '.claude' / 'claude-switch').mkdir(parents=True, exist_ok=True)      # a new PC does not have it yet
    _log = open(Path.home() / '.claude' / 'claude-switch' / 'tray.log', 'a', encoding='utf-8', buffering=1)
    sys.stdout = sys.stdout or _log; sys.stderr = sys.stderr or _log
import faulthandler; faulthandler.enable(sys.stderr)
from pathlib import Path
import pystray
from PIL import Image
sys.path.insert(0, str(Path(__file__).parent)); import switch as S
from words import T
HERE = Path(__file__).parent

def icon(): return Image.open(HERE / 'icon-32.png')      # the simple drawing: it is shown at 16 to 32 pixels

def open_window(*_):
    from claude_look import show_window; show_window()

def go(n):
    try: S.run_checks('switch', n); S.detach(['switch', n])
    except S.Fail as e: note(str(e)); open_window()

ICON = []
def note(text):
    """a Windows message from the tray icon"""
    try: ICON[0].notify(text, T("Claude accounts"))
    except Exception as e: sys.stderr.write(f'message: {e!r}\n')

def notes():
    """what the switcher wants to say, also when the menu in Claude or the 100% started it"""
    import time
    f = S.HOME / 'notice.txt'
    while True:
        try:
            if f.exists(): fresh = time.time() - f.stat().st_mtime < 120; t = f.read_text('utf-8'); f.unlink(); fresh and note(t)      # old news is no news
        except OSError: pass
        time.sleep(1)

def items():
    S.state()['current']
    rows = [pystray.MenuItem(a, (lambda n: lambda *_: go(n))(a), checked=(lambda n: lambda _: S.state()['current'] == n)(a), radio=True)
            for a in S.accounts()]
    return rows + [pystray.Menu.SEPARATOR, pystray.MenuItem(T('Manage accounts…'), open_window, default=True),
                   pystray.MenuItem(T('Quit'), lambda i, *_: i.stop())]

if __name__ == '__main__':
    try: ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except Exception: pass
    from claude_look import start_hidden_window; start_hidden_window()
    import badge; threading.Thread(target=badge.watch, daemon=True).start()
    ICON.append(pystray.Icon('claude-accounts', icon(), T('Claude accounts'), menu=pystray.Menu(lambda: items())))
    threading.Thread(target=notes, daemon=True).start(); ICON[0].run()
