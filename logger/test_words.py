"""python test_words.py    wrong words, missing files and damaged data: every command answers in plain words, never with a program's error text"""
import json, os, shutil, sqlite3, subprocess, sys, tempfile
from pathlib import Path
HERE = Path(__file__).resolve().parent; T = Path(tempfile.mkdtemp()); H = T / "home"; bad = []
for d in ("logger", "jobs", "hooks", "plugin"): shutil.copytree(HERE / d, H / d, ignore=shutil.ignore_patterns("__pycache__", "*.db*", "test_*", "backups"))
ENV = {**{k: v for k, v in os.environ.items() if k not in ("LOGGER_DB", "CLAUDE_CODE_SESSION_ID")}, "PYTHONIOENCODING": "utf-8"}; DB = H / "logger/logger.db"


def tell(what, args, words, code=None):
    r = subprocess.run([sys.executable, *map(str, args)], capture_output=True, text=True, encoding="utf-8", env=ENV, cwd=T, stdin=subprocess.DEVNULL, timeout=60); said = r.stdout + r.stderr
    if "Traceback" in said or words not in said or code is not None and bool(r.returncode) != bool(code): bad.append(f"{what}: code {r.returncode}, {said.strip()[-300:]!r}")


L, J, D, B = H / "logger/logger.py", H / "jobs/jobs.py", H / "hooks/door.py", H / "plugin/skills/owner-audit/build.py"
for what, args, words in [("read a word", ["read", "x"], "Not done"), ("a day that is none", ["list", "garbage"], "Not done"), ("a time that is none", ["timer", "x", "notatime"], "Not done"),
                          ("no title", ["write", ""], "needs a title"), ("only blanks", ["write", "  "], "needs a title")]: tell(what, [L, *args], words, 1)
tell("a good note", [L, "write", "a", "b"], '"id": 1', 0)
for what, args, words, code in [("help", ["--help"], "jobs.py run NAME", 0), ("status without a name", ["status"], "which job?", 1), ("a job nobody knows", ["status", "zz"], "no job named zz", 1), ("waiting for a job nobody knows", ["done", "zz"], "nothing to wait for", 0), ("no such command", ["dance"], "unknown command dance", 1),
                                ("run alone", ["run"], "give the job a name", 1), ("a path as name", ["run", "../x", "--goal", "1", "--", "ls"], "give the job a name", 1), ("goal without number", ["run", "x", "--goal"], "number of an open goal", 1),
                                ("goal in letters", ["run", "x", "--goal", "abc", "--", "ls"], "number of an open goal", 1), ("folder missing", ["run", "x", "--cwd"], "needs a folder", 1), ("no such folder", ["run", "x", "--cwd", "nope", "--goal", "7", "--", "ls"], "there is no folder nope", 1), ("nothing to run", ["run", "x", "--goal", "1"], "after --", 1)]: tell("jobs, " + what, [J, *args], words, code)
for shape in ("[]", '{"a": {}}', '{"a": 5}', "null"): (H / "jobs/registry.json").write_text(shape); tell("jobs, list of the shape " + shape, [J, "ls"], "is no list of jobs", 1)
for x in ("nonsense", "--help", "planmode=maybe"): tell("door, " + x, [D, x], "report=answer", 0)
tell("page, no such file", [B, "plan", "nope.json", "o.html", "nope.json"], "there is no file nope.json", 1); tell("map, no such file", [B, "nope.json", "nope.md", "o.html", "nope.json"], "REFUSED", 1)
(DB.parent / "backups").mkdir(); (DB.parent / "backups/notebook-20260101.db").write_bytes(b"")
for f in DB.parent.glob("logger.db*"): f.unlink()
DB.write_bytes(b"broken" * 400)
for args in (["goals"], ["write", "a", "b"], ["search", "a"]): tell("damaged notebook, " + args[0], [L, *args], "notebook-20260101.db", 1)
if DB.read_bytes() != b"broken" * 400: bad.append("the damaged notebook was changed")
shutil.rmtree(T, ignore_errors=True)
print(*bad or ["ok: 33 wrong words, missing files and damaged data are answered in plain words"], sep="\n"); sys.exit(bool(bad))
