import { expect, test } from 'claude-code/testing'

test('keeps Claude colors: the look sets no colors, only glass, backdrop and message cards', async ($, on) => {
  let sent: any
  on('theme.set', (_, e) => { sent = e; return { value: { isDrawn: true } as any } })
  on('session.start', (_, e) => ({ cwd: e.cwd }))
  await $.session.start({ cwd: '/', surface: 'desktop', isInteractive: true })
  expect(sent.colors).toBe(undefined)
  expect(sent.backdrop.scene).toBe('plus-glass')
  expect(sent.style.UserMessage.radius[2]).toBe(5); expect(sent.style.AssistantMessage.backgroundColor).not.toBe(sent.style.UserMessage.backgroundColor)
})

test('an app that refuses the style still gets the glass', async ($, on) => {
  const sets: any[] = []
  on('theme.set', (_, e) => { sets.push(e); if (e.style) throw new Error('no style'); return { value: { isDrawn: true } as any } })
  on('session.start', (_, e) => ({ cwd: e.cwd }))
  await $.session.start({ cwd: '/', surface: 'desktop', isInteractive: true })
  expect(sets.length).toBe(2)
  expect(sets[1].backdrop.glass.blur).toBe(32)
})
