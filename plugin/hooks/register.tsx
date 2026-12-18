import type { Register } from 'claude-code'

// The installer puts the app in %LOCALAPPDATA%; PowerShell finds it for each user, spaces in the path included.
const q = (a: string) => "'" + a.replace(/'/g, "''") + "'"
const ps = (cmd: string) => ['powershell', '-NoProfile', '-NonInteractive', '-Command',
  "$a=Join-Path $env:LOCALAPPDATA 'claude-account-switcher\\app'; " + cmd]
const run = ($: any, ...args: string[]) =>
  $.process.run(ps("& (Join-Path $a 'python.cmd') -u (Join-Path $a 'switch.py') " + args.map(q).join(' ')), { timeoutMs: 15000 })
// Start-Process hands the window no pipes of ours, so this returns at once.
const openWindow = ($: any) => $.process.run(ps("Start-Process -WindowStyle Hidden (Join-Path $a 'open.cmd')"), { timeoutMs: 15000 })

export const known = async ($: any): Promise<Known> => {
  const v = await $.store.get('accounts')
  return v && Array.isArray(v.accounts) ? v : { accounts: [], current: null }
}
const refresh = async ($: any) => {
  const r = await run($, 'json')
  if (r.exitCode !== 0) return
  const s = JSON.parse(r.stdout)
  await $.store.set('accounts', { accounts: s.accounts, current: s.current })
}

export const register: Register = on => {
  on('session.start', async ($, e, next) => {
    $.ui.status(undefined)                    // clear the 2.0 status-line label
    void refresh($).catch(() => {})
    return next(e)
  })

  // The account name in the free space of the row under the message box: a
  // cell of width 0 floats a strip over that row; label.tsx centres the name
  // in the widest gap between the app's own chips, so it never covers them.
  on('ui.render', { component: 'BesidePrompt' }, async ($, e, next) => {
    const { current } = await known($)
    const { Box, Client } = $.ui.resolve(e) as any
    const w = Math.min(90, e.props.floatColumns)
    if (w < 12) return next(e)
    return (
      <Box key="account" width={0} height={1}>
        <Box position="absolute" right={0} bottom={0} width={w} height={1}>
          <Client key="label" module="./label.tsx" props={current || 'Accounts'} width={w} height={1} />
        </Box>
      </Box>
    )
  })
  on('ui.message', async ($, e) => {
    if ((e as any).data === 'open') await openWindow($)
    return {}
  })

  on('ui.render', { component: 'ContextMenu' }, async ($, e) => {
    const { Box, Button, Text } = $.ui.resolve(e)
    const { accounts, current } = await known($)
    const others = accounts.filter(a => a !== current)
    const press = (name: string) => async () => {
      const r = await run($, 'switch', name)
      if (r.exitCode !== 0) { $.ui.toast(String(r.stderr).replace(/^error:\s*/, '').trim() || 'Could not switch'); void refresh($) }
    }
    return (
      <Box flexDirection="column">
        {others.map(name => (
          <Button key={'switch:' + name} onPress={press(name)}>Switch to {name}</Button>
        ))}
        <Button key="manage" onPress={() => openWindow($)}>
          Accounts… <Text dimColor>{current ? 'On ' + current : 'Add or name accounts'}</Text>
        </Button>
      </Box>
    )
  })
}
