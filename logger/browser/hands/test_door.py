"""made-up cookies in temporary folders"""
import json, os, sqlite3, tempfile, unittest
from pathlib import Path
d = Path(tempfile.mkdtemp()); os.environ["DOOR_HOME"] = str(d / "Mozilla")
import door as D
D.STORE = d / "cookies.json"
c = lambda dom, **k: {"name": "sid", "value": "v", "domain": dom, "path": "/", "expires": None, "hostOnly": False, "httpOnly": True, "secure": True, "sameSite": "None", **k}
class T(unittest.TestCase):
    def setUp(s): D.close(); D.STORE.write_text(json.dumps([c("x.com"), c("api.x.com", hostOnly=True, sameSite="Lax"), c("notx.com"), c("bank.com"), c("x.com", name="old", expires=5)]))
    def test_only_the_named_sites_and_still_protected(s):
        D.open_(["x.com"]); q = sqlite3.connect(D.FOX / "Profiles/claude.signins/cookies.sqlite")
        s.assertEqual(q.execute("SELECT host,isHttpOnly,isSecure,sameSite FROM moz_cookies ORDER BY host").fetchall(), [(".x.com", 1, 1, 0), ("api.x.com", 1, 1, 1)]); q.close()
        D.close(); s.assertFalse((d / "Mozilla").exists())
    def test_unknown_site_is_named(s):
        with s.assertRaisesRegex(SystemExit, "medium.com"): D.open_(["x.com", "medium.com"])
        s.assertFalse(D.FOX.exists())
    def test_real_firefox_is_left_alone(s):
        D.FOX.mkdir(parents=True); (D.FOX / "profiles.ini").write_text("mine")
        for f in (D.close, lambda: D.open_(["x.com"])):
            with s.assertRaises(SystemExit): f()
        s.assertEqual((D.FOX / "profiles.ini").read_text(), "mine"); (D.FOX / "profiles.ini").unlink(); D.FOX.rmdir()
unittest.main()
