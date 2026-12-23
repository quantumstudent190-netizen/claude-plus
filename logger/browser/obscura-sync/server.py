"""Local bridge: the browser extension posts its cookies; Obscura and hands keep them in cookies.json.
Both ways: changes Obscura made since the last sync go back to the browser. Listens on 127.0.0.1 only, token checked."""
import json, os, socket, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).parent
TOKEN = (HERE / 'token.txt').read_text().strip()
FILE = Path(os.environ.get('OBSCURA_COOKIES') or HERE.parent / 'cookies' / 'cookies.json')
SNAP = HERE / 'last.json'          # what both sides agreed on at the last sync
LOCK = threading.Lock()
key = lambda c: (c['name'], c['domain'].lstrip('.'), c.get('path') or '/')

def load(p):
    """a missing file is empty; one that cannot be read raises: taken as empty it would sign the owner out everywhere"""
    if not p.exists(): return {}
    return {key(c): c for c in json.loads(p.read_text('utf-8'))}

def save(p, d):
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix('.tmp'); tmp.write_text(json.dumps(list(d.values()), indent=1), 'utf-8'); os.replace(tmp, p)

def merge(browser):
    """browser: list of cookies from the browser. Returns (to set in browser, to remove from browser)."""
    with LOCK:
        snap, obs, br = load(SNAP) if FILE.exists() else {}, load(FILE), {key(c): c for c in browser}
        same = lambda a, b: a and b and a.get('value') == b.get('value') and a.get('expires') == b.get('expires')
        obs_new = {k: c for k, c in obs.items() if not same(c, snap.get(k))}          # Obscura set/changed these
        obs_gone = [k for k in snap if k not in obs]                                    # Obscura deleted these
        merged = dict(br)
        for k in obs_gone:
            if same(br.get(k), snap.get(k)): merged.pop(k, None)                        # browser did not touch it
        to_set = []
        for k, c in obs_new.items():
            if same(br.get(k), snap.get(k)) or k not in snap and k not in br:           # browser did not touch it
                merged[k] = c; to_set.append(c)
        to_remove = [snap[k] for k in obs_gone if k not in merged and k in br]
        save(FILE, merged); save(SNAP, merged)
        return to_set, to_remove

def change(cookies):
    """the clicking browser (tools/hands) got new or renewed cookies: only these change, the next sync takes them to the browser"""
    with LOCK:
        d = load(FILE); d.update({key(c): c for c in cookies}); save(FILE, d)

class H(BaseHTTPRequestHandler):
    def do_POST(self):
        if self.path not in ('/sync', '/get', '/change', '/stop') or self.headers.get('X-Token') != TOKEN: self.send_error(403); return
        body = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        if self.path == '/stop': os._exit(0)
        if self.path == '/sync': s, r = merge(body); out = {'set': s, 'remove': r}
        elif self.path == '/change': out = change(body)
        else:
            with LOCK: out = list(load(FILE).values())
        out = json.dumps(out).encode()
        self.send_response(200); self.send_header('Content-Type', 'application/json'); self.end_headers(); self.wfile.write(out)
    def log_message(self, *a): pass

class Server(ThreadingHTTPServer):
    allow_reuse_address = False; request_queue_size = 64      # Windows lets several programs share a port with reuse on: only one bridge may run
    def server_bind(self):
        if hasattr(socket, 'SO_EXCLUSIVEADDRUSE'): self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        super().server_bind()

if __name__ == '__main__':
    Server(('127.0.0.1', int(os.environ.get('HANDS_PORT', 8765))), H).serve_forever()
