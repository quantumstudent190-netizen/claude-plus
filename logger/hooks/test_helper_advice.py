"""helper_advice.py: the owner's numbers (1, 2, 3 accounts), full weeks, passed resets, and one hold that the same call passes."""
import datetime as D, json, os, subprocess, sys, tempfile, uuid
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import helper_advice as H
now = D.datetime(2027, 1, 1, 12, 0)
def acc(h, w=0, hr=5, wr=100):
    at = lambda x: (now + D.timedelta(hours=x)).isoformat()
    return {"hourly": {"percent": h, "resets_at": at(hr)}, "weekly": {"percent": w, "resets_at": at(wr)}}
for n, rate in ((1, "20%"), (2, "40%"), (3, "60%")):
    assert f"({rate} an hour)" in H.advise({str(k): acc(0) for k in range(n)}, now)[1]
assert H.advise({"a": acc(0)}, now)[0] == 2 and H.advise({"a": acc(0), "b": acc(0)}, now)[0] == 3
assert H.advise({"a": acc(70)}, now)[0] == 0 and H.advise({"a": acc(40)}, now)[0] == 1
assert H.advise({"a": acc(100, hr=2.5), "b": acc(0, hr=-1)}, now)[0] == 3          # just after a switch
s, words = H.advise({"a": acc(0), "b": acc(0, w=99)}, now); assert s == 2 and "week full: b" in words and "NOT at your task" in words
assert H.advise({"a": acc(0, w=99, wr=-1)}, now)[0] == 2                              # week reset passed
assert H.advise({"a": acc(0, w=100)}, now)[0] == 0
assert H.advise({}, now) is None and H.advise(None, now) is None and H.advise({"a": {}}, now) is None

assert H.advise({"a": acc(0, w=98), "b": acc(0, w=98)}, now)[0] == 0                # weeks almost full
assert H.advise({"a": acc(90, hr=0.25)}, now)[0] == 2                                  # near reset, little room
for bad in (None, {"hourly": {"percent": "x"}}, {"hourly": {"percent": 0, "resets_at": "2027-01-01T20:00:00Z"}}, {"hourly": {"percent": 0, "seen": "2026-01-01T00:00"}}):
    assert H.advise({"bad": bad, "a": acc(0)}, now)[0] == 2, bad
assert H.model("zz-none", None) == 2 and H.model("helper", "claude-opus-5-6") == 3

with tempfile.TemporaryDirectory() as home:
    env = {**os.environ, "HOME": home, "USERPROFILE": home}
    def run(kind, sid):
        r = subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "web_route.py")], capture_output=True, text=True, env=env,
                           input=json.dumps({"tool_name": "Agent", "session_id": sid, "tool_input": {"subagent_type": kind, "prompt": "x", "model": "opus"}}))
        assert r.returncode == 0, r.stderr
        return json.loads(r.stdout)["hookSpecificOutput"] if r.stdout.strip() else None
    assert run("worker", "s") is None                                                 # no usage file
    os.makedirs(os.path.join(home, ".claude", "claude-switch"))
    open(os.path.join(home, ".claude", "claude-switch", "usage.json"), "w").write(json.dumps({"a": {"hourly": {"percent": 95}}}))
    sid = uuid.uuid4().hex
    assert run("worker", sid)["permissionDecision"] == "deny"
    assert "permissionDecision" not in run("worker", sid)                             # the same call again
    assert "permissionDecision" not in run("logger-keeper", sid)
print("ok")
