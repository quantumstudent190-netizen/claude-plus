"""PreToolUse on Agent: a new helper (subagent) waits while your usage pace is too fast. The goal, the most helpers and the
on switch are in the Claude+ window (type /account, then the slider button); off = this hook does nothing."""
import json, os, sys
sys.path.insert(0, os.path.expandvars(r'%LOCALAPPDATA%\claude-account-switcher\app'))


def main():
    e = json.load(sys.stdin)
    if e.get('tool_name') != 'Agent' or e.get('agent_id'): return      # (only the main chat's own starts)
    import pace
    ok, why = pace.start()
    if not ok: print('No new helper now, the usage pace is full. ' + why + '. Wait for one to finish, or do this step yourself.', file=sys.stderr); sys.exit(2)


if __name__ == '__main__':
    try: main()
    except Exception as x: print('pace_gate:', type(x).__name__, x, file=sys.stderr)      # a fault here never blocks work
