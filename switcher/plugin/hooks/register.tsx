import type { Register } from 'claude-code'

type Known = { accounts: string[]; current: string | null; say?: Record<string, string> }      // say: the words of the menu in the person's language

// The installer puts the app in %LOCALAPPDATA%; PowerShell finds it for each user, spaces in the path included.
const q = (a: string) => "'\"" + a.replace(/'/g, "''") + "\"'"      // in quotes for cmd too: python.cmd would take an & in a name for a second command
const ps = (cmd: string) => ['powershell', '-NoProfile', '-NonInteractive', '-Command',
  "$a=Join-Path $env:LOCALAPPDATA 'claude-account-switcher\\app'; " + cmd]
// Linux and macOS: Claude+ keeps it in its own folder.
const sh = (args: string[]) => ['sh', '-c', 'd="$HOME/.claude-plus/switcher/app"; exec "$d/python" -u "$d/switch.py" "$@"', 'sh', ...args]
const run = async ($: any, ...args: string[]) =>
  $.process.run((await $.session.info()).platform !== 'windows' ? sh(args) : ps("& (Join-Path $a 'python.cmd') -u (Join-Path $a 'switch.py') " + args.map(q).join(' ')), { timeoutMs: 15000 })

// Claude opens the right-click menu without waiting for a slow answer, and asks anew for every new spot. So the rows come
// from memory at once; the shared list is read behind them, and the menu is drawn again only when it changed.
let now: Known = { accounts: [], current: null }
const DIRECT = 5                              // more accounts than this: the rest is in the accounts window, which always has its own row

const T = (text: string, fill = '') => (now.say?.[text] ?? text).replace('{0}', () => fill)
const show = ($: any, v: any) => {
  if (!v || !Array.isArray(v.accounts) || JSON.stringify([v.accounts, v.current, v.say]) === JSON.stringify([now.accounts, now.current, now.say])) return
  now = { accounts: v.accounts, current: v.current ?? null, say: v.say }
  $.ui.invalidate('ui.render')
}
const reread = async ($: any) => show($, await $.store.get('accounts'))
const refresh = async ($: any) => {
  await reread($)
  const r = await run($, 'json')
  if (r.exitCode !== 0) return
  const s = JSON.parse(r.stdout)
  const v = { accounts: s.accounts, current: s.current, say: s.say }
  await $.store.set('accounts', v)
  show($, v)
}

export const register: Register = on => {
  on('session.start', async ($, e, next) => {
    $.ui.status(undefined)                    // clear the 2.0 status-line label
    void refresh($).catch(() => {})
    return next(e)
  })

  on('ui.render', { component: 'ContextMenu' }, ($, e) => {
    const { Box, Button } = $.ui.resolve(e)
    void reread($).catch(() => {})            // another chat may have learned of a new account
    const others = now.accounts.filter(a => a !== now.current)
    const press = (name: string) => async () => {
      const r = await run($, 'switch', name)
      if (r.exitCode !== 0) { $.ui.toast(String(r.stderr).replace(/^error:\s*/, '').trim() || T('Could not switch')); void refresh($) }
    }
    const all = async () => {
      const r = await run($, 'window')
      if (r.exitCode !== 0) $.ui.toast(T('Could not open the accounts window'))
    }
    return (
      <Box flexDirection="column">
        {others.slice(0, DIRECT).map(name => (
          <Button key={'switch:' + name} onPress={press(name)}>{T('Switch to {0}', name)}</Button>
        ))}
        <Button key="manage" onPress={all}>{T('Accounts…')}</Button>
      </Box>
    )
  })
}
