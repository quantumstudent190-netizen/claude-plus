"""python test_parts_disk.py    readings on the disk (about 70 MB each): a list that is new at every look is never saved, one that stays is saved once, a forgotten one goes"""
import os, sys, tempfile, time
from pathlib import Path
H = Path(__file__).resolve().parent; sys.path[:0] = [str(H), str(H.parent / "hooks")]; import brain, live
T = Path(tempfile.mkdtemp()); brain.HOME = T; saved = []
def call(path, body=None, timeout=1, at=None):
    if "save" in path: saved.append(body["filename"]); (T / body["filename"]).write_text("x"); return {"n_saved": 9}
    return {"tokens_evaluated": 9, "completion_probabilities": [{"top_logprobs": [{"token": "A", "logprob": -.01}]}]}
brain.call = call; brain.live = lambda: {"frame": True, "on": "card", "model": "m", "port": 1, "key": ""}; brain.turn = lambda: None
rules = [f"Never touch shelf {i}." for i in range(60)]
live.nearest = lambda acts, lines: [r for r in lines if r[-3:-1].strip() in acts[0]] + lines[:12]
for i in range(20, 40): live.broken(brain, "shop", [], [f"Bash: touch {i}"], rules)
assert not saved, f"{len(saved)} readings saved for lists that never come back"
live.nearest = lambda acts, lines: None
for i in range(3): live.broken(brain, "shop", [], [f"Bash: touch {i}"], rules)
assert len(saved) == len(set(saved)) == 2, saved                       # the whole list, in two parts, once each
old, new = T / "turn-1.part", T / "turn-2.part"; old.write_text("x"); new.write_text("x"); os.utime(old, (time.time() - 3600,) * 2)
h = brain.hold("many words " * 60); assert h["file"] and not old.exists() and new.exists(); brain.drop(h); assert not (T / h["file"]).exists()
for f in T.glob("rules-*.part"): f.unlink()
def lists(n, age): return [(f := T / f"rules-{age}-{i}.part", f.write_text("x"), os.utime(f, (time.time() - age - i,) * 2))[0] for i in range(n)]
look = lambda door: live.head(brain, "Rules", [f"Never open {door} {i}." for i in range(30)], "Then:")
day, few = lists(3, 90000), lists(2, 60); look("door"); assert [f.exists() for f in day + few] == [False] * 3 + [True] * 2, "not used for a day: gone, even when there is room"
many = lists(12, 30); look("window"); assert len(list(T.glob("rules-*.part"))) == 10 and many[0].exists() and not few[1].exists(), "ten at most, the newest stay"
print("ok: only what is read again is kept on the disk")
