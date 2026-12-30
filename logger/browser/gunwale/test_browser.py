"""The real hidden browser on a small local page: python test_browser.py   (after `setup.py browser on`)"""
import http.server, json, os, queue, re, subprocess, sys, tempfile, threading, time
from pathlib import Path
HERE = Path(__file__).resolve().parent
WIN = os.name == "nt"; APP = [f for f in (HERE.parent / "gunwale-app/gunwale.exe", Path(os.environ.get("LOCALAPPDATA", "")) / "Programs/Gunwale/gunwale.exe") if f.is_file()] if WIN else [f for f in (HERE.parent / "moli").rglob("moli") if f.is_file()]
if WIN: os.environ["USERPROFILE"] = str(Path(os.environ["LOCALAPPDATA"]).parent.parent)      # Windows lets nobody drive the web engine when the home folder is a made-up one, as in all_tests.py; nothing is written there
if not APP or not (HERE / "node_modules").is_dir(): print("left out: the hidden browsers are not installed here (`setup.py browser on`)"); raise SystemExit
PAGE = b"<title>lab</title><input id=t aria-label=box><button onclick=\"document.title=t.value+'|'+event.isTrusted\">Post</button><div contenteditable aria-label=rich role=textbox>x</div>"


class Page(http.server.BaseHTTPRequestHandler):
    def do_GET(s): s.send_response(200); s.send_header("Content-Type", "text/html"); s.end_headers(); s.wfile.write(PAGE)
    def log_message(s, *a): pass


web = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Page); threading.Thread(target=web.serve_forever, daemon=True).start()
work = tempfile.mkdtemp(); got = queue.Queue()
p = subprocess.Popen(["node", str(HERE / "gunwale.js")], cwd=work, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, encoding="utf-8")
threading.Thread(target=lambda: [got.put(x) for x in p.stdout], daemon=True).start()
def ask(i, method, params):
    p.stdin.write(json.dumps({"jsonrpc": "2.0", "id": i, "method": method, "params": params}) + "\n"); p.stdin.flush()
    while True:
        r = json.loads(got.get(timeout=60))
        if r.get("id") == i: return r
n = 1
def do(tool, **a):
    global n; n += 1; return "\n".join(c.get("text", "") for c in ask(n, "tools/call", {"name": "browser_" + tool, "arguments": a})["result"]["content"])
try:
    ask(1, "initialize", {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "test", "version": "1"}})
    do("navigate", url=f"http://127.0.0.1:{web.server_address[1]}/")
    page = do("snapshot")                                           # one look: a second one lists only what changed
    def ref(what):
        m = re.search(what + r".*?\[ref=(\w+)\]", page); assert m, page; return m[1]
    do("type", target=ref('textbox "box"'), element="box", text="hello"); do("click", target=ref('button "Post"'), element="Post")
    do("type", target=ref('textbox "rich"'), element="rich", text="long text")
    end = do("evaluate", function="() => document.title + ' / ' + document.querySelector('[contenteditable]').textContent + ' / ' + navigator.userAgent")
    assert "hello|true / long text / " in end, end
    ADMIN = False
    if WIN: import ctypes; ADMIN = bool(ctypes.windll.shell32.IsUserAnAdmin())      # then it takes the small Chrome of Playwright
    assert ("Chrome/" if ADMIN else "Edg/" if WIN else "automated") in end, "its own browser is here but was not used: " + end
    mine = Path(tempfile.gettempdir(), "claude-gunwale-profiles") / f"{p.pid}-1"
    if WIN:                                                         # never on the screen, never the keyboard
        import psutil
        from ctypes import wintypes as w
        u = ctypes.windll.user32; kin = {c.pid for c in psutil.Process(p.pid).children(recursive=True)}; seen = []
        def one(h, _):
            d = w.DWORD(); u.GetWindowThreadProcessId(h, ctypes.byref(d))
            if d.value in kin and u.IsWindowVisible(h): seen.append(h)
            return True
        u.EnumWindows(ctypes.WINFUNCTYPE(w.BOOL, w.HWND, w.LPARAM)(one), 0); assert len(kin) > 4 and not seen and mine.is_dir() != ADMIN, (len(kin), seen, mine)
    p.stdin.close(); assert p.wait(30) == 0; end = time.time() + 20
    while WIN and (mine.exists() or not ADMIN and any(map(psutil.pid_exists, kin))): assert time.time() < end, "something stayed behind"; time.sleep(.2)
    assert os.listdir(work) == [], os.listdir(work)
    print("browser OK: typed, clicked, rich text, clean end")
finally:
    if p.poll() is None: p.kill()
