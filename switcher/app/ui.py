"""The Claude+ windows (accounts, logger): fixed in the middle of the screen, no taskbar button, owned by Claude,
close with X or Esc. Run: ui.py [accounts|logger] [--hidden]"""
import json, sys
PAGE = next((a for a in sys.argv[1:] if a in ('accounts', 'logger')), 'accounts')
TITLE = {'accounts': 'Claude accounts', 'logger': 'Claude+ logger'}[PAGE]

def already_open():
    """One window only: if it is open, bring it forward instead of opening another."""
    import ctypes
    k = ctypes.windll.kernel32; u = ctypes.windll.user32
    global _mutex; _mutex = k.CreateMutexW(None, False, f'claude-plus-window-{PAGE}')
    if k.GetLastError() != 183: return False                    # ERROR_ALREADY_EXISTS
    h = u.FindWindowW(None, TITLE)
    if h and '--hidden' not in sys.argv: u.ShowWindow(h, 5); u.SetForegroundWindow(h)
    return True

if __name__ == '__main__' and already_open(): sys.exit(0)

from pathlib import Path
import webview
sys.path.insert(0, str(Path(__file__).parent)); import switch as S

W, H = {'accounts': (460, 600), 'logger': (560, 680)}[PAGE]
HIDDEN = '--hidden' in sys.argv
HTML = (Path(__file__).parent / {'accounts': 'ui.html', 'logger': 'logger.html'}[PAGE]).read_text(encoding='utf-8')

class Api:
    def state(self):
        s = json.loads(S.run('json', '', False)); s['logo'] = logo_data_url()
        return s
    def act(self, cmd, name):
        name = str(name).strip()
        try:
            if cmd == 'remove': return {'ok': True, 'msg': S.run('remove', name, False)}
            if cmd == 'auto': return {'ok': True, 'msg': S.run('auto', name, False)}
            if cmd not in ('switch', 'add', 'save'): return {'ok': False, 'msg': 'unknown action'}
            S.run_checks(cmd, name); S.detach([cmd, name])
            return {'ok': True}
        except S.Fail as e:
            return {'ok': False, 'msg': str(e)}
        except Exception as e:                                   # never fail silently
            return {'ok': False, 'msg': f'Could not start: {e}'}
    def close(self):
        for w in webview.windows: w.hide()                     # stay ready: the next open is instant
    def logger(self):
        import logger_data
        d = logger_data.snapshot(); d['theme'] = json.loads(S.run('json', '', False)).get('theme', 'system'); d['logo'] = logo_data_url()
        return d
    def copy(self, text):
        import subprocess
        subprocess.run(['clip'], input=str(text).encode('utf-16-le'), creationflags=0x08000000)
        return True

from claude_look import claude_logo, own_by_claude, claude_window

def logo_data_url():
    """Claude's logo from this PC as a data URL for the header, or None."""
    im = claude_logo()
    if im is None: return None
    import base64, io
    buf = io.BytesIO(); im.resize((64, 64)).save(buf, format='PNG')
    return 'data:image/png;base64,' + base64.b64encode(buf.getvalue()).decode()

def logo_icon():
    """Claude's own logo from its install folder, as a WinForms icon (nothing is shipped)."""
    im = claude_logo()
    if im is None: return None
    import io, System, System.Drawing as D
    buf = io.BytesIO(); im.save(buf, format='ICO', sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (256, 256)])
    return D.Icon(System.IO.MemoryStream(buf.getvalue()))

def drop_taskbar_button(hwnd):
    """Claude not open: remove only the taskbar button (ITaskbarList::DeleteTab)."""
    import ctypes
    from ctypes import byref, c_void_p, POINTER, WINFUNCTYPE, HRESULT
    class GUID(ctypes.Structure): _fields_ = [('d1', ctypes.c_ulong), ('d2', ctypes.c_ushort), ('d3', ctypes.c_ushort), ('d4', ctypes.c_ubyte * 8)]
    def guid(s):
        import uuid; u = uuid.UUID(s); g = GUID(); ctypes.memmove(byref(g), u.bytes_le, 16); return g
    ole = ctypes.oledll.ole32; ole.CoInitialize(None)
    obj = c_void_p()
    ole.CoCreateInstance(byref(guid('56FDF344-FD6D-11d0-958A-006097C9A090')), None, 1,
                         byref(guid('56FDF342-FD6D-11d0-958A-006097C9A090')), byref(obj))
    vt = ctypes.cast(ctypes.cast(obj, POINTER(c_void_p))[0], POINTER(c_void_p))
    WINFUNCTYPE(HRESULT, c_void_p)(vt[3])(obj)                       # HrInit
    WINFUNCTYPE(HRESULT, c_void_p, c_void_p)(vt[5])(obj, hwnd)       # DeleteTab
    WINFUNCTYPE(ctypes.c_ulong, c_void_p)(vt[2])(obj)                # Release

def on_shown(win):
    try:
        form = win.native
        from System import Action
        icon = logo_icon()
        def apply():
            if icon: form.Icon = icon
            form.TopMost = False
            import System.Windows.Forms as F, System.Drawing as D2, ctypes
            wa = F.Screen.FromHandle(form.Handle).WorkingArea
            form.Location = D2.Point(wa.X + (wa.Width - form.Width) // 2, wa.Y + (wa.Height - form.Height) // 2)
            pref = ctypes.c_int(2)                                    # Windows 11 rounded corners
            ctypes.windll.dwmapi.DwmSetWindowAttribute(form.Handle.ToInt64(), 33, ctypes.byref(pref), 4)
            h = form.Handle.ToInt64()
            # As Claude's own dialog it has no taskbar button and Alt+Tab shows it as Claude.
            if not own_by_claude(h): drop_taskbar_button(h)
            off = ctypes.c_int(1)                                     # no fade: appear at once
            ctypes.windll.dwmapi.DwmSetWindowAttribute(h, 3, ctypes.byref(off), 4)
        form.Invoke(Action(apply))
    except Exception as e:
        sys.stderr.write(f'window setup: {e!r}\n')

def make_window():
    scr = webview.screens[0] if webview.screens else None
    x = (scr.x + (scr.width - W) // 2) if scr else None
    y = (scr.y + (scr.height - H) // 2) if scr else None
    theme = json.loads(S.run('json', '', False)).get('theme', 'system')
    win = webview.create_window(TITLE, html=HTML, js_api=Api(), width=W, height=H, x=x, y=y,
                                resizable=False, frameless=True, easy_drag=False, on_top=True, hidden=HIDDEN,
                                background_color='#f9f9f9' if theme == 'light' else '#1f1f1f')
    win.events.shown += lambda: on_shown(win)
    win.events.loaded += lambda: (on_shown(win), watch_visible(win))
    return win

def watch_visible(win):
    """Each time the ready window is shown: centre it, own it by Claude, refresh the list (no reload, no flicker)."""
    import ctypes, threading, time
    u = ctypes.windll.user32
    def loop():
        was = None
        while True:
            h = u.FindWindowW(None, TITLE); vis = bool(h and u.IsWindowVisible(h))
            if vis and not was:
                if u.GetWindow(h, 4) != claude_window(): on_shown(win)   # Claude restarted: re-own once
                win.evaluate_js('draw()')
            was = vis; time.sleep(0.05)
    threading.Thread(target=loop, daemon=True).start()

if __name__ == '__main__':
    make_window(); webview.start()
