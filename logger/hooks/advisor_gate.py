"""PreToolUse: when a smaller model (Sonnet, Haiku) runs the main chat it MUST ask the Opus advisor before it starts work
on a goal (owner 2026-12-21: "make this before starting any goal ... if it ends a goal, it needs to talk to the advisor for
the next one ... it can talk midway as well, just not forced"). The goal is the [bracket] of the task in progress on the
todo list; work with no "Goal N" is a simple ask and stays free. If the advisor does not answer (off, limit, removed) it blocks twice per goal (six times if none was even tried), then lets it go: never hangs."""
import json, os, re, sys
NONE = "no goal yet"      # no todo list yet
ASK = 'the Agent tool with subagent_type "opus-advisor" (not loaded yet? general-purpose, model opus (that is 5.5), effort low, "advisor" in the description)'


def advisor_call(i):
    return i.get("subagent_type") == "opus-advisor" or (i.get("model") == "opus" and "advisor" in str(i.get("description", "")).lower())


FREE = re.compile(r"update_plan|TodoWrite|ToolSearch|AskUserQuestion|SendUserFile|mcp__logger__|ReadNotifications|advisor")


def tag(items):
    """the goal of the task in progress: "[Goal 70 M5] x" -> "Goal 70"; no bracket -> ""; nothing in progress -> None"""
    cur = [i for i in items if i.get("status") == "in_progress"] or [i for i in items if i.get("status") == "pending"]
    for i in cur[:1]:
        c = str(i.get("content", ""))
        t = re.match(r"\s*\[([^\]]*)\]", c)
        g = re.match(r"(?i)goal\s*\d+", t[1]) if t else None
        return g[0].title() if g else (t[1] if t else c)
    return None


def step(items, a):
    """the todo list after one update_plan / TodoWrite call"""
    if a.get("items") or a.get("todos"): return [dict(i) for i in (a.get("items") or a.get("todos"))]
    items = [dict(i) for i in items]
    done = list(a.get("done") or [])
    if a.get("advance"): done += [n + 1 for n, i in enumerate(items) if i.get("status") == "in_progress"]
    for n in done:
        if 0 < n <= len(items): items[n - 1]["status"] = "completed"
    start = a.get("start") or (a.get("advance") and next((n + 1 for n, i in enumerate(items) if i.get("status") == "pending"), 0))
    if start and 0 < start <= len(items): items[start - 1]["status"] = "in_progress"
    return items


def look(path):
    """(main model, goal in progress now, goal that was in progress at the last real advice)"""
    model, items, advised, asked, seen = "", [], None, set(), set()
    with open(path, encoding="utf-8", errors="replace") as f:
        for l in f:
            done = [i for i in asked if i in l]          # the answer of a background advisor arrives as a notification
            if done and '"assistant"' not in l and "<status>completed</status>" in l:
                advised = tag(items) if items else NONE
                continue
            if not done and not ('"assistant"' in l and '"model"' in l): continue
            try: d = json.loads(l)
            except ValueError: continue
            if not isinstance(d, dict) or d.get("type") not in ("assistant", "user") or d.get("isSidechain"): continue
            m = d.get("message") or {}; c = m.get("content")
            if str(m.get("model", "")).startswith("claude"): model = m["model"]
            for b in c if isinstance(c, list) else []:
                if not isinstance(b, dict): continue
                key = (b.get("type"), b.get("id") or b.get("tool_use_id"))
                if key[1]:                       # the app writes old messages again: count each call once
                    if key in seen: continue
                    seen.add(key)
                if b.get("type") == "advisor_tool_result" and "error" not in str((b.get("content") or {}).get("type", "")):
                    advised = tag(items) if items else NONE
                elif b.get("type") == "tool_use" and b.get("name") == "Agent" and advisor_call(b.get("input") or {}):
                    asked.add(b.get("id"))
                elif b.get("type") == "tool_result" and b.get("tool_use_id") in asked and not b.get("is_error") \
                        and not re.search("Async agent launched|hit your", str(b.get("content"))):
                    advised = tag(items) if items else NONE
                elif b.get("type") == "tool_use" and re.search(r"update_plan|TodoWrite", b.get("name", "")):
                    items = step(items, b.get("input") or {})
    return model, tag(items) if items else NONE, advised, bool(asked)


def first(e):
    """a chat with no advice yet: remind the smaller model to ask for big work; simple asks are free (owner 2026-12-21)"""
    try: model, _, advised, _ = look(e["transcript_path"])
    except OSError: model, advised = "", None          # brand new chat: no file yet
    if not model:
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "settings.json"), encoding="utf-8") as f:
            model = json.load(f).get("model", "")
    if advised is None and re.search("sonnet|haiku", model):
        print(f"If this request is big or starts a real goal, ask Opus before you start: use {ASK}. A simple ask needs no advisor: just do it.")


def main():
    e = json.load(sys.stdin); tool = e.get("tool_name", "")
    if e.get("hook_event_name") == "UserPromptSubmit": return first(e)
    if e.get("agent_id") or FREE.search(tool): return
    if tool == "Agent" and advisor_call(e.get("tool_input") or {}): return
    model, goal, advised, tried = look(e["transcript_path"])
    if not re.search("sonnet|haiku", model) or not str(goal).startswith("Goal "): return   # simple asks are free
    p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "advisor-" + re.sub(r"\W", "", str(e.get("session_id", "")))[:12])
    try: s = json.load(open(p))
    except (OSError, ValueError): s = {}
    done = s.get("done") or []               # every goal already advised: jumping back and forth never asks again
    if goal in done: return
    if goal == advised:
        with open(p, "w") as f: json.dump({"done": done + [goal]}, f)
        return
    n = s.get("blocks", 0) + 1 if s.get("goal") == goal else 1
    stop = n <= (2 if tried else 6)          # never hangs, but plain retries do not skip the advisor
    with open(p, "w") as f: json.dump({"done": done, "goal": goal, "blocks": n} if stop else {"done": done + [goal]}, f)
    if stop:
        print(f"ASK OPUS FIRST: new goal '{goal}'. Ask now about how to do it with {ASK} (or the `advisor` tool if you have it), "
              "then retry this call. "
              "Asking again midway is allowed, not forced.", file=sys.stderr)
        sys.exit(2)


if __name__ == "__main__":
    try: main()
    except Exception as x: print("advisor_gate:", type(x).__name__, x, file=sys.stderr)   # never blocks on its own bug
