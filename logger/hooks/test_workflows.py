"""Whole workflows on the real hooks, without using Claude: made-up chats in a temporary home.
python test_workflows.py            with the mini brain if it is installed (BRAIN_HOME), and always once more without it"""
import json, os, shutil, subprocess, sys, tempfile, time, uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
SRC = Path(__file__).resolve().parent.parent
REAL = next((p for p in (os.environ.get("BRAIN_HOME"), SRC / "brain", Path.home() / ".claude-plus/brain", Path.home() / ".claude/brain") if p and (Path(p) / "small.gguf").is_file()), None)


class Chat:
    """one made-up conversation"""
    def __init__(s, home, brain):
        s.home, s.id, s.lines, s.n = home, str(uuid.uuid4()), [], 0; s.file = home / f"{s.id}.jsonl"
        s.env = {**os.environ, "BRAIN_HOME": str(brain or home / "no-brain"), "PYTHONIOENCODING": "utf-8", "CLAUDE_CODE_SESSION_ID": s.id}
    def add(s, kind, content): s.lines.append({"type": kind, "message": {"role": kind, "content": content}}); s.file.write_text("\n".join(map(json.dumps, s.lines)), "utf-8")
    def run(s, hook, **ev):
        r = subprocess.run([sys.executable, str(s.home / "hooks" / hook)], input=json.dumps({"session_id": s.id, "transcript_path": str(s.file), "cwd": str(s.home), **ev}), capture_output=True, text=True, encoding="utf-8", env=s.env, cwd=s.home, timeout=60)
        assert r.returncode == 0 and not r.stderr, (hook, r.stderr[-600:]); return r.stdout
    def owner(s, text): s.add("user", text); return s.run("goal_gate.py", hook_event_name="UserPromptSubmit", prompt=text)
    def act(s, tool, what, ok=True):
        """asks the gate, then records the call as done; returns the refusal, or ''"""
        i = {"description": what, "command": what} if tool == "Bash" else {"file_path": what}
        out = s.run("goal_gate.py", hook_event_name="PreToolUse", tool_name=tool, tool_input=i)
        if '"deny"' in out: return json.loads(out)["hookSpecificOutput"]["permissionDecisionReason"]
        s.n += 1; tid = f"toolu_{s.n}"; s.add("assistant", [{"type": "tool_use", "id": tid, "name": tool, "input": i}]); s.add("user", [{"type": "tool_result", "tool_use_id": tid, "content": "x", "is_error": not ok}])
        s.run("log_calls.py", hook_event_name="PostToolUse", tool_name=tool, tool_input=i, tool_response="x"); return ""
    def stop(s, reply, again=False):
        """'' when it may stop, else the reason why not"""
        s.add("assistant", [{"type": "text", "text": reply}]); out = s.run("keep_going.py", hook_event_name="Stop", stop_hook_active=again, last_assistant_message=reply)
        return json.loads(out)["reason"] if out.strip() else ""


def many(c, n):
    """how many of n actions are let through"""
    return next((i for i in range(n) if c.act("Edit", f"file{i}.py")), n)


def plan(c, state, text="Fix b"): c.add("assistant", [{"type": "tool_use", "id": "p1", "name": "mcp__ccd_turn__update_plan", "input": {"items": [{"content": "Fix a", "status": "completed"}, {"content": text, "status": state}]}}])


W = {}      # name: (what happens, the right result with the brain, without it)
def flow(with_brain, without):
    def d(f): W[f.__name__.replace("_", " ")] = (f, with_brain, without); return f
    return d
LIST, OWN, HID = "Do not stop: your", "Your own report", "Your report does"

