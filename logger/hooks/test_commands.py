"""hooks/commands.py and hooks/diagram.py: every command leads to a program or to words for Claude, wrong calls are answered in plain words, and the diagram holds every question, answer, command and helper."""
import html, json, os, re, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, HERE)
import commands as c, diagram


def call(name, line="", here="."):
    r = subprocess.run([sys.executable, os.path.join(HERE, "commands.py"), "run", name], input=line, capture_output=True, text=True, encoding="utf-8", env={**os.environ, "CLAUDEPLUS_CWD": here}); return r.returncode, (json.loads(r.stdout) if r.returncode == 0 else r.stderr)


with tempfile.TemporaryDirectory() as d:
    L = json.loads(subprocess.run([sys.executable, os.path.join(HERE, "commands.py"), "list"], capture_output=True, text=True, encoding="utf-8").stdout); assert set(L) == {*c.C, *c.INSIDE} and not set(c.C) & set(c.INSIDE)
    for n, (hint, about, least, most, p, say) in c.C.items():
        assert re.fullmatch(r"[a-z]+", n) and 10 < len(about) < 90 and (p or say) and least <= (most if most is not None else 99) and bool(hint) == bool(most is None or most), n
        argv, page = c.program(n, ["x-plan.json"] if n == "planpage" and not open(os.path.join(d, "x-plan.json"), "w").close() else ["a"] * least, None) if p and n not in ("planpage", "account") else ([sys.executable, __file__], "")
        assert argv[1] == "-c" or os.path.isfile(argv[1]), (n, argv)
        if most is not None: code, said = call(n, "a " * (most + 1)); assert code and f"/{n}" in said, (n, said)
        if least: code, said = call(n); assert code and f"/{n}" in said, (n, said)
    assert "quote is open" in call("note", 'a "b')[1] and "There are:" in call("nope")[1] and "ends in .json" in call("planpage", "x.txt", d)[1]
    code, r = call("keeper", "I want \"it\" {so} & <that>"); assert code == 0 and r["say"].endswith("I want \"it\" {so} & <that>"), r
    for name, line, want in (("find", " the person's \"words\" ", ["the person's \"words\""]), ("keeper", "don't forget", ["don't forget"]), ("timer", '"friday 19:30" call "Jo" \\ it\'s late', ["friday 19:30", 'call "Jo" \\ it\'s late']), ("timer", "35m x", ["35m", "x"]), ("timer", "35m", ["35m"]),
                             ("note", '"it\'s" "say \\"hi\\" # C:\\new"', ["it's", 'say "hi" # C:\\new']), ("video", 'C:\\a\\new "x y" l', ["C:\\a\\new", "x y", "l"]), ("goals", " ", [])): assert c.split(name, line) == want, (name, c.split(name, line))
    here = os.path.join(d, "a b é"); os.mkdir(here); code, r = call("diagram", "", here); page = os.path.join(here, "claude-plus-diagram-chat.html"); assert code == 0 and page.replace("\\", "/") in r["say"], r
    t = open(page, encoding="utf-8").read()
texts = [html.unescape(x) for x in re.findall(r"<b>(.*?)</b>", t)]; tree = json.load(open(os.path.join(ROOT, "packs", "tree.json"), encoding="utf-8"))
for q in tree["questions"].values(): assert q["ask"] in texts and set(q["options"]) <= set(texts), q["ask"]
assert {"/" + n for n in L} <= set(texts) and {f[:-3] for f in os.listdir(os.path.join(ROOT, "plugin", "agents"))} <= set(texts)
assert t.count('aria-expanded="false"') == t.count('<div class="sub'), "every box that opens has a diagram under it"; assert t.count("<div") == t.count("</div>") and t.count("<button") == t.count("</button>")
assert not re.search(r"https?:|<link|<img|@import|fetch\(", t) and "gone" not in t.lower()
def walk(b): yield b; yield from (y for k in b["k"] for y in walk(k))
every = [b for top in diagram.whole() for b in walk(top)]; assert all(b["n"].strip() for b in every) and all(b["k"] for b in every if b["t"] in ("ask", "way"))
print(f"{len(L)} commands, {len(every)} boxes in the diagram: ALL OK")
