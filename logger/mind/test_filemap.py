"""Run: python test_filemap.py   which files a request needs, learned from made-up chats in a folder of their own; with a model (MIND_MODEL or recall.py install) also through the real hooks"""
import json, os, subprocess, sys, tempfile, time
from pathlib import Path
T = Path(tempfile.mkdtemp(prefix="fm-", dir=Path.home())); HERE = Path(__file__).parent; os.environ["USERPROFILE"] = os.environ["HOME"] = str(T); sys.path.insert(0, str(HERE)); import filemap as F
MODEL = Path(os.environ.get("MIND_MODEL") or "none")
try:
    w = T / "proj"; (w / "src").mkdir(parents=True); P = T / "c/projects/p"; P.mkdir(parents=True); names = ["src/pay.py", "src/map.js", "README.md", "src/night.py", "secret.json", "CLAUDE.md"]
    for n in names: (w / n).write_text("x")
    full = {n: (w / n).as_posix() for n in names}; day = [0]
    def user(t): day[0] += 1; return {"type": "user", "origin": {"kind": "human"}, "cwd": str(w), "timestamp": f"2026-12-01T00:{day[0]:02}:00Z", "message": {"content": t}}
    def tool(**i): return {"type": "assistant", "cwd": str(w), "message": {"content": [{"type": "tool_use", "name": "X", "input": i}]}}
    def chat(name, *r):
        f = P / f"{name}.jsonl"; f.parent.mkdir(parents=True, exist_ok=True)
        with open(f, "a", encoding="utf-8") as h: h.writelines(json.dumps(x) + "\n" for x in r)
        return f
    chat("a", user("Customers cannot pay with a credit card in the shop"), tool(file_path=str(w / "src/pay.py")), tool(command="cat secret.json CLAUDE.md nothere.py"), user("The world map of the game shows the wrong rivers"), tool(command="cd src && cat map.js; ls"), user("thanks, now something else entirely please"))
    s = F.scan(T / "c/projects", None); got = [(j["ask"][:9], j["files"]) for j in s["jobs"]]
    assert got == [("Customers", [full["src/pay.py"]]), ("The world", [full["src/map.js"]])], got                        # no secrets, no rules file, nothing that is not there
    f = P / "a.jsonl"; whole = json.dumps(tool(command="sed -n 1p ./README.md")) + "\n"
    with open(f, "a") as h: h.write(whole[:30])
    n = len(F.scan(T / "c/projects", s)["jobs"])
    with open(f, "a") as h: h.write(whole[30:] + json.dumps(user("one more message that is long enough")) + "\n")
    s = F.scan(T / "c/projects", json.loads(json.dumps(s))); assert n == 2 and [j["files"] for j in s["jobs"]][2:] == [[full["README.md"]]], s["jobs"]      # half a line is read when it is whole; nothing twice
    assert len(F.scan(T / "c/projects", s)["jobs"]) == 3
    h = chat("a/subagents/agent-1", {"type": "user", "cwd": str(w), "timestamp": "2026-12-01T01:00:00Z", "message": {"content": "Make the night mode of the screen darker"}}, tool(file_path=str(w / "src/night.py"))); old = time.time() - 900; os.utime(h, (old, old))
    s = F.scan(T / "c/projects", s); assert s["jobs"][-1]["files"] == [full["src/night.py"]] and s["jobs"][-1]["chat"] == "a"
    J = s["jobs"]; assert F.pick(J, [.9, .1, .1, .1], "card trouble")[0] == full["src/pay.py"]; assert F.pick([], [], "x") == []
    assert full["src/pay.py"] not in F.pick(J, [.9, .1, .1, .1], "look at pay.py"), "a file that the message names itself is not told"
    assert F.pick(J, [.9, .1, .1, .1], "card trouble", 1.2) == F.pick(J, [.9, .1, .1, .1], "card trouble", 1.2, 9)[:3]; assert F.pick(J, [0, 0, 0, 0], "x y z", 1.0) == []
    (w / "src/pay.py").unlink(); assert full["src/pay.py"] not in F.pick(J, [.9, .1, .1, .1], "card trouble"); (w / "src/pay.py").write_text("x")
    if not (MODEL / "model.onnx").is_file(): print("ok (the part with the model was skipped: no MIND_MODEL)"); sys.exit()
    home = T / "m"; (home / "model").mkdir(parents=True); env = {**os.environ, "MIND_HOME": str(home), "MIND_CLAUDE": str(T / "c"), "MIND_MODEL": str(MODEL), "PYTHONIOENCODING": "utf-8"}
    def hook(**e):
        r = subprocess.run([sys.executable, str(HERE / "mind.py"), "hook"], input=json.dumps({"session_id": "n1", **e}), capture_output=True, text=True, encoding="utf-8", env=env, timeout=20); assert (r.returncode, r.stderr) == (0, ""), r.stderr
        return json.loads(r.stdout)["hookSpecificOutput"] if r.stdout else {}
    ask = dict(hook_event_name="UserPromptSubmit", prompt="A buyer says that paying by card fails at the checkout", transcript_path=str(T / "none.jsonl")); text = ""
    for _ in range(40):
        text = hook(**ask).get("additionalContext", "")
        if text: break
        time.sleep(.5)
    assert "pay.py" in text and "a guess" in text, text
    assert hook(**{**ask, "transcript_path": str(chat("later", tool(command="ls")))}) == {}, "a later message gets nothing"; assert hook(**{**ask, "prompt": "ok"}) == {}
    a = dict(hook_event_name="PreToolUse", tool_name="Agent", tool_input={"prompt": "Make the night mode of the screen much darker"}); out = hook(**a); assert "night.py" in out["updatedInput"]["prompt"], out
    assert hook(**{**a, "permission_mode": "auto"}) == {}, "auto mode: the brief stays as it was checked"; assert hook(**{**a, "tool_input": {"prompt": "What is the capital of Mongolia and how big is it"}}) == {}
    subprocess.run([sys.executable, str(HERE / "recall.py"), "stop"], env=env, capture_output=True); time.sleep(1); log = home / "mind.log"; assert not log.exists(), log.read_text()
    print("ok, with the model")
finally:
    import shutil; shutil.rmtree(T, ignore_errors=True)
