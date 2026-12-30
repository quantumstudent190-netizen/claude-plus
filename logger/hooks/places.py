"""Where things are on this system (Windows, macOS, Linux), and how to start something that lives on by itself without a window."""
import os, re, subprocess, sys, time
HOME = os.path.expanduser("~")
DATA = os.environ.get("LOCALAPPDATA") or os.path.join(HOME, "AppData", "Local") if os.name == "nt" else os.path.join(HOME, "Library", "Application Support") if sys.platform == "darwin" else os.environ.get("XDG_DATA_HOME") or os.path.join(HOME, ".local", "share")
SWITCHER = os.path.join(DATA, "claude-account-switcher", "app") if os.name == "nt" else os.path.join(HOME, ".claude-plus", "switcher", "app")
AWAY = {"creationflags": 0x08000200, "close_fds": True} if os.name == "nt" else {"start_new_session": True, "close_fds": True}


def idle_minutes(unknown=0.0):
    """minutes since the last key or mouse move; 0 when the system does not tell: nobody is called away on a guess"""
    try:
        if os.name == "nt":
            import ctypes
            class LII(ctypes.Structure): _fields_ = [("cbSize", ctypes.c_uint), ("dwTime", ctypes.c_uint)]
            li = LII(); li.cbSize = ctypes.sizeof(LII)
            return ((ctypes.windll.kernel32.GetTickCount() - li.dwTime) & 0xFFFFFFFF) / 60000 if ctypes.windll.user32.GetLastInputInfo(ctypes.byref(li)) else unknown
        run = lambda *a: subprocess.run(a, capture_output=True, text=True, timeout=3).stdout
        if sys.platform == "darwin":
            return next((int(x.split("=")[1]) / 6e10 for x in run("ioreg", "-r", "-d", "1", "-k", "HIDIdleTime").splitlines() if '"HIDIdleTime"' in x), unknown)
        out = run("gdbus", "call", "--session", "--dest", "org.gnome.Mutter.IdleMonitor", "--object-path", "/org/gnome/Mutter/IdleMonitor/Core", "--method", "org.gnome.Mutter.IdleMonitor.GetIdletime")      # GNOME: Ubuntu and Debian
        return int(out.split()[1].strip(",)")) / 60000
    except (OSError, ValueError, IndexError, subprocess.SubprocessError): return unknown


def pads():
    """what every connected controller says now (Windows, XInput); two different answers = somebody holds one"""
    try:
        import ctypes
        for name in ("xinput1_4", "xinput1_3", "xinput9_1_0"):
            try: x = ctypes.WinDLL(name); break
            except OSError: pass
        else: return []
        out = []
        for i in range(4):
            b = ctypes.create_string_buffer(16)
            if x.XInputGetState(i, b) == 0: out.append((i, b.raw))
        return out
    except (OSError, AttributeError, ImportError): return []


def game():
    """is a game open? The watchdog knows how to tell one (watchdog/containers.py); without it nobody can say, so no"""
    sys.path.append(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "watchdog"))
    try: import containers; return containers.playing()
    except Exception: return ""


def front():
    """the number of the program whose window is in front, 0 = nobody can say (Linux without X)"""
    try:
        if os.name == "nt":
            import ctypes
            from ctypes import wintypes
            u = ctypes.windll.user32; u.GetForegroundWindow.restype = wintypes.HWND; pid = wintypes.DWORD()
            u.GetWindowThreadProcessId(wintypes.HWND(u.GetForegroundWindow()), ctypes.byref(pid)); return pid.value
        run = lambda *a: subprocess.run(a, capture_output=True, text=True, timeout=3).stdout
        if sys.platform == "darwin": return int(run("lsappinfo", "info", "-only", "pid", run("lsappinfo", "front").strip()).split("=")[1])
        return int(run("xprop", "-id", run("xprop", "-root", "_NET_ACTIVE_WINDOW").split()[-1], "_NET_WM_PID").split("=")[1])
    except (OSError, ValueError, IndexError, AttributeError, subprocess.SubprocessError): return 0


def with_claude():
    """is Claude in front? The front window belongs to a program this one was started by: the app, the terminal or the editor Claude runs in. Not the desktop, which starts everything"""
    try:
        import psutil
        pid = front(); return pid > 1 and any(x.pid == pid for x in psutil.Process().parents() if x.name().lower() not in ("explorer.exe", "launchd", "systemd", "gnome-shell"))
    except Exception: return False


def away(most=10, said_so=False):
    """why the person is not there, or "": they said so (/afk), a game is open, or for so many minutes no key, no mouse, no controller and no message in any chat (a phone counts too). Claude in front and a key or the mouse used within that time: they are there, whatever else"""
    m = idle_minutes(None)      # None: this system does not tell it, then Claude in front proves nothing
    if m is not None and m < most and with_claude(): return ""
    m = m or 0
    if said_so: return "they said so (/afk)"
    if g := game(): return f"a game is open ({g})"
    if m < most: return ""
    said = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "quiet", "said")
    try: m = min(m, (time.time() - os.path.getmtime(said)) / 60)
    except OSError: pass
    if m < most: return ""
    before = pads()
    if before and (time.sleep(1.5) or pads() != before): return ""
    return f"no sign of life for {m:.0f} minutes"


def owner_text(content):
    """the person's own words in a chat message. The app puts its <system-reminder> notes in the same message; they are cut greedily, so a note can never pass as the person's words"""
    parts = [content] if isinstance(content, str) else [x.get("text", "") for x in content or [] if isinstance(x, dict) and x.get("type") == "text"]
    return " ".join(re.sub(r"<system-reminder>.*</system-reminder>", " ", p, flags=re.S) for p in parts).strip()


AUTO = ("<task-notification", "<scheduled-task", "<cross-session-message", "<side-sessions-event", "<ci-monitor-event", "<local-command", "<command-", "[SYSTEM NOTIFICATION", "Another Claude session sent", "<agent-message", "<teammate-message", "I hit my usage limit while you were working, but it has reset now.")
def said(prompt):
    """the person's own words. The app puts notes in front of them (a new chat always starts with some); a message that is only notes, or a notice, holds none"""
    p = str(prompt or "").lstrip()
    while p.startswith("<system-reminder>") and "</system-reminder>" in p: p = p.split("</system-reminder>", 1)[1].lstrip()
    return "" if p.startswith(AUTO + ("<system-reminder",)) else p
