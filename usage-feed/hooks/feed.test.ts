import { expect, test } from 'claude-code/testing'

const LIM = [{ kind: 'five_hour', percentUsed: 63, resetsAt: '2026-12-19T19:50:00Z' }]

test('feeds the live reading at start and when a window moves, never otherwise', async ($, onT) => {
  const on = onT as any
  const ran: string[][] = []
  on('session.usage', () => ({ value: { startedAt: 0, context: {}, rateLimits: LIM } }))
  on('process.run', (_: any, e: any) => { ran.push([...e.argv]); return { value: { exitCode: 0, stdout: '1', stderr: '' } } })
  on('session.start', (_: any, e: any) => ({ cwd: e.cwd }))
  on('session.measure', (_: any, e: any) => ({ changed: e.changed, rateLimits: e.rateLimits }))
  await $.session.start({ cwd: '/', surface: 'desktop', isInteractive: true })
  expect(ran.length).toBe(1)
  expect(ran[0]![0]).toBe('python')
  expect(ran[0]![3]).toBe(JSON.stringify(LIM))
  await ($.session as any).measure({ rateLimits: LIM, changed: ['context'] } as any)
  expect(ran.length).toBe(1)
  await ($.session as any).measure({ rateLimits: LIM, changed: ['rateLimits'] } as any)
  expect(ran.length).toBe(2)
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
