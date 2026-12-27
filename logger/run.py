"""Every Claude+ hook starts here: run.py hooks/door.py [args]. It does nothing when that part is switched off or missing,
and gives the hooks the short names of the notebook tools and the agents (inside a plugin Claude Code makes them longer).
run.py a.py b.py c.py runs several in one go (starting Python costs more than the checks): the first refusal wins, notes are put together.
What each part did goes to the full log (logger/full_log.py).
Friendly mode (a file named friendly beside this one: somebody asked for it): a part never stops anything, Claude reads its reason as a hint; only a change to Claude+ itself still asks you. setup.py strict on|off"""
import contextlib, io, json, os, re, runpy, sys, time, traceback
from pathlib import Path

PLUS = Path(__file__).resolve().parent


def right_python(t, posix=os.name != "nt"):
    """Linux and macOS often have no command named python: a hint to run one of our programs names the one that is there"""
    return re.sub(r"\bpython3?(?= (?:-\w )?[\"'\\]*(?:(?:~|\$HOME)/\.claude-plus|" + re.escape(PLUS.as_posix()) + "))", lambda m: Path(sys.executable).as_posix(), t) if posix else t


class Both(io.TextIOBase):
    """passes everything on at once and remembers the beginning"""
    def __init__(s, to): s.to, s.kept, s.buffer = to, "", s
    def write(s, t):
        if isinstance(t, (bytes, bytearray)) and not hasattr(s.to, "buffer"): t = t.decode("utf-8", "replace")
        if isinstance(t, (bytes, bytearray)): s.kept += t.decode("utf-8", "replace")[:3000]; s.to.flush(); s.to.buffer.write(t); return len(t)
        n = len(t); t = right_python(t)
        if len(s.kept) < 3000: s.kept += t[:3000]
        s.to.write(t); return n
    def flush(s): s.to.flush()
    def reconfigure(s, **k): getattr(s.to, "reconfigure", lambda **k: None)(**k)      # text kept in memory needs none
    def fileno(s): return s.to.fileno()
    def isatty(s): return False


def one(script, args, said):
    sys.stdin = io.TextIOWrapper(io.BytesIO(said.encode()), encoding="utf-8")
    sys.argv = [str(script), *args]; sys.path.insert(0, str(script.parent))
    for left in range(100):                                                # an update changes this file at this moment: it is back in the blink of an eye
        try: open(script, "rb").close(); break
        except PermissionError: time.sleep(.02)
    runpy.run_path(str(script), run_name="__main__")


