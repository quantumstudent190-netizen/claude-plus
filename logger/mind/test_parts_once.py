"""python test_parts_once.py    many hooks ask for the parts of a pack at the same moment: every part goes to exactly one of them (Windows told two of them "moved" for the same file)"""
import json, os, sys, tempfile, threading
from pathlib import Path
T = Path(tempfile.mkdtemp()); os.environ["MIND_HOME"] = str(T); sys.path.insert(0, str(Path(__file__).resolve().parent)); import mind
mind.HOME = T; ROUNDS, PARTS, ASK = int(sys.argv[1]) if len(sys.argv) > 1 else 150, 5, 8; wrong = []
for r in range(ROUNDS):
    for n in range(1, PARTS + 1): (T / f"pack-s.{n:02}").write_text(json.dumps({"name": "x", "n": n, "of": PARTS, "pieces": [{"title": "t", "text": f"<{n}>"}]}), encoding="utf-8")
    got, gate = [], threading.Barrier(ASK)
    def ask():
        gate.wait()
        try: got.append(mind.deliver({"session_id": "s", "tool_input": {}}))
        except Exception as x: got.append(f"{type(x).__name__}: {x}")
    all_ = [threading.Thread(target=ask) for _ in range(ASK)]; [t.start() for t in all_]; [t.join() for t in all_]
    while more := mind.deliver({"session_id": "s", "tool_input": {}}): got.append(more)
    came = sorted(x.split("<")[1][0] if "<" in x and "This is part" in x else x for x in got if x)
    if came != [str(n) for n in range(1, PARTS + 1)]: wrong.append(came)
assert not wrong, f"{len(wrong)} of {ROUNDS} rounds wrong, e.g. {wrong[0]}"; assert not list(T.iterdir()), "something was left behind"
(T / "taken-pack-s.01").write_text(""); (T / "pack-s.01").write_text("{}"); os.utime(T / "taken-pack-s.01", (1, 1)); mind.drop("s"); assert not list(T.iterdir()), "a hook that was ended in the middle leaves nothing for ever"
print(f"ok: {ROUNDS} rounds, every part once")
