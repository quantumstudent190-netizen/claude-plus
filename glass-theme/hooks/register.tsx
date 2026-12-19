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
const bend = (top: number, low: number) => ({ gradient: { angle: 135, stops: [
  { at: 0, color: `rgb(255 255 255 / ${top})` }, { at: 0.22, color: `rgb(255 255 255 / ${top / 3})` }, { at: 0.5, color: 'rgb(255 255 255 / 0)' },
  { at: 0.82, color: 'rgb(255 255 255 / 0)' }, { at: 1, color: `rgb(255 255 255 / ${low})` } ] } }) as const

// Solid enough to read as real boxes: frosted (mostly opaque) glass, a bright rim on the top edge (raised, neumorphic)
// and a deep soft drop below, so each card clearly floats above the glow.
const lift = { x: 8, y: 12, blur: 26, color: 'rgb(0 0 0 / .62)' } as const

// You: warm clay glass bubble, one tucked corner (Apple style).
const you: ThemeMessageRule = {
  backgroundColor: 'rgb(150 72 46 / .50)', fill: bend(0.30, 0.10), radius: [18, 18, 6, 18],
  borderColor: 'rgb(255 200 175 / .55)', borderWidth: 1, paddingX: 16, paddingY: 12, shadow: lift,
}
// Claude: three glass tints so replies are not all alike; each reply keeps the one it takes.
const card = (bg: `rgb${string}`, rim: `rgb${string}`): ThemeMessageRule => ({
  backgroundColor: bg, fill: bend(0.22, 0.08), radius: 18, borderColor: rim, borderWidth: 1,
  paddingX: 18, paddingY: 14, shadow: lift,
})
const claude = [
  card('rgb(44 43 48 / .46)', 'rgb(255 255 255 / .22)'),   // smoke
  card('rgb(34 46 60 / .46)', 'rgb(180 210 240 / .26)'),   // slate blue
  card('rgb(62 52 40 / .46)', 'rgb(245 215 175 / .24)'),   // warm sand
] as const

const BASE: ThemeSetArgs = { backdrop: { scene: 'plus-glass', glass: { blur: 32, opacity: 0.42 } } }

const LOOK: ThemeSetArgs = {
  ...BASE,
  style: {
    UserMessage: you,
    AssistantMessage: claude,
    // Tool work: pressed into the surface (neumorphic inset), darker and tighter, a hairline of light on the lower edge.
    ToolUse: { backgroundColor: 'rgb(12 11 10 / .70)', fill: bend(0.0, 0.06), radius: 12, paddingX: 10, borderColor: 'rgb(255 255 255 / .05)', borderWidth: 1, shadow: { x: 0, y: -1, blur: 2, color: 'rgb(255 255 255 / .06)' } },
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
