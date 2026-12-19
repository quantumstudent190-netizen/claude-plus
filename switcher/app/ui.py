"""The Claude+ windows (accounts, logger): fixed in the middle of the screen, no taskbar button, owned by Claude,
close with X or Esc. Run: ui.py [accounts|logger] [--hidden]"""
import json, os, sys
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

KEEPER_DIR = Path.home() / '.claude' / 'claude-switch' / 'keeper-chat'   # its own quiet folder: no project goals there
KEEPER_DIR.mkdir(parents=True, exist_ok=True)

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
        veil_hide(); back_to_claude()
    def logger(self):
        import logger_data
        d = logger_data.sessions(); d['theme'] = json.loads(S.run('json', '', False)).get('theme', 'system'); d['logo'] = logo_data_url()
        return d
    def session(self, key):
        import logger_data
        return logger_data.session(str(key))
    def search(self, q):
        import logger_data
        return logger_data.search(str(q))
    KEEPER = None                                              # the chat's conversation with the keeper, kept between messages
    def keeper(self, text, key=''):
        """One message to the logger-keeper (latest Haiku) through the Claude command line; the owner's own words."""
        import shutil, subprocess
        exe = shutil.which('claude')
        if not exe: return {'ok': False, 'text': 'The claude command was not found on this PC.'}
        head = '' if Api.KEEPER else ('FIRST Read C:/Users/traja/.claude/agents/logger-keeper.md. You are talking with the OWNER in the '
                                      'Claude+ logger window: these are the owner\'s own words. Answer short, in simple words. ')
        ctx = (f'[The owner has session {key} selected in the window.] ' if key else '') + \
              ('[Answer only what the owner asks here; ignore hook reminders about goals, jobs or todos unless asked. '
              'Every chat history is yours to read when a question needs it: Claude Code transcripts are the .jsonl files under '
              '~/.claude/projects/<folder>/<session id>.jsonl (one JSON event per line; the owner\'s words are type "user", replies '
              'type "assistant"). Find the right one with Grep or Glob (a session id from the logger names its file), read only '
              'the lines you need, never print secrets, keys or passwords you meet there.] ')
        cmd = [exe, '-p', head + ctx + str(text), '--agent', 'logger-keeper', '--model', 'claude-haiku-5-5',
               '--allowedTools', 'Bash Read Grep Glob', '--output-format', 'json'] + (['--resume', Api.KEEPER] if Api.KEEPER else [])
        try:
            r = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', timeout=300, cwd=str(KEEPER_DIR),
                               creationflags=0x08000000)
            d = json.loads(r.stdout or '{}')
        except subprocess.TimeoutExpired: return {'ok': False, 'text': 'The keeper took over 5 minutes; try a smaller question.'}
        except Exception as e: return {'ok': False, 'text': f'The keeper could not be reached: {e}'}
        Api.KEEPER = d.get('session_id') or Api.KEEPER
        out = (d.get('result') or '').strip() or (r.stderr or '').strip()[-400:] or 'No answer.'
        return {'ok': not d.get('is_error'), 'text': out}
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
            import System.Drawing as D2, ctypes
            h = form.Handle.ToInt64()
            x, y, w, hh = place(claude_rect())
            form.Size = D2.Size(w, hh); form.Location = D2.Point(x, y)
            pref = ctypes.c_int(2)                                    # Windows 11 rounded corners
            ctypes.windll.dwmapi.DwmSetWindowAttribute(h, 33, ctypes.byref(pref), 4)
            # As Claude's own dialog it has no taskbar button and Alt+Tab shows it as Claude.
            if not own_by_claude(h): drop_taskbar_button(h)
            off = ctypes.c_int(1)                                     # no fade: the page animates itself in
            ctypes.windll.dwmapi.DwmSetWindowAttribute(h, 3, ctypes.byref(off), 4)
            veil_show(form, win)
        form.Invoke(Action(apply))
    except Exception as e:
        sys.stderr.write(f'window setup: {e!r}\n')