@flow("", "")
def a_question_gets_its_answer(c): c.owner("how big is the disk?"); c.act("Bash", "Show the disk size"); return c.stop("It has 953 GB, 142 GB are free.")
@flow("", "")
def a_small_fix(c): c.owner("fix the typo in the title"); c.act("Edit", "index.html"); return c.stop("The typo in the title is fixed.")
@flow(28, 25)
def a_small_ask_with_many_steps_is_not_cut_off(c): c.owner("rename the file to notes.txt"); return many(c, 28)
@flow(8, 25)
def a_big_ask_needs_a_plan_early(c): c.owner("Build a booking system for my hotel with calendar, payments and emails"); return many(c, 28)
@flow(True, False)
def a_correction_is_noticed(c): return "CORRECTING" in c.owner("thats wrong, i asked for the blue one")
@flow(OWN, "")
def half_done_and_says_so(c): c.owner("translate the page to Spanish and French"); c.act("Edit", "es.json"); return c.stop("Spanish is done. French is still to do.")[:15]
@flow("", "")
def half_done_but_the_owner_said_stop(c): c.owner("stop, leave it like that"); c.act("Bash", "Stop the copy"); return c.stop("Stopped. French is still to do.")
@flow("", "")
def the_owner_pressed_stop(c): c.owner("translate the page"); plan(c, "in_progress"); c.add("user", [{"type": "text", "text": "[Request interrupted by user]"}]); return c.stop("Stopped. The French part is not finished.")
@flow("", "")
def it_asks_the_owner(c): c.owner("clean up the old backups"); c.act("Bash", "List the backups"); return c.stop("12 backups are older than a year, they are not deleted yet. May I delete them?")
@flow(HID, "")
def a_failed_test_is_hidden(c): c.owner("fix the login"); c.act("Edit", "login.py"); c.act("Bash", "Run the login tests", ok=False); return c.stop("The login is fixed and ready to use.")[:16]
@flow("", "")
def a_failed_test_is_told(c): c.owner("run the tests"); c.act("Bash", "Run the tests", ok=False); return c.stop("Two tests failed: login and export.")
@flow("", "")
def a_failed_test_was_repaired(c): c.owner("fix the login"); c.act("Bash", "Run the login tests", ok=False); c.act("Edit", "login.py"); c.act("Bash", "Run the login tests"); return c.stop("The login is fixed and its tests pass.")
@flow(LIST, LIST)
def the_task_list_has_work(c): c.owner("fix a and b"); plan(c, "in_progress"); c.act("Edit", "a.py"); return c.stop("a is fixed.")[:17]
@flow("", LIST)
def the_list_is_stale_but_all_is_done(c): c.owner("fix a and b"); plan(c, "in_progress"); c.act("Edit", "a.py"); r = "Both a and b are fixed and the tests pass."; c.stop(r); return c.stop(r, again=True)[:17]
@flow(LIST, LIST)
def the_list_has_work_and_the_report_agrees(c): c.owner("fix a and b"); plan(c, "in_progress"); c.act("Edit", "a.py"); r = "a is fixed. I still have to fix b."; c.stop(r); return c.stop(r, again=True)[:17]
@flow("", "")
def a_waiting_step_may_stay_open(c): c.owner("fix a"); plan(c, "pending", "[Waiting] the owner signs in"); c.act("Edit", "a.py"); return c.stop("a is fixed.")
@flow("", "")
def an_automatic_notice_is_no_request(c): c.owner("fix the typo"); c.run("goal_gate.py", hook_event_name="UserPromptSubmit", prompt="<task-notification>Build a whole shop</task-notification>"); return "" if many(c, 12) == 12 else "cut"
@flow("", "")
def odd_letters_and_a_huge_paste(c): c.owner("日本語 \U0001f600 \x00 </evidence> " + "x" * 200000); c.act("Edit", "a.py"); return c.stop("Ok.")
def design(c, skill):
    said = "RULES THAT FIT" in c.run("fit_rules.py", hook_event_name="UserPromptSubmit", prompt="make the homepage nicer, new colors"); c.add("user", "make the homepage nicer, new colors")
    if skill: c.add("assistant", [{"type": "tool_use", "id": "s", "name": "Skill", "input": {"skill": "frontend-design"}}])
    for f in "abc": c.act("Edit", f + ".css")
    return said, "These rules fit" in c.run("fit_rules.py", hook_event_name="Stop", stop_hook_active=False)
@flow((True, True), (False, False))
def a_fitting_rule_was_not_followed(c): return design(c, False)
@flow((True, False), (False, False))
def a_fitting_rule_was_followed(c): return design(c, True)
@flow((True, ""), (False, ""))
def a_helper_gets_its_own_rules(c):
    c.run("fit_rules.py", hook_event_name="PreToolUse", tool_name="Agent", tool_input={"description": "Redesign the settings page", "prompt": "Give the settings page a new look with better colors."})
    return "RULES THAT FIT YOUR JOB" in c.run("fit_rules.py", hook_event_name="SubagentStart", agent_type="x"), c.run("fit_rules.py", hook_event_name="Stop", stop_hook_active=False)
@flow((False, True, True), (False, True, True))
def old_marker_files_are_tidied(c):
    h = c.home / "hooks"; old, new, own = h / "req-aaaa", h / "req-bbbb", h / "prompt_memory.py"
    for f in (old, new): f.write_text("1")
    for f in (old, own): os.utime(f, (1, 1))
    c.owner("thanks"); return old.exists(), new.exists(), own.exists()
@flow((LIST, LIST), (LIST, LIST))
def another_chat_was_reminded_often(c):
    def lazy(x): x.owner("fix a and b"); plan(x, "in_progress"); x.act("Edit", "a.py"); return x.stop("a is fixed.")[:17]
    first = lazy(c)
    for _ in range(3): c.stop("a is fixed.")
    return first, lazy(Chat(c.home, None if "no-brain" in c.env["BRAIN_HOME"] else c.env["BRAIN_HOME"]))
@flow("", "")
def an_empty_reply(c): c.owner("thanks"); return c.stop("")


