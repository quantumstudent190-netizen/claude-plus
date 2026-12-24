"""python test_primed.py    the switch at 95% as a chat and its helper see it: told once, let through, noted. Everything in a temporary folder."""
import json, os, subprocess, sys, tempfile, time
H = os.path.dirname(os.path.abspath(__file__)); T = tempfile.mkdtemp(); D = os.path.join(T, "primed"); os.makedirs(D); os.environ["CLAUDE_SWITCH_HOME"] = T; sys.path.insert(0, H)
import primed


def ready(age=0):
    f = os.path.join(D, "about.json"); open(f, "w").write(json.dumps({"from": "One", "to": "Two", "percent": 96})); t = time.time() - age; os.utime(f, (t, t))


def hook(name, **ev):
    r = subprocess.run([sys.executable, os.path.join(H, name)], input=json.dumps(ev), capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60); return r.returncode, r.stdout, r.stderr


assert primed.on() is None and primed.tell("a") == "" and not primed.stops("a")
ready(age=200); assert primed.on() is None and primed.tell("a") == "", "the switcher does not run: nobody may stop for it"
ready(); assert "One is at 96%" in primed.tell("a") and primed.tell("a") == "" and "helper" in primed.tell("a", "ag1") and primed.tell("a", "ag1") == "" and primed.tell("b")
assert primed.stops("a") and primed.stops("a") and os.path.isfile(os.path.join(D, "a.stopped")) and primed.tell("") == "" and primed.tell("../../x") and not os.path.exists(os.path.join(T, "..", "x.told"))
code, out, err = hook("log_calls.py", hook_event_name="PostToolUse", tool_name="Read", tool_input={"file_path": "x"}, tool_response={}, session_id="t-c1", cwd=T); assert "ACCOUNT SWITCH IS WAITING" in json.loads(out)["hookSpecificOutput"]["additionalContext"], (out, err)
assert hook("log_calls.py", hook_event_name="PostToolUse", tool_name="Read", tool_input={"file_path": "x"}, tool_response={}, session_id="t-c1", cwd=T)[1] == ""
chat = os.path.join(T, "c.jsonl"); open(chat, "w").write(json.dumps({"type": "user", "message": {"content": "build the page"}}) + "\n" + json.dumps({"type": "assistant", "message": {"content": [{"type": "tool_use", "name": "Bash", "input": {"command": "python build.py"}}, {"type": "text", "text": "Saved."}]}}) + "\n")
stop = dict(hook_event_name="Stop", session_id="t-c2", transcript_path=chat, last_assistant_message="Saved.", stop_hook_active=False)
code, out, err = hook("keep_going.py", **stop); assert json.loads(out)["decision"] == "block" and "ACCOUNT SWITCH" in out, (out, err)
code, out, err = hook("keep_going.py", **{**stop, "stop_hook_active": True}); assert out == "" and os.path.isfile(os.path.join(D, "t-c2.stopped")), (out, err)
assert hook("fit_rules.py", **stop)[1] == ""
code, out, err = hook("pace_gate.py", hook_event_name="PreToolUse", tool_name="Agent", tool_input={"subagent_type": "Explore", "prompt": "x"}, session_id="t-c2"); assert code == 2 and "account switch" in err, (code, err)
assert hook("pace_gate.py", hook_event_name="PreToolUse", tool_name="Agent", tool_input={"subagent_type": "logger-keeper", "prompt": "x"}, session_id="t-c2")[0] == 0
print("ok: the switch at 95%, as chats and helpers see it")
