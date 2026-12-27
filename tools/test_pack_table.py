"""python test_pack_table.py    the README's table of packs says what packs.json holds: every pack, every maker, the right number"""
import json, re
from pathlib import Path
R = Path(__file__).resolve().parent.parent; d = json.loads((R / "logger/packs/packs.json").read_text(encoding="utf-8")); t = {m[1]: (int(m[2]), m[3]) for m in re.finditer(r"(?m)^\| `(\w+)` \| (\d+) \| [^|]+ \| ([^|]+) \|$", (R / "README.md").read_text(encoding="utf-8").split("## Skill packs")[1])}
want = {n: (len(p.get("own", [])) + sum(len(x["skills"]) for x in p["from"].values()), ", ".join([*p["from"], *["Claude+"] * bool(p.get("own"))])) for n, p in d.items()}
assert {k: (n, set(w.split(", "))) for k, (n, w) in t.items()} == {k: (n, set(w.split(", "))) for k, (n, w) in want.items()}, (t, want); print(f"ok: {len(want)} packs in the table")
