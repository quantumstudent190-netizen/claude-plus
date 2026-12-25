"""python test_download.py    A model download that breaks off, never comes or is the wrong file: named, never half installed, and it goes on where it stopped. No internet, no model."""
import hashlib, http.server, os, subprocess, sys, tempfile, threading
from pathlib import Path
T = Path(tempfile.mkdtemp()); os.environ["BRAIN_HOME"] = str(T); sys.path.insert(0, str(Path(__file__).resolve().parent)); import brain
DATA = os.urandom(300_000); SUM = hashlib.sha256(DATA).hexdigest(); asked = []; brain.time.sleep = lambda s: None


class Server(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        have = int((self.headers.get("Range") or "bytes=0-")[6:-1]); asked.append(have)
        if self.path == "/gone": self.send_error(503); return
        rest = DATA[have:]; self.send_response(206 if have else 200); self.send_header("Content-Length", str(len(rest))); self.end_headers()
        self.wfile.write(rest[:100_000] if self.path == "/breaks" else rest)      # breaks: the line is cut after 100 kB, each time


s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Server); threading.Thread(target=s.serve_forever, daemon=True).start(); at = f"http://127.0.0.1:{s.server_port}"
def fails(*a):
    try: brain.fetch(*a)
    except SystemExit as e: return str(e)
    raise AssertionError("it did not fail")


f = T / "a.gguf"; brain.fetch(at + "/breaks", SUM, f); assert f.read_bytes() == DATA and asked == [0, 100_000, 200_000], asked      # goes on where it stopped
g = T / "b.gguf"; assert "could not be downloaded" in fails(at + "/gone", SUM, g) and not g.exists()
assert "not the file we checked" in fails(at + "/whole", "0" * 64, g) and not g.exists() and not list(T.glob("*.part"))
brain.ENGINE = (at + "/gone", SUM)
try: brain.install(); raise AssertionError("it did not fail")
except SystemExit: pass
assert not brain.BUSY.exists() and not brain.installed() and brain.new_request("make me a page") is None      # says "off", and the plain rules stay in charge
r = subprocess.run([sys.executable, str(Path(brain.__file__)), "status"], capture_output=True, text=True, env={**os.environ}); assert r.stdout.strip() == "off", r
print("ok: a broken line goes on, a missing or wrong file is named and nothing half stays")
