"""python guide.py NAME [FILE]    the text of a skill, or of a file beside it. So nobody has to open the files of Claude+ to use them.
Only skills that are on this PC, and only what lies inside a skill's own folder."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import skill_list
from say import T
MOST = 200_000      # letters


def show(name, file="", cwd=""):
    F = skill_list.short(skill_list.files(cwd))
    if name not in F: sys.exit(T("There is no skill {0} on this PC.", name))
    base = os.path.dirname(os.path.realpath(F[name])); f = os.path.realpath(os.path.join(base, file)) if file else os.path.realpath(F[name])
    homes = {os.path.dirname(os.path.realpath(x)) for x in F.values()}      # a guide may point at the one beside it
    if not any(f.startswith(h + os.sep) for h in homes): sys.exit(T("{0} does not lie inside a skill.", file))
    if not os.path.isfile(f): sys.exit(T("The skill {0} has no file {1}.", name, file))
    if os.path.getsize(f) > 4 * MOST: sys.exit(T("{0} is too big to show ({1} bytes).", file or name, os.path.getsize(f)))
    with open(f, "rb") as h: raw = h.read()
    if b"\0" in raw: sys.exit(T("{0} is no text.", file))
    text = raw.decode("utf-8", "replace")
    if len(text) > MOST: sys.exit(T("{0} is too long to show ({1} letters).", file or name, len(text)))
    if file: return text
    beside = sorted(os.path.relpath(os.path.join(d, n), base).replace("\\", "/") for d, _, names in os.walk(base) for n in names if not n.endswith(".pyc") and os.path.join(d, n) != f)
    beside = [x for x in beside if not x.startswith(("parts/", "node_modules/"))]
    return text + (f"\n\nFiles beside it (guide {name} FILE): " + ", ".join(beside[:80]) + (f" and {len(beside) - 80} more" if len(beside) > 80 else "") + f"\nIts programs run from {base}".replace("\\", "/") if beside else "")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8"); sys.stderr.reconfigure(encoding="utf-8")
    if len(sys.argv) not in (2, 3): sys.exit(__doc__)
    print(show(*sys.argv[1:], cwd=os.environ.get("CLAUDEPLUS_CWD", "")) if len(sys.argv) == 3 else show(sys.argv[1], cwd=os.environ.get("CLAUDEPLUS_CWD", "")))
