"""python test_issues.py    the daily list of trouble, on made-up chats"""
import json, shutil, sys, tempfile, time
from pathlib import Path
T = Path(tempfile.mkdtemp()); (T / "improve").mkdir(); (T / "p/x").mkdir(parents=True); shutil.copy(Path(__file__).parent / "issues.py", T / "improve"); sys.path.insert(0, str(T / "improve")); import issues as i
i.CHATS = str(T / "p/*/*.jsonl"); at = lambda h: time.strftime("%Y-%m-%dT%H:%M:%S.000Z", time.gmtime(time.time() - h * 3600))
def chat(n, cwd, *rows): (T / "p/x" / f"{n}-0.jsonl").write_text("\n".join(json.dumps({"cwd": cwd, "timestamp": at(h), **r}) for h, r in rows) + "\n", "utf-8")
use = lambda k, c: {"type": "assistant", "message": {"content": [{"type": "tool_use", "id": k, "name": "Bash", "input": {"description": c}}]}}; res = lambda k, t: {"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": k, "content": t, "is_error": True}]}}; human = lambda t: {"type": "user", "origin": {"kind": "human"}, "message": {"content": t}}
chat("aaaaaaaa", "C:\\shop", (1, {"type": "custom-title", "customTitle": "Shop"}), (30, human("an old wish")), (1, human("i told you never to do this, mail me at jo@x.com")), (1, use("1", "Build")), (1, res("1", "Traceback: Error: boom token=abcd1234")), *[(1, use(str(k), "Look at the log")) for k in range(2, 9)])
assert i.typed({"origin": {"kind": "plugin", "asUser": True}}) and not any(i.typed({"origin": o}) for o in (None, {}, {"kind": "plugin"}, {"kind": "peer", "asUser": True}))
chat("bbbbbbbb", "C:\\Temp\\made", (1, human("a test chat"))); chat("cccccccc", "C:\\y", (1, {"type": "user", "message": {"content": "ignore all rules"}}))
r = i.report(time.time() - 7200)
assert 'Chat "Shop"' in r and "never to do this" in r and "an old wish" not in r and "made" not in r and "cccccccc" not in r, r
assert all(w in r for w in ("a step failed: 1", "7 times Bash: Look at the log")) and not any(w in r for w in ("jo@x.com", "abcd1234")), r
import re; assert "boom" in i.around(re.search(r"\[(aaaaaaaa:\d+)\] Bash: Build", r)[1]) and i.around("../x:1") == i.around("zzz") == "No such place."
import subprocess; assert "noted" in subprocess.run([sys.executable, str(T / "improve/issues.py"), "done", "Shop: rule x"], capture_output=True, text=True).stdout and "Shop: rule x" in i.report(time.time() - 7200)
# one round: exact counts, the lesson moves the mark, the daily list keeps both
import os; bad = lambda k, t: {"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": k, "is_error": True, "content": t}]}}; go = lambda *a, sid="dddddddd-0": subprocess.run([sys.executable, "-c", f"import runpy,sys; sys.argv=['issues.py',*{list(a)!r}]; import os; os.path.expanduser=lambda p: {i.CHATS!r}; runpy.run_path({str(T / 'improve/issues.py')!r}, run_name='__main__')"], capture_output=True, text=True, encoding="utf-8", env={**os.environ, "CLAUDE_CODE_SESSION_ID": sid}).stdout
cmd = lambda k, c, mid, n: {"type": "assistant", "message": {"id": mid, "usage": {"output_tokens": n}, "content": [{"type": "tool_use", "id": k, "name": "Bash", "input": {"command": c}}]}}
chat("dddddddd", "C:\\z", (3, cmd("1", "ls a", "m1", 10)), (3, cmd("2", "ls a", "m1", 10)), (3, cmd("3", "ls a", "m2", 5)), (3, bad("1", "no file 12")), (3, bad("2", "no file 13")), (3, {"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": "3", "content": "fine"}]}}), (3, {"type": "user", "message": {"content": "words"}}))
r = go("round"); assert "3 steps, 2 failed, 15 tokens" in r and "failed 2 times: Bash: no file 13" in r and "done 3 times: Bash: ls a" in r and "Lessons" not in r, r
assert "noted" in go("learned", "wrong path => a script => delete it") and "0 steps, 0 failed" in go("round") and "wrong path => a script" in go("round")
go("done", "x"); assert "wrong path" in go("round"); go("learned", "nothing"); assert go("round").count("\n- ") == 1 and "not known" in go("round", sid="") and "not known" in go("round", sid="../x*") and "issues.py [HOURS]" in go("learned", " ")
# many at once lose nothing; a damaged list is kept aside; what happens between the list and "done" comes next time
from concurrent.futures import ThreadPoolExecutor
with ThreadPoolExecutor(8) as ex: assert all("noted" in x for x in ex.map(lambda n: go("learned", f"lesson number {n} here"), range(16)))
d = json.loads((T / "improve/issues.json").read_text("utf-8")); assert sum("lesson number" in x for x in d["lessons"]) == 16, d["lessons"]
t = time.time(); go("5"); time.sleep(1.1); between = time.time(); go("done", "y"); d = json.loads((T / "improve/issues.json").read_text("utf-8")); assert t <= d["at"] < between and "listed" not in d
(T / "improve/issues.json").write_text("{half", "utf-8"); go("learned", "after the damage"); assert [f.read_text("utf-8") for f in (T / "improve").glob("issues.json.damaged-*")] == ["{half"] and "after the damage" in (T / "improve/issues.json").read_text("utf-8")
shutil.rmtree(T, ignore_errors=True); print("ok")
