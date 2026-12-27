"""Runs a program on a Windows desktop of its own: its windows are never on the screen and never take the keyboard.
desk.py hide|show PROFILE PROGRAM ARGUMENTS...   (show = on the normal screen, for a sign-in.) It ends, with everything the program started, when our input closes; then PROFILE is deleted. As administrator it refuses with 3."""
import ctypes, os, shutil, subprocess, sys, threading, time
from ctypes import wintypes as w
k, u = ctypes.WinDLL("kernel32", use_last_error=True), ctypes.WinDLL("user32", use_last_error=True)


class Start(ctypes.Structure):
    _fields_ = [("cb", w.DWORD), ("r", w.LPWSTR), ("desktop", w.LPWSTR), ("title", w.LPWSTR), *((x, w.DWORD) for x in ("x", "y", "cx", "cy", "cc", "rc", "fill", "flags")), ("show", w.WORD), ("n", w.WORD), ("r2", ctypes.c_void_p), ("i", w.HANDLE), ("o", w.HANDLE), ("e", w.HANDLE)]
class Made(ctypes.Structure): _fields_ = [("process", w.HANDLE), ("thread", w.HANDLE), ("pid", w.DWORD), ("tid", w.DWORD)]
class Limits(ctypes.Structure):
    _fields_ = [("t1", ctypes.c_int64), ("t2", ctypes.c_int64), ("flags", w.DWORD), ("min", ctypes.c_size_t), ("max", ctypes.c_size_t), ("n", w.DWORD), ("a", ctypes.c_size_t), ("p", w.DWORD), ("s", w.DWORD), ("io", ctypes.c_uint64 * 6), ("m", ctypes.c_size_t * 4)]


def sure(x):
    if not x: raise ctypes.WinError(ctypes.get_last_error())
    return x


u.CreateDesktopW.restype = k.CreateJobObjectW.restype = w.HANDLE
u.CreateDesktopW.argtypes = [w.LPCWSTR, ctypes.c_void_p, ctypes.c_void_p, w.DWORD, w.DWORD, ctypes.c_void_p]
k.CreateJobObjectW.argtypes = [ctypes.c_void_p, w.LPCWSTR]; k.SetInformationJobObject.argtypes = [w.HANDLE, ctypes.c_int, ctypes.c_void_p, w.DWORD]
k.CreateProcessW.argtypes = [w.LPCWSTR, w.LPWSTR, ctypes.c_void_p, ctypes.c_void_p, w.BOOL, w.DWORD, ctypes.c_void_p, w.LPCWSTR, ctypes.c_void_p, ctypes.c_void_p]
k.AssignProcessToJobObject.argtypes = [w.HANDLE, w.HANDLE]; k.TerminateJobObject.argtypes = [w.HANDLE, w.UINT]; k.ResumeThread.argtypes = [w.HANDLE]; k.WaitForSingleObject.argtypes = [w.HANDLE, w.DWORD]; k.TerminateProcess.argtypes = [w.HANDLE, w.UINT]
hide, profile, name = sys.argv[1] == "hide", sys.argv[2], f"claude-plus-{os.getpid()}"
if ctypes.windll.shell32.IsUserAnAdmin(): shutil.rmtree(profile, ignore_errors=True); sys.exit(3)      # Windows lets nobody drive the web engine of a program that runs as administrator
desk = hide and sure(u.CreateDesktopW(name, None, None, 0, 0x10000000, None))                       # stays as long as we live
job = sure(k.CreateJobObjectW(None, None)); l = Limits(flags=0x2000)                       # all of it ends when we end, whatever ends us
sure(k.SetInformationJobObject(job, 9, ctypes.byref(l), ctypes.sizeof(l)))
s = Start(cb=ctypes.sizeof(Start), desktop=name if hide else None); m = Made()
sure(k.CreateProcessW(None, ctypes.create_unicode_buffer(subprocess.list2cmdline(sys.argv[3:])), None, None, False, 4, None, None, ctypes.byref(s), ctypes.byref(m)))      # it waits until it is in the job
if not k.AssignProcessToJobObject(job, m.process): e = ctypes.WinError(ctypes.get_last_error()); k.TerminateProcess(m.process, 1); raise e
k.ResumeThread(m.thread)
done = threading.Event()
threading.Thread(target=lambda: (sys.stdin.buffer.read(), done.set()), daemon=True).start()
threading.Thread(target=lambda: (k.WaitForSingleObject(m.process, 0xFFFFFFFF), done.set()), daemon=True).start()
done.wait(); k.TerminateJobObject(job, 0)
for _ in range(50):                                                                        # the last file is free a moment after the last process
    shutil.rmtree(profile, ignore_errors=True)
    if not os.path.exists(profile): break
    time.sleep(.1)
