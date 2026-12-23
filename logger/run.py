"""Every Claude+ hook starts here: run.py hooks/goal_gate.py [args]. It does nothing when that part is switched off or missing,
and gives the hooks the short names of the notebook tools and the agents (inside a plugin Claude Code makes them longer).
run.py a.py b.py c.py runs several in one go (starting Python costs more than the checks): the first refusal wins, notes are put together."""
import contextlib, io, json, runpy, sys, traceback
from pathlib import Path

PLUS = Path(__file__).resolve().parent


def one(script, args, said):
    sys.stdin = io.TextIOWrapper(io.BytesIO(said.encode()), encoding="utf-8")
    sys.argv = [str(script), *args]; sys.path.insert(0, str(script.parent))
    runpy.run_path(str(script), run_name="__main__")


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")            # Windows would write and read other letters than Claude Code does
    names = [a for a in sys.argv[1:] if a.endswith(".py")]; args = [a for a in sys.argv[1:] if not a.endswith(".py")]
    f = PLUS / "off.txt"; off = f.read_text(encoding="utf-8").split() if f.is_file() else []
    todo = [PLUS / n for n in names if (PLUS / n).is_file() and Path(n).stem not in off]
    if not todo: return
    said = sys.stdin.buffer.read().decode("utf-8", "replace").replace('"mcp__plugin_claude-plus_logger__', '"mcp__logger__').replace('"claude-plus:', '"')
    if len(todo) == 1: return one(todo[0], args, said)
    notes, event = [], ""
    for s in todo:
        out, err, code = io.StringIO(), io.StringIO(), 0
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            try: one(s, args, said)
            except SystemExit as x: code = x.code if isinstance(x.code, int) else 0 if x.code is None else 1
            except Exception: traceback.print_exc()                      # one broken part never takes the others along
        if err.getvalue(): sys.stderr.write(err.getvalue())
        if code == 2: sys.exit(2)                                        # refused, the reason is on stderr
        text = out.getvalue().strip()
        try: h = json.loads(text)["hookSpecificOutput"] if text else {}
        except (ValueError, KeyError, TypeError): h = {"additionalContext": text}
        if h.get("permissionDecision") == "deny": print(text); return
        event = h.get("hookEventName") or event
        if h.get("additionalContext"): notes.append(h["additionalContext"])
    if notes: print(json.dumps({"hookSpecificOutput": {"hookEventName": event or json.loads(said).get("hook_event_name", ""), "additionalContext": "\n\n".join(notes)}}))


main()
