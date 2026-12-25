"""python test_improve.py    the collector and the ledger, on made-up chats in a home of their own"""
import json, os, shutil, sys, tempfile, time
from pathlib import Path
T = Path(tempfile.mkdtemp()); shutil.copy(Path(__file__).parent / "improve.py", T); sys.path.insert(0, str(T)); import improve as i
i.CHATS = str(T / "*.jsonl"); n = [0]; hour = lambda h: time.strftime("%Y-%m-%dT%H", time.gmtime(time.time() + h * 3600))


def step(f, h, tool, given, out="ok", bad=False):
    n[0] += 1
    with open(T / f, "a", encoding="utf-8") as o:
        for t, x in (("assistant", {"type": "tool_use", "id": f"t{n[0]}", "name": tool, "input": given}), ("user", {"type": "tool_result", "tool_use_id": f"t{n[0]}", "content": out, "is_error": bad})): o.write(json.dumps({"type": t, "timestamp": hour(h) + ":00:00Z", "message": {"content": [x]}}) + "\n")
S = i.shape
assert S("Bash", {"command": "cd /a && python x/tool.py 12 'abc' | tail -3"}) == S("Bash", {"command": "cd /b; python y/tool.py 99 \"z\" | tail -80"}) == "command: python tool.py + tail", S("Bash", {"command": "cd /a && python x/tool.py 12 'abc' | tail -3"})
assert S("Bash", {"command": "python - <<'E'\nrm -rf x\nE\ngit commit -m 'a; b'"}) == "command: python <<TEXT + git commit" and S("Bash", {"command": "cd x"}) == ""
assert i.fault("x\nError: file C:\\a\\b.py line 12 not found") == i.fault("Error: file D:\\zz.py line 7 not found")
for k in range(40): step("a.jsonl", -5, "Read", {"file_path": f"/p{k % 2}/big.py"}, "x" * 9000); step("a.jsonl", -5, "Bash", {"command": f"ls {k}"})
for k in range(6): step("a.jsonl", -5, "Bash", {"command": "npm test"}, "Error: port 80 is in use", True)
d = i.collect(); top = i.top(d, 5); assert top[0]["key"] == "read: big.py" and top[0]["n"] == 40, top[0]; assert any(x["key"].startswith("fault: Error: port") and x["n"] == 6 for x in d["seen"].values()); assert i.rate(d, "read: *")[0] >= i.rate(d, "read: big.py")[0] > 0 and i.rate(d, "read: big.py")[1] == 86, i.rate(d, "read: big.py")
assert len({w for w, _ in top[0]["last"]}) == 6, "the same case is shown twice"
for k in range(30): step("old.jsonl", -24 * 12, "Read", {"file_path": "/old/dead.py"}, "x" * 90000)
assert not any("dead.py" in x["key"] for x in i.top(i.collect(), 99)), "a finished project still counts"
again = i.collect(); assert i.top(again, 1)[0]["n"] == 40, "the same lines were counted twice"
assert "KEY read: big.py" in i.next_(d)
rules, new = T / "rules.md", T / "skill.md"; rules.write_text("a\nkeep me (PERMANENT)\n")
for bad in ("~/.claude/settings.json", "~/.claude/hooks/logger_guard.py", "~/.claude/PERMANENT.md", str(T / "improve.py")):
    try: i.begin(d, "read: big.py", "x", [bad]); raise AssertionError("it may touch " + bad)
    except SystemExit: pass
i.begin(d, "read: big.py", "a short summary of big.py", [str(rules), str(new)]); l = i.ledger(); x = l[0]; assert "nothing to try" in i.keep(x, "exit 0") and x["state"] == "begun"; rules.write_text("a\n"); assert "PERMANENT" in i.keep(x, "exit 0") and "keep me" in rules.read_text() and x["state"] == "taken back"
i.write([]); shutil.rmtree(i.KEPT); i.begin(d, "read: big.py", "a short summary of big.py", [str(rules), str(new)]); l = i.ledger(); x = l[0]; rules.write_text("b\nkeep me (PERMANENT)\n"); new.write_text("new")
assert "failed" in i.keep(x, "exit 3") and x["state"] == "begun"; assert "On trial" in i.keep(x, "exit 0"); i.write(l); assert "too early" in i.review(d)[0]
for k in range(400): step("b.jsonl", 1, "Bash", {"command": "make"})
step("b.jsonl", 1, "Read", {"file_path": "/p/big.py"}); d = i.collect(); assert "helps" in i.review(d)[0] and i.ledger()[0]["state"] == "helps"
l = i.ledger(); l[0]["state"] = "on trial"; i.write(l)
for k in range(1200): step("c.jsonl", 2, "Read", {"file_path": "/p/big.py"}, "x" * 9000)
d = i.collect(); was = rules.read_text(), new.read_text(), i.ledger(); assert "takes it back" in i.review(d, look=True)[0] and (rules.read_text(), new.read_text(), i.ledger()) == was, "looking changed something"
assert "taken back" in i.review(d)[0] and rules.read_text().startswith("a\n") and not new.exists(), "it was not put back"
assert "changed nothing" in i.ledger()[0]["lesson"]


def tried(before, change, later, made=None):
    """a change on trial, then a later edit by somebody else, then undo: (is it out, the file, the state)"""
    i.write([]); shutil.rmtree(i.KEPT, ignore_errors=True); f = T / "tool.py"; f.write_text(before); new.unlink(missing_ok=True); i.begin(d, "read: big.py", "x", [str(f), str(new)]); l = i.ledger(); f.write_text(change)
    if made: new.write_text(made[0])
    assert "On trial" in i.keep(l[0], "exit 0"); f.write_text(later)
    if made: new.write_text(made[1])
    return i.undo(l[0], "why"), f.read_text(), l[0]["state"]
lines = [f"line {k}\n" for k in range(30)]; T_ = lambda *at: "".join(dict(at).get(k, x) for k, x in enumerate(lines))
assert tried(T_(), T_((3, "slow\n")), T_((3, "slow\n"), (25, "a later cure\n"))) == (True, T_((25, "a later cure\n")), "taken back"), "a later edit was lost"
both = T_((3, "slow, and cured\n")); assert tried(T_(), T_((3, "slow\n")), both) == (False, both, "by hand"), "the two cannot be told apart: touch nothing"
assert tried(T_(), T_((3, "slow\n")), T_((3, "slow\n")), ("made", "made, then edited")) == (False, T_((3, "slow\n")), "by hand") and new.read_text() == "made, then edited", "half of it was put back"
# what the self-check found stands in the list, old and broken entries do not
i.H = str(T); day = lambda k: i.time.strftime("%m-%d", i.time.localtime(i.time.time() - k * 86400)); assert i.found() == ""
(T / "issues.json").write_text(json.dumps({"at": 1, "told": [day(30) + " Shop: old one", day(1) + " Shop: the build broke twice", day(0) + " Shop: a rule was forgotten"]}), encoding="utf-8")
for out in (i.next_(d), i.next_({"seen": {}})): assert "forgotten" in out and "broke twice" in out and "old one" not in out and out.index("forgotten") < out.index("broke twice"), out
(T / "issues.json").write_text("{broken"); assert i.found() == ""
shutil.rmtree(T, ignore_errors=True); print("ok")