def told(text):
    """(refused?, what Claude is told) from what a part printed"""
    text = text.strip()
    try: d = json.loads(text)
    except ValueError: return False, text
    if not isinstance(d, dict): return False, text
    h = d.get("hookSpecificOutput") or {}
    if h.get("permissionDecision") in ("deny", "ask") or d.get("decision") == "block": return True, h.get("permissionDecisionReason") or d.get("reason") or ""
    return False, h.get("additionalContext") or d.get("systemMessage") or text


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")            # Windows would write and read other letters than Claude Code does
    names = [a for a in sys.argv[1:] if a.endswith(".py")]; args = [a for a in sys.argv[1:] if not a.endswith(".py")]
    f = PLUS / "off.txt"; off = f.read_text(encoding="utf-8").split() if f.is_file() else []
    todo = [PLUS / n for n in names if (PLUS / n).is_file() and Path(n).stem not in off]
    said = sys.stdin.buffer.read().decode("utf-8", "replace").replace('"mcp__plugin_claude-plus_logger__', '"mcp__logger__').replace('"claude-plus:', '"')
    if os.name == "nt":                                                   # Windows opens a file with more than 259 letters in its path only when asked this way
        said = re.sub(r'("transcript_path":\s*")([A-Za-z]:(?:[^"\\]|\\.)*)"', lambda m: m[0] if len(m[2].replace("\\\\", "\\")) <= 259 else m[1] + "\\\\\\\\?\\\\" + m[2].replace("/", "\\\\") + '"', said, count=1)
    # half an emoji (a message cut in its middle) can be written into no file: a sign for "unreadable" takes its place
    said = re.sub(r"\\(?:u[dD][89abAB][0-9a-fA-F]{2}\\u[dD][c-fC-F][0-9a-fA-F]{2}|(u[dD][89a-fA-F][0-9a-fA-F]{2})|.)", lambda m: "\\ufffd" if m[1] else m[0], said)
    try: e = json.loads(said)
    except ValueError: e = None
    if not isinstance(e, dict): e, said = {}, "{}"                          # nothing we know: every part sees an empty call
    now = e.get("hook_event_name", "")
    note = lambda **k: None
    if "full_log" not in off and (PLUS / "logger/full_log.py").is_file():
        try:
            sys.path.insert(0, str(PLUS / "logger")); import full_log; e = json.loads(said or "{}")
            base = {"event": str(e.get("hook_event_name") or ""), "tool": str(e.get("tool_name") or ""), "chat": str(e.get("session_id") or "")[:8]}
            note = lambda text="", **k: full_log.write(**k, **({"text": full_log.clean(text)} if text else {}), **base)
            for n in names:
                if PLUS / n not in todo: note(part=Path(n).stem, id="", what="off" if Path(n).stem in off else "missing")
        except Exception: pass                                            # the log never stops a part

    def run(s):
        """runs one part and notes how it ended"""
        me = f"{os.getpid()}-{s.stem}-{time.time_ns()}"; note(part=s.stem, id=me, what="start"); t = time.time(); o, e = sys.stdout, sys.stderr; sys.stdout, sys.stderr = Both(o), Both(e); end = None
        try: one(s, args, said); end = 0
        except SystemExit as x: end = x.code if isinstance(x.code, int) else 0 if x.code is None else 1; raise
        finally:
            a, b = sys.stdout, sys.stderr; sys.stdout, sys.stderr = o, e; no, text = told(a.kept)
            if end is None: b.kept = traceback.format_exc()[-900:] if sys.exc_info()[0] else b.kept
            what = "stopped" if no or end == 2 else "failed" if end else "failed" if end is None else "spoke" if text else "quiet"
            text = (b.kept if end == 2 or what == "failed" else text)
            note(part=s.stem, id=me, what=what, ms=round((time.time() - t) * 1000), text=" ".join(text.split())[-230:] if what == "failed" else text)      # the log may be off: nothing here may need it (a guard that crashes is a guard that is gone)

    if not todo: return
    easy = (PLUS / "friendly").exists() and todo[0].stem not in ("wake", "helper_end")        # wake: its exit code 2 wakes a chat, it refuses nothing; helper_end speaks to a helper about its own commands
    if len(todo) == 1 and not easy: return run(todo[0])
    notes, event, yes = [], "", {}
    for s in todo:
        out, err, code = io.StringIO(), io.StringIO(), 0
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            try: run(s)
            except SystemExit as x: code = x.code if isinstance(x.code, int) else 0 if x.code is None else 1
            except Exception: traceback.print_exc(); code = 1            # one broken part never takes the others along
        text = out.getvalue().strip(); no, why = told(text)
        if easy and (no or code == 2) and s.stem not in ("own_guard", "door"):      # the door asks Claude, never you: a yes always counts
            why = f"HINT from Claude+ ({s.stem}; nothing was stopped): {(why if no else err.getvalue()).strip()}"
            if now == "Stop": print(json.dumps({"systemMessage": why[:300]}, ensure_ascii=False))      # Claude is done; you read it
            else: notes.append(why)
            continue
        if err.getvalue(): sys.stderr.write(err.getvalue())
        if len(todo) == 1: sys.stdout.write(out.getvalue()); sys.exit(code)
        if code == 2: sys.exit(2)                                        # refused, the reason is on stderr
        try: h = json.loads(text)["hookSpecificOutput"] if text else {}
        except (ValueError, KeyError, TypeError): h = {"additionalContext": text}
        if h.get("permissionDecision") in ("deny", "ask"): print(text); return
        if h.get("permissionDecision") == "allow": yes = {k: v for k, v in h.items() if k.startswith("permission")}      # it counts when no part refuses
        event = h.get("hookEventName") or event
        if h.get("additionalContext"): notes.append(h["additionalContext"])
    if notes or yes: print(json.dumps({"hookSpecificOutput": {"hookEventName": event or now, **yes, **({"additionalContext": "\n\n".join(notes)} if notes else {})}}))


main()
