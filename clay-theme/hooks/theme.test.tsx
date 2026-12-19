import { expect, test } from 'claude-code/testing'

test('the look is set at start with its scene, glass and chat style', async ($, on) => {
  let sent: any
  on('theme.set', (_, e) => { sent = e; return { value: { isDrawn: true } as any } })
  on('session.start', (_, e) => ({ cwd: e.cwd }))
  await $.session.start({ cwd: '/', surface: 'desktop', isInteractive: true })
  expect(sent.backdrop.scene).toBe('event-horizon')
  expect(sent.style.UserMessage.radius).toEqual([18, 18, 6, 18])
  expect(Object.keys(sent.colors).length > 0).toBe(true)
})

test('an app that refuses the style still gets the scene', async ($, on) => {
  const sets: any[] = []
  on('theme.set', (_, e) => { sets.push(e); if (e.style) throw new Error('style not taken'); return { value: { isDrawn: true } as any } })
  on('session.start', (_, e) => ({ cwd: e.cwd }))
  await $.session.start({ cwd: '/', surface: 'desktop', isInteractive: true })
  expect(sets.length).toBe(2)
  expect(sets[1].style).toBe(undefined)
  expect(sets[1].backdrop.scene).toBe('event-horizon')
})
