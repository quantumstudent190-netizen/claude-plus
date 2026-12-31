"""What the accounts page can ask for, in the window (ui.py) and in the browser (page.py)."""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent)); import switch as S
from words import T, spoken

class Api:
    def state(self):
        s = json.loads(S.run('json', '', False)); s['logo'] = self.logo(); s['words'] = spoken()
        return s
    def act(self, cmd, name):
        name = str(name).strip()
        try:
            if cmd == 'remove': return {'ok': True, 'msg': S.run('remove', name, False)}
            if cmd not in ('switch', 'add', 'save'): return {'ok': False, 'msg': 'unknown action'}
            S.run_checks(cmd, name); S.detach([cmd, name])
            return {'ok': True}
        except S.Fail as e:
            return {'ok': False, 'msg': str(e)}
        except Exception as e:                                   # never fail silently
            return {'ok': False, 'msg': T('Could not start: {0}', e)}
    def auto(self, on=None):
        s = S.state()
        if on is not None: s['autoSwitch'] = bool(on); S.put_state(s)
        return s.get('autoSwitch') is not False
    def logo(self):
        import base64; from pathlib import Path
        return 'data:image/svg+xml;base64,' + base64.b64encode((Path(__file__).parent / 'icon.svg').read_bytes()).decode()
