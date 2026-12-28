"""python test_handover.py    goals handed to helpers, with real git and a throwaway notebook (the real one is never touched): apart from each other, merged at delivery, nothing left behind, nothing lost"""
import json, os, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
T = Path(tempfile.mkdtemp()).resolve(); os.environ.update(LOGGER_DB=str(T / "t.db"), GIT_CONFIG_GLOBAL=str(T / "gitconfig"), GIT_CONFIG_NOSYSTEM="1")
(T / "gitconfig").write_text("[user]\nname=t\nemail=t@example.com\n[init]\ndefaultBranch=main\n[core]\nautocrlf=false\n")
H = Path(__file__).resolve().parent; sys.path[:0] = [str(H), str(H.parent / "hooks")]
import logger as L, handover as V
assert L.DB == T / "t.db"; L.WORK = T / "work"
sh = lambda at, *a: subprocess.run(["git", "-C", str(at), *a], capture_output=True, text=True, check=True).stdout.strip()


def no(f, *say):
    try: f()
    except ValueError as e: assert all(x in str(e) for x in say), e; return
    raise AssertionError(f"not refused: {say}")


up, r = T / "up.git", T / "my app"; r.mkdir(); subprocess.run(["git", "init", "-q", "--bare", str(up)], check=True); sh(r, "init", "-q"); (r / "a.txt").write_text("1\n"); (r / ".gitignore").write_text("junk\n")
g = [L.goal_set(f"wish {i} \u00fc", "m", session="chat")["goal"] for i in range(5)]; no(lambda: V.hand_over(L, g[0], r, "chat"), "rev-parse")      # no commit yet
sh(r, "add", "."); sh(r, "commit", "-qm", "1"); sh(r, "remote", "add", "origin", str(up)); sh(r, "push", "-qu", "origin", "main")
no(lambda: V.hand_over(L, 999, r, "chat"), "no open goal"); no(lambda: V.hand_over(L, g[0], r, "other"), "another chat"); no(lambda: V.hand_over(L, g[0], T, "chat"), "rev-parse"); no(lambda: V.deliver(L, g[0]), "no helper")
L.state_set("todo", f"goal {g[0]}/1-do", "do it; skills: none", "chat"); (r / "open.txt").write_text("x")
o = [V.hand_over(L, x, r, "chat") for x in g[:4]]; f = [Path(x["folder"]) for x in o]
assert len(set(f)) == 4 and "do it" in o[0]["brief"] and "wish 0" in o[0]["brief"] and "1 changed files" in o[0]["note"] and V.of_helper(json.dumps({"content": o[1]["brief"]})) == g[1]
no(lambda: V.hand_over(L, g[0], r, "chat"), "already"); no(lambda: V.deliver(L, g[0]), "nothing to deliver")
import plus; plus.NOTEBOOK = str(L.DB); left = lambda: plus.open_({"sid": "chat"}, False)["goals"]; assert left() == [g[4]] and f"Goal in work {g[4]}:" in plus.current("chat")[0], plus.current("chat")      # the main chat works on the one that is left


def hook(name, **e):
    """one hook as Claude Code runs it, on this notebook"""
    code = f"import sys; sys.path[:0]={[str(H), str(H.parent / 'hooks')]!r}; import logger as L; L.WORK=L.Path({str(L.WORK)!r}); import {name} as G; G.main()"
    p = subprocess.run([sys.executable, "-c", code], input=json.dumps({"session_id": "chat", **e}), capture_output=True, text=True); assert not p.returncode and not p.stderr, p; return p.stdout


