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


def session_account(names):
    """the account this reading belongs to: the session's own sign-in (CLAUDE_CODE_USER_EMAIL, set per session by the
    app), named as in the switcher; with none given, nothing (the account in use now is not a safe guess). A session started before a switch still measures
    its old account, so that guess filed the other account's used-up week under this one (2026-12-20)."""
    import os
    mine = os.environ.get('CLAUDE_CODE_ACCOUNT_UUID')
    if mine:                                             # the app tells each chat the number of its account: no name has to be known
        import switch as S
        hit = [n for n in names if S.owner_id(n) == mine]
        if hit: return hit[0]
        now = S.state()['current']                       # an account just added has no saved copy yet: it is the one signed in now
        try:
            if now and S.read_config().get('lastKnownAccountUuid') == mine: return now
        except (S.Fail, OSError, ValueError): pass
    email = os.environ.get('CLAUDE_CODE_USER_EMAIL', '').strip().lower()
    if email:
        try:
            sys.path.insert(0, os.path.expanduser('~/.claude-plus/logger')); import logger
            label = ((logger.state_get('accountname', email) or [{}])[0].get('value') or '').lower()
        except Exception: label = ''
        hit = [n for n in names if label.split()[:1] == [n.lower()]]
        if len(hit) == 1: return hit[0]
        return None                                  # a sign-in the switcher does not know: store nothing rather than guess
    return None   # no sign-in given (2026-12-20: such a reader filed the other account's used-up week as this one's): never guess


if __name__ == '__main__':
    import switch as S
    account = session_account(list(S.accounts()))
    if not account: sys.exit('this session\'s account is not one the switcher knows: nothing stored')
    limits = json.loads(sys.argv[1] if len(sys.argv) > 1 else '[]')
    try:   # one line per reading: which session account it was filed under (names and figures only, no keys)
        import os, time
        with open(S.state_path().parent / 'usage_feed.log' if hasattr(S, 'state_path') else os.path.expanduser('~/.claude/claude-switch/usage_feed.log'), 'a', encoding='utf-8') as f:
            f.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')} pid {os.getppid()} env {'set' if os.environ.get('CLAUDE_CODE_USER_EMAIL') else 'missing'} -> {account}: "
                    + ', '.join(f"{l.get('kind')} {l.get('percentUsed')}%" for l in limits) + '\n')
    except Exception: pass
    print(feed(limits, account))
