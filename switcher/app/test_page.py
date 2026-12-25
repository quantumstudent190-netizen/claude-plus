"""The accounts page in the browser: the first key works once, a stranger gets nothing, and it ends by itself. Own temporary folders, no browser is opened."""
import http.client, json, os, re, tempfile, threading, time
from pathlib import Path
T = Path(tempfile.mkdtemp()); (T / 'data').mkdir(); (T / 'data/config.json').write_text('{"oauth:tokenCache": "x", "lastKnownAccountUuid": "u1"}')
os.environ.update(CLAUDE_SWITCH_DATA=str(T / 'data'), CLAUDE_SWITCH_HOME=str(T / 'home')); (T / 'home/accounts/Work').mkdir(parents=True); (T / 'home/accounts/Work/auth.json').write_text('{"lastKnownAccountUuid": "u1"}')
import page
url = []; t = threading.Thread(target=page.serve, args=(url.append, 2.5)); t.start()
while not url: time.sleep(.05)
port, path = re.match(r'http://127\.0\.0\.1:(\d+)(/.+)', url[0]).groups()
def ask(method, path, body=None, **h):
    c = http.client.HTTPConnection('127.0.0.1', int(port), timeout=5); c.request(method, path, body, h); r = c.getresponse(); return r.status, r.read().decode()
assert ask('GET', '/')[0] == ask('GET', '/?wrong')[0] == ask('GET', path, Host='evil.example')[0] == 403
code, html = ask('GET', path); key = re.search(r"'X-Key':'([^']+)'", html)[1]; assert code == 200 and 'pywebview' in html and key not in url[0]
assert ask('GET', path)[0] == 403, 'the address in the list of programs is worth nothing any more'
call = lambda n, *a, **h: ask('POST', '/', json.dumps([n, a]), **{'X-Key': key, **h})
assert call('state', **{'X-Key': 'no'})[0] == call('state', Host='evil.example')[0] == 403
s = json.loads(call('state')[1]); assert s['accounts'] == ['Work'] and s['current'] == 'Work', s
assert json.loads(call('act', 'switch', 'Nobody')[1])['ok'] is False and json.loads(call('act', 'burn', 'Work')[1])['ok'] is False and call('__class__')[1] == 'null'
assert json.loads(call('auto', False)[1]) is False and json.loads(call('auto')[1]) is False
t.join(8); assert not t.is_alive(), 'it ends when the page is closed'
print('ok: the page works, strangers get nothing, and it ends by itself')
