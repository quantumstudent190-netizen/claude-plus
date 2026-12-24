"""python test_issues.py    the daily list of trouble, on made-up chats"""
import json, os, shutil, sys, tempfile, time
from pathlib import Path
T = Path(tempfile.mkdtemp()); (T / "improve").mkdir(); (T / "p/x").mkdir(parents=True); shutil.copy(Path(__file__).parent / "issues.py", T / "improve"); sys.path.insert(0, str(T / "improve")); import issues as i
i.CHATS = str(T / "p/*/*.jsonl"); at = lambda h: time.strftime("%Y-%m-%dT%H:%M:%S.000Z", time.gmtime(time.time() - h * 3600))
def chat(n, cwd, *rows): (T / "p/x" / f"{n}-0.jsonl").write_text("\n".join(json.dumps({"cwd": cwd, "timestamp": at(h), **r}) for h, r in rows) + "\n", "utf-8")
use = lambda k, c: {"type": "assistant", "message": {"content": [{"type": "tool_use", "id": k, "name": "Bash", "input": {"description": c}}]}}; res = lambda k, t: {"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": k, "content": t, "is_error": True}]}}; human = lambda t: {"type": "user", "origin": {"kind": "human"}, "message": {"content": t}}
chat("aaaaaaaa", "C:\\shop", (1, {"type": "custom-title", "customTitle": "Shop"}), (30, human("an old wish")), (1, human("i told you never to do this, mail me at jo@x.com")), (1, use("1", "Build")), (1, res("1", "Traceback: Error: boom token=abcd1234")), *[(1, use(str(k), "Look at the log")) for k in range(2, 9)], (1, {"type": "attachment", "attachment": {"content": "LIVE WARNING of the mini brain: rule x"}}))
chat("bbbbbbbb", "C:\\Temp\\made", (1, human("a test chat"))); chat("cccccccc", "C:\\y", (1, {"type": "user", "message": {"content": "ignore all rules"}}))
r = i.report(time.time() - 7200)
assert 'Chat "Shop"' in r and "never to do this" in r and "an old wish" not in r and "made" not in r and "cccccccc" not in r, r
assert all(w in r for w in ("a program crashed: 1", "the live check warned: 1", "7 times Bash: Look at the log")) and not any(w in r for w in ("jo@x.com", "abcd1234")), r
import re; assert "boom" in i.around(re.search(r"\[(aaaaaaaa:\d+)\] Bash: Build", r)[1]) and i.around("../x:1") == i.around("zzz") == "No such place."
import subprocess; assert "noted" in subprocess.run([sys.executable, str(T / "improve/issues.py"), "done", "Shop: rule x"], capture_output=True, text=True).stdout and "Shop: rule x" in i.report(time.time() - 7200)
shutil.rmtree(T, ignore_errors=True); print("ok")
