"""python score.py SONG|none OUT.wav [DROP_SECONDS_IN_SONG]   the sounds of every glued part, taken from the score of its own film (node build.mjs writes parts.json first)"""
import json, runpy, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE.parent)); from sounds import *
glue, C, hush, drop, SEAM = json.loads((HERE / "parts.json").read_text()), [], [], 0, 1.6
films = {p["film"]: None for p in glue["parts"]}
for f in films: films[f] = runpy.run_path(str(HERE.parent / f / "score.py"), run_name="part")
for i, p in enumerate(glue["parts"]):
    s, a, z, move = films[p["film"]], p["a"], p["z"], p["at"] - p["a"]
    C += [(b + move, x, g, pan) for b, x, g, pan in s["C"] if a - (SEAM / 2 if i else 0) <= b < z and not any(abs(b - s["AT"][q[0]] - q[1]) < .01 for q in p.get("mute", []))]
    hush += [(lo + move, hi + move, v) for lo, hi, v in s.get("hush", []) if a <= lo < z]
    if "morning" in s["AT"] and a <= s["AT"]["morning"] + 4 < z: drop = s["AT"]["morning"] + 4 + move
    if i:
        C.append((p["at"] - .8, whoosh(.8, 600), .25, .2)); steps(lambda b, x, g=.3, pan=0: C.append((b, x, g, pan)), p["at"] - .7, p["at"] + .7, 5, -.2, .3, .13)
if not drop: raise SystemExit("no part holds the big moment (morning + 4)")
print("big moment on beat", drop)
if __name__ == "__main__": mix(C, glue["beats"], sys.argv[2], sys.argv[1], float(sys.argv[3]) if len(sys.argv) > 3 else 0, drop, hush)
