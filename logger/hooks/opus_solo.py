"""PreToolUse on Agent and SendMessage: the Opus worker runs ALONE and one at a time (owner 2026-12-21: "one at a time
always, and if its on, nothing else should be on only it (in agent terms)"). A launch never seen finishing is forgotten
after STALE hours, so a lost agent cannot block forever."""
import json, os, pathlib, re, sys, time, calendar
WORKER, STALE = "opus-worker", 3 * 3600
SONNETS = pathlib.Path(__file__).with_name("SONNETS")    # there = as many as the usage pace fits (Claude+ pace.py); no file = 1
FREE = (WORKER, "opus-advisor", "logger-keeper")          # not counted as helpers


def kind(i):
    """what a launch is: a named special agent, or the model a helper runs on (none given = Sonnet, the default)"""
    t, m = i.get("subagent_type"), str(i.get("model") or "").lower()
    return t if t in FREE else next((w for w in ("haiku", "opus", "fable") if w in m), "sonnet")


def running(path, skip="", now=None, seen=None):
    """{agent id or pending call id: type} of the agents still working, from the main transcript; seen (a dict) also gets every agent ever started"""
    now = now or time.time(); calls, live, done = {} if seen is None else seen, {}, set()      # done: the app writes old messages again, count each call once
    with open(path, encoding="utf-8", errors="replace") as f:
        for l in f:
            if not re.search(r'"Agent"|"SendMessage"|tool_result|<task-id>', l): continue
            try: d = json.loads(l)
            except ValueError: continue
            if not isinstance(d, dict) or d.get("isSidechain"): continue
            try: at = calendar.timegm(time.strptime(d["timestamp"][:19], "%Y-%m-%dT%H:%M:%S"))
            except (KeyError, ValueError): at = now
            c = (d.get("message") or {}).get("content")
            for b in c if isinstance(c, list) else []:
                if not isinstance(b, dict): continue
                if b.get("type") == "tool_use" and b.get("name") in ("Agent", "SendMessage") and b.get("id") != skip and b.get("id") not in done:
                    i = b.get("input") or {}
                    calls[b["id"]] = kind(i) if b["name"] == "Agent" else calls.get(i.get("to"), "sonnet")
                    if b["name"] == "Agent": live[b["id"]] = (calls[b["id"]], at)
                elif b.get("type") == "tool_result" and b.get("tool_use_id") in calls and b["tool_use_id"] not in done:
                    done.add(b["tool_use_id"]); what = calls[b["tool_use_id"]]; live.pop(b["tool_use_id"], None); text = str(b.get("content"))
                    m = re.search(r"agentId: (\w+)", text) if "Async agent launched" in text else re.search(r'resumedAgentId\W+(\w+)', text)
                    if m:
                        what = calls.get(m[1], what); calls[m[1]] = what; live[m[1]] = (what, at)
            if d.get("type") != "assistant" and "<status>" in l:
                for i in re.findall(r"<task-id>(\w+)</task-id>", l): live.pop(i, None)
    return {i: k for i, (k, at) in live.items() if now - at < STALE}


def main():
    e = json.load(sys.stdin); tool = e.get("tool_name"); i = e.get("tool_input") or {}
    if tool not in ("Agent", "SendMessage"): return
    if e.get("agent_id"):
        if e.get("agent_type") == WORKER and tool == "Agent":
            print("The Opus worker runs alone: it starts no other agent.", file=sys.stderr); sys.exit(2)
        return
    seen = {}; live = running(e["transcript_path"], e.get("tool_use_id", ""), seen=seen)
    if tool == "Agent" and i.get("subagent_type") == WORKER and live:
        print(f"Opus worker must run ALONE: {len(live)} agent(s) still working ({', '.join(sorted(live))}). Wait for them to "
              "finish (or stop them), then start it.", file=sys.stderr); sys.exit(2)
    if WORKER in live.values() and not (tool == "SendMessage" and live.get(i.get("to")) == WORKER):
        print("The Opus worker is running: no other agent until it reports. Wait.", file=sys.stderr); sys.exit(2)
    to = i.get("to")
    new = kind(i) if tool == "Agent" else (seen.get(to) if to not in live else None)      # a message to a working helper starts nothing
    if new == "sonnet" and SONNETS.is_file():      # by live usage, no fixed count (owner 2026-12-22: "you can go past or below those 3")
        sys.path.insert(0, os.path.expandvars(r"%LOCALAPPDATA%\claude-account-switcher\app")); import pace
        ok, why = pace.start()
        if not ok: print("No new Sonnet now, the usage pace is full. " + why, file=sys.stderr); sys.exit(2)
        return
    if new == "sonnet" and list(live.values()).count("sonnet") >= 1:
        print(f"Only ONE Sonnet helper at a time, at every project size (owner 2026-12-22). Wait for "
              f"{', '.join(k for k, v in live.items() if v == 'sonnet')}, or give truly mechanical work to model haiku.", file=sys.stderr); sys.exit(2)


if __name__ == "__main__":
    try: main()
    except Exception as x: print("opus_solo:", type(x).__name__, x, file=sys.stderr)
