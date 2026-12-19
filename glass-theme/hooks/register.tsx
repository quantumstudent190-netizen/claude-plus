import type { Register, ThemeMessageRule, ThemeSetArgs } from 'claude-code'

// Claude+ Glass. No colors are set, so every color stays Claude's own palette, in light and dark.
// Behind the chat: a still, soft wash of Claude's clay and stone tones; the app's panels frost over it (glass),
// and messages sit on softly raised cards (neumorphism) in Claude's own message colors. Nothing moves: it costs nothing.
const SCENE = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1600 1000" preserveAspectRatio="xMidYMid slice">
<style>
.bg{fill:#f5f1ea}.a{fill:#d97757;opacity:.30}.b{fill:#e9c8a8;opacity:.55}.c{fill:#c96442;opacity:.18}.g{opacity:.05}
@media (prefers-color-scheme: dark){.bg{fill:#1c1b19}.a{opacity:.34}.b{fill:#6b5a4a;opacity:.40}.c{opacity:.22}.g{opacity:.07}}
</style>
<defs>
<filter id="soft" x="-60%" y="-60%" width="220%" height="220%"><feGaussianBlur stdDeviation="130"/></filter>
<filter id="grain"><feTurbulence type="fractalNoise" baseFrequency=".9" numOctaves="2" stitchTiles="stitch"/><feColorMatrix values="0 0 0 0 1  0 0 0 0 1  0 0 0 0 1  0 0 0 .9 0"/></filter>
</defs>
<rect class="bg" width="1600" height="1000"/>
<g filter="url(#soft)"><ellipse class="a" cx="180" cy="900" rx="560" ry="380"/><ellipse class="b" cx="1450" cy="80" rx="520" ry="320"/><ellipse class="c" cx="1100" cy="760" rx="380" ry="260"/></g>
<rect class="g" width="1600" height="1000" filter="url(#grain)"/>
</svg>`

// glass cards: see-through, a faint light catching the top edge, a hairline rim and a soft lift (neumorphism)
const sheen = { gradient: { stops: ['rgb(255 255 255 / .07)', 'rgb(255 255 255 / 0)'], angle: 180 } } as const
const card: ThemeMessageRule = { radius: 20, paddingX: 18, paddingY: 14, fill: sheen, borderColor: 'rgb(255 255 255 / .09)', borderWidth: 1, shadow: { x: 0, y: 12, blur: 30, color: 'rgb(0 0 0 / .35)' } }

const BASE: ThemeSetArgs = { backdrop: { scene: 'plus-glass', glass: { blur: 32, opacity: 0.42 } } }

const LOOK: ThemeSetArgs = {
  ...BASE,
  style: {
    UserMessage: { ...card, backgroundColor: 'rgb(217 119 87 / .16)', borderColor: 'rgb(217 119 87 / .38)', radius: [20, 20, 6, 20] },
    AssistantMessage: { ...card, backgroundColor: 'rgb(40 39 36 / .55)' },
    ToolUse: { backgroundColor: 'rgb(255 255 255 / .04)', radius: 12, paddingX: 10, borderColor: 'rgb(255 255 255 / .07)', borderWidth: 1 },
  },
}

export const register: Register = on => {
  on('session.start', async ($, e, next) => {
    let set
    try {
      set = await $.theme.set(LOOK)
    } catch (error) {
      $.ui.log(String(error)) // an older app without `style`: the backdrop and glass alone
      set = await $.theme.set(BASE)
    }
    if (!set.isDrawn) $.ui.status(set.reason)
    return next(e)
  })
  on('ui.render', { component: 'Backdrop' }, ($, e, next) => {
    if (e.surface !== 'desktop' && e.surface !== 'mobile') return next(e)
    const { Svg } = $.ui.resolve(e)
    return <Svg source={SCENE} alt="A soft wash of warm clay and stone light" />
  })
}
