"""python test_update.py    Claude+ keeps itself equal to branch main: the newest commit, whole or not at all, never quietly half. The installer and the net are played here; a real one runs on the robots."""
import contextlib, hashlib, io, json, os, sys, zipfile, tempfile, time, types
from pathlib import Path
T = Path(tempfile.mkdtemp()); os.environ["CLAUDEPLUS_HOME"] = str(T); sys.path.insert(0, str(Path(__file__).parent)); import setup as s
P = s.PLUS; P.mkdir(); net, ran = {}, []
def sha(v): return hashlib.sha1(v.encode()).hexdigest()
def pack(version, name=None, leave=""):
    b, name = io.BytesIO(), name or "claude-plus-" + sha(version)
    with zipfile.ZipFile(b, "w") as z:
        for n, x in (("logger/setup.py", f'VERSION = "{version}"\n'), ("install.ps1", ""), ("install.sh", "")):
            if n != leave: z.writestr(f"{name}/{n}", x)
    return b.getvalue()
def heads(c): return f"001e# service=git-upload-pack\n00000155{c} HEAD\0multi_ack symref=HEAD:refs/heads/main\n003d{c} refs/heads/main\n003e{'f' * 40} refs/heads/other\n0000".encode()
def urlopen(u, timeout=0):
    u = getattr(u, "full_url", u); x = net.get(u)
    if x is None: raise OSError("no net")
    return io.BytesIO(x)
s.urllib.request.urlopen = urlopen
def installer(a, **k): ran.append(a); installer.does(); return types.SimpleNamespace(returncode=installer.code)
s.subprocess = types.SimpleNamespace(run=installer, DEVNULL=-3)
lack, again = [], []; s.packs = lambda: types.SimpleNamespace(lacking=lambda: lack); s.refresh = lambda: again.append(1); real_theirs, s.theirs = s.theirs, lambda: None
def state(): return json.loads((P / "installed.json").read_text())
def have(v, commit=True): (P / "installed.json").write_text(json.dumps({"version": v, **({"commit": sha(v)} if commit else {})}))
def go(new, code=0, does=None, itself=False, body=None, at=None):
    """main stands at version `new`: its words, and how often the installer ran"""
    net.clear(); ran.clear(); installer.code, installer.does = code, does or (lambda: have(new, False))      # an installer writes no commit
    if new is not None: net[s.HEADS] = heads(at or sha(new))
    if body is not False and new is not None: net[s.CODE_AT.format(at or sha(new))] = pack(new) if body is None else body
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        try: s.update(itself)
        except SystemExit as e: print(e.code)
    return out.getvalue(), len(ran)
assert go("3.2.0") == ("Claude+ is not installed here.\n", 0)
have("3.1.0"); before = set(Path(tempfile.gettempdir()).glob("claudeplus-*"))
t, n = go("3.1.0"); assert n == 0 and "newest" in t
assert not again; lack.append("music"); t, n = go("3.1.0"); assert n == 0 and "music" in t and again == [1]; lack.clear()      # a pack that had no net at the install is fetched by the daily look
got = []; s.fetch_browsers = lambda: got.append(1); os.environ["CLAUDEPLUS_EXTRAS"] = "1"; go("3.1.0"); assert got == [1]      # the hidden browsers too
(P / "browser").mkdir(exist_ok=True); (P / "browser/no").write_text(""); go("3.1.0"); assert got == [1]; (P / "browser/no").unlink(); del os.environ["CLAUDEPLUS_EXTRAS"]; again.clear()      # switched off: they stay away
# no net, a list without main, a half download, a wrong one: nothing changes
assert "Nothing was changed" in go(None)[0] and "Nothing was changed" in go("3.2.0", body=False)[0]
net.clear(); net[s.HEADS] = b"nothing here"
with contextlib.redirect_stdout(io.StringIO()):
    try: s.update(); raise AssertionError("an odd answer went through")
    except SystemExit as e: assert "Nothing was changed" in str(e.code)
for body in (b"", b"no archive", pack("3.2.0")[:60], pack("3.2.0", name="claude-plus-main"), pack("3.2.0", leave="install.sh"), pack("3.2.0-beta", name="claude-plus-" + sha("3.2.0"))):
    t, n = go("3.2.0", body=body); assert n == 0 and "Nothing was changed" in t and state() == {"version": "3.1.0", "commit": sha("3.1.0")}, body[:9]
# main is the truth: the same number with other content, and older content, come in too
t, n = go("3.1.0", at="a" * 40, body=pack("3.1.0", name="claude-plus-" + "a" * 40)); assert n == 1 and state()["commit"] == "a" * 40
t, n = go("3.0.9"); assert n == 1 and "is now 3.0.9" in t and state() == {"version": "3.0.9", "commit": sha("3.0.9")}
have("3.1.0", False); assert go("3.1.0")[1] == 1 and go("3.1.0")[1] == 0                                                                 # a copy from before takes main once
# the installer fails: kept in view, tried by itself three times at most, by hand always
have("3.1.0"); (P / "updated.txt").unlink(missing_ok=True)
t, n = go("3.2.0", code=1, does=lambda: None, itself=True); assert n == 1 and "did not finish" in t and "did not finish" in (P / "updated.txt").read_text() and state()["unfinished"]
(P / "updated.txt").unlink(); assert go("3.2.0", does=lambda: None, itself=True)[1] == 1 and not (P / "updated.txt").exists()             # it says yes and did nothing; said once
assert go("3.2.0", code=1, does=lambda: None, itself=True)[1] == 1; t, n = go("3.2.0", itself=True); assert n == 0 and "three times" in t
t, n = go("3.2.0"); assert n == 1 and "is now 3.2.0" in t and not (P / "update.failed").exists() and "unfinished" not in state()
# the chat hears of a new first or second number only
have("3.2.0"); (P / "updated.txt").unlink(missing_ok=True)
for v in ("3.2.0.1", "3.2.1", "3.2.0"): assert go(v)[1] == 1 and not (P / "updated.txt").exists(), v
assert go("3.10.0")[1] == 1 and "from 3.2.0 to 3.10.0" in (P / "updated.txt").read_text()
s.autoupdate(False); assert go("3.11.0", itself=True) == ("", 0) and go("3.11.0")[1] == 1; s.autoupdate(True); assert go("3.12.0", itself=True)[1] == 1
# the last step failed: the same commit is taken once more; and one failed moment is tried again
(P / "installed.json").write_text(json.dumps({"version": "3.12.0", "commit": sha("3.12.0"), "unfinished": True})); t, n = go("3.12.0"); assert n == 1 and "is now 3.12.0" in t; assert go("3.12.0")[1] == 0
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
print("ok: equal to main, all or nothing, once a day, off means off")
