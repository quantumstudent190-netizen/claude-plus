"""Every rule for the mini brain, whole: those of Claude+ (hooks/directives.md), yours (CLAUDE.md, a project's, .claude/rules, @imports) and single ones, one line each, in rules.txt of your .claude folder.
Nothing is cut quietly: what is not a rule is listed with the reason, and too many rules for the model are refused with the numbers.
rules.py [FOLDER ...]            how many rules each file gives          rules.py left [FOLDER ...]    every line that is not loaded, and why"""
import os, re, sys
from pathlib import Path
PLUS = Path(__file__).resolve().parent.parent; sys.path[:0] = [str(PLUS / "hooks"), str(PLUS / "brain")]
import live
WHOLE = 10 ** 6


class TooMany(Exception): pass


def sources(*folders):
    out = [str(PLUS / "hooks/directives.md"), *live.files(*folders), os.path.join(os.path.expanduser("~/.claude"), "rules.txt")]
    return [f for f in dict.fromkeys(os.path.normcase(os.path.abspath(f)) for f in out) if os.path.isfile(f)]


def read(text):
    """(rules, left out as (reason, line))"""
    known, rules, left, code, plain = live.loaded(live.KNOWN, {}), [], [], False, []
    def flush():
        for s in live.sentences("\n".join(plain), WHOLE):
            sign = live.sign(s[:300]) if len(s) > 300 else live.sign(s)                     # read once by the brain (live.learn), which knows the first 300 letters
            (rules.append(s) if known.get(sign, 1) or live.DEMANDS.search(s) else left.append(("only explains", s)))      # not read yet: loaded, never dropped on a guess
        plain.clear()
    for line in text.lstrip("\ufeff").splitlines():
        bare = line.strip()
        if bare.startswith("```"): code = not code; left.append(("program text", bare)); continue
        if not bare: continue
        why = "program text" if code else "heading" if line.startswith("#") else "file taken in by itself" if line.startswith("@") else "line of a table" if re.fullmatch(r"[|\s:-]+", bare) else "too short" if len(bare.strip(" -*")) <= 5 else ""
        if why: left.append((why, bare)); continue
        plain.append(": ".join(c.strip() for c in bare.strip("|").split("|") if c.strip()) if bare.startswith("|") else line)
    flush(); return rules, left


def every(*folders):
    """[(rule, file)], each rule once"""
    out = {}
    for f in sources(*folders):
        for r in read(live.text_of(f))[0]: out.setdefault(r, f)
    return list(out.items())


def fits(rules, tokens, room):
    """the text of all rules for the model, or TooMany with the numbers. tokens(text) counts as the model does"""
    text = "\n".join(f"{i}. {r}" for i, r in enumerate(rules, 1)); n = tokens(text)
    if n > room: raise TooMany(f"{len(rules)} rules need {n} tokens, the model has room for {room}: none was dropped, choose a bigger window or find the fitting rules first")
    return text


if __name__ == "__main__":
    a = sys.argv[1:]; list_ = a[:1] == ["left"]; a = a[list_:] or [os.getcwd()]
    for f in sources(*a):
        r, l = read(live.text_of(f)); print(f"{f}: {len(r)} rules, {sum(map(len, r))} letters, {len(l)} lines or sentences left out")
        if list_: [print("   ", why + ":", s[:160]) for why, s in l]
    print(len(every(*a)), "different rules")
