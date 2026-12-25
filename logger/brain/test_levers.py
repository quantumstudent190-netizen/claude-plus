"""python test_levers.py    every lever has its program, words cannot do harm, failures are told, an own lever is one line; none for what only the owner may do"""
import json, os, re, sys, tempfile
from pathlib import Path
T = Path(tempfile.mkdtemp()); (T / ".claude").mkdir(); os.environ["CLAUDEPLUS_HOME"] = str(T); sys.path.insert(0, str(Path(__file__).resolve().parent)); import levers
L = levers.all_(); ROOT = Path(__file__).resolve().parents[2]
for n, x in L.items():
    assert x.get("means") and set(x) <= {"means", "run", "undo"} and bool(x.get("run")) == bool(x.get("undo")), n
    if x.get("run"):
        program, verb = x["run"][1], x["run"][2]; f = Path(program.replace("{plus}", str(levers.PLUS)).replace("{switcher}", str(ROOT / "switcher/app")))
        assert f.is_file() or not (ROOT / "switcher").is_dir(), (n, f); assert not f.is_file() or re.search(rf"\b{verb}\b", f.read_text("utf-8")), (n, verb)
        assert not re.search(r"\b(buy|pay|publish|post|delete|remove|uninstall|login|sign|password|permission|off|strict|brain|guard)\b", " ".join(x["run"][2:]), re.I), n      # money, publishing, deleting, sign-ins, permissions and guards have no lever
(T / ".claude/levers.json").write_text(json.dumps({"wave": {"means": "Say hello.", "run": ["{python}", "-c", "import sys; print('hello', sys.argv[1])", "{who}"], "undo": "none"}, "break": {"means": "Fails.", "run": ["{python}", "-c", "import sys; sys.exit('it broke')"], "undo": "none"}, "gone": {"means": "x", "run": ["no-such-program"], "undo": "none"}, "hang": {"means": "x", "run": ["{python}", "-c", "import time; time.sleep(30)"], "undo": "none"}, "note": {"means": "mine", "run": ["x"], "undo": "none"}}), "utf-8")
assert levers.pull("wave", {"who": "Ana; rm -rf / && $(x)"}) == {"lever": "wave", "done": True, "said": "hello Ana; rm -rf / && $(x)", "undo": "none"}      # one line, no code; and a word starts nothing
assert levers.pull("wave")["said"] == "missing: who" and levers.pull("wave", {"who": "--x"})["done"] is False
r = levers.pull("break"); assert r["done"] is False and "it broke" in r["said"]
assert levers.pull("gone")["said"].startswith("could not start") and "no end" in levers.pull("hang", timeout=2)["said"] and levers.pull("fly")["done"] is False
assert levers.pull("nothing")["done"] is None and levers.all_()["note"]["means"] != "mine"
print("ok:", len(L), "levers,", sum(bool(x.get("run")) for x in L.values()), "of them carried out by a program")
