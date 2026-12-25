"""python test_install_twice.py    two installs of the search and of the mini brain at the same moment: both end well, everything is fetched once. No download: pip, the net and the engine are made up"""
import os, subprocess, sys, tempfile
from pathlib import Path
H = Path(__file__).resolve().parent; T = Path(tempfile.mkdtemp())
SEARCH = f'''
import sys, pathlib, time, hashlib, subprocess, urllib.request
sys.path.insert(0, {str(H)!r}); import recall as r
home = pathlib.Path(sys.argv[1]); r.HOME, r.LIB, r.MODEL = home, home / "lib", home / "model"; r.FILES = {{"m.bin": ("m", hashlib.sha256(b"good").hexdigest())}}
def pip(cmd, **k):
    d = pathlib.Path(cmd[cmd.index("--target") + 1])
    for n in range(12): d.mkdir(parents=True, exist_ok=True); (d / f"{{n}}.py").write_text("x"); time.sleep(.05)
    (home / "fetched").open("a").write("lib\\n"); return subprocess.CompletedProcess(cmd, 0, "", "")
def get(url, to): time.sleep(.3); pathlib.Path(to).write_bytes(b"good"); (home / "fetched").open("a").write("model\\n")
r.subprocess.run = pip; urllib.request.urlretrieve = get; r.install()
'''
BRAIN = f'''
import sys, pathlib, time
sys.path.insert(0, {str(H.parent / "brain")!r}); import brain as b
home = pathlib.Path(sys.argv[1]); b.HOME, b.OFF, b.BUSY, b.EXE, b.GGUF, b.BEST = home, home / "off", home / "installing", home / "engine/e", home / "g", home / "best"; b.ENGINE = ("e", "0"); b.card = lambda *a: ""; b.start = lambda: None
def fetch(url, sha, to):
    if to.exists(): return
    (home / "fetched").open("a").write(to.name + "\\n"); p = to.with_suffix(".part"); p.write_text("x"); time.sleep(1); p.rename(to)
b.fetch = fetch; b.install()
'''
for name, code, want in (("search", SEARCH, ["lib", "lib", "model"]), ("brain", BRAIN, ["e", "g"])):
    home = T / name; home.mkdir(); two = [subprocess.Popen([sys.executable, "-c", code, str(home)], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, env={**os.environ, "PYTHONUTF8": "1", "BRAIN_HOME": str(home)}) for _ in range(2)]
    said = [p.communicate(timeout=60)[0] for p in two]
    assert [p.returncode for p in two] == [0, 0], said; assert sorted((home / "fetched").read_text().split()) == want, (name, (home / "fetched").read_text().split()); assert not list(home.glob("*.part")) and not (home / "installing").exists(), list(home.iterdir())
print("ok: two installs at once, everything fetched once")
