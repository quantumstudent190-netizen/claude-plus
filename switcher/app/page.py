"""The accounts window on Linux and macOS: the same page as on Windows, in your browser. Only this computer can reach it, only with a key
that is made anew each time and works once, and it ends by itself when the page is closed."""
import http.server, json, secrets, sys, threading, time, webbrowser
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from api import Api
FIRST, KEY, SEEN = [secrets.token_urlsafe(24)], secrets.token_urlsafe(24), [time.time()]
CAN = {n: getattr(Api(), n) for n in ('state', 'act', 'auto')}
SHIM = """<style>html{max-width:460px;margin:0 auto}</style><script>history.replaceState(0,'','/');
const ask=(n,a)=>fetch('/',{method:'POST',headers:{'X-Key':'KEY'},body:JSON.stringify([n,a])}).then(r=>r.json());
window.pywebview={api:{close:()=>{document.body.textContent='You can close this tab.';window.close()},copy:t=>navigator.clipboard.writeText(t).then(()=>true)}};
for(const n of NAMES)pywebview.api[n]=(...a)=>ask(n,a);
addEventListener('load',()=>dispatchEvent(new Event('pywebviewready')));setInterval(()=>ask('',[]),20000)</script>"""


class Page(http.server.BaseHTTPRequestHandler):
    timeout = 10      # a caller that names a length and sends nothing
    def answer(s, code, body=b'', kind='application/json'):
        s.send_response(code)
        for k, v in (('Content-Type', kind + '; charset=utf-8'), ('Content-Length', str(len(body))), ('Cache-Control', 'no-store'), ('Referrer-Policy', 'no-referrer'), ('X-Frame-Options', 'DENY')): s.send_header(k, v)
        s.end_headers(); s.wfile.write(body)
    def ours(s): return s.headers.get('Host') == f'127.0.0.1:{s.server.server_port}'      # not a site that points its name at this computer
    def do_GET(s):
        if not s.ours() or not FIRST or not secrets.compare_digest(s.path, '/?' + FIRST[0]): return s.answer(403)
        FIRST.clear(); html = (Path(__file__).parent / 'ui.html').read_text(encoding='utf-8'); shim = SHIM.replace('KEY', KEY).replace('NAMES', json.dumps(list(CAN)))
        s.answer(200, (html.replace('<head>', '<head>' + shim, 1) if '<head>' in html else shim + html).encode(), 'text/html')
    def do_POST(s):
        size = s.headers.get('Content-Length', ''); said = s.rfile.read(min(int(size), 100000) if size.isascii() and size.isdigit() else 0)      # read before any answer: Windows cuts the line of a caller whose words nobody read, and the 403 never arrives
        if not s.ours() or not secrets.compare_digest(s.headers.get('X-Key', ''), KEY): return s.answer(403)
        SEEN[0] = time.time(); n, a = json.loads(said)
        s.answer(200, json.dumps(CAN[n](*a) if n in CAN else None).encode())
    def log_message(s, *a): pass


def serve(show=webbrowser.open, quiet=150):
    web = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Page); threading.Thread(target=web.serve_forever, daemon=True).start()
    show(f'http://127.0.0.1:{web.server_port}/?{FIRST[0]}')
    while time.time() - SEEN[0] < quiet: time.sleep(min(1, quiet / 5))      # a hidden tab reports once a minute


if __name__ == '__main__': serve()
