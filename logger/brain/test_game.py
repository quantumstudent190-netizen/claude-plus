"""python test_game.py    While a game runs the mini brain leaves the graphics card alone; the brain and the report rule speak at most once at the end of a turn. No model needed."""
import json, os, subprocess, sys, tempfile, uuid
from pathlib import Path
T = Path(tempfile.mkdtemp()); os.environ["BRAIN_HOME"] = str(T); HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE)); import brain
(T / "engine").mkdir()
for f in (brain.EXE, brain.GGUF, brain.BEST): f.write_bytes(b"x")
tried = []


class Engine:
    pid = 0
    def __init__(s, cmd, **k): tried.append(Path(cmd[cmd.index("-m") + 1]).name)
    def poll(s): return 1
    def kill(s): pass


brain.stop = lambda: None; brain.card = lambda *a: "a card"; real = brain.subprocess.Popen; brain.subprocess.Popen = Engine
brain.gaming = lambda: False; brain.launch(); assert tried == [brain.BEST.name, brain.GGUF.name], tried      # the card first, then the processor
tried.clear(); brain.gaming = lambda: True; brain.launch(); assert tried == [brain.GGUF.name], tried            # a game: the processor only
brain.subprocess.Popen = real

sid = str(uuid.uuid4()); log = T / f"{sid}.jsonl"; plan = {"items": [{"content": "a", "status": "completed"}]}
log.write_text("\n".join(json.dumps(x) for x in ({"type": "user", "message": {"role": "user", "content": "build the page"}}, {"type": "assistant", "message": {"role": "assistant", "content": [{"type": "tool_use", "id": "1", "name": "mcp__ccd_turn__update_plan", "input": plan}, {"type": "text", "text": "I left half of it out."}]}})), "utf-8")
for hook in ("fit_rules.py", "report_due.py"):
    r = subprocess.run([sys.executable, str(HERE.parent / "hooks" / hook)], input=json.dumps({"hook_event_name": "Stop", "session_id": sid, "transcript_path": str(log), "cwd": str(T), "stop_hook_active": True, "last_assistant_message": "I left half of it out."}), capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert r.returncode == 0 and '"block"' not in r.stdout, (hook, r)      # the turn was held once already: they let it go
print("ok: a game keeps the card, and nobody holds the same turn twice")
