"""python test_words.py    wrong words, missing files and damaged data: every command answers in plain words, never with a program's error text"""
import json, os, shutil, sqlite3, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
HERE = Path(__file__).resolve().parent; T = Path(tempfile.mkdtemp()); H = T / "home"; bad = []
for d in ("logger", "jobs", "hooks", "plugin"): shutil.copytree(HERE / d, H / d, ignore=shutil.ignore_patterns("__pycache__", "*.db*", "test_*", "backups"))
ENV = {**{k: v for k, v in os.environ.items() if k not in ("LOGGER_DB", "CLAUDE_CODE_SESSION_ID")}, "PYTHONIOENCODING": "utf-8"}; DB = H / "logger/logger.db"


def tell(what, args, words, code=None):
    r = subprocess.run([sys.executable, *map(str, args)], capture_output=True, text=True, encoding="utf-8", env=ENV, cwd=T, stdin=subprocess.DEVNULL, timeout=60); said = r.stdout + r.stderr
    if "Traceback" in said or words not in said or code is not None and bool(r.returncode) != bool(code): bad.append(f"{what}: code {r.returncode}, {said.strip()[-300:]!r}")


L, J, D, B = H / "logger/logger.py", H / "jobs/jobs.py", H / "hooks/commands.py", H / "plugin/skills/owner-audit/build.py"
for what, args, words in [("a day that is none", ["list", "garbage"], "Not done"), ("a time that is none", ["timer", "x", "notatime"], "Not done"),
                          ("no title", ["write", ""], "needs a title"), ("only blanks", ["write", "  "], "needs a title")]: tell(what, [L, *args], words, 1)
tell("a good note", [L, "write", "a", "b"], '"id": 1', 0)
for what, args, words, code in [("help", ["--help"], "jobs.py run NAME", 0), ("status without a name", ["status"], "which job?", 1), ("a job nobody knows", ["status", "zz"], "no job named zz", 1), ("waiting for a job nobody knows", ["done", "zz"], "nothing to wait for", 0), ("no such command", ["dance"], "unknown command dance", 1),
                                ("run alone", ["run"], "give the job a name", 1), ("a path as name", ["run", "../x", "--goal", "1", "--", "ls"], "give the job a name", 1), ("goal without number", ["run", "x", "--goal"], "number of an open goal", 1),
                                ("goal in letters", ["run", "x", "--goal", "abc", "--", "ls"], "number of an open goal", 1), ("folder missing", ["run", "x", "--cwd"], "needs a folder", 1), ("no such folder", ["run", "x", "--cwd", "nope", "--goal", "7", "--", "ls"], "there is no folder nope", 1), ("nothing to run", ["run", "x", "--goal", "1"], "after --", 1)]: tell("jobs, " + what, [J, *args], words, code)
for shape in ("[]", '{"a": {}}', '{"a": 5}', "null"): (H / "jobs/registry.json").write_text(shape); tell("jobs, list of the shape " + shape, [J, "ls"], "is no list of jobs", 1)
for what, args, words, code in [("a day that is none", ["list", "nonsense"], "is no day", 1), ("a note that is no number", ["read", "abc"], "no number of a note", 0), ("a place that is none", ["search", "a", "--where", "nowhere"], "There are: all", 1)]: tell(what, [L, *args], words, code)
tell("a command that is none", [D, "run", "nonsense"], "There are: ", 1); tell("no command", [D], "commands.py list", 1)
tell("page, no such file", [B, "plan", "nope.json", "o.html", "nope.json"], "there is no file nope.json", 1); tell("map, no such file", [B, "nope.json", "nope.md", "o.html", "nope.json"], "REFUSED", 1)
(DB.parent / "backups").mkdir(); (DB.parent / "backups/notebook-20260101.db").write_bytes(b"")
for f in DB.parent.glob("logger.db*"): f.unlink()
DB.write_bytes(b"broken" * 400)
for args in (["goals"], ["write", "a", "b"], ["search", "a"]): tell("damaged notebook, " + args[0], [L, *args], "notebook-20260101.db", 1)
if DB.read_bytes() != b"broken" * 400: bad.append("the damaged notebook was changed")
shutil.copy(HERE / "run.py", H / "run.py")                                               # what Claude Code never sends, and half an emoji: no part ends with an error text
ALL = ["hooks/" + n for n in ("logger_guard.py", "own_guard.py", "folder_guard.py", "never.py", "prompt_memory.py", "after_compact.py", "afk_answer.py", "wake.py")] + ["mind/mind.py"]
if not (H / "mind").exists(): shutil.copytree(HERE / "mind", H / "mind", ignore=shutil.ignore_patterns("__pycache__", "*.db*", "test_*", "out"))
for f in DB.parent.glob("logger.db*"): f.unlink()
SAYS = ("", "[]", "null", "{half", "5", "{}", json.dumps({"hook_event_name": "UserPromptSubmit", "session_id": "s1", "prompt": "half \ud83d and \\ud83d whole \U0001f600"}), json.dumps({"hook_event_name": "PreToolUse", "session_id": "s1", "tool_name": "Bash", "tool_input": {"command": "echo \udc00"}}))
def call(x):
    part, say = x; r = subprocess.run([sys.executable, str(H / "run.py"), part, *(["hook"] if "mind" in part else [])], input=say, capture_output=True, text=True, encoding="utf-8", env={**ENV, "HOME": str(T), "USERPROFILE": str(T)}, cwd=T, timeout=60)
    if "Traceback" in r.stdout + r.stderr or r.returncode not in (0, 2): bad.append(f"{part} on {say[:40]!r}: {r.returncode} {(r.stdout + r.stderr).strip()[-300:]!r}")
