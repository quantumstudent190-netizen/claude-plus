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

USAGE = STATE.with_name('usage.json')

def track_usage(buttons, account):
    """Claude's own usage label ("Usage: 66% of 5-hour limit, Resets at 4:40 PM") per account; auto switch at 100%."""
    import re, datetime as D
    if not account: return
    lab = next((b[0] for b in buttons if b[0].startswith('Usage:')), None)
    if not lab: return
    m = re.search(r'(\d+)% of ([^,]+?) limit(?:, Resets (?:at )?(.+))?', lab)
    if not m: return
    try: all_ = json.loads(USAGE.read_text('utf-8'))
    except Exception: all_ = {}
    new = {'label': lab, 'percent': int(m.group(1)), 'window': m.group(2), 'resets': m.group(3), 'seen': D.datetime.now().isoformat(timespec='seconds')}
    # owner 2026-12-19: the 5-hour and the weekly limit are two meters: a reset named by day or date ("Sat 12:00 AM") is the weekly one
    kind = 'weekly' if 'week' in new['window'].lower() or re.match(r'(Mon|Tue|Wed|Thu|Fri|Sat|Sun|Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)', new['resets'] or '') else 'hourly'
    new['window'] = 'weekly' if kind == 'weekly' else new['window']
    r = reset_at(new); new['resets_at'] = r.isoformat(timespec='minutes') if r else None   # owner 2026-12-19: a full date, so a reset passed while the PC was off still counts
    old = all_.get(account, {})
    meters = {k: old[k] for k in ('hourly', 'weekly') if isinstance(old.get(k), dict)}
    if not meters and old.get('percent') is not None: meters['hourly'] = {k: old.get(k) for k in ('label', 'percent', 'window', 'resets', 'seen')}
    was = meters.get(kind, {})
    meters[kind] = new
    # the top level (read by free/auto switch/hooks) is the meter that blocks: a full one, else the 5-hour one
    top = next((meters[k] for k in ('weekly', 'hourly') if k in meters and meters[k]['percent'] >= 100), meters.get('hourly') or new)
    if {k: was.get(k) for k in ('percent', 'window', 'resets')} != {k: new[k] for k in ('percent', 'window', 'resets')} or \
       was.get('seen', '')[:16] != new['seen'][:16]:
        all_[account] = {**top, **meters}
        tmp = USAGE.with_suffix('.tmp'); tmp.write_text(json.dumps(all_)); os.replace(tmp, USAGE)
    new = all_.get(account, new)
    if new['percent'] >= 100: auto_switch(account, all_)

def reset_at(entry):
    """When an account's limit resets, from Claude's label ("4:40 PM", "Mon 9:00 AM", "Dec 20, 9:00 AM"), or None."""
    import datetime as D
    try:
        seen = D.datetime.fromisoformat(entry['seen']); txt = (entry.get('resets') or '').strip()
    except Exception: return None
    for fmt in ('%I:%M %p', '%a %I:%M %p', '%b %d, %I:%M %p', '%b %d %I:%M %p'):
        try: t = D.datetime.strptime(txt, fmt)
        except ValueError: continue
        if fmt == '%I:%M %p':
            r = D.datetime.combine(seen.date(), t.time()); return r if r > seen else r + D.timedelta(days=1)
        if fmt.startswith('%a'):
            wd = ['mon','tue','wed','thu','fri','sat','sun'].index(txt[:3].lower())
            days = (wd - seen.weekday()) % 7
            r = D.datetime.combine(seen.date() + D.timedelta(days=days), t.time()); return r if r > seen else r + D.timedelta(days=7)
        r = t.replace(year=seen.year)
        return r if r > seen - D.timedelta(days=1) else r.replace(year=seen.year + 1)
    return None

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

class Badge:
    def __init__(self):
        self.root = tk.Tk(); self.root.withdraw()
        self.top = tk.Toplevel(self.root); self.top.title('Claude account badge'); self.top.overrideredirect(True); self.top.withdraw(); self.top.configure(takefocus=0, highlightthickness=0); self.hides = 0; self.moves = 0
        self.lbl = tk.Label(self.top, bd=0, padx=0, pady=0, cursor='hand2', highlightthickness=0, takefocus=0, relief='flat'); self.lbl.pack(fill='both', expand=True)
        self.lbl.bind('<Button-1>', lambda e: show_window())
        self.lbl.bind('<Enter>', lambda e: self.lbl.config(fg=self.hi)); self.lbl.bind('<Leave>', lambda e: self.lbl.config(fg=self.lo))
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
        look = (name, bg, hgt)
        if look != self.look:                                # restyle only when something changed
            self.look = look
            dark = sum(bg) < 384; ink = (255, 255, 255) if dark else (0, 0, 0)
            self.lo, self.hi = self.mix(bg, ink, .55), self.mix(bg, ink, .93)
            self.lbl.config(text=name, bg='#%02x%02x%02x' % bg, fg=self.lo, font=('Segoe UI', -max(11, round(hgt * .54))))
            self.top.update_idletasks(); self.w = self.lbl.winfo_reqwidth() + 8
        if self.w > (r - l) - 4: return self.hide()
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
