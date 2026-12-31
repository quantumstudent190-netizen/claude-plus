"""python tools/words.py            every text Claude+ shows to a person, read out of the programs themselves, as JSON
python tools/words.py check     fails on a text without its words in a language, on words nobody uses any more, and on a printed sentence that does not go through T()
A text is shown through T() (hooks/say.py; map.html and ui.html have their own T) or stands in one of the tables below. Nothing is listed by hand."""
import ast, json, re, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent; L = ROOT / "logger"; sys.path[:0] = [str(L / "hooks"), str(L / "plugin/skills/owner-audit")]
import build, collect, commands, diagram, say
SPEAK = ["logger/setup.py", "logger/jobs/jobs.py", "logger/logger/full_log.py", "logger/hooks/guide.py", "logger/hooks/commands.py", "logger/packs/packs.py", "logger/watchdog/watchdog.py", "logger/watchdog/containers.py", "logger/plugin/skills/pstatus/status.py", "logger/plugin/skills/owner-audit/build.py", "logger/plugin/skills/owner-audit/collect.py", "logger/hooks/diagram.py", "logger/logger/logger.py", "logger/packs/own/make-music/music.py", "switcher/app/switch.py", "switcher/app/tray.py", "switcher/app/api.py", "switcher/app/badge.py"]      # what they print, a person reads
ALSO = ["logger/hooks/own_guard.py", "logger/hooks/logger_guard.py", "logger/hooks/plus.py", "logger/hooks/usage_view.py"]
read = lambda f: (ROOT / f).read_text(encoding="utf-8")
name = lambda c: getattr(c.func, "id", None) or getattr(c.func, "attr", None)


def strings(n):
    """the texts an expression can be"""
    if isinstance(n, ast.Constant): return [n.value] if isinstance(n.value, str) else []
    if isinstance(n, ast.IfExp): return strings(n.body) + strings(n.orelse)
    if isinstance(n, ast.BoolOp): return [s for v in n.values for s in strings(v)]
    if isinstance(n, ast.JoinedStr): return ["".join(v.value if isinstance(v, ast.Constant) else "{}" for v in n.values)]
    return strings(n.left) + strings(n.right) if isinstance(n, ast.BinOp) and isinstance(n.op, ast.Add) else []


def python(f):
    for c in ast.walk(ast.parse(read(f))):
        if isinstance(c, ast.Call) and name(c) == "T" and c.args: yield from strings(c.args[0])
        if isinstance(c, ast.DictComp) and isinstance(c.value, ast.Call) and name(c.value) == "T": yield from (x.value for x in c.generators[0].iter.elts)      # {t: T(t) for t in (...)}


def script(f, calls="T"):
    """the texts in the first place of T('...'), T(a ? '...' : '...')"""
    t = read(f)
    for m in re.finditer(rf"\b(?:{calls})\((?:\$, )?", t):
        depth, i, part = 0, m.end(), ""
        while i < len(t):
            c = t[i]
            if c in "'\"`":
                j = i + 1
                while t[j] != c: j += 1 + (t[j] == "\\")
                part += t[i:j + 1]; i = j + 1; continue
            if c in "([{": depth += 1
            elif c in ")]}":
                if not depth: break
                depth -= 1
            elif c == "," and not depth: break
            part += c; i += 1
        yield from (x for eq, x in re.findall(r"(=?)'((?:[^'\\]|\\.)*)'", part) if not eq)      # not what is compared: a === 'x'


def table(f, start):
    """the values of a table of a script: const NAME = { key: 'value' }"""
    return re.findall(r": '([^']+)'", next(l for l in read(f).splitlines() if l.startswith(start)))


def every():
    out = {q[k] for q in commands_tree() for k in ("ask", "head")} | {l for q in commands_tree() for l in q["options"]} | set(say.SAYS) | {x for v in [*commands.C.values(), *commands.INSIDE.values()] for x in v[:2]} | set(commands.FIELD.values())
    out |= {t for b in diagram.whole() for t in diagram.texts(b)} | set(diagram.BAR)
    for f in SPEAK + ALSO: out |= set(python(f))
    page = "logger/plugin/skills/owner-audit/map.html"
    for f, calls in ((page, "T|but|part|fold|go2"), ("switcher/app/ui.html", "T"), ("switcher/plugin/hooks/register.tsx", "T"), ("logger/quiet/hooks/register.ts", "tell")): out |= set(script(f, calls))
    for f in ("install.ps1", "switcher/install.ps1"): out |= set(re.findall(r"\(T '([^']+)'", read(f)))
    out |= set(re.findall(r"(?:\bsay|\|\| stop) '([^']+)'", read("install.sh")))
    out |= {*table(page, "const KIND"), *table(page, "const MOMENT"), "Parts", "Features", "Functions", "Zoom in", "Zoom out", "5-hour", "weekly", *"Mon Tue Wed Thu Fri Sat Sun".split(), *build.STATES, *collect.PLACES.values(), *(t for _, t in build.FACTS)}
    for u in ("part", "feature", "function", "step", "detail", "goal", "other", "result", "file", "save"): out |= {f"1 {u}", f"{{0}} {u}s"}
    for u in ("part", "goal", "step"): out |= {f"{u.capitalize()}s", f"All {u}s"}
    for fn in ast.parse(read("logger/plugin/skills/owner-audit/build.py")).body:      # the headings of the status and the plan page: "Group|Heading"
        if getattr(fn, "name", "") in ("tree", "plan", "line"): out |= {p.lstrip("+") for c in ast.walk(fn) if isinstance(c, ast.Constant) and isinstance(c.value, str) and re.match(r"\+?[A-Z]", c.value) and c.value != ast.get_docstring(fn, False) for p in c.value.split("|")}
    return sorted(t for t in out if re.search(r"[A-Za-z]{2}", re.sub(r"\{\d\}", "", t)))


def commands_tree(): return json.loads(read("logger/packs/tree.json"))["questions"].values()


def beside():
    """sentences that are printed without T()"""
    for f in SPEAK:
        lines = read(f).splitlines()
        for c in ast.walk(ast.parse(read(f))):
            if isinstance(c, ast.Call) and "# plain:" not in lines[c.end_lineno - 1] and name(c) in ("print", "exit", "Fail", "Busy", "notice", "notify"):
                for s in (s for a in c.args for s in strings(a)):
                    if len(re.findall(r"[A-Za-z]{2,}", re.sub(r"\S*[/\\.=<-]\S*", "", s))) >= 2: yield f"{f}:{c.lineno} {s[:90]!r}"


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8"); all_ = every()
    if sys.argv[1:] != ["check"]: print(json.dumps(all_, ensure_ascii=False, indent=1)); sys.exit()
    bad = [f"not through T(): {x}" for x in beside()]
    for f in sorted((L / "packs/words").glob("*.json")):
        w = json.loads(f.read_text(encoding="utf-8")); marks = lambda t: sorted(re.findall(r"\{\d\}", t))
        bad += [f"{f.name}: no words for {t[:70]!r}" for t in all_ if not w.get(t, "").strip()] + [f"{f.name}: nobody uses {t[:70]!r}" for t in w if t not in all_] + [f"{f.name}: other marks in {t[:70]!r}" for t in w if marks(t) != marks(w[t])] + [f"{f.name}: a sign of a page in {t[:70]!r}" for t in w if ("<" in w[t]) != ("<" in t)]
    print("\n".join(bad) or f"ok: {len(all_)} texts, each in every language"); sys.exit(bool(bad))
