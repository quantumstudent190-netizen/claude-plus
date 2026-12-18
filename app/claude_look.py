"""Claude's own window and logo, found on this PC at run time (nothing of Anthropic's is shipped)."""
import ctypes, glob, os
from ctypes import wintypes as W

def claude_exe():
    """Claude's claude.exe: from its running process (Windows hides the WindowsApps listing), else the package query."""
    try:
        import psutil
        for p in psutil.process_iter(['exe']):
            if is_claude_path(p.info['exe']): return p.info['exe']
    except Exception: pass
    old = os.path.expandvars(r'%LOCALAPPDATA%\AnthropicClaude\claude.exe')
    if os.path.exists(old): return old
    try:
        import subprocess
        loc = subprocess.run(['powershell', '-NoProfile', '-Command', '(Get-AppxPackage Claude).InstallLocation'],
                             capture_output=True, text=True, timeout=15, creationflags=0x08000000).stdout.strip().splitlines()
        exe = os.path.join(loc[0], 'app', 'claude.exe') if loc else ''
        return exe if os.path.exists(exe) else None
    except Exception: return None

def claude_logo():
    """Claude's logo PNG from its own install folder, as a PIL image, or None."""
    exe = claude_exe()
    if not exe: return None
    pkg = os.path.dirname(os.path.dirname(exe))
    for pat in ('assets/Square44x44Logo.targetsize-256_altform-unplated.png', 'assets/Square44x44Logo.targetsize-256.png',
                'assets/*256*.png', 'app/resources/*.png'):
        for f in sorted(glob.glob(os.path.join(pkg, pat))):
            try:
                from PIL import Image
                return Image.open(f).convert('RGBA')
            except Exception: pass
    return None

_u = ctypes.windll.user32
_u.GetWindowLongPtrW.restype = ctypes.c_ssize_t
_u.GetWindowLongPtrW.argtypes = [W.HWND, ctypes.c_int]
_u.SetWindowLongPtrW.restype = ctypes.c_ssize_t
_u.SetWindowLongPtrW.argtypes = [W.HWND, ctypes.c_int, ctypes.c_ssize_t]

def set_owner(hwnd, owner, add=0, remove=0):
    """Make owner own hwnd (kept above it, hidden with it, no taskbar button) and adjust extended styles."""
    ex = _u.GetWindowLongPtrW(hwnd, -20)
    _u.SetWindowLongPtrW(hwnd, -20, (ex | add) & ~remove)
    _u.SetWindowLongPtrW(hwnd, -8, owner)                   # GWLP_HWNDPARENT

def is_claude_path(p):
    p = (p or '').lower()
    return p.endswith('\\claude.exe') and ('\\windowsapps\\claude_' in p or '\\anthropicclaude\\' in p)

def claude_window():
    """The biggest visible top-level window of the Claude desktop app, or 0."""
    u = ctypes.windll.user32; k = ctypes.windll.kernel32
    best = [0, 0]
    def path(pid):
        h = k.OpenProcess(0x1000, False, pid)
        if not h: return ''
        buf = ctypes.create_unicode_buffer(1024); n = W.DWORD(1024)
        k.QueryFullProcessImageNameW(h, 0, buf, ctypes.byref(n)); k.CloseHandle(h)
        return buf.value
    @ctypes.WINFUNCTYPE(W.BOOL, W.HWND, W.LPARAM)
    def each(h, _):
        cls = ctypes.create_unicode_buffer(64); u.GetClassNameW(h, cls, 64)
        if cls.value == 'Chrome_WidgetWin_1' and u.IsWindowVisible(h) and not u.GetWindow(h, 4):
            r = W.RECT(); u.GetWindowRect(h, ctypes.byref(r)); a = (r.right - r.left) * (r.bottom - r.top)
            pid = W.DWORD(); u.GetWindowThreadProcessId(h, ctypes.byref(pid))
            if a > best[1] and is_claude_path(path(pid.value)): best[:] = [h, a]
        return True
    u.EnumWindows(each, 0)
    return best[0]

def own_by_claude(hwnd):
    """Make hwnd Claude's own window: no taskbar button, shown with Claude in Alt+Tab, kept above Claude only."""
    owner = claude_window()
    if owner: set_owner(hwnd, owner, remove=0x40000)        # WS_EX_APPWINDOW would force a button
    return owner

WINDOW_TITLE = 'Claude accounts'

def show_window():
    """Show the account window at once: the ready hidden one if it runs, else start it."""
    u = ctypes.windll.user32
    h = u.FindWindowW(None, WINDOW_TITLE)
    if h:
        u.ShowWindow(h, 5); u.SetForegroundWindow(h); return
    import subprocess, sys
    from pathlib import Path
    exe = Path(sys.executable).with_name('pythonw.exe')
    subprocess.Popen([str(exe if exe.exists() else sys.executable), str(Path(__file__).with_name('ui.py'))], creationflags=0x08000000)

def start_hidden_window():
    """Keep one account window ready but hidden, so opening it is instant."""
    import subprocess, sys
    from pathlib import Path
    exe = Path(sys.executable).with_name('pythonw.exe')
    subprocess.Popen([str(exe if exe.exists() else sys.executable), str(Path(__file__).with_name('ui.py')), '--hidden'], creationflags=0x08000000)
