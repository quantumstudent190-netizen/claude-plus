import { atom, read, update } from 'claude-code'
import type { EngineInterface, Register, RenderChildren } from 'claude-code'
import type { Snapshot, Usage } from '../types'

const EMPTY: Snapshot = { goals: [], todos: [], notes: [], accounts: [], autoSwitch: false, switcher: '', error: 'Loading…' }
const snap = atom({ plugin: 'logger-plus', key: 'snap' } as const, EMPTY, { shape: 'snap-1' })
const PANES = { logger: 'Claude+ Logger', accounts: 'Claude+ Accounts' } as const
type PaneId = keyof typeof PANES

async function refresh($: EngineInterface) {
  const env = await $.process.hookEnv()
  const live = await $.session.usage().then(u => u.rateLimits, () => [])
  const r = await $.process.run(['python', `${env.CLAUDE_PLUGIN_ROOT}/scripts/snapshot.py`, env.CLAUDE_CODE_SESSION_ID ?? '', JSON.stringify(live)], { timeoutMs: 40000 })
  try {
    const s = JSON.parse(r.stdout) as Snapshot
    await update($, snap, () => s)
  } catch {
    await update($, snap, old => ({ ...old, error: `Snapshot failed: ${r.stderr.slice(0, 200)}` }))
  }
}


export const register: Register = on => {
  on('session.start', async ($, e, next) => {
    const started = await next(e)
    for (const id of Object.keys(PANES) as PaneId[]) {
      await $.command.register({ name: `plus-${id}`, description: `Open the ${PANES[id]} pane` })
      void $.ui.open({ id, title: PANES[id] })
    }
    await refresh($)
    $.clock.every(5000, () => refresh($))
    return started
  })

  for (const id of Object.keys(PANES) as PaneId[]) {
    on('command.run', { command: `plus-${id}` }, async $ => {
      await $.ui.open({ id, title: PANES[id] })
      return { text: `${PANES[id]} opened.` }
    })
  }

  on('ui.render', { component: 'Pane', requestId: 'logger' }, async ($, e) => {
    const { Box, Text } = $.ui.resolve(e)
    const s = await read($, snap)
    const card = (title: string, kids: RenderChildren) => (
      <Box flexDirection="column" gap={1} padding={1} borderStyle="round" borderColor="promptBorder" backgroundColor="userMessageBackground">
        <Text bold color="claude">{title}</Text>
        {kids}
      </Box>
    )
    return (
      <Box flexDirection="column" gap={1}>
        {s.error ? <Text color="warning">{s.error}</Text> : null}
        {card(`This session's goals · ${s.goals.length} open`,
          s.goals.length === 0 ? <Text dimColor>No open goals.</Text> : s.goals.map(g => (
            <Box flexDirection="column">
              <Text bold>Goal {g.n} · {g.words.slice(0, 160)}</Text>
              <Text dimColor>{g.meaning.slice(0, 200)}</Text>
            </Box>
          )))}
        {card(`Todos · ${s.todos.length}`,
          s.todos.length === 0 ? <Text dimColor>Nothing to do.</Text> : s.todos.map(t => {
            const waits = /waits:\s*(.+)$/.exec(t.value)?.[1]
            return (
              <Box flexDirection="column">
                <Text bold>○ {t.key}</Text>
                <Text dimColor>{t.value.replace(/;?\s*\(?waits:.*$/, '').slice(0, 180)}{waits ? `  · waits: ${waits}` : ''}</Text>
              </Box>
            )
          }))}
        {card('Latest notes', s.notes.map(n => <Text dimColor>{n.at}  {n.title.slice(0, 120)}</Text>))}
      </Box>
    )
  })

  on('ui.render', { component: 'Pane', requestId: 'accounts' }, async ($, e) => {
    const { Box, Text, Button } = $.ui.resolve(e)
    const s = await read($, snap)
    const bar = (label: string, u: Usage | null) => u
      ? (
        <Box flexDirection="column">
          <Text dimColor>{label} · {u.percent}% · resets {u.resets}</Text>
          <Box backgroundColor="promptBorder" height={0.3} width="100%">
            <Box backgroundColor={u.percent >= 90 ? 'error' : u.percent >= 70 ? 'warning' : 'claude'} width={`${Math.round(Math.min(100, Math.max(0, u.percent)))}%`} height={0.3} />
          </Box>
        </Box>
      )
      : <Text dimColor>{label} · not seen yet</Text>
    return (
      <Box flexDirection="column" gap={1}>
        {s.error ? <Text color="warning">{s.error}</Text> : null}
        {s.accounts.map(a => (
          <Box flexDirection="column" gap={1} padding={1} borderStyle="round" borderColor={a.current ? 'claude' : 'promptBorder'} backgroundColor="userMessageBackground">
            <Text bold color={a.current ? 'claude' : undefined}>{a.name}{a.current ? ' · signed in' : ''}</Text>
            {bar('5-hour', a.hourly)}
            {bar('Weekly', a.weekly)}
            {a.current ? null : (
              <Box flexDirection="row" justifyContent="flex-end">
                <Button key={`switch-${a.name}`} variant="primary" onPress={async () => {
                  $.ui.toast(`Switching to ${a.name}. Claude will close and reopen.`)
                  await $.process.run(['python', s.switcher, 'switch', a.name, '--resume-latest'], { timeoutMs: 120000 })
                }}>Switch to {a.name}</Button>
              </Box>
            )}
          </Box>
        ))}
        <Text dimColor>Auto-switch at 100%: {s.autoSwitch ? 'on' : 'off'}</Text>
      </Box>
    )
  })
}
