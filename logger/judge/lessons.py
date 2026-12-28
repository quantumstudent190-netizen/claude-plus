"""Trains the judge on made-up situations: lessons.py SITUATIONS.json      writes weights.json and lessons.json (the fixed set)
SITUATIONS.json: [{"moment": {"moment", "project", "messages", "skills"}, "need": {"NAME": true | false}}]. Every fifth one is never trained on."""
import json, random, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent)); import judge as J


def train(cases, rounds=20, seed=1):
    w, r = {}, random.Random(seed); cases = list(cases)
    for i in range(rounds): r.shuffle(cases); [J.step(w, [], c["moment"], c["need"], J.RATE * 4 / (1 + i / 5)) for c in cases]
    return {n: {k: round(v, 4) for k, v in d.items() if abs(v) >= 5e-4} for n, d in w.items()}


def split(cases): return [c for i, c in enumerate(cases) if i % 5], cases[::5]


if __name__ == "__main__":
    if len(sys.argv) != 2: sys.exit(__doc__)
    cases = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8")); random.Random(1).shuffle(cases); a, b = split(cases); w = train(a)
    J.SHIPPED.write_text(json.dumps(w), encoding="utf-8"); J.FIXED.write_text(json.dumps(b, ensure_ascii=False), encoding="utf-8"); print(f"trained on {len(a)}; on {len(b)} never seen: {J.right([w], b)[0]:.0%} of the needed caught, {J.right([w], b)[1]:.0%} of the others left alone")
