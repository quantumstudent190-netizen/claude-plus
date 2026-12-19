import type { Register } from 'claude-code'

import { makeColors } from './make-colors.js'
import { SCENE } from './scene.js'

// Event Horizon: a black hole with a clay-hot disk, top right, over deep space; panels are frosted glass.
const { theme, problems } = makeColors({
  label: 'Claude+ Event Horizon',
  only: 'dark',
  roles: { accent: '#d97757', danger: '#e06a55', success: '#7fb07a', warning: '#e0a548', pro: '#a58ad0' },
  dark: { gray: { anchors: { 'surface-0': '#08080a', 'surface-1': '#111013', 'surface-2': '#18161a', 'surface-3': '#1c1a1e',
    'text-primary': '#f3ece0', 'text-secondary': '#cfc6b8', 'text-muted': '#a39a8c' } } },
})

export const register: Register = on => {
  on('session.start', async ($, e, next) => {
    const unpainted = problems.find(line => line.startsWith("Desktop won't paint"))
    if (unpainted !== undefined) $.ui.toast(unpainted)
    const set = await $.theme.set({ colors: theme, backdrop: { scene: 'event-horizon', glass: { blur: 22, tint: '#0b0a0d', opacity: 0.55 } } })
    if (!set.isDrawn) $.ui.status(set.reason)
    return next(e)
  })
  on('ui.render', { component: 'Backdrop' }, ($, e, next) => {
    if (e.surface !== 'desktop' && e.surface !== 'mobile') return next(e)
    const { Svg } = $.ui.resolve(e)
    return <Svg source={SCENE} alt="A black hole with a glowing disk over a field of stars" />
  })
}