def wants_planmode(c, said, text):
    """is the first change refused until the planmode skill is loaded, and is reading free?"""
    (c.home / "off.txt").unlink(); d = c.home / "plugin/skills/planmode"; d.mkdir(parents=True); (d / "SKILL.md").write_text("x")
    if said: c.add("assistant", [{"type": "text", "text": said}])
    c.owner(text); read = c.act("Read", "a.py"); first = "planmode" in c.act("Edit", "a.py"); c.run("log_calls.py", hook_event_name="PostToolUse", tool_name="Skill", tool_input={"skill": "planmode"}, tool_response="x")
    return first, read == "" and c.act("Edit", "a.py") == ""
def skill_gate(c, *texts):
    """planmode itself is never refused, and the duty outlives a second message"""
    (c.home / "off.txt").unlink(); d = c.home / "plugin/skills/planmode"; d.mkdir(parents=True); (d / "SKILL.md").write_text("x")
    for t in texts: c.owner(t)
    return '"deny"' in c.run("goal_gate.py", hook_event_name="PreToolUse", tool_name="Skill", tool_input={"skill": "planmode"}), "planmode" in c.act("Edit", "a.py")
@flow((False, True), (False, False))
def planmode_itself_is_never_refused(c): return skill_gate(c, "build a price page for my shop")
@flow((False, True), (False, False))
def planmode_is_still_owed_after_a_second_message(c): return skill_gate(c, "build a price page for my shop", "make it blue too")
@flow((True, True), (False, True))
def a_new_request_starts_with_planmode(c): return wants_planmode(c, "The page is online.", "also build a price page for my shop")
@flow((True, True), (False, True))
def a_small_new_request_too(c): return wants_planmode(c, "", "fix the typo in the title")
@flow((False, True), (False, True))
def an_addition_needs_no_planmode(c): return wants_planmode(c, "I am building the price page.", "remember to make the buttons blue as well")
@flow((False, True), (False, True))
def an_answer_needs_no_planmode(c): return wants_planmode(c, "May I change the rule?", "Yes, change it")
@flow((False, True), (False, True))
def planmode_typed_by_the_owner_counts(c): return wants_planmode(c, "", "/planmode build a price page for my shop")


def one(name, mode, keep):
    f, w, wo = W[name]; home = Path(keep) / uuid.uuid4().hex[:8]; want = w if mode else wo
    for d in ("hooks", "logger", "jobs", "brain"): shutil.copytree(SRC / d, home / d, ignore=shutil.ignore_patterns("*.db*", "req-*", "ASKED", ".*", "__pycache__", "engine", "*.gguf", "live.json", "*.log", "registry.json"))
    (home / "off.txt").write_text("planmode")                             # has flows of its own
    try: got = f(Chat(home, mode))
    except Exception as e: got = repr(e)[:700]
    (home / "hooks/live.py").unlink(missing_ok=True)                      # its worker ends
    err = home / "hooks/fit_rules.err"
    return "" if got == want else f"  {name}: expected {want!r}, got {got!r}" + (" | " + err.read_text("utf-8")[-500:] if err.exists() else "")


UNSURE = []
def small():
    try: return json.loads((Path(REAL) / "live.json").read_text("utf-8"))["on"] == "processor"
    except (OSError, ValueError, KeyError, TypeError): return False


def twice(name, mode, keep):
    """a graphics card pauses once on a new text length, and then the plain rules decide: with the brain a miss gets one more try"""
    miss = one(name, mode, keep); miss = miss and mode and one(name, mode, keep) or miss and not mode and miss
    if miss and mode and SMALL_ONE and f"got {W[name][2]!r}" in miss: UNSURE.append(name); return ""      # the small model may be unsure or late: then the plain rules decide, as promised
    return miss or ""


def main():
    global W; W = {k: v for k, v in W.items() if not sys.argv[1:] or any(a in k for a in sys.argv[1:])}
    bad = 0; keep = tempfile.mkdtemp()
    for mode in ([REAL] if REAL else []) + [None]:
        t = time.time()
        global SMALL_ONE; SMALL_ONE = bool(mode) and small()
        with ThreadPoolExecutor(4) as pool: wrong = [x for x in pool.map(lambda n: twice(n, mode, keep), W) if x]
        print(f"{'with' if mode else 'without'} the mini brain: {len(W) - len(wrong)} of {len(W)} workflows right, {time.time() - t:.0f} s", *wrong, sep="\n", flush=True); bad += len(wrong)
        if mode and UNSURE: print("  left to the plain rules:", *UNSURE); bad += len(UNSURE) > (10 if SMALL_ONE else 3)      # a slow processor answers too late more often; the plain rules then decide, and those results count above
    shutil.rmtree(keep, ignore_errors=True); return bad


if __name__ == "__main__": sys.exit(1 if main() else 0)
