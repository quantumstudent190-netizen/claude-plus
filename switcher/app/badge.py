"""The account name in Claude's own bar under the message box (home screen and chats).

Windows' UI Automation tells where Claude's bar buttons are; a tiny window owned by
Claude sits in the free gap between the left chips and the model button. Click opens
the account window."""
import ctypes, json, os, subprocess, sys, threading, time, tkinter as tk
from ctypes import wintypes
from pathlib import Path
HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
from claude_look import claude_window, set_owner, show_window
from usage_store import reset_at, USAGE
STATE = Path.home() / '.claude' / 'claude-switch' / 'state.json'

def gap_in(buttons, shown=lambda b: True):
    """buttons: [(name, l, t, r, b)]. The free run left of the Model button on its row, or None.
    shown(button) says whether it is really on screen (a hidden screen kept in memory is not)."""
    models = [b for b in buttons if b[0].startswith('Model:')]
    if len(models) == 1: shown = lambda b: True          # one bar: it is the visible one, no hit test needed
    for model in models:
        if not shown(model): continue
        _, ml, mt, mr, mb = model; cy = (mt + mb) / 2
        left = sorted((b for b in buttons if b is not model and abs((b[2] + b[4]) / 2 - cy) < 6 and b[3] <= ml),
                      key=lambda b: -b[3])
        chip = next((b for b in left if shown(b)), None)
        if chip: return (chip[3], mt, ml, mb)
    return None

_UIA = None
def uia():
    global _UIA
    if _UIA is None:
        import uiautomation.uiautomation as m
        ui = m._AutomationClient.instance().IUIAutomation
        cr = ui.CreateCacheRequest()
        for pid in (30005, 30001, 30022): cr.AddProperty(pid)        # Name, BoundingRectangle, IsOffscreen
        _UIA = (ui, cr, ui.CreatePropertyCondition(30003, 50000))   # ControlType == Button
    return _UIA

def find_buttons(hwnd):
    """All visible named buttons of the window, in one batched call (~0.1 s)."""
    ui, cr, cond = uia()
    arr = ui.ElementFromHandle(hwnd).FindAllBuildCache(4, cond, cr)   # TreeScope_Descendants
    out = []
    for i in range(arr.Length):
        e = arr.GetElement(i); n = e.CachedName
        if n and not e.CachedIsOffscreen:
            r = e.CachedBoundingRectangle
            if r.right > r.left: out.append((n, r.left, r.top, r.right, r.bottom))
    return out

