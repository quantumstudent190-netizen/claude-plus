import { expect, mock, test } from 'claude-code/testing'

const MENU = { plugin: 'account-switcher', surface: 'desktop', component: 'ContextMenu' } as const
const spot = (n: number) => ({ ...MENU, requestId: 'spot' + n, props: { row: { component: 'AssistantMessage', requestId: 'm' + n } } }) as any
const settle = async ($: any) => { const ui = await $.ui.mount({ ...MENU, props: {} }); await ui.find({ key: 'none' }); await new Promise<void>(r => r()); await ui.unmount() }

test('menu: every new spot has the rows at once, also when reading the list is slow', async ($, on) => {
  let slow = false
  on('store.get', () => slow ? new Promise<any>(() => {}) : ({ value: { accounts: ['Work', 'Ablit', 'Conta José', 'x y&z'], current: 'Work' }, version: 1 }) as any)
  await settle($)
  slow = true                                            // from here on the disk never answers
  for (let n = 0; n < 20; n++) {
    const ui = await $.ui.mount(spot(n))
    for (const a of ['Ablit', 'Conta José', 'x y&z']) expect(await ui.find({ key: 'switch:' + a })).toBeDefined()
    expect(await ui.find({ key: 'switch:Work' })).toBeUndefined()
    expect(await ui.find({ key: 'manage' })).toBeDefined()      // the accounts window, at every spot
    await ui.unmount()
  }
})

test('menu: with many accounts five rows, and one for all of them', async ($, on) => {
  const names = ['Work', 'one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine']
  mock.store(on, { accounts: { accounts: names, current: 'Work' } })
  await settle($)
  const ui = await $.ui.mount(spot(1))
  for (const a of names.slice(1, 6)) expect(await ui.find({ key: 'switch:' + a })).toBeDefined()
  expect(await ui.find({ key: 'switch:six' })).toBeUndefined()
  expect(await ui.find({ key: 'manage' })).toBeDefined()
  await ui.unmount()
})

test('menu: nothing saved yet, or a broken list, shows only the row for the accounts window', async ($, on) => {
  mock.store(on, { accounts: 'garbage' })
  const ui = await $.ui.mount({ ...MENU, props: {} })
  expect(await ui.find({ key: 'manage' })).toBeDefined()
  expect(await ui.find({ key: 'switch:Work' })).toBeUndefined()
  await ui.unmount()
})