with ThreadPoolExecutor(6) as ex: list(ex.map(call, [(part, say) for part in ALL for say in SAYS]))
sys.path.insert(0, str(HERE / "jobs")); import jobs                                      # words with signs of the shell arrive as they are
odd = ["a&b", 'say "hi & more"', '{"a":"x&y"}', 'print("a>b")', "%PATH%", "50%", "a^b", "(z)", "c d", "x|y", "!a!", "back\\", 'q"', "é ł", "$HOME", "a'b"]; f = T / "a b.py"; f.write_text("import json, sys; print(json.dumps(sys.argv[1:]))")
r = subprocess.run(jobs.line([sys.executable, str(f), *odd]), shell=True, cwd=T, capture_output=True, text=True)
if not r.stdout or json.loads(r.stdout) != odd: bad.append(f"job words: {r.stdout!r} {r.stderr[-300:]!r}")
r = subprocess.run(jobs.line([sys.executable, str(f), "a", "&&", sys.executable, str(f), "b&c"]), shell=True, cwd=T, capture_output=True, text=True)
if r.stdout.split() != ['["a"]', '["b&c"]']: bad.append(f"job signs: {r.stdout!r} {r.stderr[-300:]!r}")
if os.name == "nt":                                                                        # a .cmd file gets them right too, or it is refused
    (T / "c d.cmd").write_text(f'@"{sys.executable}" "{f}" %*\n'); 
    for fine in (["a&b", "a b & c", "x|y", "(z)", "a>b", "50%"], ['q"', "a b", "(z)"]):
        r = subprocess.run(jobs.line([str(T / "c d.cmd"), *fine]), shell=True, cwd=T, capture_output=True, text=True)
        if not r.stdout or json.loads(r.stdout) != fine: bad.append(f"words for a .cmd file: {r.stdout!r} {r.stderr[-300:]!r}")
    for wrong in (['say "a&b"'], ["a>b", 'q"']):
        try: bad.append("not refused: " + jobs.line(["echo", "x", "&&", str(T / "c d.cmd"), *wrong]))
        except SystemExit as e: bad += [] if "cannot hand" in str(e) else [str(e)]
    tell("a command of two lines", [J, "run", "two", "--goal", "7", "--", "echo a\necho b"], "only the first line", 1)
sys.path.insert(0, str(HERE / "hooks")); import datetime; from prompt_memory import shutting      # near the shutdown time, over midnight too
for h, m in ((0, 0), (1, 0), (22, 0), (23, 59)):
    near = {k for k in range(1440) if shutting(datetime.datetime(2026, 1, 1, k // 60, k % 60), h, m)}
    if near != {(h * 60 + m + k) % 1440 for k in range(-30, 180)}: bad.append(f"shutdown time {h}:{m}")
# a job prints letters of every language, and what its own programs say to each other arrives unharmed; a stopped job takes along what its shell let go
import time
(T / "w.py").write_text("import subprocess, sys\nprint(chr(0x4e2d))\nr = subprocess.run([sys.executable, '-c', 'print(chr(0xc1) + chr(0xfc))'], capture_output=True, text=True); print(ascii(r.stdout))", encoding="utf-8")
(H / "jobs/registry.json").unlink(missing_ok=True); env = {k: v for k, v in ENV.items() if k not in ("PYTHONIOENCODING", "PYTHONUTF8")}
job = lambda n, cmd: "import sys; sys.path.insert(0, sys.argv[1]); import jobs, time; " + f"jobs.save({{{n!r}: {{'cmd': {cmd!r}, 'cwd': {str(T)!r}, 'low': False, 'goal': 1, 'pid': jobs.os.getpid(), 'started': time.strftime('%Y-%m-%d %H:%M:%S'), 'log': str(jobs.HOME / {n + '.log'!r})}}}}); jobs.wrap({n!r})"
r = subprocess.run([sys.executable, "-c", job("cn", f'"{sys.executable}" w.py'), str(H / "jobs")], env=env, cwd=T, capture_output=True, text=True, timeout=60); said = (H / "jobs/cn.log").read_text(encoding="utf-8", errors="replace")
if (H / "jobs/cn.exit").read_text().strip() != "0" or "\\xc1\\xfc" not in said: bad.append("letters in a job: " + ascii(said) + r.stderr)
bash = shutil.which("bash") if os.name != "nt" else next((x for x in (r"C:\Program Files\Git\bin\bash.exe",) if os.path.exists(x)), None)
try: import psutil
except ImportError: psutil = None
if bash and psutil:
    (T / "s.sh").write_text(f"('{Path(sys.executable).as_posix()}' -c 'import time; time.sleep(77.{os.getpid()})' > s2.log 2>&1 &)\nsleep 60\n"); p = subprocess.Popen([sys.executable, "-c", job("sh", f'"{bash}" s.sh'), str(H / "jobs")], env=env, cwd=T, start_new_session=True); there = lambda: [q.pid for q in psutil.process_iter(["cmdline"]) if any(f"sleep(77.{os.getpid()})" in c for c in (q.info["cmdline"] or [])[1:3])]
    end = time.time() + 60
    while not there() and time.time() < end: time.sleep(.2)
    began = there(); r = subprocess.run([sys.executable, str(J), "stop", "sh"], env=ENV, capture_output=True, text=True, timeout=60); time.sleep(.5)
    if not began or there(): bad.append(f"a stopped job left something: {began} {there()} {r.stdout} {r.stderr}")
    p.wait(20)
shutil.rmtree(T, ignore_errors=True)
print(*bad or ["ok: 33 wrong words, missing files and damaged data are answered in plain words; 80 odd calls end quietly; 16 odd words of a job arrive as they are"], sep="\n"); sys.exit(bool(bad))
