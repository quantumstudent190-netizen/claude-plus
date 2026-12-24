"""python test_primed.py    the switch at 95%, as chats and helpers hear it: once, to save a note; nobody is stopped. Temporary folder."""
import json, os, sys, tempfile, time
T = tempfile.mkdtemp(); os.environ["CLAUDE_SWITCH_HOME"] = T; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import primed
D = os.path.join(T, "primed"); f = os.path.join(D, "about.json"); assert primed.tell("a") == "" and primed.on() is None
os.makedirs(D); open(f, "w").write(json.dumps({"from": "One", "to": "Two", "percent": 96, "since": time.time()}))
said = primed.tell("a"); assert "Two is free" in said and "go on working" in said and primed.tell("a") == "", said
assert "go on working" in primed.tell("a", "helper1") and primed.tell("a", "helper1") == "" and primed.tell("b") and primed.tell("") == ""
os.utime(f, (time.time() - 200,) * 2); assert primed.on() is None and primed.tell("c") == ""        # the switcher is gone: no word
H = os.path.dirname(os.path.abspath(__file__))
for n in ("keep_going.py", "pace_gate.py", "fit_rules.py"): assert "primed.on" not in open(os.path.join(H, n), encoding="utf-8").read(), n      # nothing is refused or cut short for a switch
print("ok: the switch at 95%, as chats and helpers hear it")
