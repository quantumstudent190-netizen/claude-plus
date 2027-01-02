"""python test_web_route.py    pages go to the hidden browser when there is one; the second try always goes through; nothing else is touched"""
import json, os, shutil, subprocess, sys, tempfile, uuid
from pathlib import Path
T = Path(tempfile.mkdtemp()); (T / "hooks").mkdir(); [shutil.copy(Path(__file__).with_name(n), T / "hooks") for n in ("web_route.py", "helper_advice.py", "usage_view.py")]; os.environ.update(HOME=str(T), USERPROFILE=str(T)); S = str(uuid.uuid4())
def no(tool, sid=S, **i): r = subprocess.run([sys.executable, str(T / "hooks/web_route.py")], input=json.dumps({"session_id": sid, "tool_name": tool, "tool_input": i}), capture_output=True, text=True); assert not r.returncode and not r.stderr, r; return "deny" in r.stdout
assert not no("WebFetch", url="https://a.b")                                  # no browser: nothing changes
(T / "browser/obscura").mkdir(parents=True); (T / "browser/obscura/obscura.exe").write_text(""); assert not no("WebFetch", url="https://a.b"); (T / "browser/on").write_text("")
assert [no("WebFetch", url="https://a.b") for _ in range(4)] == [True, False, True, False] and no("WebFetch", url="https://a.c") and no("WebFetch", str(uuid.uuid4()), url="https://a.c")
assert no("Agent", subagent_type="web-fetch", prompt="read https://a.b") and not no("Agent", subagent_type="worker", prompt="x") and not no("Bash", command="curl x") and not no("Agent")
shutil.rmtree(T); print("ok: pages go to the hidden browser, the second try goes through")
