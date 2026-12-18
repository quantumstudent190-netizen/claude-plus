"""Tray icon: click to open the Accounts window; right-click to switch straight away."""
import math, subprocess, sys
from pathlib import Path
import pystray
from PIL import Image, ImageDraw
sys.path.insert(0, str(Path(__file__).parent)); import switch as S
HERE = Path(__file__).parent
PYW = str(Path(sys.executable).with_name('pythonw.exe'))

def icon():
    im = Image.new('RGBA', (64, 64), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.ellipse((2, 2, 62, 62), fill=(201, 100, 66, 255))
    for a in range(0, 360, 45):
        r = math.radians(a); d.line((32, 32, 32 + 19 * math.cos(r), 32 + 19 * math.sin(r)), fill=(255, 255, 255, 255), width=5)
    return im

def open_window(*_):
    subprocess.Popen([PYW, str(HERE / 'ui.py')], creationflags=0x08000000)

def go(n):
    try: S.run_checks('switch', n); S.detach(['switch', n])
    except S.Fail: open_window()

def items():
    cur = S.state()['current']
    rows = [pystray.MenuItem(a, (lambda n: lambda *_: go(n))(a), checked=(lambda n: lambda _: S.state()['current'] == n)(a), radio=True)
            for a in S.accounts()]
    return rows + [pystray.Menu.SEPARATOR, pystray.MenuItem('Manage accounts…', open_window, default=True),
                   pystray.MenuItem('Quit', lambda i, *_: i.stop())]

if __name__ == '__main__':
    pystray.Icon('claude-accounts', icon(), 'Claude accounts', menu=pystray.Menu(lambda: items())).run()
