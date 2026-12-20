"""Feeds Claude Code's own live rate-limit reading into usage.json for the signed-in account, so the badge, the
account window and auto switch never work from a stale figure.
Usage: usage_feed.py '[{"kind": "five_hour", "percentUsed": 63, "resetsAt": "2026-12-19T19:50:00Z"}, ...]'"""
import datetime as D, json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import usage_store

WINDOWS = {'five_hour': ('5-hour', 'hourly'), 'seven_day': ('weekly', 'weekly')}


def feed(limits, account):
    """Store each known window; returns how many were stored. Unknown kinds are skipped."""
    n = 0
    for lim in limits:
        if lim.get('kind') not in WINDOWS or lim.get('percentUsed') is None: continue
        window, kind = WINDOWS[lim['kind']]
        at = D.datetime.fromisoformat(lim['resetsAt'].replace('Z', '+00:00')).astimezone().replace(tzinfo=None) if lim.get('resetsAt') else None
        if at is None: resets = None
        elif kind == 'hourly': resets = at.strftime('%I:%M %p').lstrip('0')
        else: resets = at.strftime('%b %d, %I:%M %p').replace(' 0', ' ')
        pct = round(float(lim['percentUsed']))
        usage_store.save(account, f'Claude Code: {pct}% of {window} limit', pct, window, resets, at)
        n += 1
    return n


def session_account(names, current):
    """the account this reading belongs to: the session's own sign-in (CLAUDE_CODE_USER_EMAIL, set per session by the
    app), named as in the switcher; else the switcher's current one. A session started before a switch still measures
    its old account, so 'current' alone filed the other account's used-up week under this one (2026-12-20)."""
    import os
    email = os.environ.get('CLAUDE_CODE_USER_EMAIL', '').strip().lower()
    if email:
        try:
            sys.path.insert(0, os.path.expanduser('~/.claude/logger')); import logger
            label = ((logger.state_get('accountname', email) or [{}])[0].get('value') or '').lower()
        except Exception: label = ''
        hit = [n for n in names if label.split()[:1] == [n.lower()]]
        if len(hit) == 1: return hit[0]
        return None                                  # a sign-in the switcher does not know: store nothing rather than guess
    return current


if __name__ == '__main__':
    import switch as S
    account = session_account(list(S.accounts()), S.state().get('current'))
    if not account: sys.exit('this session\'s account is not one the switcher knows: nothing stored')
    print(feed(json.loads(sys.argv[1] if len(sys.argv) > 1 else '[]'), account))
