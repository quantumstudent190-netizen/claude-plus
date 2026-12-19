import { expect, test } from 'claude-code/testing'

const pane = (requestId: 'logger' | 'accounts', surface: 'terminal' | 'desktop' | 'vscode' | 'mobile') => ({
  plugin: 'logger-plus', component: 'Pane', requestId, surface,
  props: { title: requestId, isFocused: false, bodyColumns: 40, placement: 'dock', scroll: { offset: 0, bodyRows: 30 }, view: {} },
}) as const

const FULL = {
  goals: [{ id: 61, n: 1, words: 'x'.repeat(5000), meaning: 'm', at: '1' }],
  todos: [{ key: 'goal 1 / write-mod', value: 'write it; waits: owner' }, { key: 'goal 1 / empty', value: '' }],
  notes: [{ id: 1, at: '12:05', title: 'note one' }],
  accounts: [
    { name: 'Quantum', current: true, hourly: { percent: 14, resets: '4:50 PM' }, weekly: { percent: 80, resets: 'Dec 23' } },
    { name: 'Ablit', current: false, hourly: { percent: 140, resets: '3:00 PM' }, weekly: null },
  ],
  autoSwitch: true, switcher: '/sw.py', error: '',
}

const engine = (on: any, stdout: string, ran: string[][] = []) => {
  on('command.register', () => ({ value: { command: 'x' } }))
  on('ui.open', () => ({ value: { isPlaced: true } }))
  on('clock.every', () => ({ value: undefined }))
  on('process.hookEnv', () => ({ value: { CLAUDE_PLUGIN_ROOT: '/mod', CLAUDE_CODE_SESSION_ID: 's1' } }))
  on('process.run', (_: any, e: any) => { ran.push([...e.argv]); return { value: { exitCode: 0, stdout, stderr: 'boom' } } })
  on('session.usage', () => ({ value: { startedAt: 0, context: {}, rateLimits: [{ kind: 'five_hour', percentUsed: 63, resetsAt: '2026-12-19T19:50:00Z' }] } }))
  on('session.start', (_: any, e: any) => ({ cwd: e.cwd }))
}

const SURFACES = ['terminal', 'desktop', 'vscode', 'mobile'] as const

test('logger pane: goals numbered per session, todos with waits, notes, on every surface', async ($, on) => {
  const ran: string[][] = []
  engine(on, JSON.stringify(FULL), ran)
  await $.session.start({ cwd: '/', surface: 'desktop', isInteractive: true })
  expect(ran[0]).toEqual(['python', '/mod/scripts/snapshot.py', 's1', JSON.stringify([{ kind: 'five_hour', percentUsed: 63, resetsAt: '2026-12-19T19:50:00Z' }])])
  for (const s of SURFACES) {
    const ui = await $.ui.mount(pane('logger', s))
    expect((await ui.find({ type: 'Text', text: /^Goal 1 · x/ }))).toBeTruthy()
    expect((await ui.find({ type: 'Text', text: /waits: owner/ }))).toBeTruthy()
    expect((await ui.find({ type: 'Text', text: /note one/ }))).toBeTruthy()
    await ui.unmount()
  }
})

test('accounts pane: bars, over-100% clamps, unseen meter, switch button only for others', async ($, on) => {
  const ran: string[][] = []
  engine(on, JSON.stringify(FULL), ran)
  await $.session.start({ cwd: '/', surface: 'desktop', isInteractive: true })
  for (const s of SURFACES) {
    const ui = await $.ui.mount(pane('accounts', s))
    expect(await ui.find({ type: 'Text', text: /Weekly · not seen yet/ })).toBeTruthy()
    expect(await ui.find({ type: 'Text', text: /140%/ })).toBeTruthy()
    expect(await ui.find({ type: 'Button', text: /Switch to Quantum/ })).toBeFalsy()
    expect(await ui.find({ type: 'Button', text: /Switch to Ablit/ })).toBeTruthy()
    await ui.unmount()
  }
})

test('empty logger and broken snapshot show a named error, never a blank pane', async ($, on) => {
  engine(on, 'not json')
  await $.session.start({ cwd: '/', surface: 'desktop', isInteractive: true })
  const ui = await $.ui.mount(pane('logger', 'desktop'))
  expect(await ui.find({ type: 'Text', text: /Snapshot failed: boom/ })).toBeTruthy()
  expect(await ui.find({ type: 'Text', text: /No open goals/ })).toBeTruthy()
  expect(await ui.find({ type: 'Text', text: /Nothing to do/ })).toBeTruthy()
  await ui.unmount()
})
