"""The person's language, from Claude+ (hooks/say.py). The switcher alone, without Claude+: English."""
import re, sys
from pathlib import Path
for d in (Path.home() / '.claude-plus/hooks', Path.home() / '.claude/hooks', Path(__file__).resolve().parents[2] / 'logger/hooks'):
    if (d / 'say.py').is_file(): sys.path.append(str(d)); break
try: from say import T, lang, words
except Exception:
    def T(text, *x): return re.sub(r'\{(\d)\}', lambda m: str(x[int(m[1])]) if int(m[1]) < len(x) else m[0], text)
    lang, words = lambda: '', lambda _: {}

def spoken():
    """all texts in the person's language, for the page; nothing for English"""
    try: return words(lang())
    except Exception: return {}
