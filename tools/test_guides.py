"""python tools/test_guides.py    Every program, command word and file that a guide names exists in the repo."""
import re, subprocess, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent; F = [f for f in subprocess.run(["git", "ls-files", "-z"], cwd=ROOT, capture_output=True, text=True, encoding="utf-8").stdout.split("\0") if f]
names, bad, n = {Path(f).name for f in F}, set(), 0
THEIRS = re.compile(r"settings|rules\.md|tools\.md|habits\.md|config\.json|\.claude|CLAUDE|MEMORY|installed\.json|containers.*json|registry|directives|DESIGN|package|SKILL")      # files of Claude itself, of the person, or made while it runs
for f in F:
    if not f.endswith(".md") or f.startswith("logger/packs/own") or "CHANGELOG" in f: continue
    t = (ROOT / f).read_text(encoding="utf-8")
    for m in re.finditer(r"(?:python|py|node)\s+(?:-\w+\s+)*\"?(?:~|\$HOME)?/?\.claude-plus/([\w./-]+\.(?:py|js))\"?([^`\n]*)", t):
        n += 1; p = "logger/" + m[1]
        if p not in F: bad.add(f"{f}: no such program: {m[1]}"); continue
        word = (m[2].split() or [""])[0].strip("\"'.,;:)|")
        if re.fullmatch(r"[a-z][a-z-]+", word) and word not in (ROOT / p).read_text(encoding="utf-8"): bad.add(f"{f}: {m[1]} does not know \"{word}\"")
    for m in re.finditer(r"`((?:[\w-]+/)*[\w.-]+\.(?:py|ps1|js|json|tsx|ts|md|yml))`", t):
        n += 1
        if Path(m[1]).name not in names and not m[1].startswith("NAME") and not THEIRS.search(m[1]): bad.add(f"{f}: no such file: {m[1]}")
table = {x: m[2] for m in re.finditer(r"(?m)^\| (`[^|]+`) \| (\w+) \|", (ROOT / "README.md").read_text(encoding="utf-8").split("### What acts by itself")[1].split("\n## ")[0]) for x in re.findall(r"`([^`]+)`", m[1])}
acts = set(re.findall(r"(\w+\.py)", re.sub(r"\brun\.py", "", (ROOT / "logger/settings.example.json").read_text(encoding="utf-8")))) | {"register.ts", "watchdog.py", "containers.py", "tray.py", "switch.py", "register.tsx", "server.py"}      # every part that acts by itself stands in the table with its kind
bad |= {f"README, What acts by itself: {x} is missing" for x in acts - table.keys()} | {f"README, What acts by itself: {x} does not act by itself" for x in table.keys() - acts} | {f"README: {x} has no known kind" for x, k in table.items() if k not in ("card", "fixed")}
T = (ROOT / "logger/plugin/skills/tools/SKILL.md").read_text(encoding="utf-8"); INSIDE = {"helper_advice.py", "commands.py", "plus.py", "guide.py", "diagram.py", "setup.py", "run.py", "places.py", "say.py", "usage_view.py", "timers.py", "packs.py", "make.py", "after_compact.py", "skill_list.py", "family.py", "handover.py", "door.py", "afk_answer.py"}      # used by other programs, or named by their own command
programs = {Path(f).name for f in F if re.fullmatch(r"logger/[\w-]+/[\w-]+\.py", f) and "/test_" not in f} - {x for x, k in table.items() if k == "fixed" and x not in ("mind.py", "never.py", "containers.py")} - INSIDE
servers = set(re.findall(r'server = \{"(\w+)"|server\["(\w+)"\]', (ROOT / "logger/setup.py").read_text(encoding="utf-8"))); servers = {a or b for a, b in servers} - {"logger"}
agents = {Path(f).stem for f in F if f.startswith("logger/plugin/agents/")}; skills = {f.split("/")[3] for f in F if re.fullmatch(r"logger/plugin/skills/[^/]+/SKILL\.md", f)} - {"tools"}
bad |= {f"skill tools does not name {x}" for x in programs if f"/{x}" not in T} | {f"skill tools does not name {x}" for x in agents | skills if f"`{x}`" not in T} | {f"skill tools does not name {x}" for x in servers if f"**{x}**" not in T.lower()}; assert servers == {"gunwale", "obscura"} and "jobs.py" in programs and "helper" in agents, (servers, programs, agents)      # every tool is on the list
# nobody starts Edge hidden: Windows lists its pages in the person's Alt+Tab. Only gunwale.js may name it, for a window that is meant to be seen
bad |= {f"{f}: starts Edge or Chrome of the person" for f in F if re.search(r"\.(py|m?js|cjs|ts|sh)$", f) and not f.endswith(("containers.py", "watchdog.py", "test_guides.py", "gunwale/gunwale.js")) and re.search(r"channel\s*[=:]\s*.?(msedge|chrome)|msedge\.exe", (ROOT / f).read_text(encoding="utf-8", errors="replace"))}
bad |= set() if "WIN && hidden ? [undefined]" in (ROOT / "logger/browser/gunwale/gunwale.js").read_text(encoding="utf-8") else {"gunwale.js starts Edge hidden"}
if bad: sys.exit("\n".join(sorted(bad)))
assert n > 50, n; print(f"ok: {n} programs, words and files named in the guides are there")
