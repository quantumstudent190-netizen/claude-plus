"""python private_check.py [REPO] [--words FILE]      before every release: keys, tokens, passwords, mail addresses and private folders in all tracked files AND in the whole history. Exit 1 = stop.
FILE: one private word per line (names, accounts). It stays on your PC, never in the project. Lines "ok: TEXT" are harmless finds that were looked at."""
import re, subprocess, sys
from collections import defaultdict
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
KINDS = {"private key": r"-----BEGIN (?:[A-Z]+ )*PRIVATE KEY-----\s*[A-Za-z0-9+/]{20}",
 "key or token": r"\b(?:sk-(?:ant-|proj-)?[A-Za-z0-9_-]{20,}|gh[pousr]_[A-Za-z0-9]{30,}|github_pat_\w{30,}|glpat-[\w-]{18,}|xox[abprs]-[\w-]{12,}|AKIA[0-9A-Z]{16}|AIza[\w-]{35}|ya29\.[\w-]{20,}|KGAT_\w{16,}|hf_[A-Za-z0-9]{30,}|npm_[A-Za-z0-9]{36}|[sr]k_live_\w{16,}|eyJ[\w-]{15,}\.eyJ[\w-]{15,}\.[\w-]{10,})",
 "password": r"""(?i)\b(?:password|passwd|secret|api_?key|access_?token|auth_?token|cookie)\b["']?\s*[:=]\s*["'][^"'\s{}<>$%]{8,}["']""",
 "mail address": r"\b[\w.+-]+@(?!example\.|users\.noreply|noreply|anthropic\.com)[\w-]+\.(?:com|net|org|io|dev|me|ca|br)\b",
 "private folder": r"(?i)\b[A-Z]:[\\/]+Users[\\/]+(?!(?:me|you|user|name|public|runneradmin|x|ann|USERNAME)\b)[\w.-]+|/(?:home|Users)/(?!(?:me|you|user|name|runner|x|ann)\b)[a-z][\w.-]+/"}


def git(repo, *a, text=None): return subprocess.run(["git", "-C", repo, *a], input=text, capture_output=True, check=True).stdout


def blobs(repo):
    """{id: first path} of every file that ever was in the public history, and of the commit messages"""
    out = {}
    for l in git(repo, "rev-list", "--objects", "--all").decode("utf-8", "replace").splitlines():
        i, _, p = l.partition(" "); out.setdefault(i, p)
    return out


def main(a):
    words, ok = [], []
    if "--words" in a:
        k = a.index("--words"); lines = [l.strip() for l in open(a[k + 1], encoding="utf-8") if l.strip() and l[0] != "#"]; del a[k:k + 2]
        ok = [l[3:].strip() for l in lines if l.startswith("ok:")]; words = [l for l in lines if not l.startswith("ok:")]
    repo = a[0] if a else "."; kinds = {k: re.compile(v) for k, v in KINDS.items()}
    if words: kinds["private word"] = re.compile("(?i)" + "|".join(map(re.escape, words)))
    all_ = blobs(repo); now = {}
    for l in git(repo, "ls-files", "-s").decode("utf-8", "replace").splitlines(): head, path = l.split("\t", 1); now[head.split()[1]] = path
    raw = git(repo, "cat-file", "--batch", text="\n".join(dict.fromkeys([*now, *all_])).encode()); pos = n = 0; found = defaultdict(set)
    while pos < len(raw):
        end = raw.index(b"\n", pos); i, kind, size = raw[pos:end].decode().split(); body = raw[end + 1:end + 1 + int(size)]; pos = end + 2 + int(size)
        if kind == "tree" or b"\0" in body[:4000]: continue
        n += 1; t = body.decode("utf-8", "replace"); where = "NOW" if i in now else "history"; name = now.get(i) or all_.get(i) or "commit message"
        for k, r in kinds.items():
            for m in r.finditer(t):
                if not any(o.lower() in t[max(0, m.start() - 40):m.end() + 40].lower() for o in ok): found[(where, k, m[0][:8] + "..." if k in ("private key", "key or token", "password") else m[0][:60])].add(name)
    for (w, k, x), names in sorted(found.items(), key=lambda f: (f[0][0] != "NOW", f[0])): print(f"{w:8}{k:15}{x:42}{len(names):4} files: {', '.join(sorted(names)[:4])[:150]}")
    print(f"{n} files and messages searched, {len(now)} of them ship now; {len(found)} finds"); return bool(found)


if __name__ == "__main__": sys.exit(main(sys.argv[1:]))
