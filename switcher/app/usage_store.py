"""One writer for usage.json: each account keeps two meters (5-hour 'hourly' and 'weekly'); the top level is the meter
that blocks (a full one, else the 5-hour one). Fed by usage_feed.py: Claude Code's own live numbers."""
import contextlib, datetime as D, json, os, time
from pathlib import Path
USAGE = Path.home() / '.claude' / 'claude-switch' / 'usage.json'


def load():
    try: return json.loads(USAGE.read_text('utf-8'))
    except Exception: return {}


@contextlib.contextmanager
def alone(file=None):
    """one writer at a time; a lock older than 10 seconds was left by a crash"""
    USAGE.parent.mkdir(parents=True, exist_ok=True); f = (file or USAGE).with_suffix('.lock'); end = time.time() + 15
    while True:
        try: os.close(os.open(f, os.O_CREAT | os.O_EXCL)); break
        except OSError:
            with contextlib.suppress(OSError):
                if time.time() - f.stat().st_mtime > 10: f.unlink()
            if time.time() > end: raise TimeoutError(f'{f.name} is held by another program')
            time.sleep(.02)
    try: yield
    finally: f.unlink(missing_ok=True)


def patient(do):
    """Windows refuses for a moment while another program reads or replaces the file"""
    for left in range(100, -1, -1):
        try: return do()
        except FileNotFoundError: raise
        except OSError:
            if not left: raise
            time.sleep(.02)


def stored():
    """what the file holds, for the writer: one that cannot be read now is no empty one"""
    try: d = json.loads(patient(lambda: USAGE.read_text('utf-8')))
    except FileNotFoundError: return {}
    except ValueError: return {}                       # damaged: nothing in it can be saved
    return d if isinstance(d, dict) else {}


def now(all_):
    """the usage as it is at this moment: a meter whose reset has passed counts as 0 until it is measured again. For showing only; the file keeps the last measurement"""
    out = {}
    for account, e in all_.items():
        if not isinstance(e, dict): continue
        def fresh(m):
            try: r = D.datetime.fromisoformat(m['resets_at']) if m.get('resets_at') else None
            except (TypeError, ValueError): r = None
            return {**m, 'percent': 0, 'resets': '', 'passed': True} if r and D.datetime.now() >= r else m
        meters = {k: fresh(e[k]) for k in ('hourly', 'weekly') if isinstance(e.get(k), dict)}
        top = next((meters[k] for k in ('weekly', 'hourly') if k in meters and (meters[k].get('percent') or 0) >= 100), meters.get('hourly') or meters.get('weekly') or fresh({k: v for k, v in e.items() if k not in ('hourly', 'weekly')}))
        out[account] = {**top, **meters}
    return out


def save(account, label, percent, window, resets, resets_at=None):
    """Store one reading of the meter `window` ("5-hour" or "weekly"); returns the whole file's data. `resets`: words to show, `resets_at`: the moment itself"""
    with alone(): return _save(account, label, percent, window, resets, resets_at)


def _save(account, label, percent, window, resets, resets_at):
    all_ = stored()
    new = {'label': label, 'percent': int(percent), 'window': window, 'resets': resets, 'seen': D.datetime.now().isoformat(timespec='seconds')}
    kind, r = 'weekly' if window == 'weekly' else 'hourly', resets_at
    if not r and int(percent) >= 95 and all_.get(account): return all_      # a full label without a reset time is an old one: its reset has passed (2026-12-24: it hid a reset)
    new['resets_at'] = r.isoformat(timespec='minutes') if r else None
    old = all_.get(account, {})
    meters = {k: old[k] for k in ('hourly', 'weekly') if isinstance(old.get(k), dict)}
    if not meters and old.get('percent') is not None: meters['hourly'] = {k: old.get(k) for k in ('label', 'percent', 'window', 'resets', 'seen')}
    was = meters.get(kind, {})
    meters[kind] = new
    top = next((meters[k] for k in ('weekly', 'hourly') if k in meters and meters[k]['percent'] >= 100), meters.get('hourly') or new)
    if {k: was.get(k) for k in ('percent', 'window', 'resets')} != {k: new[k] for k in ('percent', 'window', 'resets')} or \
       was.get('seen', '')[:16] != new['seen'][:16]:
        all_[account] = {**top, **meters}
        tmp = USAGE.with_suffix('.tmp'); tmp.write_text(json.dumps(all_)); patient(lambda: os.replace(tmp, USAGE))
    return all_