guard = lambda path, **k: "deny" in hook("folder_guard", **{"tool_name": "Write", "tool_input": {"file_path": str(path)}, "cwd": str(T), **k})
assert guard(f[0] / "x") and guard(f[0] / "x", session_id="other", agent_id="h") and not guard(f[0] / "x", agent_id="h") and not guard(f[0] / "x", agent_id="h") and not guard(r / "x")
(T / "chat/subagents").mkdir(parents=True)
for i, x in enumerate([*o, {"brief": "just read"}]): (T / f"chat/subagents/agent-h{i}.jsonl").write_text(json.dumps({"type": "user", "message": {"role": "user", "content": x["brief"]}}) + "\n", encoding="utf-8")
may = lambda i, k: not guard(f[k] / "x", agent_id=f"h{i}", transcript_path=str(T / "chat.jsonl")); assert [[may(i, k) for k in range(4)] for i in range(5)] == [[i == k for k in range(4)] for i in range(5)]      # each only in its own, whoever writes first
(f[0] / "b.txt").write_text("b"); no(lambda: V.deliver(L, g[0]), "not everything is committed")
for i, x in enumerate(f): (x / f"n{i}.txt").write_text(str(i)); (x / "junk").write_text("j"); sh(x, "add", "."); sh(x, "commit", "-qm", f"n{i}")
(f[3] / "a.txt").write_text("3\n"); sh(f[3], "commit", "-qam", "a3"); sh(f[0], "push", "-q", "origin", f"goal-{g[0]}")
with ThreadPoolExecutor(3) as ex: d = list(ex.map(lambda x: V.deliver(L, x), g[:3]))      # three in the same moment
assert not any("left behind" in x for x in d), d
assert all((r / f"n{i}.txt").read_text() == str(i) for i in range(3)) and (r / "open.txt").exists() and not any(x.exists() for x in f[:3])
assert sorted(sh(r, "branch", "--format=%(refname:short)").split()) == [f"goal-{g[3]}", "main"] and "goal" not in sh(r, "ls-remote", "--heads", "origin") and "n0" in sh(up, "log", "--format=%s", "main")
(r / "a.txt").write_text("me\n"); no(lambda: V.deliver(L, g[3]), "could not take it"); assert (r / "a.txt").read_text() == "me\n"      # open work of the main chat is never written over
sh(r, "commit", "-qam", "me"); no(lambda: V.deliver(L, g[3]), "clash in: a.txt")
z = L.goal_set("free of it", "m", session="chat")["goal"]; q = Path(V.hand_over(L, z, r, "chat")["folder"]); (q / "z").write_text("z"); sh(q, "add", "."); sh(q, "commit", "-qm", "z"); assert "left behind" not in V.deliver(L, z)      # a clash of one helper is no hurdle for the others
L.goal_done(z, aside=True); (f[3] / "a.txt").write_text("me 3\n"); sh(f[3], "commit", "-qam", "both"); sh(r, "checkout", "-qb", "side")      # the main line is not checked out
assert "left behind" not in V.deliver(L, g[3]) and sh(r, "show", "main:a.txt") == "me 3" and (r / "a.txt").read_text() == "me\n"; sh(r, "checkout", "-q", "main")

# the main folder in the middle of a rebase: refused, nothing lost; a server that is away: said; standing in the folder: refused
o = V.hand_over(L, g[4], r, "chat"); w = Path(o["folder"]); (w / "late.txt").write_text("l"); sh(w, "add", "."); sh(w, "commit", "-qm", "late"); sh(r, "checkout", "-q", "main"); (r / "a.txt").write_text("x\n"); sh(r, "commit", "-qam", "x"); sh(r, "branch", "far", "main~1"); sh(r, "checkout", "-q", "far"); (r / "a.txt").write_text("y\n"); sh(r, "commit", "-qam", "y"); sh(r, "checkout", "-q", "main")
assert subprocess.run(["git", "-C", str(r), "rebase", "far"], capture_output=True).returncode; no(lambda: V.deliver(L, g[4]), "is being rebased"); sh(r, "rebase", "--abort"); assert w.exists() and sh(r, "log", "-1", "--format=%s") == "x"
old = os.getcwd(); os.chdir(w); no(lambda: V.deliver(L, g[4]), "Step out first"); os.chdir(old); sh(r, "remote", "set-url", "origin", str(T / "gone.git"))
d = V.deliver(L, g[4]); assert "could not be reached" in d["left behind"][0] and len(d["left behind"]) == 1 and (r / "late.txt").exists() and not w.exists(), d; sh(r, "remote", "set-url", "origin", str(up))
assert set(left()) == set(g)                       # delivered: the main chat checks and closes them

# a helper that ends without delivering is told once; then the goal goes back, its work stays
o = V.hand_over(L, g[4], r, "chat"); w = Path(o["folder"]); (w / "half").write_text("h"); chat = T / "agent-1.jsonl"; chat.write_text(json.dumps({"type": "user", "message": {"role": "user", "content": o["brief"]}}, ensure_ascii=False) + "\n", encoding="utf-8")
end = lambda what, **k: hook("helper_end", hook_event_name=what, **{"background_tasks": [], **k})
assert "deliver" in end("SubagentStop", agent_transcript_path=str(chat)) and V.handed(L); assert not end("Stop", background_tasks=[{"id": "a1", "status": "running", "prompt": "x"}]) and V.handed(L)      # still at work
assert not end("SubagentStop", agent_transcript_path=str(chat), stop_hook_active=True) and not V.handed(L) and (w / "half").exists()
o = V.hand_over(L, g[4], r, "chat"); assert Path(o["folder"]) == w and (w / "half").exists(); end("Stop", session_id="other"); assert V.handed(L); end("Stop"); assert not V.handed(L)      # broken off: back too, and only for its own chat
(w / "half").unlink(); V.hand_over(L, g[4], r, "chat"); assert V.take_back(L, g[4]) == {"taken back": g[4]} and not w.exists() and "goal" not in sh(r, "branch")
print("ok: goals handed over, delivered, taken back")
