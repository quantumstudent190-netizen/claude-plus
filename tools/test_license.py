"""python test_license.py    one license text in every part, and no place that still calls Claude+ itself MIT or open source"""
import re, subprocess
from pathlib import Path
R = Path(__file__).resolve().parent.parent; read = lambda p: (R / p).read_text(encoding="utf-8")
one = read("LICENSE"); assert one.startswith("Claude+ License 1.0") and all(read(f"{d}/LICENSE") == one for d in ("logger", "switcher"))
files = [f for f in subprocess.run(["git", "ls-files"], cwd=R, capture_output=True, text=True, check=True).stdout.splitlines() if f.endswith("plugin.json") or f == "logger/setup.py"]
said = [(f, x) for f in files for x in re.findall(r'"license": "([^"]*)"', read(f))]; assert len(said) >= 4 and {x for _, x in said} == {"LicenseRef-Claude-Plus-1.0"}, said
for f in ("README.md", "logger/README.md", "switcher/README.md"):
    for n, l in enumerate(read(f).splitlines(), 1): assert not re.search(r"open[- ]source|\bMIT\b", l, re.I) or "makers" in l, f"{f}:{n}: {l[:120]}"      # the makers of other skills keep theirs
print("ok: one license everywhere")
