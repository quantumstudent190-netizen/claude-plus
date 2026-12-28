"""packs/tree.json: every way through the questions ends, names only skills that exist, and stays small enough for Claude's memory."""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import skill_list

MOST = 25000      # tokens (about 4 letters each) that one way may put into the chat
T = json.load(open(os.path.join(os.path.dirname(HERE), "packs", "tree.json"), encoding="utf-8")); Q = T["questions"]


def ways(q, seen=()):
    assert q in Q, f"no question {q}"; assert q not in seen, f"{q} leads back to itself"
    for label, o in Q[q]["options"].items():
        assert set(o) <= {"skills", "more", "next", "block"}, (q, label); assert set(o.get("block", [])) <= {"keeper", "plan"}, (q, label)
        for rest in (ways(o["next"], seen + (q,)) if "next" in o else [[]]): yield [(label, o)] + rest


def known():
    """{skill: its file}: the packs of Claude+, and what this PC holds"""
    root, out = os.path.dirname(HERE), {}
    for d, _, names in os.walk(root):
        for n in names:
            if n in ("SKILL.md", "GUIDE.md"): out.setdefault(os.path.basename(d), os.path.join(d, n))
    return {**skill_list.files(), **out}


F = known(); all_ways = list(ways(T["start"])); used = {q for q in Q}; n = big = 0
for q, x in Q.items():
    assert 2 <= len(x["options"]) <= 4, f"{q}: a card takes 2 to 4 answers"; assert len(x["head"]) <= 12, q
for w in all_ways:
    names = sorted({s for _, o in w for s in o["skills"]}); assert names, w
    gone = [s for s in names + [m for _, o in w for m in o.get("more", [])] if s not in F]; assert not gone, f"{[l for l, _ in w]}: no such skill {gone}"
    size = sum(len(open(F[s], encoding="utf-8", errors="replace").read()) for s in names) // 4; big = max(big, size)
    assert size <= MOST, f"{[l for l, _ in w]}: {size} tokens"
print(f"{len(all_ways)} ways, the biggest {big} tokens: ALL OK")
