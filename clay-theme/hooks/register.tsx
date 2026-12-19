import type { Register, ThemeSetArgs } from 'claude-code'

import { makeColors } from './make-colors.js'
import { SCENE } from './scene.js'

// Event Horizon: a black hole in the top right, its near disk crossing the shadow, light bent over it,
// over deep space. The chat reads as glass panels floating in front of it.
const { theme, problems } = makeColors({
  label: 'Claude+ Event Horizon',
  only: 'dark',
  roles: { accent: '#e0896a', danger: '#e8705c', success: '#86b882', warning: '#e6ae55', pro: '#ad94d8' },
  dark: { gray: { anchors: { 'surface-0': '#07070a', 'surface-1': '#0f0e12', 'surface-2': '#151318', 'surface-3': '#19171c',
    'text-primary': '#f4eee4', 'text-secondary': '#d2c9bb', 'text-muted': '#a69d8f' } } },
})

const BASE: ThemeSetArgs = { colors: theme, backdrop: { scene: 'event-horizon', glass: { blur: 26, tint: '#09080c', opacity: 0.5 } } }

const LOOK: ThemeSetArgs = {
  ...BASE,
  style: {
    Text: { fontFamily: ['sans'], fontSize: 15, lineHeight: 24 },
    Heading: { color: '#f2b79a', fontWeight: 'semibold', letterSpacing: 0.2 },
    UserMessage: {
      color: '#fbf4ea', backgroundColor: '#1c1416', radius: [18, 18, 6, 18], paddingX: 16, paddingY: 12,
      borderColor: '#e0896a55', borderWidth: 1, shadow: { x: 0, y: 8, blur: 28, color: '#e0896a26' },
    },
    AssistantMessage: {
      color: '#efe8dc', backgroundColor: '#0c0b0f', radius: 16, paddingX: 18, paddingY: 14,
      borderColor: '#ffffff12', borderWidth: 1, shadow: { x: 0, y: 10, blur: 30, color: '#00000080' },
    },
    ToolUse: { color: '#bdb3a4', backgroundColor: '#100f13', radius: 10, paddingX: 10, borderColor: '#ffffff0d', borderWidth: 1 },
  },
}

export const register: Register = on => {
  on('session.start', async ($, e, next) => {
    const unpainted = problems.find(line => line.startsWith("Desktop won't paint"))
    if (unpainted !== undefined) $.ui.toast(unpainted)
    let set
    try {
      set = await $.theme.set(LOOK)
    } catch (error) {
      $.ui.log(String(error)) // an older app without `style`: the scene and colours alone
      set = await $.theme.set(BASE)
    }
    if (!set.isDrawn) $.ui.status(set.reason)
    return next(e)
  })
  on('ui.render', { component: 'Backdrop' }, ($, e, next) => {
    if (e.surface !== 'desktop' && e.surface !== 'mobile') return next(e)
    const { Shader, Svg } = $.ui.resolve(e)
    // the real render plays on the GPU; the drawing shows where shaders can't (phone, Reduce Motion, slow GPU)
    return (
      <Shader module="./hole.ts">
        <Svg source={SCENE} alt="A black hole, its glowing disk crossing in front, over a field of stars" />
      </Shader>
    )
  })
}
