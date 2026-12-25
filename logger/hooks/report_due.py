"""Stop hook: a finished task list in the Claude app without its /pstatus report is pointed out ONCE. Silent for plain answers, work that waits, helpers, scheduled runs,
interrupted turns and used-up limits. Off: setup.py off report_due"""
import json, os, sys
ACTS = ("Bash", "PowerShell", "Edit", "Write", "NotebookEdit", "Agent")


def due(lines):
    """True when every step of the newest list is done, work was done for it, and no report was shown since the work"""
    items, acts, first, limit = [], 0, "", False
    for l in lines:
        if not ('"tool_use"' in l or '"user"' in l or "isApiErrorMessage" in l): continue
        try: e = json.loads(l)
        except ValueError: continue
        c = (e.get("message") or {}).get("content"); limit = bool(e.get("isApiErrorMessage")) if e.get("type") in ("assistant", "user") else limit
        if e.get("type") == "user" and not first: first = str(c)[:300]
        if e.get("type") != "assistant" or not isinstance(c, list): continue
        for x in c:
            if not isinstance(x, dict) or x.get("type") != "tool_use": continue
            n, i = x.get("name", ""), x.get("input") or {}
            if n.endswith("__show_widget") and "pstatus" in str(i.get("widget_code", "")) + str(i.get("title", "")): items, acts = [], 0      # shown: what came before is reported
            elif n.endswith("__update_plan"):
                if i.get("items"): items = [[str(t.get("content")), t.get("status")] for t in i["items"] if isinstance(t, dict)]
                else:
                    for d in i.get("done") or []:
                        if isinstance(d, int) and 0 < d <= len(items): items[d - 1][1] = "completed"
                    if i.get("advance"):
                        now = next((t for t in items if t[1] == "in_progress"), None); nxt = next((t for t in items if t[1] == "pending"), None)
                        if now: now[1] = "completed"
                        if nxt: nxt[1] = "in_progress"
                    if isinstance(s := i.get("start"), int) and 0 < s <= len(items): items[s - 1][1] = "in_progress"
            elif n in ACTS or n.startswith("mcp__") and "logger__" not in n: acts += 1
    if limit or "scheduled-task" in first: return False
    open_ = [t for t in items if t[1] != "completed"]
    return bool(items) and acts >= 5 and (not open_ or len(open_) == 1 and open_[0] is items[-1] and open_[0][1] == "in_progress")      # the app itself checks off the last step


def main():
    e = json.load(sys.stdin)
    if e.get("stop_hook_active") or e.get("agent_id"): return              # asked once already, or a helper
    f = e.get("transcript_path") or ""
    if not os.path.isfile(f): return                                        # a chat without a history has no finished task
    with open(f, "rb") as h: h.seek(max(0, os.path.getsize(f) - 6_000_000)); lines = h.read().decode("utf-8", "replace").splitlines()
    if due(lines): print(json.dumps({"decision": "block", "reason": "The task is finished and its report is missing. Claude+ closes a finished task with the complete /pstatus widget (skill claude-plus:pstatus; real numbers only, short words around it). Show it now. If the task is not really finished, put the open steps on the task list."}))


if __name__ == "__main__": main()
