"""Tray icon: click to open the Accounts window; right-click to switch straight away."""
import ctypes, subprocess, sys, threading
from pathlib import Path
if sys.stdout is None or sys.stderr is None:      # pythonw has no console: keep output in a log, never crash on a print
    _log = open(Path.home() / '.claude' / 'claude-switch' / 'tray.log', 'a', encoding='utf-8', buffering=1)
    sys.stdout = sys.stdout or _log; sys.stderr = sys.stderr or _log
import faulthandler; faulthandler.enable(sys.stderr)
from pathlib import Path
import pystray
from PIL import Image, ImageDraw
sys.path.insert(0, str(Path(__file__).parent)); import switch as S
HERE = Path(__file__).parent
PYW = str(Path(sys.executable).with_name('pythonw.exe'))

def icon():
    from claude_look import claude_logo
    im = claude_logo()
    if im is not None: return im.resize((64, 64))
    im = Image.new('RGBA', (64, 64), (0, 0, 0, 0)); d = ImageDraw.Draw(im)   # Claude not found: a plain neutral dot
    d.ellipse((6, 6, 58, 58), fill=(128, 128, 128, 255))
    return im

def open_window(*_):
    from claude_look import show_window; show_window()

def go(n):
    try: S.run_checks('switch', n); S.detach(['switch', n])
    except S.Fail: open_window()

def items():
    cur = S.state()['current']
    rows = [pystray.MenuItem(a, (lambda n: lambda *_: go(n))(a), checked=(lambda n: lambda _: S.state()['current'] == n)(a), radio=True)
            for a in S.accounts()]
    return rows + [pystray.Menu.SEPARATOR, pystray.MenuItem('Manage accounts…', open_window, default=True),
                   pystray.MenuItem('Logger…', lambda *_: __import__('claude_look').show_window('logger')),
                   pystray.MenuItem('Quit', lambda i, *_: i.stop())]

if __name__ == '__main__':
    try: ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except Exception: pass
    from claude_look import start_hidden_window; start_hidden_window(); start_hidden_window('logger')
    import badge; threading.Thread(target=lambda: badge.Badge().root.mainloop(), daemon=True).start()
    pystray.Icon('claude-accounts', icon(), 'Claude accounts', menu=pystray.Menu(lambda: items())).run()
