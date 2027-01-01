"""the words in the person's language: every language has every word, the card leads to the same skills in each, and which language is taken"""
import itertools, json, os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import commands as C, plus as M, say

Q = M.tree()["questions"]; HEADS = {q["head"] for q in Q.values()}
ALL = {q["ask"] for q in Q.values()} | HEADS | {l for q in Q.values() for l in q["options"]} | set(say.SAYS) | {v[1] for v in [*C.C.values(), *C.INSIDE.values()]}
HAVE = sorted(f[:-5] for f in os.listdir(say.WORDS)); assert HAVE == sorted(set(say.NAMES) - {"en"}), HAVE
for L in HAVE:
    w = json.load(open(os.path.join(say.WORDS, L + ".json"), encoding="utf-8"))
    assert ALL <= set(w), (L, "missing:", ALL - set(w)); assert all(v.strip() and ("{0}" in v) == ("{0}" in k) for k, v in w.items()), L
    assert all(len(w[h]) <= 12 for h in HEADS), (L, "a chip takes 12 letters")
    for q in Q.values(): assert len({w[l] for l in q["options"]}) == len(q["options"]), (L, q["ask"])
    # the card in this language: every click, several too, gives the English answers of the tree
    say.lang = lambda cwd="", L=L: L
    for k, q in Q.items():
        way = {"what": [], "game": ["Game or 3D"], "model": ["Game or 3D", "3D, no game"], "design": ["Website or design"], "film": ["Film or music"], "program": ["Program or other"], "size": ["Film or music", "Song"], "others": ["Film or music", "Song", "Small"], "engine": ["Game or 3D", "Other game"], "site": ["Website or design", "Website"], "filmkind": ["Film or music", "Film"], "new": ["Program or other", "New program"], "machine": ["Program or other", "PC, server, data or automation"]}[k]; s = M.step({"answers": way})["next"]; assert s["ask"] == w[q["ask"]] + " " + w[say.CLOSE] and s["head"] == w[q["head"]]
        for n in range(1, len(s["options"]) + 1 if s["several"] else 2):
            for c in itertools.combinations(range(len(s["options"])), n):
                for p in itertools.permutations(c): got = M.step({"answers": way, "said": ", ".join(s["options"][i] for i in p)}); en = [list(q["options"])[i] for i in c]; assert got["answers"] == [*way, en if n > 1 else en[0]], (L, k, p, got)
    for which in ("same", "first"): s = M.step({which: True, "of": "my {0} words"})["next"]; assert len(set(s["options"])) == 2 and "my {0} words" in s["ask"], s
assert C.listed("no JSON") == "no JSON" and C.listed("[]") == C.listed("{}") == C.T("nothing yet") and C.listed('[{"id": 5, "own": "x", "steps": {"1-a": "y"}, "files": null}]') == f'-\n  {C.T("Number")}: 5\n  own: x\n  {C.T("Steps")}:\n    1-a: y'      # what the notebook hands over, as a person reads it
import importlib; importlib.reload(say); M.say = say
for said, want in (("pt-BR", "pt"), ("PORTUGUESE", "pt"), ("Brazilian Portuguese", "pt"), ("Português (Brasil)", "pt"), ("es-419", "es"), ("ja_JP", "ja"), ("日本語", "ja"), ("한국어", "ko"), ("हिन्दी", "hi"), ("en-US", "en"), ("Polish", ""), ("العربية", ""), ("zh-TW", ""), ("", ""), (None, ""), (5, "")): assert say.code(said) == want, (said, say.code(said))
with tempfile.TemporaryDirectory() as d:
    os.environ.update(CLAUDE_CONFIG_DIR=d + "/c"); os.makedirs(d + "/c"); os.makedirs(d + "/p/.claude"); real = say.app; assert isinstance(real(), str); say.app = lambda: "de-DE"
    def put(f, x): open(d + f, "w", encoding="utf-8").write(x if isinstance(x, str) else json.dumps(x))
    assert say.lang() == say.lang(d + "/p") == "de"                                        # nothing set: the app's
    for broken in ("", "[]", "{half", "[" * 200000, {"language": 5}, {"language": ""}): put("/c/settings.json", broken); assert say.lang() == "de", broken
    put("/c/settings.json", {"language": "french"}); assert say.lang() == "fr"; put("/p/.claude/settings.json", {"language": "Korean"}); assert say.lang(d + "/p") == "ko" and say.lang() == "fr"
    T = say.sayer(); assert T("Yes") == "Oui" and T("no such words") == "no such words" and "x, y" in T(say.SAYS[6], "x, y")
    put("/c/settings.json", {"language": "Arabic"}); assert say.lang() == "" and say.sayer()("Yes") == "Yes"      # a language we do not have: English, whole
    for bad in ("[]", "null", '{"Yes": 5}', "{half"): say.WORDS = d; put("/de.json", bad); put("/c/settings.json", {"language": "german"}); assert say.sayer()("Yes") == "Yes", bad
    os.remove(d + "/de.json"); put("/c/settings.json", {"language": "german"}); assert say.sayer()("Yes") == "Yes"      # the file is gone
print(f"{len(ALL)} words in {len(HAVE)} languages: ALL OK")
