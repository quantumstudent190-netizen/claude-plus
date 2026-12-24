"""PreToolUse on Agent: a new helper (subagent) starts only if the usage forecast has room for its kind (Haiku, Sonnet, Opus, Fable).
There is no fixed count; chats that want helpers share the room. The goal and the on switch are in the Claude+ window (right-click in a chat, Accounts…, then the slider button);
off = this hook does nothing. The keeper and the advisor always start: other rules wait for them."""
import json, os, sys
sys.path.insert(0, os.path.expandvars(r'%LOCALAPPDATA%\claude-account-switcher\app'))


def main():
    e = json.load(sys.stdin); i = e.get('tool_input') or {}; who = str(i.get('subagent_type') or '')
    if e.get('tool_name') != 'Agent' or e.get('agent_id'): return      # (only the main chat's own starts)
    if who.split(':')[-1] in ('logger-keeper', 'opus-advisor'): return
    import primed
    if primed.on(): print('No new helper now: the account switch is waiting for every chat to stop. Save your state and stop; you are woken after the switch.', file=sys.stderr); sys.exit(2)
    import pace
    what = pace.kind(i.get('model') or who); ok, why = pace.start(what=what, chat=str(e.get('session_id') or ''))
    if not ok: print(f'No new {what.capitalize()} helper now, the usage forecast has no room for one. {why}. Take a cheaper kind that fits, wait, or do this step yourself.', file=sys.stderr); sys.exit(2)


if __name__ == '__main__':
    try: main()
    except Exception as x: print('pace_gate:', type(x).__name__, x, file=sys.stderr)      # a fault here never blocks work
