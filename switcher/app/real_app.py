"""python real_app.py    only for a test machine (Linux or macOS) with the real Claude app and nobody signed in: two pretend sign-ins, and the real app is closed and
opened by the real switch. It refuses when somebody is signed in. What it cannot show: a real account, and chats that wake."""
import json, os, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent)); import switch as S
if not S.POSIX or not os.environ.get('CI'): sys.exit('only for a test machine')
def until(what, f, most=90):
    end = time.time() + most
    while not f():
        assert time.time() < end, what
        time.sleep(.5)
S.launch(); until('the app did not open', S.window_open); until('no settings file', (S.DATA / 'config.json').exists); time.sleep(8)
assert not any(k in S.read_config() for k in S.KEYS), 'somebody is signed in here'
print('open:', len(S.app_pids()), 'parts; sign-in files:', [f for f in S.FILES if (S.DATA / f).exists()])
t = time.time(); S.close_app(); print(f'closed in {time.time() - t:.1f} s'); assert not S.app_pids()
def pretend(who): S.write_config({**S.read_config(), 'oauth:tokenCache': 'pretend-' + who, 'lastKnownAccountUuid': who}); [(S.DATA / f).write_bytes(who.encode()) for f in S.FILES if 'Network' not in f]
who = lambda name: (json.loads((S.HOME / 'accounts' / name / 'auth.json').read_text()).get('lastKnownAccountUuid'), (S.HOME / 'accounts' / name / 'Cookies').read_bytes())
pretend('one'); S.save('One'); S.sign_out_locally(); s = S.state(); s['current'] = 'Two'; S.put_state(s); pretend('two'); S.save('Two')
assert who('One') == ('one', b'one') and who('Two') == ('two', b'two')
asks = []; real = S.open_app; S.open_app = lambda: (asks.append((S.read_config().get('lastKnownAccountUuid'), (S.DATA / 'Cookies').read_bytes())), real())      # what lies there at the moment the app opens
for to, want in (('One', 'one'), ('Two', 'two')):
    s = S.state(); s['current'] = {'One': 'Two', 'Two': 'One'}[to]; S.put_state(s); t = time.time(); assert S.main(['switch', to, '--here']) == 0
    assert asks[-1] == (want, want.encode()), asks[-1]; until('the app did not open again', S.window_open); print(f'switched to {to}, the app is open again after {time.time() - t:.1f} s'); time.sleep(5)
S.open_link('00000000-0000-0000-0000-000000000000'); time.sleep(5); assert S.window_open(), 'a link must not end the app'
S.close_app(); print('ok: the real app closes, changes its sign-in and opens again')
