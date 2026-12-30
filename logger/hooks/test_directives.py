"""python test_directives.py    every directive says when, what and why; what it names is there; every chat gets it at its start, and your own lines stay"""
import json, os, re, shutil, subprocess, sys, tempfile
from pathlib import Path
H = Path(__file__).resolve().parent; L = H.parent; text = (H / "claude-plus.md").read_text(encoding="utf-8")
rows = [[c.strip() for c in l.strip("|").split("|")] for l in text.splitlines() if l.startswith("|")][2:]
assert len(rows) >= 12 and all(len(r) == 3 and all(len(c) > 5 for c in r) for r in rows), [r for r in rows if len(r) != 3]
assert len({r[0] for r in rows}) == len(rows) and any("get better" in r[0] for r in rows) and len(text) < 6000
there = {"command", "finish"} | {p.name for p in (L / "plugin/skills").iterdir()} | {p.stem for p in (L / "plugin/agents").glob("*.md")}
for n in re.findall(r"`([a-z]+(?:-[a-z]+)*)`", text): assert n in there, f"no skill or helper {n}"
for f in re.findall(r"~/\.claude-plus/([\w/.-]+\.py)", text) + ["jobs/jobs.py", "logger/logger.py"]: assert (L / f).is_file(), f
assert '"round"' in (L / "improve/issues.py").read_text(encoding="utf-8") and '"learned"' in (L / "improve/issues.py").read_text(encoding="utf-8")

T = Path(tempfile.mkdtemp()).resolve() / ".claude-plus"; (T / "hooks").mkdir(parents=True)
for f in ("after_compact.py", "claude-plus.md", "directives.md", "skill_list.py"): shutil.copy(H / f, T / "hooks" / f)
def says(source, *a): return subprocess.run([sys.executable, str(T / "hooks/after_compact.py"), *a], input=json.dumps({"source": source}), capture_output=True, text=True, encoding="utf-8", env={**os.environ, "PYTHONIOENCODING": "utf-8", "HOME": str(T.parent), "USERPROFILE": str(T.parent)}).stdout
for source in ("startup", "resume", "compact", "clear"): s = says(source); assert all(r[2] in s for r in rows) and "Mid-task" not in s and "~/.claude-plus/improve" not in s and f'python "{T.as_posix()}/improve/issues.py" round' in s, (source, s)
old = "Test by code, with edge and failure cases. Never fake a result. Never print, send or commit secrets."
(T / "hooks/directives.md").write_text(f"## SKILLS\n- mine\n## MID\n- {old}\n- my line\n", encoding="utf-8"); s = says("startup"); assert s.count(old) == 1 and "- mine" in s and "- my line" in s, s
(T / "hooks/claude-plus.md").unlink(); s = says("startup"); assert old in s and "- my line" in s, s                      # without our file yours still counts
(T.parent / ".claude/claude-plus").mkdir(parents=True); (T.parent / ".claude/claude-plus/habits.md").write_text("- always answer in German", encoding="utf-8"); assert all("always answer in German" in says(x, "theirs") for x in ("startup", "compact"))      # a wish holds from the first word of the next chat
(T.parent / ".claude/claude-plus/rules.md").write_text("- RULE one\n" + "- a long rule of theirs\n" * 600, encoding="utf-8"); (T / "hooks/directives.md").write_text("## SKILLS\n" + "- mine too\n" * 900 + "## MID\n", encoding="utf-8"); shutil.copy(H / "claude-plus.md", T / "hooks")
for a in ((), ("theirs",)): s = says("compact", *a); assert len(s) < 9900 and "(cut here: " in s and not re.search(r"cut here.*claude-plus.hooks", s), (a, len(s))      # over 10,000 letters Claude Code would hide it
assert all(r[2] in says("compact") for r in rows) and "RULE one" in says("compact", "theirs")
shutil.rmtree(T.parent, ignore_errors=True); print(f"ok: {len(rows)} directives, each with its when, what and why; every chat gets them, your own lines stay")
