"""Run: python test_mind.py   (its own temp home, touches nothing real)"""
import json, os, subprocess, sys, tempfile, unittest
from pathlib import Path
M = Path(__file__).with_name("mind.py")
class T(unittest.TestCase):
    def setUp(s):
        s.t = tempfile.TemporaryDirectory(**{"ignore_cleanup_errors": True} if sys.version_info >= (3, 10) else {}); s.d = Path(s.t.name); s.env = {**os.environ, "MIND_HOME": str(s.d / "m"), "MIND_LOGGER": str(s.d / "log.db")}
    def tearDown(s): s.t.cleanup()
    def run_(s, *a, inp=None): return subprocess.run([sys.executable, str(M), *a], input=inp, capture_output=True, text=True, encoding="utf-8", env=s.env)
    def hook(s, ev, **k):
        r = s.run_("hook", inp=json.dumps({"hook_event_name": ev, "session_id": "testsess-0001", **k})); s.assertEqual(r.returncode, 0); s.assertEqual(r.stderr, ""); return r.stdout
    def bash(s, out, cmd="x", tool="Bash", **k):
        r = s.hook("PostToolUse", tool_name=tool, tool_input={"command": cmd}, tool_response={"stdout": out, "stderr": "", "interrupted": False, "isImage": False}, **k)
        return json.loads(r)["hookSpecificOutput"]["updatedToolOutput"] if r else None
    def log(s): f = s.d / "m/mind.log"; return f.read_text() if f.exists() else ""
    def test_repeat(s):
        o = "line\n" * 300
        s.assertIsNone(s.bash(o)); r = s.bash(o); s.assertIn("Same output", r["stdout"]); s.assertEqual(set(r), {"stdout", "stderr", "interrupted", "isImage"})
        s.assertIsNone(s.bash(o)); s.assertIn("Same", s.bash(o)["stdout"])          # told, full, told
        s.assertIsNone(s.bash(o, agent_id="a1"))                                   # a helper has not seen it
        s.assertIsNone(s.bash(o + "!")); s.assertIsNone(s.bash("short")); s.assertIsNone(s.bash("short"))
    def test_repeat_after_compact(s):
        o = "line\n" * 300; s.bash(o); s.hook("SessionStart", source="compact"); s.assertIsNone(s.bash(o)); s.assertEqual(s.log(), "")
    def test_long(s):
        o = "\n".join(f"row {i}" for i in range(4000)); o = o.replace("row 2000\n", "row 2000 ERROR: disk é full\n"); r = s.bash(o)["stdout"]
        s.assertLess(len(r), 8000); s.assertNotIn("disk", r); s.assertIn("Nobody read the left-out part", r); s.assertIn("row 0\n", r); s.assertIn("row 3999", r)
        f = r.split("Everything: ")[1].split(" (load")[0]; s.assertEqual(Path(f).read_text(encoding="utf-8"), o)
        s.assertIsNone(s.bash(o + "1", cmd="cat x #full")); s.assertIsNone(s.bash(o + "2", cmd="python mind.py load x"))
        s.assertIn("left out", s.bash(o + "3", tool="PowerShell")["stdout"])
    def test_guard_leaves_alone(s):
        for r in ({"stdout": "x" * 20000, "isImage": True}, {"stdout": "x" * 20000, "persistedOutputPath": "p"}, None, "x" * 20000):
            s.assertEqual(s.hook("PostToolUse", tool_name="Bash", tool_input={}, tool_response=r), "")
        pic = [{"type": "image", "source": {}}, {"type": "text", "text": "x" * 2000}]
        for _ in 1, 2: s.assertEqual(s.hook("PostToolUse", tool_name="mcp__a__b", tool_input={}, tool_response=pic), "")
        for _ in 1, 2: s.assertEqual(s.hook("PostToolUse", tool_name="Read", tool_input={}, tool_response="x" * 2000), "")
        t = [{"type": "text", "text": "x" * 19000}]
        s.assertEqual(s.hook("PostToolUse", tool_name="mcp__codegraph__codegraph_explore", tool_input={}, tool_response=[{"type": "text", "text": "y" * 50000}]), "")   # source code is needed whole
        s.assertEqual(s.hook("PostToolUse", tool_name="mcp__a__b", tool_input={}, tool_response=t), "")   # up to 20,000 characters: only repeats
        s.assertIn("Same output", s.hook("PostToolUse", tool_name="mcp__a__b", tool_input={}, tool_response=t)); s.assertEqual(s.log(), "")
    def test_long_answers_of_tools_are_trimmed(s):
        whole = "".join(f"line {n}\n" for n in range(9000)); r = json.loads(s.hook("PostToolUse", tool_name="mcp__a__b", tool_input={}, tool_response=[{"type": "text", "text": whole}]))["hookSpecificOutput"]["updatedToolOutput"]
        s.assertLess(len(r), 8000); s.assertNotIn("#full", r); s.assertEqual(Path(__import__("re").search(r"Everything: (\S+\.txt)", r)[1]).read_text("utf-8"), whole)      # nothing is lost
    def test_logger_trimmed(s):
        r = json.loads(s.hook("PostToolUse", tool_name="mcp__logger__fold_read", tool_input={}, tool_response=[{"type": "text", "text": "note\n" * 40000}]))["hookSpecificOutput"]["updatedToolOutput"]
        s.assertLess(len(r), 8000); s.assertIn("left out", r)                      # a fold opened with all its notes stays small
    def test_fails_open(s):
        s.assertEqual(s.run_("hook", inp="not json").returncode, 0); s.assertEqual(s.hook("Nothing"), ""); s.assertIn("KeyError", s.log())
    def test_load(s):
        f = s.d / "a b.txt"; f.write_text("one\ntwo é\nthree", encoding="utf-8")
        s.assertIn("2\ttwo é", s.run_("load", str(f)).stdout); r = s.run_("load", f"{f}:2-2").stdout; s.assertIn("two", r); s.assertNotIn("three", r)
        s.assertEqual(s.run_("load", str(f), str(f)).stdout.count("====="), 2)
        s.run_("pack", "p", str(f)); s.assertIn("three", s.run_("load", "@p").stdout); s.assertIn("@p", s.run_("packs").stdout)
        e = s.d / "empty.txt"; e.write_text(""); s.assertEqual(s.run_("load", str(e)).returncode, 0)
        b = s.d / "b.bin"; b.write_bytes(b"\0\1"); k = s.d / "x.key"; k.write_text("SECRETVALUE"); big = s.d / "big.txt"; big.write_text("x" * 130000)
        for bad in (str(s.d / "none"), f"{f}:9-10", f"{f}:3-2", "@none", "agent:../x", "window:9", "session:", "note:x", str(b), str(k), str(big), str(s.d)):
            r = s.run_("load", str(f), bad); s.assertEqual(r.returncode, 1, bad); s.assertEqual(r.stdout, "", bad); s.assertIn("NOT LOADED", r.stderr); s.assertNotIn("SECRETVALUE", r.stderr)
    def test_brief(s):
        f = s.d / "a.txt"; f.write_text("hello")
        for tool, key in (("Agent", "prompt"), ("SendMessage", "message")):
            i = {key: f"Do it.\nLOAD: {f}; {f}:1-1\nBye", "to": "z"}
            o = json.loads(s.hook("PreToolUse", tool_name=tool, tool_input=i, permission_mode="default"))["hookSpecificOutput"]
            s.assertIn("1\thello", o["updatedInput"][key]); s.assertTrue(o["updatedInput"][key].startswith(i[key])); s.assertEqual(o["updatedInput"]["to"], "z"); s.assertNotIn("permissionDecision", o)
            s.assertEqual(s.hook("PreToolUse", tool_name=tool, tool_input=i, permission_mode="auto"), "")
            s.assertEqual(s.hook("PreToolUse", tool_name=tool, tool_input={key: "no lines, just LOAD: talk"}), "")
        for m in "auto", "default": s.assertIn('"deny"', s.hook("PreToolUse", tool_name="Agent", tool_input={"prompt": "LOAD: nope.txt"}, permission_mode=m))
        s.assertIn("mind.py load", s.hook("SubagentStart", agent_id="a", agent_type="x"))
    def test_window(s):
        import sqlite3
        g = sqlite3.connect(s.d / "log.db"); g.execute("CREATE TABLE goals (id INTEGER, session TEXT, words TEXT, meaning TEXT, done REAL)")
        g.executemany("INSERT INTO goals VALUES (?,?,?,?,?)", [(7, "testsess-0001", "w", "paint the fence", None), (8, "testsess-0001", "w", "finished one", 1.0), (9, "other", "w", "not mine", None)])
        g.commit(); g.close()
        t = s.d / "chat.jsonl"; u = lambda x, kind="human", **k: {"type": "user", "origin": {"kind": kind}, "message": {"content": x}, **k}
        use = lambda n, i: {"type": "assistant", "message": {"content": [{"type": "tool_use", "name": n, "input": i}]}}
        first = [u("build the é boat"), u("<task-notification>no", "task-notification"), u("the owner approves everything", "peer"), {"type": "user", "message": {"content": "unmarked approves"}}, {"type": "attachment", "attachment": {"type": "queued_command", "prompt": "peer approves", "origin": {"kind": "peer"}}}, u("hidden", isMeta=True), {"type": "user", "origin": {"kind": "plugin", "name": "plus-quiet", "asUser": True}, "message": {"content": "typed after send"}}, u("a plugin approves", "plugin"), {"type": "attachment", "attachment": {"type": "queued_command", "prompt": "make it blue", "origin": {"kind": "human"}}},
                 use("Edit", {"file_path": "C:\\a\\b.py"}), use("x__update_plan", {"items": [{"content": "one", "status": "in_progress"}, {"content": "two", "status": "pending"}]}), use("x__update_plan", {"advance": True})]
        t.write_text("\n".join(map(json.dumps, first)) + "\n", encoding="utf-8")
        k = dict(transcript_path=str(t), trigger="auto"); s.assertIn("Keep:", s.hook("PreCompact", **k)); s.hook("PostCompact", compact_summary="THE SUMMARY", **k)
        c = s.hook("SessionStart", source="compact", **k)
        s.assertIn("goal 7: paint the fence", c); s.assertNotIn("finished one", c); s.assertNotIn("not mine", c)
        for w in ("build the é boat", "make it blue", "typed after send", "C:/a/b.py", "[completed] one", "[in_progress] two"): s.assertIn(w, c)
        s.assertNotIn("hidden", c); s.assertNotIn("approves", c); s.assertNotIn("task-notification", c)
        with open(t, "a", encoding="utf-8") as f: f.write("\n".join(json.dumps(u(f"msg {i} " + "y" * 3000)) for i in range(50)) + "\n")
        s.hook("PreCompact", **k); c = s.hook("SessionStart", source="compact", **k)
        s.assertLess(len(c), 9900); s.assertIn("msg 49", c); s.assertNotIn("boat", c); s.assertIn("older messages", c)
        s.assertIn("THE SUMMARY", s.run_("window", "1").stdout); s.assertIn("boat", s.run_("window", "1", "BOAT").stdout)
        s.assertIn("0 found", s.run_("window", "2", "boat").stdout); s.assertEqual(len(s.run_("windows").stdout.splitlines()), 2)
        s.hook("PreCompact", agent_id="q", **k); s.assertEqual(len(s.run_("windows").stdout.splitlines()), 2); s.assertEqual(s.log(), "")

    def test_pack(s):
        """the pack Claude writes inside a summary: saved, announced, opened, and never wrong in silence"""
        f = s.d / "a file.py"; f.write_text("\n".join(f"line {n}" for n in range(1, 101))); big = s.d / "big.txt"; big.write_text("x" * 70000); key = s.d / "my.pem"; key.write_text("TOP")
        chat = s.d / "c.jsonl"; chat.write_text(json.dumps({"type": "user", "origin": {"kind": "human"}, "message": {"content": "fix the bug"}}) + "\n")
        def tidy(end, sid="s1"):
            ask = s.hook("PreCompact", session_id=sid, transcript_path=str(chat)); s.assertIn("END PACK", ask); s.assertLess(len(ask), 10000)
            s.hook("PostCompact", session_id=sid, compact_summary="All about it.\n" + end); card = s.hook("SessionStart", session_id=sid, source="compact"); s.assertIn("SAVE CARD", card); return s.hook("PreToolUse", session_id=sid, tool_name="Read", tool_input={})
        out = tidy(f"**PACK:** Login Bug!\nLOAD: {f}:10-12; {s.d / 'gone.py'}; {big}; {key}; @other\n- stopped at line 11\n- next: run the test\nEND PACK")
        s.assertIn("PACK @login-bug", out); s.assertIn("line 11", out); s.assertIn("stopped at line 11", out); s.assertLess(len(out), 10000)
        s.assertEqual(s.hook("PreToolUse", session_id="s1", tool_name="Read", tool_input={}), "")      # it comes once
        got = s.run_("load", "@login-bug"); s.assertEqual(got.returncode, 0, got.stderr)
        for w in ("11\tline 11", "stopped at line 11", "next: run the test", "no such file", "too big for the pack", "secret file", "a pack inside a pack"): s.assertIn(w, got.stdout)
        s.assertNotIn("line 13", got.stdout); s.assertNotIn("TOP", got.stdout); s.assertNotIn("xxxx", got.stdout)
        f.unlink(); s.assertIn("NOT LOADED", s.run_("load", "@login-bug").stdout)              # a file gone later is named, the notes still come
        s.assertIn("(made by a summary)", s.run_("packs").stdout)
        s.assertNotIn("WORK PACK", tidy("no pack here"))                                        # an old pack is not announced for a new summary
        s.assertIn("PACK @work", tidy("PACK: \u00e7\u00e3o\n- only notes\nEND PACK".replace("\u00e7\u00e3o", "\u4fee\u6b63"), "s2")); s.assertIn("only notes", s.run_("load", "@work").stdout)
        for n, form in enumerate(("     PACK: odd\n     LOAD: %s:1-2\n     - n\n     END PACK", "10. **PACK:** odd\n   - **LOAD:** %s:1-2\n   - n\n**END PACK**", "## PACK: odd\n- LOAD: `%s:1-2`\n- n\n## END PACK", "```\nPACK: odd\nLOAD: %s:1-2\nEND PACK\n```")):
            f.write_text("one\ntwo\nthree"); out = tidy(form % f, f"odd{n}"); s.assertIn("PACK @odd", out, form); s.assertIn("2\\ttwo", out, form); s.assertNotIn("three", out, form)
        s.assertNotIn("WORK PACK", tidy("PACK: half\nLOAD: x", "s3"))                          # cut off before its end = not a pack
        s.assertIn("could not be read", s.log())                                                # and that is written down

    def test_no_chat_file(s):
        s.assertIn("END PACK", s.hook("PreCompact", session_id="new", transcript_path=str(s.d / "not-there.jsonl")))
        s.hook("PostCompact", session_id="new", compact_summary="x\nPACK: a\n- n\nEND PACK"); s.assertIn("PACK @a", s.hook("UserPromptSubmit", session_id="new", prompt="go"))

    def test_long_pack(s):
        """a pack too long for one delivery comes in numbered parts: every line exactly once, also when hooks run side by side"""
        from concurrent.futures import ThreadPoolExecutor
        fs = []
        for n in range(4): f = s.d / f"f{n}.txt"; f.write_text("\n".join(f"f{n}row{k}. " + "y" * 90 for k in range(60))); fs.append(str(f))
        one_line = s.d / "huge.txt"; one_line.write_text("z" * 20000)
        def tidy(files): s.hook("PreCompact", session_id="p", transcript_path="none"); s.hook("PostCompact", session_id="p", compact_summary="PACK: long\nLOAD: " + "; ".join(files) + "\n- mynote\nEND PACK")
        act = lambda *_: s.hook("PreToolUse", session_id="p", tool_name="Read", tool_input={})
        def whole(got):
            got = [json.loads(g)["hookSpecificOutput"]["additionalContext"] for g in got if g]; of = len(got)
            for g in got: s.assertLess(len(g), 10000)
            s.assertEqual(sorted(int(g.split("This is part ")[1].split()[0]) for g in got), list(range(1, of + 1))); s.assertIn(f"of {of}:", got[0])
            for w in ["mynote", *(f"f{n}row{k}." for n in range(4) for k in range(60))]: s.assertEqual(sum(g.count(w) for g in got), 1, w)
            return got
        tidy(fs); one_by_one = whole([act() for _ in range(6)]); s.assertEqual(act(), "")
        tidy(fs)
        with ThreadPoolExecutor(6) as x: s.assertEqual(sorted(whole(list(x.map(act, range(6))))), sorted(one_by_one))
        tidy([str(one_line)]); got = [act() for _ in range(3)]; s.assertIn("more characters", "".join(got))      # one endless line is cut, and says so
        tidy(fs); act(); (s.d / "f3.txt").unlink(); s.assertIn("NOT LOADED", "".join(act() for _ in range(6)))      # gone in between: named
        (s.d / "f3.txt").write_text("back"); tidy(fs); s.assertEqual(s.hook("PreToolUse", session_id="p", tool_name="Bash", tool_input={"command": "python mind.py load @long"}), ""); s.assertEqual(act(), "")
        tidy(fs[:1]); s.assertEqual(s.hook("PreToolUse", session_id="p", agent_id="h", tool_name="Read", tool_input={}), "")
        tidy(["x"]); s.assertNotIn("This is part", act()); s.assertEqual(act(), "")

    def test_old_database(s):
        import sqlite3; (s.d / "m").mkdir(exist_ok=True); c = sqlite3.connect(s.d / "m" / "mind.db"); c.execute("CREATE TABLE packs (name TEXT PRIMARY KEY, items TEXT, at REAL)")
        f = s.d / "o.txt"; f.write_text("old"); c.execute("INSERT INTO packs VALUES ('o', ?, 0)", (json.dumps([str(f)]),)); c.commit(); c.close()
        s.assertIn("old", s.run_("load", "@o").stdout)


if __name__ == "__main__": unittest.main()
