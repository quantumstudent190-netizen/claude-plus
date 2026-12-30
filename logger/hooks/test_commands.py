"""hooks/commands.py and hooks/diagram.py: every command leads to a program or to words for Claude, wrong calls are answered in plain words, and the diagram holds every question, answer, command and helper."""
import html, json, os, re, shutil, sqlite3, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, HERE)
import commands as c, diagram


def call(name, line="", here="."):
    r = subprocess.run([sys.executable, os.path.join(HERE, "commands.py"), "run", name], input=line, capture_output=True, text=True, encoding="utf-8", env={**os.environ, "CLAUDEPLUS_CWD": here}); return r.returncode, (json.loads(r.stdout) if r.returncode == 0 else r.stderr)


with tempfile.TemporaryDirectory() as d:
    L = json.loads(subprocess.run([sys.executable, os.path.join(HERE, "commands.py"), "list"], capture_output=True, text=True, encoding="utf-8").stdout); assert set(L) == {*c.C, *c.INSIDE} and not set(c.C) & set(c.INSIDE)
    names = re.search(r"^const NAMES = (\[.*\])$", open(os.path.join(ROOT, "quiet", "hooks", "quiet.test.ts"), encoding="utf-8").read(), re.M); assert json.loads(names[1].replace("'", '"')) == list(c.C), "the add-on's test tries other commands"
    for n, (hint, about, least, most, p, say) in c.C.items():
        assert re.fullmatch(r"[a-z]+", n) and 10 < len(about) < 90 and (p or say) and least <= (most if most is not None else 99) and bool(hint) == bool(most is None or most), n
        argv, page = c.program(n, ["x-plan.json"] if n == "planpage" and not open(os.path.join(d, "x-plan.json"), "w").close() else ["a"] * least, None) if p and n not in ("planpage", "account") else ([sys.executable, __file__], "")
        assert argv[1] == "-c" or os.path.isfile(argv[1]), (n, argv)
        if most is not None: code, said = call(n, "a " * (most + 1)); assert code and f"/{n}" in said, (n, said)
        if least: code, said = call(n); assert code and f"/{n}" in said, (n, said)
    assert "quote is open" in call("note", 'a "b')[1] and "There are:" in call("nope")[1] and "ends in .json" in call("planpage", "x.txt", d)[1]
    assert call("goals", "\ufeff\r\n")[0] == 0      # what Windows PowerShell hands over for nothing
    code, r = call("keeper", "I want \"it\" {so} & <that>"); assert code == 0 and r["say"].endswith("I want \"it\" {so} & <that>"), r
    for name, line, want in (("find", " the person's \"words\" ", ["the person's \"words\""]), ("keeper", "don't forget", ["don't forget"]), ("timer", '"friday 19:30" call "Jo" \\ it\'s late', ["friday 19:30", 'call "Jo" \\ it\'s late']), ("timer", "35m x", ["35m", "x"]), ("timer", "35m", ["35m"]),
                             ("note", '"it\'s" "say \\"hi\\" # C:\\new"', ["it's", 'say "hi" # C:\\new']), ("video", 'C:\\a\\new "x y" l', ["C:\\a\\new", "x y", "l"]), ("goals", " ", [])): assert c.split(name, line) == want, (name, c.split(name, line))
    here = os.path.join(d, "a b é"); os.mkdir(here); code, r = call("diagram", "", here); page = os.path.join(here, "claude-plus-diagram-chat.html"); assert code == 0 and page.replace("\\", "/") in r["say"], r
    t = open(page, encoding="utf-8").read()
    # every command once for real, in a home of its own, as after an install: right, and once with something that is not there
    P = os.path.join(d, "J Doe", ".claude-plus"); home = os.path.dirname(P); shutil.copytree(ROOT, P, ignore=shutil.ignore_patterns("*.db*", "*.log", "registry.json", "__pycache__", "node_modules"))
    env = {k: v for k, v in os.environ.items() if k not in ("LOGGER_DB", "CLAUDE_CODE_SESSION_ID")} | {"HOME": home, "USERPROFILE": home, "APPDATA": home, "LOCALAPPDATA": home, "CLAUDEPLUS_CWD": here}; done = set()
    def real(name, line="", bad=False):
        r = subprocess.run([sys.executable, os.path.join(P, "hooks", "commands.py"), "run", name, "chat-1"], input=line, capture_output=True, text=True, encoding="utf-8", env=env); said = r.stdout + r.stderr; done.add(name)
        assert (r.returncode != 0) == bad and said.strip() and "Traceback" not in said, (name, line, r.returncode, said[-1500:]); return said if bad else json.loads(said)
    os.makedirs(os.path.join(home, ".claude", "plugins")); json.dump({"plugins": {"claude-plus@claude-plus": [{"installPath": P + "/plugin"}]}}, open(os.path.join(home, ".claude", "plugins", "installed_plugins.json"), "w"))
    real("note", '"the t\u00eftle" "say \\"hi\\" it\'s C:\\new"'); assert "it's C:" in real("find", "the t\u00eftle")["text"]; real("find", "nothing-like-this")
    real("goals"); real("who"); real("timers"); real("timer", "35m call Jo's shop"); assert "Jo's shop" in real("timers")["text"]; real("timer", "whenever x", True)
    assert "No account" in real("accounts")["text"] and "not on this PC" in real("account", "", True) and real("account", "x", True); real("jobs"); real("jobs", "nojob", True); real("problems")
    assert "saved" in real("backup")["text"] and any(f.startswith("notebook-") for f in os.listdir(os.path.join(P, "logger", "backups"))); real("diagram"); real("handover", "99 " + here.replace("\\", "/").replace(" ", "?"), True)
    real("song", "x none.json", True); real("video", "out none.mp4", True); real("planpage", "none-plan.json", True); open(os.path.join(here, "bad-plan.json"), "w").write("{"); real("planpage", "bad-plan.json", True)
    open(os.path.join(here, "shop-status-data.json"), "w").write('{"name": "Shop", "parts": [{"name": "Door", "does": "It opens.", "steps": [{"name": "Hinge", "does": "It turns.", "state": "missing"}]}]}'); real("pstatus", "none", True)
    assert "# One piece" in real("guide", "one-piece")["text"] and "file" not in real("guide", "nope", True); real("guide", "pstatus nofile.md", True); assert "import" in real("guide", "pstatus status.py")["text"]
    for f in ("../../../logger/logger.py", "../../../../x", "C:/Windows/win.ini", "/etc/passwd"): assert ("has no file" if os.name != "nt" and f[1:2] == ":" else "inside a skill") in real("guide", f"pstatus {f}", True), f      # elsewhere C: is only a folder with an odd name
    real("place", '"nope" "Small"', True); real("place", '"one-piece" "Nowhere"', True)
    r = real("pstatus", "shop"); assert os.path.isfile(os.path.join(here, "shop-status-chat.html")) and "shop-status-chat.html" in r["say"], r
    for n in ("keeper", "check"): real(n, "don't {x} \"y\" $(z)")
    real("map", "C:/x")
    assert done == set(c.C), set(c.C) - done
    # and every command with strange and missing words: an answer or a plain refusal, never the insides of a program, never a hang
    from concurrent.futures import ThreadPoolExecutor
    ODD = ["", " \t\n", '"', "\U0001F41F \u6f22 \u0627\u0644", "$(x) ; & | > <b> {page} {args} %s", "--help", "-x --y", "a\0b", "../../x", "a b c d e", "w" * 40000]
    def odd(job):
        n, line = job; r = subprocess.run([sys.executable, os.path.join(P, "hooks", "commands.py"), "run", n, "chat-1"], input=line, capture_output=True, text=True, encoding="utf-8", env=env, timeout=100); said = r.stdout + r.stderr
        return None if said.strip() and "Traceback" not in said and (r.returncode or set(json.loads(r.stdout)) == {"text", "say"}) else (n, line[:40], r.returncode, said[-300:])
    with ThreadPoolExecutor(4) as ex: wrong = [x for x in ex.map(odd, [(n, line) for n in c.C if n not in ("song", "video", "backup", "diagram", "planpage", "pstatus") for line in ODD] + [(n, line) for n in ("song", "video", "planpage", "pstatus") for line in ODD[:3] + ODD[7:8]]) if x]      # those that make something: only what they refuse
    assert not wrong, wrong[:6]
texts = [html.unescape(x) for x in re.findall(r"<b>(.*?)</b>", t)]; tree = json.load(open(os.path.join(ROOT, "packs", "tree.json"), encoding="utf-8"))
for q in tree["questions"].values(): assert q["ask"] in texts and set(q["options"]) <= set(texts), q["ask"]
assert {"/" + n for n in L} <= set(texts) and {f[:-3] for f in os.listdir(os.path.join(ROOT, "plugin", "agents"))} <= set(texts)
assert t.count('aria-expanded="false"') == t.count('<div class="sub'), "every box that opens has a diagram under it"; assert t.count("<div") == t.count("</div>") and t.count("<button") == t.count("</button>")
assert not re.search(r"https?:|<link|<img|@import|fetch\(", t) and "gone" not in t.lower()
def walk(b): yield b; yield from (y for k in b["k"] for y in walk(k))
every = [b for top in diagram.whole() for b in walk(top)]; assert all(b["n"].strip() for b in every) and all(b["k"] for b in every if b["t"] in ("ask", "way"))
print(f"{len(L)} commands, {len(every)} boxes in the diagram: ALL OK")
