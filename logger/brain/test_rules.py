"""python test_rules.py    every word of every rules file is in a rule or in the list of what was left out; long rules whole; too many is said; an own rule is one line; another person's files too"""
import collections, os, re, sys, tempfile
from pathlib import Path
REAL = os.path.expanduser("~"); T = Path(tempfile.mkdtemp()); (T / ".claude/rules").mkdir(parents=True); (T / "shop/.claude").mkdir(parents=True)
sys.path.insert(0, str(Path(__file__).resolve().parent)); import rules, live
W = lambda t: collections.Counter(re.findall(r"\w{3,}", t.lower()))
def whole(text):      # an independent count, straight from the text: no word may be lost
    r, l = rules.read(text); return W(re.sub(r"\((?:owner\b|PERMANENT)[^()]*(?:\([^()]*\)[^()]*)*\)", "", text)) - W(" ".join(r + [s for _, s in l]))
for f in [PLUS for PLUS in rules.sources(REAL)]:
    lost = whole(live.text_of(f)); assert not lost, (f, lost.most_common(8))
os.environ["USERPROFILE"] = os.environ["HOME"] = str(T); live.KNOWN = str(T / "known.json")
long = "Never sell " + "very " * 200 + "old bread."
(T / ".claude/CLAUDE.md").write_text("# Mine\n- " + long + "\n- Answer in Portuguese.\n\n| When | What |\n|---|---|\n| Friday | never deploy |\n\n```\nrm all\n```\n@more.md\n", "utf-8"); (T / ".claude/more.md").write_text("- Always greet Ana.\n", "utf-8")
(T / "shop/CLAUDE.md").write_text("\n".join(f"- Never touch shelf number {i}." for i in range(500)), "utf-8")
r = [x for x, _ in rules.every(str(T / "shop"))]; own = [x for x in r if "shelf" in x]
assert len(own) == 500 and long in r and "Always greet Ana." in r and "Answer in Portuguese." in r and "Friday: never deploy" in r and not any("rm all" in x for x in r)
n = len(r); (T / ".claude/rules.txt").write_text("Never paint the door green.\n", "utf-8"); r2 = [x for x, _ in rules.every(str(T / "shop"))]; assert len(r2) == n + 1 and "Never paint the door green." in r2
count = lambda t: len(t) // 4
assert rules.fits(r2, count, 10 ** 6).count("\n") == len(r2) - 1
try: rules.fits(r2, count, 1000); raise SystemExit("too many rules, and nobody was told")
except rules.TooMany as e: assert str(len(r2)) in str(e)
print("ok:", len(r2), "rules, none cut")
