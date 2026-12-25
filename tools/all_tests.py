"""python tools/all_tests.py [WORD]    runs every test file by itself, four at once, each for at most 5 minutes, the installer for 15; one line for each, and the reason of every failure"""
import os, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
FILES = sorted(f for f in ROOT.rglob("test_*.py") if ".git" not in f.parts and (len(sys.argv) < 2 or sys.argv[1] in str(f)))

SAID = {}
LEFT = "\0"      # a test that needs something that is not installed here says so


def run(f):
    home = tempfile.mkdtemp()                       # never the real home
    env = {**os.environ, "PYTHONUTF8": "1", "HOME": home, "USERPROFILE": home}
    try: r = subprocess.run([sys.executable, f.name], cwd=f.parent, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=(most := 900 if f.name in ("test_install.py", "test_page.py", "test_shells.py") else 300), stdin=subprocess.DEVNULL)
    except subprocess.TimeoutExpired: return f, f"no end after {most} s"
    if r.returncode: SAID[f] = (r.stdout[-1500:] + "\n" + r.stderr[-2500:]).strip()
    last = [x for x in (r.stdout + "\n" + r.stderr).splitlines() if x.strip()][-1:] or [""]
    return f, ("" if not last[0].startswith("left out") else LEFT + last[0][8:]) if r.returncode == 0 else last[0][:300]


with ThreadPoolExecutor(4) as pool: all_ = list(pool.map(run, FILES))
for f, why in sorted(all_, key=lambda x: x[1]): print("ok   " if not why else "LEFT " if why[0] == LEFT else "FAILS", f.relative_to(ROOT).as_posix(), "" if not why else "| " + why.strip(LEFT))
for f, t in SAID.items(): print(f"\n---- {f.relative_to(ROOT).as_posix()}\n{t}")
left = sum(w[:1] == LEFT for _, w in all_); bad = sum(bool(w) for _, w in all_) - left; print(f"{sys.platform}: {len(all_) - bad - left} of {len(all_)} pass, {left} left out, {bad} fail"); sys.exit(bool(bad))