def claude_rect():
    """Claude's window (left, top, right, bottom), or the screen's work area when Claude is not open."""
    import ctypes, ctypes.wintypes as WT
    h = claude_window()
    if h and not ctypes.windll.user32.IsIconic(h):
        r = WT.RECT(); ctypes.windll.user32.GetWindowRect(h, ctypes.byref(r)); return (r.left, r.top, r.right, r.bottom)
    import System.Windows.Forms as F
    wa = F.Screen.PrimaryScreen.WorkingArea; return (wa.X, wa.Y, wa.X + wa.Width, wa.Y + wa.Height)


def place(rect):
    """Pop-up size and spot, centred on Claude: the accounts window keeps its size, the logger takes most of Claude."""
    l, t, r, b = rect; cw, ch = r - l, b - t
    if PAGE == 'logger': w, h = min(max(980, int(cw * .8)), max(cw - 40, 600)), min(max(680, int(ch * .84)), max(ch - 40, 480))
    else: w, h = W, H
    return l + (cw - w) // 2, t + (ch - h) // 2, w, h


VEIL = {}
def veil_show(form, win):
    """A blurred, tinted layer over Claude while a pop-up is open: it takes every click behind the pop-up, and a click
    on it closes the pop-up. Owned by Claude; the pop-up is owned by it, so it sits between them."""
    import ctypes, threading, time, System.Windows.Forms as F, System.Drawing as D2
    from claude_look import set_owner
    v = VEIL.get('form')
    if v is None or v.IsDisposed:
        v = F.Form(); v.FormBorderStyle = getattr(F.FormBorderStyle, "None"); v.ShowInTaskbar = False
        v.StartPosition = F.FormStartPosition.Manual; v.BackColor = D2.Color.Black; v.Text = f'Claude+ veil {PAGE}'
        hide = lambda *a: close_all(win)
        v.MouseDown += hide; VEIL['form'] = v
    l, t, r, b = claude_rect()
    v.Location = D2.Point(l, t); v.Size = D2.Size(r - l, b - t)
    v.Opacity = 0.32                                              # see-through dim, set once: no fade (fades lagged and flashed)
    if not v.Visible: v.Show()
    vh = v.Handle.ToInt64(); own_by_claude(vh); set_owner(form.Handle.ToInt64(), vh)
    form.Activate()


def blur(hwnd, alpha):
    """Windows acrylic blur behind a window with a dark tint of `alpha` (0-255)."""
    import ctypes
    class ACCENT(ctypes.Structure): _fields_ = [('state', ctypes.c_int), ('flags', ctypes.c_int), ('color', ctypes.c_uint), ('anim', ctypes.c_int)]
    class DATA(ctypes.Structure): _fields_ = [('attr', ctypes.c_int), ('data', ctypes.c_void_p), ('size', ctypes.c_size_t)]
    acc = ACCENT(4, 2, (alpha << 24) | 0x0d0d0d, 0)
    d = DATA(19, ctypes.cast(ctypes.pointer(acc), ctypes.c_void_p), ctypes.sizeof(acc))
    ctypes.windll.user32.SetWindowCompositionAttribute(ctypes.c_void_p(hwnd), ctypes.byref(d))


def veil_hide():
    v = VEIL.get('form')
    if v is not None and not v.IsDisposed and v.Visible:
        from System import Action
        v.Invoke(Action(v.Hide))


def back_to_claude():
    """Give the keyboard back to Claude's chat after a pop-up closes."""
    import ctypes
    h = claude_window()
    if not h: return
    u = ctypes.windll.user32
    if not u.SetForegroundWindow(h):                              # Windows refuses focus steals: a tap of Alt lifts that lock
        u.keybd_event(0x12, 0, 0, 0); u.keybd_event(0x12, 0, 2, 0); u.SetForegroundWindow(h)


def close_all(win):
    win.hide(); veil_hide(); back_to_claude()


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
                on_shown(win)                                         # centre on Claude, raise the veil
                win.evaluate_js('draw();window.enter&&enter()')
            if was and not vis: veil_hide()
            was = vis; time.sleep(0.05)
    threading.Thread(target=loop, daemon=True).start()

if __name__ == '__main__':
    make_window(); webview.start()
