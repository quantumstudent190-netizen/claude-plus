"""Bring sign-ins from the shared store into the Claude app's own browser, through the app's own import window.
On Windows that window reads only Firefox, so this lays out the sites you name (and nothing else) as a small Firefox profile.
  python door.py open x.com medium.com     then, in the browser panel: Browser settings, import cookies, Firefox
  python door.py close                     deletes the profile again (do it right after the import)
Values are never printed. A real Firefox is never touched."""
import json, os, shutil, sqlite3, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
STORE = next((p for p in (HERE.parent / "cookies/cookies.json", Path.home() / ".claude/obscura-owner/cookies.json") if p.is_file()), None)
FOX = Path(os.environ.get("DOOR_HOME") or Path(os.environ.get("APPDATA", "")) / "Mozilla") / "Firefox"
MARK, NAME = FOX / "made-by-claude-door", "Claude sign-ins"


def close():
    if FOX.exists() and not MARK.exists(): sys.exit("A real Firefox lives here. Nothing was changed.")
    shutil.rmtree(FOX, ignore_errors=True)
    if FOX.exists(): sys.exit(f"Could not delete {FOX}. Close the import window and run this again.")
    if FOX.parent.exists() and not any(FOX.parent.iterdir()): FOX.parent.rmdir()


def open_(sites):
    if not STORE: sys.exit("No shared sign-ins on this PC yet.")
    if FOX.exists() and not MARK.exists(): sys.exit("You have a real Firefox: sign in there and import from it.")
    now, sites = time.time(), [s.lower().lstrip(".") for s in sites]
    mine = lambda c, s: (d := c["domain"].lower().lstrip(".")) == s or d.endswith("." + s)
    rows = [c for c in json.loads(STORE.read_text("utf-8")) if any(mine(c, s) for s in sites) and not (c.get("expires") and c["expires"] < now)]
    missing = [s for s in sites if not any(mine(c, s) for c in rows)]
    if missing: sys.exit("No sign-in stored for: " + ", ".join(missing))
    close(); prof = FOX / "Profiles/claude.signins"; prof.mkdir(parents=True); MARK.write_text("")
    (FOX / "profiles.ini").write_text(f"[Profile0]\nName={NAME}\nIsRelative=1\nPath=Profiles/claude.signins\nDefault=1\n\n[General]\nStartWithLastProfile=1\nVersion=2\n")
    db = sqlite3.connect(prof / "cookies.sqlite")
    db.execute("""CREATE TABLE moz_cookies(id INTEGER PRIMARY KEY, originAttributes TEXT NOT NULL DEFAULT '', name TEXT, value TEXT, host TEXT, path TEXT, expiry INTEGER, lastAccessed INTEGER,
        creationTime INTEGER, isSecure INTEGER, isHttpOnly INTEGER, inBrowserElement INTEGER DEFAULT 0, sameSite INTEGER DEFAULT 0, schemeMap INTEGER DEFAULT 0, isPartitionedAttributeSet INTEGER DEFAULT 0)""")
    us = int(now * 1e6)
    db.executemany("INSERT INTO moz_cookies(name,value,host,path,expiry,lastAccessed,creationTime,isSecure,isHttpOnly,sameSite) VALUES(?,?,?,?,?,?,?,?,?,?)",
        [(c["name"], c["value"], ("" if c.get("hostOnly") else ".") + c["domain"].lstrip("."), c.get("path") or "/", int(c.get("expires") or now + 30 * 86400), us, us,
          int(bool(c.get("secure"))), int(bool(c.get("httpOnly"))), {"None": 0, "Lax": 1, "Strict": 2}.get(c.get("sameSite"), 1)) for c in rows])
    db.execute("PRAGMA user_version=16"); db.commit(); db.close()
    print("ready: " + ", ".join(f"{s} {sum(mine(c, s) for c in rows)} cookies" for s in sites))


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["open"] and a[1:]: open_(a[1:])
    elif a == ["close"]: close(); print("closed: the profile is deleted")
    else: print(__doc__)
