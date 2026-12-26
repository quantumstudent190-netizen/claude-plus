"""python tools/test_hints.py    Linux and macOS: a hint to run one of our programs names the Python that is there, every other text stays as it is"""
import sys
from pathlib import Path
F = Path(__file__).resolve().parent.parent / "logger/run.py"; s = F.read_text(encoding="utf-8"); ns = {"__file__": str(F)}; exec(s[:s.index("class Both")], ns)
fix, P, X = ns["right_python"], ns["PLUS"].as_posix(), Path(sys.executable).as_posix()
for t, ours in (("run `python ~/.claude-plus/jobs/jobs.py ls`", 1), (f'python -u "{P}/a.py"', 1), (f'\\"python \\"{P}/a.py', 1), ("python3 ~/.claude-plus/x", 1), ('python "$HOME/.claude-plus/x.py"', 1), ("python my.py", 0), ("use python here", 0)):
    assert (X in fix(t, True)) == bool(ours), (t, fix(t, True)); assert fix(t, False) == t
S = Path(__file__).resolve().parent.parent / "logger/setup.py"; s = S.read_text(encoding="utf-8"); i = s.index("def for_this_pc"); s = s[i:s.index("\n\n\n", i)]
for home, q in (("C:/Users/John Smith/.claude-plus", '"'), ("C:/Users/O'Brien/.claude-plus", '"'), ("C:/Users/José/.claude-plus", ""), ("C:/Users/jo/.claude-plus", "")):
    ns = {"re": __import__("re"), "sys": sys, "Path": Path, "PLUS": Path(home), "WINDOWS": True}; exec(s, ns); f = ns["for_this_pc"]
    for t, want in (("`python ~/.claude-plus/jobs/jobs.py ls`", f"`python {q}{home}/jobs/jobs.py{q} ls`"), ('python "$HOME/.claude-plus/mind/mind.py" load', f'python "{home}/mind/mind.py" load'), ("python $HOME/.claude-plus/mind/mind.py load", f"python {q}{home}/mind/mind.py{q} load"), ("(~/.claude-plus/logger/logger.py).", f"({q}{home}/logger/logger.py{q})."), ("no path here", "no path here")): assert f(t) == want, (t, f(t), want)
print("ok: only our own programs get the right name")
