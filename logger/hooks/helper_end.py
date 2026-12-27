"""SubagentStop and Stop: a helper takes its running tasks with it when it ends, for nobody wakes it for a task that hangs.
It wants to end while commands it started still run: it is sent back once, to wait for them or to do without. What still runs when it ends again is ended here.
A helper that was stopped or broke down never says goodbye: what it left behind is ended when the chat's own round ends.
Exact on both sides. Whose task: the helper's own chat holds the very command, and the answer to it names the task. Which programs: family.py. A job of jobs.py writes elsewhere and is nobody's task; the chat's own commands and those of other helpers stay."""
import glob, json, os, re, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import family
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "logger"))
try: import psutil
except ImportError: psutil = None


def far(p): return "\\\\?\\" + os.path.abspath(p) if p and os.name == "nt" and not str(p).startswith("\\\\") else p


def same(told, asked):
    """is this the command? Claude Code tells a hook only the first 1000 letters of a long one, then "… [+N chars]" """
    cut = re.fullmatch(r"(.*)… \[\+\d+ chars\]", told.strip(), re.S)
    return asked is not None and (asked.startswith(cut[1].strip()) if cut else asked == told.strip())


def started(chat, tasks):
    """those of these tasks that were started in this helper's chat"""
    try:
        with open(far(chat), "rb") as f: raw = f.read()
    except OSError: return []
    tasks = [t for t in tasks if t["id"].encode() in raw]
    if not tasks: return []
    asked, mine = {}, set()
    for l in raw.decode("utf-8", "replace").splitlines():
        try: said = (json.loads(l).get("message") or {}).get("content")
        except (ValueError, AttributeError): continue
        for b in said if isinstance(said, list) else []:
            if not isinstance(b, dict): continue
            if b.get("type") == "tool_use": asked[b.get("id")] = (lambda x: str(x["command"]).strip() if x.get("command") else "" if x.get("prompt") else None)(b.get("input") or {})      # "" = a helper of its own
            elif b.get("type") == "tool_result": mine |= {t["id"] for t in tasks if t["id"] in json.dumps(b.get("content")) and same(t["command"], asked.get(b.get("tool_use_id")))}
    return [t for t in tasks if t["id"] in mine]


def end(sid, tasks):
    """ends the programs of these tasks"""
    for home in psutil.Process().parents() if psutil else ():
        for t in tasks:
            if p := family.first(sid, t["id"], home): family.end(p)


def mine_is(chat):
    """the goal that the brief of this helper hands over: only its first message counts"""
    try:
        with open(far(chat), encoding="utf-8", errors="replace") as f:
            for l in f:
                m = json.loads(l)
                if m.get("type") == "user": import handover; return handover.of_helper(json.dumps(m.get("message"), ensure_ascii=False))
    except (OSError, ValueError, AttributeError): pass


def main():
    e = json.load(sys.stdin); what, sid = e.get("hook_event_name"), re.sub(r"[^\w-]", "", str(e.get("session_id") or "")); all_ = [t for t in e.get("background_tasks") or [] if isinstance(t, dict) and t.get("id")]
    run = [{**t, "id": str(t["id"]), "command": str(t.get("command") or "")} for t in all_ if t.get("status", "running") == "running"]
    if what == "SubagentStop" and (g := mine_is(str(e.get("agent_transcript_path") or ""))):
        import handover, logger as L
        if str(g) in handover.handed(L):
            if not e.get("stop_hook_active"): print(json.dumps({"decision": "block", "reason": f"Goal {g} is yours and not delivered. Finished: commit, run logger.py deliver {g}, then give your whole answer again. Not finished: commit what is good, and begin your answer with NOT DONE and what is missing."})); return
            handover.take_back(L, g)                                    # the main chat has it again; the work so far stays in its folder
    if what == "Stop" and all(t["command"] for t in run):                  # no helper is at work any more: one that was stopped or broke down never gave its goal back
        try:
            import handover, logger as L
            for g, h in handover.handed(L).items():
                if h["session"] == e.get("session_id"): handover.take_back(L, g)
        except Exception as x: print(f"goals of helpers: {x!r}", file=sys.stderr)
    if not run: return
    if what == "SubagentStop":
        mine = started(str(e.get("agent_transcript_path") or ""), run)
        if not mine: return
        if not e.get("stop_hook_active"):
            print(json.dumps({"decision": "block", "reason": "You end, but what you started still runs: " + "; ".join(f"{t['id']} {str(t.get('description') or t['command'] or 'a helper')[:80]}" for t in mine) +
                ". Nobody wakes you when one hangs. You need the result: wait for it now, in the foreground and with an end (at most a few minutes each time), then give your whole answer. You do not need it: give your whole answer again; " + ("what still runs then is ended by the program" if psutil else "but first stop what still runs (TaskStop)") + ". A helper you started: wait for it or stop it (TaskStop)."}))
            return
        return end(sid, mine)
    if what == "Stop" and all(t["command"] for t in run):                  # while any helper is at work, also one that a helper or a workflow started, nobody can say whose hands are still needed: then the next round does it
        d = glob.escape(far(str(e.get("transcript_path") or "")).removesuffix(".jsonl"))
        for f in glob.glob(os.path.join(d, "subagents", "**", "agent-*.jsonl"), recursive=True):
            if time.time() - os.path.getmtime(f) < 7 * 86400 and (left := started(f, run)): end(sid, left)


if __name__ == "__main__": sys.stdin.reconfigure(encoding="utf-8", errors="replace"); sys.stdout.reconfigure(encoding="utf-8", errors="replace"); main()
