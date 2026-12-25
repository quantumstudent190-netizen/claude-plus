"""What the accounts page can ask for, in the window (ui.py) and in the browser (page.py)."""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent)); import switch as S

class Api:
    def state(self):
        s = json.loads(S.run('json', '', False)); s['logo'] = self.logo()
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
            return {'ok': False, 'msg': f'Could not start: {e}'}
    def pace(self):
        import pace
        return pace.look()
    def pace_set(self, key, value):
        import pace
        try: pace.change(key, value); return {'ok': True, **pace.look()}
        except (ValueError, OSError) as e: return {'ok': False, 'msg': str(e)}
    def auto(self, on=None):
        s = S.state()
        if on is not None: s['autoSwitch'] = bool(on); S.put_state(s)
        return s.get('autoSwitch') is not False
    def logo(self): return None
