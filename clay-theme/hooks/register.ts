import type { Register } from 'claude-code'

import { makeColors } from './make-colors.js'

// Claude+ Clay: warm stone surfaces that sit like soft pressed clay, Claude's own clay as the accent.
const { theme, problems } = makeColors({
  label: 'Claude+ Clay',
  roles: { accent: '#d97757', danger: '#c4553f', success: '#4a7c45', warning: '#a8741c', pro: '#8a6fb0' },
  light: { gray: { anchors: { 'surface-0': '#e6e1d7', 'surface-1': '#f1eee7', 'surface-2': '#f7f5f0', 'surface-3': '#f7f5f0',
    'text-primary': '#28251f', 'text-secondary': '#4f4a41', 'text-muted': '#6b655a' } } },
  dark: { gray: { anchors: { 'surface-0': '#1d1c1a', 'surface-1': '#242320', 'surface-2': '#2b2a26', 'surface-3': '#2d2b27',
    'text-primary': '#f0ede6', 'text-secondary': '#cdc8bd', 'text-muted': '#a8a296' } } },
})

export const register: Register = on => {
  on('session.start', async ($, e, next) => {
    const unpainted = problems.find(line => line.startsWith("Desktop won't paint"))
    if (unpainted !== undefined) $.ui.toast(unpainted)
    const set = await $.theme.set({ colors: theme })
    if (!set.isDrawn) $.ui.status(set.reason)
    return next(e)
  })
}
