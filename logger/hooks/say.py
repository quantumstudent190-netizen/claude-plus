"""The words of Claude+ in the person's language. What Claude reads stays English; what the person reads goes through here.
Which language: the one they set in Claude Code (settings.json, "language"), else the one of the Claude app (config.json, "locale"), else English.
The words stand in packs/words/CODE.json, {English: translated}. A language or a word without an entry: English, never an empty place."""
import json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); WORDS = os.path.join(os.path.dirname(HERE), "packs", "words"); sys.path.insert(0, HERE)
# every way people write the languages the Claude app has (its own list, version 20.12062)
NAMES = {"de": "german deutsch", "es": "spanish español espanol castellano", "fr": "french français francais", "hi": "hindi हिन्दी हिंदी", "id": "indonesian indonesia bahasa", "it": "italian italiano", "ja": "japanese 日本語 nihongo", "ko": "korean 한국어 hangugeo", "pt": "portuguese português portugues brazilian", "en": "english"}
# what the add-on says beside the questions and the commands
SAYS = ("Is this still the same job?", "Skip, go on as before", "New answers", '(your message "{0}")', "You are away: Claude works alone.", "You are back.", "This chat: {0}. Your next message brings the questions again.", "Not asked yet: your next message brings the questions.",
        "Questions first, or start at once?", "Skip, start at once", "Questions", "(close the card = skip)")
FIRST, CLOSE = SAYS[8:11], SAYS[11]


def code(said):
    """"pt-BR", "Portuguese", "Brazilian Portuguese", "Português (Brasil)" -> "pt"; a language we do not have, or nothing -> "" """
    w = "".join(c if c.isalpha() or not c.isascii() else " " for c in str(said or "").casefold()).split()
    if w and w[0] in NAMES and len(w) <= 2: return w[0]
    return next((k for k, names in NAMES.items() if set(names.split()) & set(w)), "")


def read(f, key):
    try:
        with open(f, encoding="utf-8-sig") as h: v = json.load(h).get(key); return v if isinstance(v, str) else ""
    except (OSError, ValueError, AttributeError, RecursionError): return ""


def app():
    """the settings of the app Claude Code runs in: its programs lie in the folder of its data; else the usual folder"""
    home, at = os.path.expanduser("~"), []
    try:
        import psutil
        for p in psutil.Process().parents():
            try: x = p.exe().replace("\\", "/")
            except psutil.Error: continue
            if "/claude-code/" in x: at.append(x.split("/claude-code/")[0])
    except Exception: pass
    base = os.environ.get("APPDATA") or os.path.join(home, "AppData", "Roaming") if os.name == "nt" else os.path.join(home, "Library", "Application Support") if sys.platform == "darwin" else os.environ.get("XDG_CONFIG_HOME") or os.path.join(home, ".config")
    return next((v for d in [*at, os.path.join(base, "Claude")] if (v := read(os.path.join(d, "config.json"), "locale"))), "")


def lang(cwd=""):
    c = os.environ.get("CLAUDE_CONFIG_DIR") or os.path.join(os.path.expanduser("~"), ".claude")
    said = next((v for f in [*([os.path.join(cwd, ".claude", n) for n in ("settings.local.json", "settings.json")] if cwd else []), os.path.join(c, "settings.json")] if (v := read(f, "language"))), "")
    return code(said) if said else code(app())      # they set one we do not have: English, not the one of the app


def words(L):
    try:
        with open(os.path.join(WORDS, L + ".json"), encoding="utf-8") as f: w = json.load(f) if L else {}
        return {k: v for k, v in w.items() if isinstance(v, str)} if isinstance(w, dict) else {}
    except (OSError, ValueError, RecursionError): return {}


def sayer(cwd=""):
    """the one that translates; {0}, {1} ... are filled in, in one go: a filling that looks like a mark stays as it is"""
    w = words(lang(cwd)); return lambda t, *x: re.sub(r"\{(\d)\}", lambda m: str(x[int(m[1])]) if int(m[1]) < len(x) else m[0], w.get(t) or t)


ONE = {}


def T(text, *x):
    """one text in the person's language. The language is looked up once in a program's life"""
    here = os.environ.get("CLAUDEPLUS_CWD", ""); ONE.setdefault(here, None) or ONE.update({here: sayer(here)}); return ONE[here](text, *x)
