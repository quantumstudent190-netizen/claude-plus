"""A hidden browser is fetched once, again when Claude+ names another file, and a broken or wrong download never replaces the good copy."""
import io, os, tempfile, types, zipfile
from pathlib import Path
HOME = Path(tempfile.mkdtemp()); os.environ["CLAUDEPLUS_HOME"] = str(HOME)
import setup as s
B = s.PLUS / "browser"; (B / "gunwale/node_modules/playwright").mkdir(parents=True); (B / "obscura-sync/extension").mkdir(parents=True)
s.shutil.which = lambda x: "npm"; s.subprocess.run = lambda *a, **k: types.SimpleNamespace(returncode=0, stderr="")
def pack(word, app):
    o = io.BytesIO()
    with zipfile.ZipFile(o, "w") as z: z.writestr("in/" + app + s.EXE, word)
    return o.getvalue()
net, asked = {}, []
def get(url, timeout):
    asked.append(url)
    if url not in net: raise OSError("no net")
    return io.BytesIO(net[url])
s.urllib.request.urlopen = get
def names(o, c): s.OBSCURA, s.CLICKS = o, c
def file(word, app): d = pack(word, app); u = f"https://x/{app}-{word}.zip"; net[u] = d; return u, s.hash_(d)
APP, NAME = ("gunwale", "gunwale-app") if s.WINDOWS else ("moli", "moli")
def fetch():
    asked.clear()
    try: s.fetch_browsers(); return ""
    except SystemExit as e: return str(e.code)
def word(name, app): return (B / name / "in" / (app + s.EXE)).read_text()
one, two = file("1", "obscura"), file("1", APP); names(one, two)
assert s.lacking_browsers() and fetch() == "" and len(asked) == 2 and not s.lacking_browsers()
assert fetch() == "" and asked == []                                                     # nothing new: nothing is fetched
new = file("2", APP); names(one, new); assert s.lacking_browsers()                       # Claude+ names a newer one
good = net.pop(new[0]); assert "failed" in fetch() and word(NAME, APP) == "1"            # no net: the old one stays
net[new[0]] = b"something else"; assert "not the file" in fetch() and word(NAME, APP) == "1"
net[new[0]] = good; real = Path.rename
def busy(f, to):
    if f.name == NAME: raise PermissionError("in use")
    return real(f, to)
Path.rename = busy; assert "in use" in fetch() and word(NAME, APP) == "1" and s.lacking_browsers(); Path.rename = real
assert fetch() == "" and asked == [new[0]] and word(NAME, APP) == "2" and not s.lacking_browsers() and sorted(x.name for x in B.iterdir() if x.name.startswith((NAME, "obscura"))) == sorted([NAME, "obscura", "obscura-sync"])
empty = io.BytesIO(); zipfile.ZipFile(empty, "w").close(); u = "https://x/empty.zip"; net[u] = empty.getvalue(); names(one, (u, s.hash_(net[u]))); assert "holds no" in fetch() and word(NAME, APP) == "2"
names(one, new); (B / NAME / "from.txt").unlink(); assert s.lacking_browsers()           # a copy from before this file existed: unknown, so fetched once more
(B / "no").write_text(""); assert not s.lacking_browsers()                               # switched off: left alone
s.shutil.rmtree(HOME, ignore_errors=True); print("ok: the named browser and no other, fetched once")
