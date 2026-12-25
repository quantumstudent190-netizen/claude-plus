import { expect, test } from 'claude-code/testing'

const LIM = [{ kind: 'five_hour', percentUsed: 63, resetsAt: '2026-12-19T19:50:00Z' }]

test('feeds the live reading only when a window moves, and by the way of each system', async ($, onT) => {
  const on = onT as any
  const ran: string[][] = []
  on('session.usage', () => ({ value: { startedAt: 0, context: {}, rateLimits: LIM } }))
  on('process.run', (_: any, e: any) => { ran.push([...e.argv]); return { value: { exitCode: 0, stdout: '1', stderr: '' } } })
  let platform = 'windows'
  on('session.info', () => ({ value: { platform } }))
  on('session.start', (_: any, e: any) => ({ cwd: e.cwd }))
  on('session.measure', (_: any, e: any) => ({ changed: e.changed, rateLimits: e.rateLimits }))
  await $.session.start({ cwd: '/', surface: 'desktop', isInteractive: true })
  expect(ran.length).toBe(0)                  // a resumed chat starts with the last limits it saw: maybe those of another account
  await ($.session as any).measure({ rateLimits: LIM, changed: ['rateLimits'] } as any)
  expect(ran.length).toBe(1)
  expect(ran[0]![0]).toBe('python')
  expect(ran[0]![3]).toBe(JSON.stringify(LIM))
  await ($.session as any).measure({ rateLimits: LIM, changed: ['context'] } as any)
  expect(ran.length).toBe(1)
  await ($.session as any).measure({ rateLimits: LIM, changed: ['rateLimits'] } as any)
  expect(ran.length).toBe(2)
  platform = 'macos'
  await ($.session as any).measure({ rateLimits: LIM, changed: ['rateLimits'] } as any)
  expect(ran[2]![0]).toBe('sh')
  expect(ran[2]!.at(-1)).toBe(JSON.stringify(LIM))
})

test('off a subscription (no limits) it runs nothing', async ($, onT) => {
  const on = onT as any
  const ran: string[][] = []
  on('session.usage', () => ({ value: { startedAt: 0, context: {}, rateLimits: [] } }))
  on('process.run', (_: any, e: any) => { ran.push([...e.argv]); return { value: { exitCode: 0, stdout: '', stderr: '' } } })
  on('session.start', (_: any, e: any) => ({ cwd: e.cwd }))
  await $.session.start({ cwd: '/', surface: 'terminal', isInteractive: true })
  expect(ran.length).toBe(0)
})
