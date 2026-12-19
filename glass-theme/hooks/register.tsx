import type { Register, ThemeMessageRule, ThemeSetArgs } from 'claude-code'

// Claude+ Glass. No colors are set, so every color stays Claude's own palette, in light and dark.
// Behind the chat: a still, soft wash of Claude's clay and stone tones; the app's panels frost over it (glass),
// and messages sit on softly raised cards (neumorphism) in Claude's own message colors. Nothing moves: it costs nothing.
const SCENE = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1600 1000" preserveAspectRatio="xMidYMid slice">
<style>
.bg{fill:#faf9f5}.a{fill:#d97757;opacity:.16}.b{fill:#c6b8a4;opacity:.28}.c{fill:#e8a07f;opacity:.14}
@media (prefers-color-scheme: dark){.bg{fill:#262624}.a{opacity:.13}.b{fill:#5a5148;opacity:.3}.c{opacity:.08}}
</style>
<defs><filter id="soft" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="110"/></filter></defs>
<rect class="bg" width="1600" height="1000"/>
<g filter="url(#soft)"><ellipse class="a" cx="1320" cy="140" rx="420" ry="300"/><ellipse class="b" cx="220" cy="860" rx="520" ry="320"/><ellipse class="c" cx="820" cy="520" rx="360" ry="240"/></g>
</svg>`

const card: ThemeMessageRule = { radius: 18, paddingX: 16, paddingY: 12, borderColor: 'surface-3', borderWidth: 1, shadow: { x: 0, y: 8, blur: 22, color: '#0000001f' } }

const BASE: ThemeSetArgs = { backdrop: { scene: 'plus-glass', glass: { blur: 28, opacity: 0.62 } } }

const LOOK: ThemeSetArgs = {
  ...BASE,
  style: {
    UserMessage: { ...card, backgroundColor: 'bg-user-message', color: 'text-user-message', radius: [18, 18, 6, 18] },
    AssistantMessage: { ...card, backgroundColor: 'surface-1', paddingX: 18, paddingY: 14 },
    ToolUse: { backgroundColor: 'surface-2', radius: 12, paddingX: 10, borderColor: 'surface-3', borderWidth: 1 },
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
