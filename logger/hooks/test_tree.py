"""packs/tree.json: every way through the questions ends, names only skills that exist, and stays small enough for Claude's memory.
python test_tree.py real    after an install: every skill must be on this PC"""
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


# when.json has a line for each skill we bring, those too that come only with an install (tools/test_when.py holds it to that)
OURS = set(json.load(open(os.path.join(os.path.dirname(HERE), "packs", "when.json"), encoding="utf-8"))) if sys.argv[1:] != ["real"] else set(); away = set()
# what lies inside a bigger skill (packs/groups.json) comes with it
G = json.load(open(os.path.join(os.path.dirname(HERE), "packs", "groups.json"), encoding="utf-8")); EVERY = json.load(open(os.path.join(os.path.dirname(HERE), "packs", "when.json"), encoding="utf-8"))
inside = lambda lead: {n for n in EVERY if any(n == p or p[0] == "@" and (n.startswith(p[1:]) or n.endswith(p[1:])) for p in G.get(lead, {}).get("parts", []))}
F = known(); all_ways = list(ways(T["start"])); reached = set(); n = big = 0
for q, x in Q.items():
    assert 2 <= len(x["options"]) <= 4, f"{q}: a card takes 2 to 4 answers"; assert len(x["head"]) <= 12, q
for w in all_ways:
    names = sorted({s for _, o in w for s in o["skills"]}); assert names, w
    gone = [s for s in names + [m for _, o in w for m in o.get("more", [])] if s not in F and s not in OURS]; assert not gone, f"{[l for l, _ in w]}: no such skill {gone}"
    size = sum(len(open(F[s], encoding="utf-8", errors="replace").read()) for s in names if s in F) // 4; away |= {s for s in names if s not in F}; big = max(big, size)
    assert size <= MOST, f"{[l for l, _ in w]}: {size} tokens"
    for s in names + [m for _, o in w for m in o.get("more", [])]: reached |= {s} | inside(s)
every = {s for x in Q.values() for o in x["options"].values() for s in o["skills"] if s in F}; whole = sum(len(open(F[s], encoding="utf-8", errors="replace").read()) for s in every) // 4
assert whole <= 1.5 * MOST, f"all answers clicked at once: {whole} tokens"; assert all(x.get("several") in (None, True) for x in Q.values())
assert not set(EVERY) - reached, f"no way through the tree leads to: {sorted(set(EVERY) - reached)}"      # the person, 2026-12-30: every single skill stands in at least one last branch
print(f"{len(reached)} skills, all reached. {len(all_ways)} ways, the biggest {big} tokens: ALL OK" + (f" (not on this PC, so not weighed: {', '.join(sorted(away))})" if away else ""))
