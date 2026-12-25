"""Where things are on this system (Windows, macOS, Linux), and how to start something that lives on by itself without a window."""
import os, subprocess, sys
HOME = os.path.expanduser("~")
DATA = os.environ.get("LOCALAPPDATA") or os.path.join(HOME, "AppData", "Local") if os.name == "nt" else os.path.join(HOME, "Library", "Application Support") if sys.platform == "darwin" else os.environ.get("XDG_DATA_HOME") or os.path.join(HOME, ".local", "share")
SWITCHER = os.path.join(DATA, "claude-account-switcher", "app") if os.name == "nt" else os.path.join(HOME, ".claude-plus", "switcher", "app")
AWAY = {"creationflags": 0x08000200, "close_fds": True} if os.name == "nt" else {"start_new_session": True, "close_fds": True}


def idle_minutes():
    """minutes since the last key or mouse move; 0 when the system does not tell: nobody is called away on a guess"""
    try:
        if os.name == "nt":
            import ctypes
            class LII(ctypes.Structure): _fields_ = [("cbSize", ctypes.c_uint), ("dwTime", ctypes.c_uint)]
            li = LII(); li.cbSize = ctypes.sizeof(LII)
            return ((ctypes.windll.kernel32.GetTickCount() - li.dwTime) & 0xFFFFFFFF) / 60000 if ctypes.windll.user32.GetLastInputInfo(ctypes.byref(li)) else 0.0
        run = lambda *a: subprocess.run(a, capture_output=True, text=True, timeout=3).stdout
        if sys.platform == "darwin":
            return next((int(x.split("=")[1]) / 6e10 for x in run("ioreg", "-r", "-d", "1", "-k", "HIDIdleTime").splitlines() if '"HIDIdleTime"' in x), 0.0)
        out = run("gdbus", "call", "--session", "--dest", "org.gnome.Mutter.IdleMonitor", "--object-path", "/org/gnome/Mutter/IdleMonitor/Core", "--method", "org.gnome.Mutter.IdleMonitor.GetIdletime")      # GNOME: Ubuntu and Debian
        return int(out.split()[1].strip(",)")) / 60000
    except (OSError, ValueError, IndexError, subprocess.SubprocessError): return 0.0
