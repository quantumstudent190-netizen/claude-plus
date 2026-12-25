"""python tools/test_parts.py    logger/brain/PARTS.md names every part, and says "uses it" of exactly those that ask the mini brain"""
import re
from pathlib import Path
L = Path(__file__).resolve().parent.parent / "logger"; yes, no = (L / "brain/PARTS.md").read_text(encoding="utf-8").split("## Does not use it"); named = lambda t: set(re.findall(r"`(\w+/(?:\w+\.py)?)`", t))
parts = {f"hooks/{f.name}" for f in (L / "hooks").glob("*.py") if not f.name.startswith("test_")} | {f"{d.name}/" for d in L.iterdir() if d.is_dir() and d.name[0] not in "._" and d.name not in ("hooks", "brain")} | {"switcher/"}
assert named(yes) | named(no) == parts, (named(yes) | named(no)) ^ parts
asks = {p for p in parts if any(re.search(r"^\s*(?:try: )?(?:.*; )?import (?:\w+, )*brain\b|from keep_going import .*\bbrain\b", f.read_text(encoding="utf-8"), re.M) for f in ([L / p] if p.endswith(".py") else (L / p).rglob("*.py") if (L / p).is_dir() else []) if not f.name.startswith("test_"))}
assert asks == named(yes), asks ^ named(yes)
print(f"ok: {len(named(yes))} parts ask the mini brain, {len(named(no))} do not")
