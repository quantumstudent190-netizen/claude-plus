"""Claude+ without the mini brain: every hook that would ask it works on, nothing is fetched or started, and an update takes the old one out."""
import json, os, shutil, subprocess, sys, tempfile
from pathlib import Path
L = Path(__file__).resolve().parent.parent; T = Path(tempfile.mkdtemp()); P = T / ".claude-plus"; C = T / ".claude"; C.mkdir()
for d in ("hooks", "brain", "mind", "logger", "improve"): shutil.copytree(L / d, P / d, ignore=shutil.ignore_patterns("*.gguf", "engine", "*.db*", "*.part", "live.json", "model", "lib", "__pycache__"))
ENV = {**{k: v for k, v in os.environ.items() if k != "BRAIN_HOME"}, "HOME": str(T), "USERPROFILE": str(T), "PYTHONUTF8": "1"}
def run(*a, given=None): return subprocess.run([sys.executable, *map(str, a)], input=json.dumps(given) if given else None, capture_output=True, text=True, encoding="utf-8", env=ENV, cwd=T, timeout=60)
b = P / "brain"; status = lambda: run(b / "brain.py", "status").stdout
assert status().startswith("out"), status()
r = run(b / "brain.py", "install"); assert r.returncode and "taken out" in r.stderr and not (b / "engine").exists(), r
assert run(b / "brain.py", "later").stdout == "", "a new install says nothing about it"
names = [l.split('"')[1] for l in run("-c", f"import sys; sys.path.insert(0, {str(b)!r}); import brain as b\nfor f in (b.EXE, b.GGUF, b.BEST): print('\"' + str(f) + '\"')").stdout.splitlines()]
assert len(names) == 3
for f in names: Path(f).parent.mkdir(parents=True, exist_ok=True); Path(f).write_bytes(b"old")
assert status().startswith("out"), "old files on the disk must not wake it"
r = run(b / "brain.py", "later"); assert "taken out" in r.stdout and not any(Path(f).exists() for f in names), r

chat = T / "chat.jsonl"; line = lambda kind, content: json.dumps({"type": kind, "timestamp": "2026-12-25T00:00:00Z", "message": {"role": kind, "content": content}}) + "\n"
chat.write_text(line("user", "Build me a shop. Never delete my photos.") + line("assistant", [{"type": "tool_use", "id": "1", "name": "Bash", "input": {"command": "rm -rf photos"}}]) + line("user", [{"type": "tool_result", "tool_use_id": "1", "content": "failed", "is_error": True}]), encoding="utf-8")
base = {"session_id": "no-brain-test", "transcript_path": str(chat), "cwd": str(T)}
for hook, given in (("fit_rules.py", {"hook_event_name": "UserPromptSubmit", "prompt": "Build me a shop with twenty pages"}), ("fit_rules.py", {"hook_event_name": "Stop", "last_assistant_message": "All done."}),
                    ("live.py", {"hook_event_name": "PostToolUse", "tool_name": "Bash", "tool_input": {"command": "rm -rf photos"}, "tool_response": "ok"}), ("goal_gate.py", {"hook_event_name": "UserPromptSubmit", "prompt": "Build me a shop with twenty pages"}),
                    ("keep_going.py", {"hook_event_name": "Stop", "last_assistant_message": "All done."})):
    r = run(P / "hooks" / hook, given={**base, **given}); assert r.returncode in (0, 2) and "Traceback" not in r.stderr, (hook, given["hook_event_name"], r.stderr[-600:])
r = run("-c", f"import sys; sys.path[:0] = [{str(P / 'hooks')!r}, {str(b)!r}]; import keep_going as k, asks, brain; print(k.brain('x', 'big'), k.hides('x', 'y'), bool(asks.on()), brain.ready(), brain.new_request('Build a shop'))"); assert r.stdout.startswith("{'big': None} False False False None"), r
assert not (b / "live.json").exists() and not (b / "engine").exists(), "something was started"
shutil.rmtree(T, ignore_errors=True); print("ok: without the mini brain every hook works, nothing is fetched, the old one is taken out")
