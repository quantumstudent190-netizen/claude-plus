import { expect, mock, test } from 'claude-code/testing'

const MENU = { plugin: 'account-switcher', surface: 'desktop', component: 'ContextMenu' } as const

test('menu: a row for every other account, exact names, plus Accounts…', async ($, on) => {
  const names = ['Work', 'Ablit', 'Conta José', 'a', 'x y&z', 'six', 'seven', 'eight', 'nine']
  mock.store(on, { accounts: { accounts: names, current: 'Work' } })
  const ui = await $.ui.mount({ ...MENU, props: {} })
  for (const n of names.slice(1)) expect(await ui.find({ key: 'switch:' + n })).toBeDefined()
  expect(await ui.find({ key: 'switch:Work' })).toBeUndefined()
  expect(await ui.find({ key: 'manage' })).toBeDefined()
  await ui.unmount()
})

test('menu: nothing saved yet shows only Accounts…', async ($, on) => {
  mock.store(on, {})
  const ui = await $.ui.mount({ ...MENU, props: {} })
  expect(await ui.find({ key: 'manage' })).toBeDefined()
  expect(await ui.find({ type: 'Button', key: 'switch:Work' })).toBeUndefined()
  await ui.unmount()
})

test('menu: a broken store value does not break the menu', async ($, on) => {
  mock.store(on, { accounts: 'garbage' })
  const ui = await $.ui.mount({ ...MENU, props: {} })
  expect(await ui.find({ key: 'manage' })).toBeDefined()
  await ui.unmount()
})
