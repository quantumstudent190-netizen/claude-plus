"""One writer for usage.json: each account keeps two meters (5-hour 'hourly' and 'weekly'); the top level is the meter
that blocks (a full one, else the 5-hour one). Fed by the badge (Claude's on-screen usage label) and by usage_feed.py
(Claude Code's own live rate-limit reading, so the figures are never stale)."""
import datetime as D, json, os, re
from pathlib import Path
USAGE = Path.home() / '.claude' / 'claude-switch' / 'usage.json'
DAY = r'(Mon|Tue|Wed|Thu|Fri|Sat|Sun|Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)'


def reset_at(entry):
    """When an account's limit resets, from Claude's label ("4:40 PM", "Mon 9:00 AM", "Dec 20, 9:00 AM"), or None."""
    import datetime as D
    try:
        seen = D.datetime.fromisoformat(entry['seen']); txt = (entry.get('resets') or '').strip()
    except Exception: return None
    for fmt in ('%I:%M %p', '%a %I:%M %p', '%b %d, %I:%M %p', '%b %d %I:%M %p'):
        try: t = D.datetime.strptime(txt, fmt)
        except ValueError: continue
        if fmt == '%I:%M %p':
            r = D.datetime.combine(seen.date(), t.time()); return r if r > seen else r + D.timedelta(days=1)
        if fmt.startswith('%a'):
            wd = ['mon','tue','wed','thu','fri','sat','sun'].index(txt[:3].lower())
            days = (wd - seen.weekday()) % 7
            r = D.datetime.combine(seen.date() + D.timedelta(days=days), t.time()); return r if r > seen else r + D.timedelta(days=7)
        r = t.replace(year=seen.year)
        return r if r > seen - D.timedelta(days=1) else r.replace(year=seen.year + 1)
    return None


def load():
    try: return json.loads(USAGE.read_text('utf-8'))
    except Exception: return {}


def now(all_):
    """the usage as it is at this moment: a meter whose reset has passed counts as 0 until it is measured again. For showing only; the file keeps the last measurement"""
    out = {}
    for account, e in all_.items():
        if not isinstance(e, dict): continue
        def fresh(m):
            try: r = D.datetime.fromisoformat(m['resets_at']) if m.get('resets_at') else reset_at(m)
            except (TypeError, ValueError): r = None
            return {**m, 'percent': 0, 'resets': '', 'passed': True} if r and D.datetime.now() >= r else m
        meters = {k: fresh(e[k]) for k in ('hourly', 'weekly') if isinstance(e.get(k), dict)}
        top = next((meters[k] for k in ('weekly', 'hourly') if k in meters and (meters[k].get('percent') or 0) >= 100), meters.get('hourly') or meters.get('weekly') or fresh({k: v for k, v in e.items() if k not in ('hourly', 'weekly')}))
        out[account] = {**top, **meters}
    return out


def save(account, label, percent, window, resets, resets_at=None):
    """Store one reading; returns the whole file's data. resets_at (datetime) is worked out from `resets` when not given."""
    all_ = load()
    new = {'label': label, 'percent': int(percent), 'window': window, 'resets': resets, 'seen': D.datetime.now().isoformat(timespec='seconds')}
    # the meter's own name decides; a day in the reset time only counts when the name says neither (owner 2026-12-21:
    # a 5-hour meter that resets after midnight reads "Tue 1:30 AM" and was filed as weekly)
    name = (window or '').lower()
    kind = 'hourly' if 'hour' in name else 'weekly' if 'week' in name or re.match(DAY, resets or '') else 'hourly'
    new['window'] = 'weekly' if kind == 'weekly' else window
    r = resets_at or reset_at(new)
    if not r and int(percent) >= 95 and all_.get(account): return all_      # a full label without a reset time is an old one: its reset has passed (2026-12-24: it hid a reset)
    new['resets_at'] = r.isoformat(timespec='minutes') if r else None
    old = all_.get(account, {})
    meters = {k: old[k] for k in ('hourly', 'weekly') if isinstance(old.get(k), dict)}
    # a "weekly" reading that resets within 5 hours at the very minute the 5-hour meter resets is a 5-hour reading filed
    # under the wrong meter (owner 2026-12-20: a 97% "weekly" that was really the 5-hour figure)
    h = meters.get('hourly', {})
    if kind == 'weekly' and r and h.get('resets_at') == new['resets_at'] and r - D.datetime.now() <= D.timedelta(hours=5, minutes=1):
        kind = 'hourly'; new['window'] = '5-hour'; new['label'] = new['label'].replace('weekly', '5-hour')
    if not meters and old.get('percent') is not None: meters['hourly'] = {k: old.get(k) for k in ('label', 'percent', 'window', 'resets', 'seen')}
    was = meters.get(kind, {})
    meters[kind] = new
    top = next((meters[k] for k in ('weekly', 'hourly') if k in meters and meters[k]['percent'] >= 100), meters.get('hourly') or new)
    if {k: was.get(k) for k in ('percent', 'window', 'resets')} != {k: new[k] for k in ('percent', 'window', 'resets')} or \
       was.get('seen', '')[:16] != new['seen'][:16]:
        all_[account] = {**top, **meters}
        USAGE.parent.mkdir(parents=True, exist_ok=True)
        tmp = USAGE.with_suffix('.tmp'); tmp.write_text(json.dumps(all_)); os.replace(tmp, USAGE)
    return all_
