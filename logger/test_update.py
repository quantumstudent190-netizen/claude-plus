"""python test_update.py    Claude+ updates itself: only to a newer released version, never quietly half. The installer and the net are played here; a real one runs on the robots."""
import contextlib, io, json, os, sys, zipfile, tempfile, time, types
from pathlib import Path
T = Path(tempfile.mkdtemp()); os.environ["CLAUDEPLUS_HOME"] = str(T); sys.path.insert(0, str(Path(__file__).parent)); import setup as s
P = s.PLUS; P.mkdir(); net, ran = {}, []
def pack(version, name="claude-plus-x"):
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z:
        for n, x in ((f"{name}/logger/setup.py", f'VERSION = "{version}"\n'), (f"{name}/install.ps1", ""), (f"{name}/install.sh", "")): z.writestr(n, x)
    return b.getvalue()
def urlopen(u, timeout=0):
    u = getattr(u, "full_url", u); x = net.get(u)
    if x is None: raise OSError("no net")
    r = Answer(x if isinstance(x, bytes) else b""); r.at = x; return r
class Answer(io.BytesIO):
    def geturl(self): return self.at      # where GitHub led to
s.urllib.request.urlopen = urlopen
def installer(a, **k): ran.append(a); installer.does(); return types.SimpleNamespace(returncode=installer.code)
s.subprocess = types.SimpleNamespace(run=installer, DEVNULL=-3)
lack, again = [], []; s.packs = lambda: types.SimpleNamespace(lacking=lambda: lack); s.refresh = lambda: again.append(1); real_theirs, s.theirs = s.theirs, lambda: None
def have(v): (P / "installed.json").write_text(json.dumps({"version": v}))
def go(new, code=0, does=None, itself=False, body=None):
    """its words, and how often the installer ran"""
    net.clear(); ran.clear(); installer.code, installer.does = code, does or (lambda: have(new))
    if new is not None: net[s.NEWEST] = "https://github.com/x/releases/tag/v" + new
    if body is not False: net[s.CODE_AT.format(new)] = pack(new) if body is None else body
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        try: s.update(itself)
        except SystemExit as e: print(e.code)
    return out.getvalue(), len(ran)
assert go("3.2.0") == ("Claude+ is not installed here.\n", 0)
have("3.1.0"); before = set(Path(tempfile.gettempdir()).glob("claudeplus-*"))
for same in ("3.1.0", "3.0.9", "2.99.0"): t, n = go(same); assert n == 0 and "newest" in t, same
assert not again; lack.append("music"); t, n = go("3.1.0"); assert n == 0 and "music" in t and again == [1]; lack.clear()      # a pack that had no net at the install is fetched by the daily look
got = []; s.fetch_browsers = lambda: got.append(1); os.environ["CLAUDEPLUS_EXTRAS"] = "1"; go("3.1.0"); assert got == [1]      # the hidden browsers too
(P / "browser").mkdir(exist_ok=True); (P / "browser/no").write_text(""); go("3.1.0"); assert got == [1]; (P / "browser/no").unlink(); del os.environ["CLAUDEPLUS_EXTRAS"]; again.clear()      # switched off: they stay away
for odd in ("", "4", "3.2.0-beta", "../../x", "3.2.0; rm x"): t, n = go(odd); assert n == 0 and "Nothing was changed" in t, odd
assert "Nothing was changed" in go(None)[0] and "Nothing was changed" in go("3.2.0", body=False)[0]                                       # no net
for body in (b"", b"no archive", pack("9.9.9")): t, n = go("3.2.0", body=body); assert n == 0 and "Nothing was changed" in t, body[:9]      # a broken or a wrong download
t, n = go("3.2.0", code=1, does=lambda: None); assert n == 1 and "did not finish" in t and "did not finish" in (P / "updated.txt").read_text()
t, n = go("3.2.0", does=lambda: None); assert "did not finish" in t                                                                      # it says yes and did nothing
t, n = go("3.10.0"); assert n == 1 and "is now 3.10.0" in t and "from 3.1.0 to 3.10.0" in (P / "updated.txt").read_text()                     # 3.10 is newer than 3.9
s.autoupdate(False); assert go("3.11.0", itself=True) == ("", 0) and go("3.11.0")[1] == 1; s.autoupdate(True); assert go("3.12.0", itself=True)[1] == 1
# the last step failed: the same version is taken once more; and one failed moment is tried again
(P / "installed.json").write_text(json.dumps({"version": "3.12.0", "unfinished": True})); t, n = go("3.12.0"); assert n == 1 and "is now 3.12.0" in t; assert go("3.12.0")[1] == 0
s.time.sleep = lambda n: None; said = []; fails = [1]
def shop(*a, need=True):
    said.append(a[0])
    if need and fails[0]: fails[0] -= 1; sys.exit("refused")
s.claude = shop; s.renew(); assert said == ["uninstall", "install"] * (len(s.OURS) + 1)
fails[0] = 99
try: s.renew(); raise AssertionError("a failed install went through")
except SystemExit: pass
assert set(Path(tempfile.gettempdir()).glob("claudeplus-*")) == before                                                                 # nothing left behind
# once a day, beside the work
sys.path.insert(0, str(Path(__file__).parent / "hooks")); import prompt_memory as m
R = T / "r"; (R / "hooks").mkdir(parents=True); m.__file__ = str(R / "hooks/prompt_memory.py"); began = []; m.subprocess = types.SimpleNamespace(Popen=lambda a, **k: began.append(a), DEVNULL=-3)
m.update("c"); assert not began                                                                                                        # not an install
(R / "installed.json").write_text("{}"); m.update("c"); m.update("c"); assert len(began) == 1 and began[0][-2:] == ["update", "itself"]
os.utime(R / "update.log", (time.time() - 90000,) * 2); (R / "autoupdate-off").write_text(""); m.update("c"); assert len(began) == 1; (R / "autoupdate-off").unlink(); m.update("c"); assert len(began) == 2
# Anthropic's plugins: once, only what is missing; no net = later; one the person took out never comes back
s.CLAUDE = P / "claude"; (s.CLAUDE / "plugins").mkdir(parents=True); book = s.CLAUDE / "plugins/installed_plugins.json"; mine = s.THEIRS[0]; book.write_text(json.dumps({"plugins": {mine: []}})); called, online = [], []
def fake(*a, need=True):
    called.append(a)
    if a[0] == "install" and online: d = json.loads(book.read_text()); d["plugins"][a[1]] = []; book.write_text(json.dumps(d))
s.claude = fake; have("3.3.0"); state = lambda: json.loads((P / "installed.json").read_text())["theirs"]
with contextlib.redirect_stdout(io.StringIO()): real_theirs(); assert state()["left"] == s.THEIRS[1:] and not state()["plugins"]; online.append(1); real_theirs()
assert state() == {"plugins": s.THEIRS[1:], "left": [], "market": True}; book.write_text("{}"); called.clear(); real_theirs(); assert not called
print("ok: newer releases only, all or nothing, once a day, off means off")
