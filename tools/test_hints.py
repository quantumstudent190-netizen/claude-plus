"""python tools/test_hints.py    Linux and macOS: a hint to run one of our programs names the Python that is there, every other text stays as it is"""
import sys
from pathlib import Path
F = Path(__file__).resolve().parent.parent / "logger/run.py"; s = F.read_text(encoding="utf-8"); ns = {"__file__": str(F)}; exec(s[:s.index("class Both")], ns)
fix, P, X = ns["right_python"], ns["PLUS"].as_posix(), Path(sys.executable).as_posix()
for t, ours in (("run `python ~/.claude-plus/jobs/jobs.py ls`", 1), (f'python -u "{P}/a.py"', 1), (f'\\"python \\"{P}/a.py', 1), ("python3 ~/.claude-plus/x", 1), ("python my.py", 0), ("use python here", 0)):
    assert (X in fix(t, True)) == bool(ours), (t, fix(t, True)); assert fix(t, False) == t
print("ok: only our own programs get the right name")