def on_screen(b):
    """The element Windows finds at the button's centre is that button (or inside it)."""
    ui = uia()[0]
    import ctypes.wintypes as W
    try:
        pt = W.POINT((b[1] + b[3]) // 2, (b[2] + b[4]) // 2)
        e = ui.ElementFromPoint(pt); walker = ui.ControlViewWalker
        for _ in range(4):
            if e is None: return False
            if e.CurrentName == b[0]: return True
            e = walker.GetParentElement(e)
    except Exception: pass
    return False


def track_usage(buttons, account):
    """Claude's own usage label ("Usage: 66% of 5-hour limit, Resets at 4:40 PM") per account; auto switch at 100%."""
    import re
    if not account: return
    lab = next((b[0] for b in buttons if b[0].startswith('Usage:')), None)
    if not lab: return
    m = re.search(r'(\d+)% of ([^,]+?) limit(?:, Resets (?:at )?(.+))?', lab)
    if not m: return
    import usage_store
    all_ = usage_store.save(account, lab, int(m.group(1)), m.group(2), m.group(3))
    if all_.get(account, {}).get('percent', 0) >= 100: auto_switch(account, all_)

def free(entry):
    """True if an account's last known usage leaves room now (under 100%, or its reset time has passed)."""
    import datetime as D
    if not entry or entry.get('percent', 0) < 100: return True
    r = D.datetime.fromisoformat(entry['resets_at']) if entry.get('resets_at') else reset_at(entry)
    return bool(r and D.datetime.now() >= r)

_last_auto = [0.0]
WAIT = STATE.with_name('waiting.json')

def auto_switch(account, usage):
    """At 100%: switch to an account with room; if none, wait for the first reset (this account or another)."""
    import switch as S, datetime as D
    s = S.state()
    if not s.get('autoSwitch', True) or time.time() - _last_auto[0] < 600 or WAIT.exists(): return
    target = next((a for a in S.accounts() if a != account and free(usage.get(a))), None)
    if target:
        _last_auto[0] = time.time()
        try: S.run_checks('switch', target); S.detach(['switch', target, '--resume-latest'])
        except Exception as e: sys.stderr.write(f'auto switch: {e!r}\n')
        return
    times = {a: reset_at(usage.get(a, {})) for a in S.accounts()}
    known = {a: t for a, t in times.items() if t}
    first = min(known, key=known.get) if known else None
    at = known[first] if first else D.datetime.now() + D.timedelta(minutes=30)   # unknown: look again in 30 min
    sess = S.latest_session()
    WAIT.write_text(json.dumps({'account': first, 'at': at.isoformat(timespec='seconds'), 'from': account,
                                'session': sess[0] if sess else None}))

def check_wait(current):
    """Called every scan: when the awaited reset time comes, switch (or just resume) and send queued messages."""
    import switch as S, datetime as D
    if not WAIT.exists(): return
    w = json.loads(WAIT.read_text('utf-8'))
    try: mine = json.loads(USAGE.read_text('utf-8')).get(current, {})
    except Exception: mine = {}
    if current and mine and mine.get('percent', 100) < 100:      # the account in use has room again: go now
        w['at'] = (D.datetime.now() - D.timedelta(minutes=1)).isoformat(); w['account'] = current
    if D.datetime.now() < D.datetime.fromisoformat(w['at']) + D.timedelta(seconds=30): return
    WAIT.unlink(); _last_auto[0] = time.time()
    info = S.session_info(w['session']) if w.get('session') else None
    text = 'Claude usage is free again. Continue the work where you left off.'
    if w.get('account') and w['account'] != current and w['account'] in S.accounts():
        S.detach(['switch', w['account'], '--resume-latest'])     # switch resumes the last session and sends the queue
    else:
        if info: S.resume(info, text)
        S.flush_outbox()

def fit(widths, room):
    """widths = (logger button + dot, account name). True: both fit; False: the name alone fits; None: nothing fits."""
    if sum(widths) <= room - 4: return True
    if widths[1] <= room - 4: return False
    return None


def badge_text(todos):
    """The logger button: a check mark and the open todos (none: the mark alone)."""
    return '\u2713 %d' % todos if todos > 0 else '\u2713'


class Badge:
    def __init__(self):
        self.root = tk.Tk(); self.root.withdraw()
        self.top = tk.Toplevel(self.root); self.top.title('Claude account badge'); self.top.overrideredirect(True); self.top.withdraw(); self.top.configure(takefocus=0, highlightthickness=0); self.hides = 0; self.moves = 0
        # two quiet buttons in Claude's bar: the logger (open todos) and the account name; each opens its window
        self.logb = tk.Label(self.top, bd=0, padx=0, pady=0, cursor='hand2', highlightthickness=0, takefocus=0, relief='flat'); self.logb.pack(side='left', fill='y')
        self.sep = tk.Label(self.top, bd=0, padx=0, pady=0, highlightthickness=0, text='\u00b7'); self.sep.pack(side='left', fill='y')
        self.lbl = tk.Label(self.top, bd=0, padx=0, pady=0, cursor='hand2', highlightthickness=0, takefocus=0, relief='flat'); self.lbl.pack(side='left', fill='both', expand=True)
        self.lbl.bind('<Button-1>', lambda e: show_window())
        self.logb.bind('<Button-1>', lambda e: show_window('logger'))
        for w in (self.lbl, self.logb):
            w.bind('<Enter>', lambda e, w=w: w.config(fg=self.hi)); w.bind('<Leave>', lambda e, w=w: w.config(fg=self.lo))
        self.todos = 0; self._todos_at = 0; self.both = True; self.ws = (0, 0)
        self.hi = self.lo = '#ffffff'; self.found = None; self.owner = 0
        self._mt = None; self._name = None; self.look = None; self.last = None; self.shown = False; self.w = 0
        threading.Thread(target=self.watch, daemon=True).start()
        self.tick()

    def watch(self):                                   # UI Automation and screen reads off the drawing thread
        import uiautomation as a
        u = ctypes.windll.user32; misses = 0; bg = None; bg_at = 0; cand = None
        with a.UIAutomationInitializerInThread():
            while True:
                try:
                    try: check_wait(self.account())     # also while Claude is minimised or closed
                    except Exception as e: sys.stderr.write(f'wait: {e!r}\n')
                    if time.time() - self._todos_at > 3:   # the logger button's count, read rarely
                        import logger_data; self.todos = logger_data.open_todos(); self._todos_at = time.time()
                    h = claude_window()
                    if h and not u.IsIconic(h):
                        r = wintypes.RECT(); u.GetWindowRect(h, ctypes.byref(r))
                        btns = find_buttons(h); g = gap_in(btns, on_screen)
                        track_usage(btns, self.account())
                        if g:
                            misses = 0
                            if bg is None or time.time() - bg_at > 2:     # re-read the bar colour rarely
                                c = self.pixel(g[0] + 2, g[1] + 2)        # bar corner: never under the badge
                                if bg is None or c == cand: bg = c        # a new colour must be seen twice
                                cand = c; bg_at = time.time()
                            self.found = (h, g, (r.left, r.top, r.right, r.bottom), bg)
                        else:
                            misses += 1
                            if misses >= 5: self.found = None
                    else: self.found = None; misses = 0
                except Exception: self.found = None
                time.sleep(0.02)

    def tick(self):
        try: self.place()
        except Exception as e: sys.stderr.write(f'badge: {e!r}\n'); self.hide()
        self.root.after(15, self.tick)

    def account(self):
        try:
            m = STATE.stat().st_mtime
            if m != self._mt: self._mt = m; self._name = json.loads(STATE.read_text('utf-8')).get('current')
        except OSError: self._name = None
        return self._name

    def hide(self):
        if self.shown: self.top.withdraw(); self.shown = False; self.last = None

    def place(self):
        f = self.found; name = self.account()
        if not f or not name: return self.hide()
        h, (l, t, r, b), (wl, wt, wr, wb), bg = f
        u = ctypes.windll.user32
        now = wintypes.RECT(); u.GetWindowRect(h, ctypes.byref(now))
        # follow moves and resizes at once, between scans: the bar is centred in the window, and sits
        # at its bottom in a chat or in its middle on the home screen
        same = (now.right - now.left, now.bottom - now.top) == (wr - wl, wb - wt)
        if not same: return                                   # resizing: keep still until the next scan
        dx, dy = now.left - wl, now.top - wt
        l, r, t, b = l + dx, r + dx, t + dy, b + dy
        hwnd = int(self.top.wm_frame(), 16)
        if self.owner != h:
            set_owner(hwnd, h, add=0x08000080); self.owner = h
            off = ctypes.c_int(1); ctypes.windll.dwmapi.DwmSetWindowAttribute(hwnd, 3, ctypes.byref(off), 4)
            none = ctypes.c_uint(0xFFFFFFFE)       # Windows 11 draws a 1 px border (blue when active, black after Alt+Tab): none
            ctypes.windll.dwmapi.DwmSetWindowAttribute(hwnd, 34, ctypes.byref(none), 4)
            sq = ctypes.c_int(1); ctypes.windll.dwmapi.DwmSetWindowAttribute(hwnd, 33, ctypes.byref(sq), 4)  # no fade  # never takes focus, no taskbar/Alt+Tab of its own
        hgt = b - t
        look = (name, bg, hgt, self.todos)
        if look != self.look:                                # restyle only when something changed
            self.look = look
            dark = sum(bg) < 384; ink = (255, 255, 255) if dark else (0, 0, 0)
            self.lo, self.hi = self.mix(bg, ink, .55), self.mix(bg, ink, .93)
            font = ('Segoe UI', -max(11, round(hgt * .54))); hexbg = '#%02x%02x%02x' % bg
            self.lbl.config(text=name, bg=hexbg, fg=self.lo, font=font)
            self.logb.config(text=badge_text(self.todos), bg=hexbg, fg=self.lo, font=font)
            self.sep.config(bg=hexbg, fg=self.mix(bg, ink, .3), font=font, padx=max(4, hgt // 6))
            self.top.update_idletasks()
            self.ws = (self.logb.winfo_reqwidth() + self.sep.winfo_reqwidth(), self.lbl.winfo_reqwidth() + 8)
        both = fit(self.ws, r - l)
        if both is None: return self.hide()
        if both != self.both:                                # narrow bar: the account name alone, as before
            self.both = both
            for w in (self.logb, self.sep): w.pack_forget()
            if both: self.logb.pack(side='left', fill='y', before=self.lbl); self.sep.pack(side='left', fill='y', before=self.lbl)
        self.w = sum(self.ws) if both else self.ws[1]
        spot = (l + (r - l - self.w) // 2, t, self.w, hgt)
        if spot != self.last:                                # move only when the spot changed
            self.last = spot
            u.SetWindowPos(hwnd, 0, *spot, 0x0010 | 0x0004); self.moves += 1   # SWP_NOACTIVATE | SWP_NOZORDER
        if not self.shown: self.top.deiconify(); u.SetWindowPos(hwnd, 0, *spot, 0x0010 | 0x0004); self.shown = True

    @staticmethod
    def pixel(x, y):
        u = ctypes.windll.user32; g = ctypes.windll.gdi32
        u.GetDC.restype = ctypes.c_void_p; u.ReleaseDC.argtypes = (ctypes.c_void_p, ctypes.c_void_p)
        g.GetPixel.argtypes = (ctypes.c_void_p, ctypes.c_int, ctypes.c_int); g.GetPixel.restype = ctypes.c_uint32
        dc = u.GetDC(None); c = g.GetPixel(dc, x, y); u.ReleaseDC(None, dc)
        return (c & 255, (c >> 8) & 255, (c >> 16) & 255) if c >= 0 else (31, 31, 31)

    @staticmethod
    def mix(a, b, k):
        return '#%02x%02x%02x' % tuple(round(x + (y - x) * k) for x, y in zip(a, b))

def run():
    try: ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except Exception: pass
    Badge().root.mainloop()

if __name__ == '__main__': run()
