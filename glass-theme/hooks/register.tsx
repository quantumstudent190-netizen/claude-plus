import type { Register, ThemeMessageRule, ThemeSetArgs } from 'claude-code'

// Claude+ Glass, light build: Claude's own colors; a still gradient behind everything; the sidebars, menus and chat are
// see-through over it with no blur; message boxes are clear with a thin rim, and only yours is tinted, half see-through.
// No blur, shadows, grain or animation anywhere, so it costs next to nothing to draw.
const SCENE = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1600 1000" preserveAspectRatio="xMidYMid slice">
<style>.s0{stop-color:#f6f2eb}.s1{stop-color:#ece2d4}.a{stop-color:#d97757;stop-opacity:.30}.b{stop-color:#f0c9a0;stop-opacity:.50}.c{stop-color:#b9a7c9;stop-opacity:.18}
@media (prefers-color-scheme: dark){.s0{stop-color:#201e1b}.s1{stop-color:#121110}.a{stop-opacity:.40}.b{stop-color:#8a6a4c;stop-opacity:.34}.c{stop-color:#4a4560;stop-opacity:.28}}</style>
<defs>
<linearGradient id="base" x1="0" y1="0" x2=".35" y2="1"><stop offset="0" class="s0"/><stop offset="1" class="s1"/></linearGradient>
<radialGradient id="ga"><stop offset="0" class="a"/><stop offset="1" class="a" style="stop-opacity:0"/></radialGradient>
<radialGradient id="gb"><stop offset="0" class="b"/><stop offset="1" class="b" style="stop-opacity:0"/></radialGradient>
<radialGradient id="gc"><stop offset="0" class="c"/><stop offset="1" class="c" style="stop-opacity:0"/></radialGradient>
</defs>
<rect width="1600" height="1000" fill="url(#base)"/>
<ellipse cx="120" cy="960" rx="900" ry="620" fill="url(#ga)"/>
<ellipse cx="1500" cy="40" rx="820" ry="520" fill="url(#gb)"/>
<ellipse cx="900" cy="400" rx="620" ry="440" fill="url(#gc)"/>
</svg>`

// You: clay tint, half see-through, Apple bubble with one tucked corner.
const you: ThemeMessageRule = {
  backgroundColor: 'rgb(217 119 87 / .38)', radius: [18, 18, 6, 18],
  borderColor: 'rgb(255 200 175 / .50)', borderWidth: 1, paddingX: 16, paddingY: 12,
}
// Claude: clear boxes, three rim tints so replies are not all alike.
const card = (rim: `rgb${string}`): ThemeMessageRule => ({
  backgroundColor: 'rgb(0 0 0 / 0)', radius: 18, borderColor: rim, borderWidth: 1, paddingX: 18, paddingY: 14,
})
const claude = [card('rgb(255 255 255 / .18)'), card('rgb(180 210 240 / .24)'), card('rgb(245 215 175 / .22)')] as const

const BASE: ThemeSetArgs = { backdrop: { scene: 'plus-glass', glass: { blur: 0, tint: 'rgb(18 17 15)', opacity: 0.28 } } }

const LOOK: ThemeSetArgs = {
  ...BASE,
  style: {
    UserMessage: you,
    AssistantMessage: claude,
    ToolUse: { backgroundColor: 'rgb(0 0 0 / 0)', radius: 12, paddingX: 10, borderColor: 'rgb(255 255 255 / .10)', borderWidth: 1 },
    Heading: { color: '#e8a283' },
  },
}

export const register: Register = on => {
  on('session.start', async ($, e, next) => {
    let set
    try {
      set = await $.theme.set(LOOK)
    } catch (error) {
      $.ui.log(String(error)) // an older app without `style`: the backdrop and see-through panels alone
      set = await $.theme.set(BASE)
    }
    if (!set.isDrawn) $.ui.status(set.reason)
    return next(e)
  })
  on('ui.render', { component: 'Backdrop' }, ($, e, next) => {
    if (e.surface !== 'desktop' && e.surface !== 'mobile') return next(e)
    const { Svg } = $.ui.resolve(e)
    return <Svg source={SCENE} alt="A still wash of warm clay and stone light" />
  })
}
