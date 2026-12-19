import type { Register, ThemeMessageRule, ThemeSetArgs } from 'claude-code'

// Claude+ Glass. No colors are set, so every color stays Claude's own palette, in light and dark.
// Behind the chat: a still, soft wash of Claude's clay and stone tones; the app's panels frost over it (glass),
// and messages sit on softly raised cards (neumorphism) in Claude's own message colors. Nothing moves: it costs nothing.
const SCENE = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1600 1000" preserveAspectRatio="xMidYMid slice">
<style>
.s0{stop-color:#f6f2eb}.s1{stop-color:#efe6da}.a{fill:#d97757;opacity:.32}.b{fill:#f0c9a0;opacity:.55}.c{fill:#b9a7c9;opacity:.20}.d{fill:#c96442;opacity:.18}.v{opacity:.10}.g{opacity:.05}
@media (prefers-color-scheme: dark){.s0{stop-color:#201e1b}.s1{stop-color:#121110}.a{opacity:.42}.b{fill:#8a6a4c;opacity:.38}.c{fill:#4a4560;opacity:.30}.d{opacity:.30}.v{opacity:.55}.g{opacity:.06}}
</style>
<defs>
<linearGradient id="base" x1="0" y1="0" x2=".35" y2="1"><stop offset="0" class="s0"/><stop offset="1" class="s1"/></linearGradient>
<radialGradient id="vig" cx=".5" cy=".45" r=".75"><stop offset=".55" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#000"/></radialGradient>
<filter id="soft" x="-60%" y="-60%" width="220%" height="220%"><feGaussianBlur stdDeviation="140"/></filter>
<filter id="grain"><feTurbulence type="fractalNoise" baseFrequency=".85" numOctaves="2" stitchTiles="stitch"/><feColorMatrix values="0 0 0 0 1  0 0 0 0 1  0 0 0 0 1  0 0 0 .9 0"/></filter>
</defs>
<rect width="1600" height="1000" fill="url(#base)"/>
<g filter="url(#soft)">
<ellipse class="a" cx="120" cy="960" rx="620" ry="400"/>
<ellipse class="d" cx="760" cy="1060" rx="520" ry="220"/>
<ellipse class="b" cx="1500" cy="40" rx="560" ry="330"/>
<ellipse class="c" cx="900" cy="380" rx="420" ry="300"/>
</g>
<rect class="v" width="1600" height="1000" fill="url(#vig)"/>
<rect class="g" width="1600" height="1000" filter="url(#grain)"/>
</svg>`

// Light bending through glass: a bright top edge that fades, then a faint rim catching light again at the bottom.
const bend = (top: number, low: number) => ({ gradient: { angle: 165, stops: [
  { at: 0, color: `rgb(255 255 255 / ${top})` }, { at: 0.32, color: `rgb(255 255 255 / ${top / 5})` },
  { at: 0.7, color: 'rgb(255 255 255 / 0)' }, { at: 1, color: `rgb(255 255 255 / ${low})` } ] } }) as const

// You: warm clay glass, lifted toward the eye, Apple bubble with one tucked corner.
const you: ThemeMessageRule = {
  backgroundColor: 'rgb(217 119 87 / .20)', fill: bend(0.14, 0.05), radius: [16, 16, 5, 16],
  borderColor: 'rgb(240 160 125 / .42)', borderWidth: 1, paddingX: 16, paddingY: 11,
  shadow: { x: 0, y: 10, blur: 26, color: 'rgb(60 20 5 / .45)' },
}
// Claude's words: clear smoky glass, cooler and more see-through, resting lower.
const claude: ThemeMessageRule = {
  backgroundColor: 'rgb(42 41 46 / .42)', fill: bend(0.08, 0.03), radius: 16,
  borderColor: 'rgb(255 255 255 / .08)', borderWidth: 1, paddingX: 18, paddingY: 14,
  shadow: { x: 0, y: 6, blur: 18, color: 'rgb(0 0 0 / .30)' },
}

const BASE: ThemeSetArgs = { backdrop: { scene: 'plus-glass', glass: { blur: 32, opacity: 0.42 } } }

const LOOK: ThemeSetArgs = {
  ...BASE,
  style: {
    UserMessage: you,
    AssistantMessage: claude,
    // Tool work: pressed into the surface (neumorphic inset), darker and tighter, a hairline of light on the lower edge.
    ToolUse: { backgroundColor: 'rgb(0 0 0 / .22)', fill: bend(0.0, 0.06), radius: 12, paddingX: 10, borderColor: 'rgb(255 255 255 / .05)', borderWidth: 1, shadow: { x: 0, y: -1, blur: 2, color: 'rgb(0 0 0 / .4)' } },
    Heading: { color: '#e8a283' },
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
