"""The hidden browser dies or is closed, also in the middle of a sync: the next page is signed in again. And big files upload.
python test_again.py   (after `setup.py browser on`; uses its own pretend cookie bridge, never your sign-ins)"""
import http.server, json, os, queue, re, subprocess, tempfile, threading, time
from pathlib import Path
import psutil
HERE = Path(__file__).resolve().parent
WIN = os.name == "nt"; APP = [f for f in (HERE.parent / "gunwale-app/gunwale.exe", Path(os.environ.get("LOCALAPPDATA", "")) / "Programs/Gunwale/gunwale.exe") if f.is_file()] if WIN else [f for f in (HERE.parent / "moli").rglob("moli") if f.is_file()]
if WIN: os.environ["USERPROFILE"] = str(Path(os.environ["LOCALAPPDATA"]).parent.parent)      # Windows lets nobody drive the web engine when the home folder is a made-up one, as in all_tests.py; nothing is written there
if not APP or not (HERE / "node_modules").is_dir(): print("left out: the hidden browsers are not installed here (`setup.py browser on`)"); raise SystemExit
wait = 0.0; asked = threading.Event()
PAGE = b"<title>lab</title><input type=file id=f aria-label=film><script>f.onchange=async()=>{let n=0,F=f.files[0];for(let i=0;i<F.size;i+=4e6){const d=new FormData();d.append('m',F.slice(i,i+4e6));await fetch('/',{method:'POST',body:d});n++}document.title='sent '+F.size+' in '+n}</script>"


class Site(http.server.BaseHTTPRequestHandler):
    def do_GET(s): b = PAGE + b"<p>" + (b"signed in" if "sid=ok" in s.headers.get("Cookie", "") else b"signed OUT"); s.send_response(200); s.send_header("Content-Type", "text/html"); s.end_headers(); s.wfile.write(b)
    def do_POST(s): s.rfile.read(int(s.headers["Content-Length"])); s.send_response(200); s.send_header("Content-Length", "0"); s.end_headers()
    def log_message(s, *a): pass


class Bridge(Site):
    def do_POST(s):
        s.rfile.read(int(s.headers["Content-Length"])); asked.set(); time.sleep(wait)
        b = json.dumps([{"name": "sid", "value": "ok", "domain": "127.0.0.1", "path": "/", "expires": time.time() + 9999, "hostOnly": True, "secure": False, "sameSite": "Lax"}] if s.path == "/get" else {}).encode()
        s.send_response(200); s.send_header("Content-Length", str(len(b))); s.end_headers(); s.wfile.write(b)


web, bridge = [http.server.ThreadingHTTPServer(("127.0.0.1", 0), h) for h in (Site, Bridge)]
for w in (web, bridge): threading.Thread(target=w.serve_forever, daemon=True).start()
work = tempfile.mkdtemp(); Path(work, "token.txt").write_text("t"); got = queue.Queue(); n = 0
p = subprocess.Popen(["node", str(HERE / "gunwale.js")], cwd=work, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, encoding="utf-8", env={**os.environ, "GUNWALE_SYNC": work, "GUNWALE_PORT": str(bridge.server_address[1])})
threading.Thread(target=lambda: [got.put(x) for x in p.stdout], daemon=True).start()
def ask(method, **params):
    global n; n += 1; p.stdin.write(json.dumps({"jsonrpc": "2.0", "id": n, "method": method, "params": params}) + "\n"); p.stdin.flush()
    while True:
        r = json.loads(got.get(timeout=60))
        if r.get("id") == n: return r
def do(tool, **a): return "\n".join(c.get("text", "") for c in ask("tools/call", name="browser_" + tool, arguments=a)["result"]["content"])
def state():
    go = lambda: do("navigate", url=f"http://127.0.0.1:{web.server_address[1]}/")
    if "has been closed" in go(): go()                             # asked for in the very instant of the crash: an open error, never a signed-out page
    return "signed in" in do("evaluate", function="() => document.body.innerText")
def kill(): [c.kill() for c in psutil.Process(p.pid).children(recursive=True)]
bad = []
def check(what, ok): print(("ok    " if ok else "WRONG ") + what, flush=True); ok or bad.append(what)
try:
    ask("initialize", protocolVersion="2025-06-18", capabilities={}, clientInfo={"name": "test", "version": "1"})
    check("signed in at the start", state())
    do("close"); check("signed in after browser_close", state())
    kill(); time.sleep(1); check("signed in after a crash", state())
    for pause in (0, .3, 1.2):                                   # it dies while a sync waits for the bridge; the next page is asked for before or after the answer
        wait = 1.0; asked.clear(); asked.wait(10); kill(); time.sleep(pause); check(f"signed in after a crash in the middle of a sync, {pause} s later", state()); wait = 0.0
    film = Path(work, "film.bin"); film.write_bytes(b"A" * 24_000_000)
    page = do("snapshot"); do("click", target=re.search(r'"film".*?\[ref=(\w+)\]', page)[1], element="film"); r = do("file_upload", paths=[str(film)]); t = ""
    for _ in range(15):
        if "sent " in (t := do("evaluate", function="() => document.title")): break
        time.sleep(1)
    check("24 MB file sent in pieces" + ("" if "sent 24000000 in 6" in t else ": " + (r + t)[:300]), "sent 24000000 in 6" in t)
finally: kill(); p.kill()
print("ALL OK" if not bad else f"{len(bad)} wrong"); raise SystemExit(bool(bad))
