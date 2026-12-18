"""The account name in Claude's own bar under the message box (home screen and chats).

Windows' UI Automation tells where Claude's bar buttons are; a tiny window owned by
Claude sits in the free gap between the left chips and the model button. Click opens
the account window."""
import ctypes, json, os, subprocess, sys, threading, time, tkinter as tk
from pathlib import Path
HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
from claude_look import claude_window, set_owner
STATE = Path.home() / '.claude' / 'claude-switch' / 'state.json'

def gap_in(buttons):
    """buttons: [(name, l, t, r, b)]. The free run left of the Model button on its row, or None."""
    model = next((b for b in buttons if b[0].startswith('Model:')), None)
    if not model: return None
    _, ml, mt, mr, mb = model; cy = (mt + mb) / 2
    left = [b[3] for b in buttons if b is not model and abs((b[2] + b[4]) / 2 - cy) < 6 and b[3] <= ml]
    if not left: return None
    return (max(left), mt, ml, mb)

def shown(a, name, r):
    """True if the button is really on screen there (a hidden screen kept in memory is not)."""
    if r.right <= r.left: return False
    try:
        c = a.ControlFromPoint((r.left + r.right) // 2, (r.top + r.bottom) // 2)
        for _ in range(4):
            if c is None: return False
            if c.Name == name: return True
            c = c.GetParentControl()
    except Exception: pass
    return False

def find_buttons(hwnd):
    import uiautomation as a
    w = a.ControlFromHandle(hwnd); out = []
    for c, _ in a.WalkControl(w, maxDepth=40):
        if c.ControlTypeName == 'ButtonControl' and c.Name and not c.IsOffscreen:
            r = c.BoundingRectangle
            if shown(a, c.Name, r): out.append((c.Name, r.left, r.top, r.right, r.bottom))
    return out

class Badge:
    def __init__(self):
        self.root = tk.Tk(); self.root.withdraw()
        self.top = tk.Toplevel(self.root); self.top.title('Claude account badge'); self.top.overrideredirect(True); self.top.withdraw()
        self.lbl = tk.Label(self.top, bd=0, padx=0, pady=0, cursor='hand2'); self.lbl.pack(fill='both', expand=True)
        self.lbl.bind('<Button-1>', lambda e: subprocess.Popen([sys.executable, str(HERE / 'ui.py')], creationflags=0x08000000))
        self.lbl.bind('<Enter>', lambda e: self.lbl.config(fg=self.hi)); self.lbl.bind('<Leave>', lambda e: self.lbl.config(fg=self.lo))
        self.hi = self.lo = '#ffffff'; self.found = None; self.owner = 0
        threading.Thread(target=self.watch, daemon=True).start()
        self.tick()

    def watch(self):                                   # UI Automation off the drawing thread
        import uiautomation as a
        with a.UIAutomationInitializerInThread():
            while True:
                try:
                    h = claude_window()
                    u = ctypes.windll.user32
                    self.found = (h, gap_in(find_buttons(h))) if h and not u.IsIconic(h) else None
                except Exception: self.found = None
                time.sleep(1.5)                     # a scan takes ~1 s of UI Automation: keep CPU low

    def tick(self):
        try: self.place()
        except Exception as e: sys.stderr.write(f'badge: {e!r}\n'); self.top.withdraw()
        self.root.after(250, self.tick)

    def place(self):
        f = self.found
        name = json.loads(STATE.read_text('utf-8')).get('current') if STATE.exists() else None
        if not f or not f[1] or not name: return self.top.withdraw()
        h, (l, t, r, b) = f
        hwnd = int(self.top.wm_frame(), 16)
        u = ctypes.windll.user32
        if self.owner != h:
            set_owner(hwnd, h, add=0x08000080); self.owner = h  # never takes focus, no taskbar/Alt+Tab of its own
        bg = self.pixel(l + 3, (t + b) // 2)
        dark = sum(bg) < 384
        self.lo = self.mix(bg, (255, 255, 255) if dark else (0, 0, 0), .55)
        self.hi = self.mix(bg, (255, 255, 255) if dark else (0, 0, 0), .93)
        hgt = b - t
        self.lbl.config(text=name, bg='#%02x%02x%02x' % bg, font=('Segoe UI', -max(11, round(hgt * .54))))
        if str(self.lbl.cget('fg')) not in (self.lo, self.hi): self.lbl.config(fg=self.lo)
        self.top.update_idletasks()
        w = self.lbl.winfo_reqwidth() + 8
        if w > (r - l) - 16: return self.top.withdraw()
        self.top.geometry(f'{w}x{hgt}+{l + (r - l - w) // 2}+{t}')
        self.top.deiconify()

    @staticmethod
    def pixel(x, y):
        u = ctypes.windll.user32; g = ctypes.windll.gdi32
        dc = u.GetDC(0); c = g.GetPixel(dc, x, y); u.ReleaseDC(0, dc)
        return (c & 255, (c >> 8) & 255, (c >> 16) & 255) if c >= 0 else (31, 31, 31)

    @staticmethod
    def mix(a, b, k):
        return '#%02x%02x%02x' % tuple(round(x + (y - x) * k) for x, y in zip(a, b))

def run():
    try: ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except Exception: pass
    Badge().root.mainloop()

if __name__ == '__main__': run()
