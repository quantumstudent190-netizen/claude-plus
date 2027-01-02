import { expect, test } from 'claude-code/testing'

const text = (index: number, text: string) => ({ kind: 'text', index, text }), tool = (index: number, name: string) => ({ kind: 'tool', index, id: 't' + index, name }), input = (index: number, json: string) => ({ kind: 'input', index, json })
const W = 'mcp__visualize__show_widget', stop = { kind: 'stop', stopReason: 'end_turn', usage: null }, SIGN = '\u200B'
const way = (e: any) => String(e.path).replaceAll('\\', '/')
const MSG: any = [{ role: 'user', text: 'x', content: [{ type: 'text', text: 'x' }], toolUses: [], handle: 'h1' }]
const TREE = { start: 'what', questions: {
  what: { ask: 'What is it?', head: 'Job', several: true, options: { Game: { skills: ['games'], next: 'size' }, Talk: { skills: ['manners'] } } },
  size: { ask: 'How big?', head: 'Size', options: { Small: { skills: [] }, Medium: { skills: ['planmode'], block: ['keeper'] }, Big: { skills: ['planmode', 'tools'], block: ['keeper', 'plan'] } } } } }
const WAY: any = { 'Game,Small': [['games'], []], 'Game,Medium': [['games', 'planmode'], ['keeper']], 'Game,Big': [['games', 'planmode', 'tools'], ['keeper', 'plan']], Talk: [['manners'], []], 'Game,Talk,Small': [['games', 'manners'], []], 'Program or other,Program that exists,Medium,No': [['planmode'], ['keeper']] }

const FIRST = 'Questions first, or start at once?', SKIP = 'Skip, start at once'
// plus.py step, played for this small tree; the real one is tried on every way in test_plus.py
const step = ({ answers = [], said, of, same, first }: any): any => {
  const about = of ? ` (your message "${of}")` : ''
  if (same) return { answers, next: { ask: 'Is this still the same job?' + about, head: 'Job', options: ['Skip, go on as before', 'New answers'], several: false } }
  if (first) return { answers, next: { ask: FIRST + about, head: 'Job', options: [SKIP, 'Questions'], several: false } }
  let q: any = answers.length ? ([answers[0]].flat().includes('Game') && answers.length === 1 ? 'size' : '') : 'what'
  if (said !== undefined) { const l = said.split(', '); if (!l.every((x: string) => (TREE.questions as any)[q].options[x])) return { answers, own: said }; return step({ of, answers: [...answers, l.length > 1 ? l : l[0]] }) }
  const x = (TREE.questions as any)[q]; return x ? { answers, next: { ask: x.ask + about, head: x.head, options: Object.keys(x.options), several: !!x.several } } : { answers }
}

// Everything beneath the add-on, played: the card, the disk, the notebook.
const world = ($: any, on: any, o: any = {}) => {
  const w: any = { cards: [], said: [], goals: [], jobs: [], served: false, saved: null, ran: [], notes: [], commands: [], tools: [], ...o }
  on('session.start', (_: any, e: any) => ({ cwd: e.cwd })); on('command.register', (_: any, e: any) => { (w.registered ??= []).push([e.name, e.immediate]); return { value: { command: e.name } } }); on('tool.register', (_: any, e: any) => { w.tools.push(e.name); return { value: { tool: e.name } } })
  on('session.id', () => ({ value: 'chat' })); on('session.cwd', () => ({ value: 'C:/fish' }))
  on('fs.exists', (_: any, e: any) => ({ value: w.off === true && way(e).endsWith('/quiet.off') }))
  on('fs.read', (_: any, e: any) => { if (!way(e).endsWith('C:/a b/x-chat.html')) throw new Error('no file'); return { value: '<b>"page"</b>\n' } })
  on('fs.write', (_: any, e: any) => { w.rest = way(e).endsWith('/quiet/chat.rest') ? e.text ?? e.content ?? e.data : w.rest; return { value: undefined } })
  on('process.run', (_: any, e: any) => {
    if (w.broken) throw new Error('no python')
    if (String(e.argv[1]).endsWith('wakemark.py')) { w.notes.push('no wake'); return { value: { exitCode: 0, stdout: '', stderr: '' } } }
    const what = e.argv[2]
    if (what === 'list' && w.list === 'no') return { value: { exitCode: 1, stdout: '', stderr: 'slow' } }
    if (what === 'list') return { value: { exitCode: 0, stdout: JSON.stringify(w.list ? Object.fromEntries(w.list.map((n: string) => [n, { hint: '', about: 'x' }])) : { note: { hint: 'T', about: 'writes' }, keeper: { hint: 'W', about: 'goal' }, planpage: { hint: 'F', about: 'plan' }, talk: { hint: 'R', about: 'door' }, afk: { hint: '', about: 'away' }, finish: { hint: '', about: 'end' }, rounds: { hint: 'more', about: 'r' } }), stderr: '' } }
    if (what === 'run') { w.commands.push([e.argv[3], e.init?.stdin ?? e.stdin]); if (w.page === 'broken' && e.argv[3] === 'pstatus') return { value: { exitCode: 1, stdout: '', stderr: 'no page' } }; return { value: e.argv[3] === 'note' && !(e.init?.stdin ?? e.stdin) ? { exitCode: 1, stdout: '', stderr: 'Right: /note T' } : { exitCode: 0, stdout: JSON.stringify({ text: 'out', say: e.argv[3] === 'keeper' ? 'start the keeper' : '' }), stderr: '' } } }
    const i = JSON.parse(e.init?.stdin ?? e.stdin)
    const r = what === 'away' ? { why: w.front ? '' : JSON.parse(e.init?.stdin ?? e.stdin).afk ? 'said' : w.away ?? '' } : what === 'daily' ? { say: w.day ?? '' } : what === 'step' ? step(i) : what === 'say' ? { text: i.text.replace('{0}', i.with) } : what === 'open' ? { goals: w.goals, jobs: w.jobs } : what === 'served' ? { served: w.served }
      : what === 'answers' ? (i.answers ? { answers: (w.saved = i.answers) } : { answers: w.saved })
      : { put: [...new Set<string>(i.ways.flatMap((a: any) => WAY[a.join()][0]))].filter((n: string) => !i.loaded.includes(n)).map((n: string) => ({ name: n, text: 'TEXT ' + n })), still: [...new Set<string>(i.ways.flatMap((a: any) => WAY[a.join()][0]))].filter((n: string) => i.loaded.includes(n)), gone: [], more: [], blocks: i.ways.map((a: any) => WAY[a.join()][1]) }
    return { value: { exitCode: 0, stdout: JSON.stringify({ ...r, now: (w.clock = (w.clock ?? 1767261600.5) + 1) }), stderr: '' } }
  })
  on('tool.call', (_: any, e: any) => {
    if (e.tool === 'AskUserQuestion' && e.questions[0].question.startsWith(FIRST) && w.said[0] && ![SKIP, GONE, 'Clear last tree'].includes(w.said[0])) return { result: { questions: e.questions, answers: { [e.questions[0].question]: 'Questions' } } }      // a test that plays answers of the tree wants the questions
    if (e.tool === 'AskUserQuestion') { w.cards.push(e.questions[0]); const a = w.said.shift(); return a ? { result: { questions: e.questions, answers: { [e.questions[0].question]: a } } } : { deny: 'closed' } }
    w.ran.push(e.tool); return { result: e.tool === 'Bash' && e.run_in_background ? { backgroundTaskId: 'b1', stdout: '' } : {} }
  })
  w.logs = []; on('ui.log', (_: any, e: any) => { w.logs.push(e.text ?? String(e)); return { value: undefined } }); on('clock.after', async (_: any, e: any) => { await new Promise(r => setTimeout(r, e.ms)); return { value: undefined } })
  w.sent = []; on('prompt.submit', (_: any, e: any) => { w.sent.push([e.text, e.origin]); return w.refuse ? { drop: 'limit' } : { text: e.text, context: e.context } })
  on('classic.PermissionRequest', () => ({})); on('classic.Stop', () => ({})); on('session.end', (_: any, e: any) => ({ sessionId: e.sessionId ?? 'chat' })); on('session.compact', () => (w.veto ? { skip: 'no' } : { messages: MSG }))
  on('turn.step', async function* (_: any, e: any) { yield* w.chunks ?? [stop]; return { turnId: e.turnId, index: e.index, answer: 'a', toolUses: [], stopReason: 'end_turn', usage: null } })
  w.say = async (t: string, kind = 'composer') => ((await $.prompt.submit({ text: t, wait: false, origin: { kind } })).context ?? []) as string[]
  w.step = async (chunks: any[], more: any = {}) => { if (!w.started) { w.started = true; await $.session.start({ cwd: '/', surface: 'desktop', isInteractive: true }) }      // the add-on hides only once its command tool is there
    w.chunks = chunks; const out: any[] = []; for await (const c of $.turn.step({ turnId: 't', index: 0, model: 'haiku', messageCount: 1, ...more })) out.push(c); return out }
  w.end = async (tasks: any[] = []) => (await $.classic.Stop({ hook_event_name: 'Stop', session_id: 'chat', transcript_path: 'x', cwd: 'x', stop_hook_active: false, background_tasks: tasks })).block
  w.do = async (tool: string, more: any = {}) => $.tool.call({ tool, ...more })
  return w
}
const skills = (c: string[]) => c.filter(x => x.startsWith('TEXT')).map(x => x.slice(5))
const ANSWER = [text(0, 'Good'), text(0, ' day'), stop], HELD = [text(0, SIGN), stop]

// 1. the card
test('first message: the questions without Skip, later ones with it', async ($, on) => {
  const w = world($, on, { said: ['Game', 'Small', 'Skip, go on as before', 'New answers', 'Talk'] })
  expect(skills(await w.say('a'))).toEqual(['games']); expect(w.cards.map((c: any) => c.options.map((x: any) => x.label))).toEqual([['Game', 'Talk'], ['Small', 'Medium', 'Big']]); expect(w.saved).toEqual(['Game', 'Small'])
  expect(skills(await w.say('b'))).toEqual([]); expect(w.cards.length).toBe(3); expect(w.cards[2].options[0].label).toBe('Skip, go on as before')
  expect(skills(await w.say('c'))).toEqual(['manners']); expect(w.cards.length).toBe(5)
})
for (const [where, said] of [['by its button', [SKIP]], ['closed at once', ['']], ['closed at the first question', ['Game', '']].slice(0, 2), ['closed at the second question', ['Game', 'Small', 'New answers', 'Game', '']]] as [string, string[]][]) test(`the card is skipped ${where}: no more questions, nothing held back, nothing comes back`, async ($, on) => {
  const w = world($, on, { said: [...said] }); let c: string[] = []; for (let i = said.includes('New answers') ? 2 : 1; i; i--) c = await w.say('a')
  expect(w.said).toEqual([]); const cards = w.cards.length; expect(c.join()).not.toContain('Before any file is changed'); expect(c.join()).not.toContain('No whole answer'); if (!said.includes('New answers')) { expect(skills(c)).toEqual([]); expect(c.join()).toContain('skipped the card') }
  expect((await w.do('Edit', { file_path: 'x' })).deny).toBe(undefined); w.said.push(SKIP); await w.say('b'); expect(w.cards.length).toBe(cards + 1); expect(w.cards[cards].question).toBe(said.includes('New answers') ? 'Is this still the same job?' : FIRST)
})
test('the card is closed later: the same as Skip', async ($, on) => { const w = world($, on, { said: ['Game', 'Small'] }); await w.say('a'); expect((await w.say('b')).map(x => x.split('.')[0])).toEqual(['Still on in this chat: the skills games']) })
test('own words on the card reach Claude', async ($, on) => { const w = world($, on, { said: ['a boat'] }); expect((await w.say('a')).join()).toContain('a boat') })
test('after /project or a delivery, skipped: as before, and not a word about a missing answer', async ($, on) => {
  const w = world($, on, { said: ['Game', 'Medium'], served: true }); await start($); await w.say('a'); w.said = ['New answers', '']; expect((await w.say('b')).join()).not.toContain('No whole answer'); expect((await w.do('Edit', { file_path: 'x' })).deny).toBe(undefined)
  await w.do('mcp__plus-quiet__command', { name: 'project' }); w.said = [SKIP]; expect((await w.say('c')).join()).not.toContain('No whole answer'); expect((await w.do('Edit', { file_path: 'x' })).deny).toBe(undefined)
})
test('one message skipped, the next card closed by a newer one: that one still waits and holds', async ($, on) => {
  const w = world($, on, { said: ['Game', GONE, '', GONE] }); await w.say('a'); await w.say('b'); w.said = [GONE]; const c = await w.say('c')
  expect(c.join()).not.toContain('skipped the card'); expect((await w.do('Edit', { file_path: 'x' })).deny).toContain('keeper')
})
test('a card closed by a newer message goes on where it stopped; closed by the person it is gone', async ($, on) => {
  const w = world($, on, { said: ['Game', GONE] }), asks = () => w.cards.map((c: any) => c.question)
  await w.say('a'); expect(asks()).toEqual(['What is it?', 'How big?']); w.said.push(GONE); await w.say('b'); expect(asks().slice(2)).toEqual(['How big? (your message "a")'])
  w.said.push(''); await w.say('c'); expect(asks().slice(3)).toEqual(['How big? (your message "a")']); expect((await w.do('Edit', { file_path: 'x' })).deny).toBe(undefined)
  w.said.push(SKIP); await w.say('d'); expect(asks().slice(4)).toEqual([FIRST])
})

const GONE = '[User did not answer this question — they sent a message instead. Treat that message as their response; do not re-ask.]'      // the app's own words, seen on 2026-12-30
test('a new message closes the open card: its clicks stay, no message is lost, each gets its own answers', async ($, on) => {
  const w = world($, on, { said: ['Game', GONE, 'Medium', 'New answers', 'Talk'], served: true }), [a, b] = await Promise.all([w.say('first one'), w.say('second one')])
  expect(w.cards.map((c: any) => c.question)).toEqual(['What is it?', 'How big?', 'How big? (your message "first one")', 'Is this still the same job?', 'What is it?'])
  expect(a.join()).not.toContain('did not answer'); expect(b.join()).toContain('for the message "first one": Game, Medium'); expect(b.join()).toContain('for the message "second one": Talk'); expect(skills(b)).toEqual(['games', 'manners'])      // planmode came with the plain answers already
})
test('three messages, each closes the card before it: none is forgotten', async ($, on) => {
  const w = world($, on, { said: ['Game', GONE, GONE, 'Small', GONE, 'New answers', 'Talk', 'Skip, go on as before', 'Skip, go on as before'], served: true }), all: string[][] = []
  for (const t of ['one', 'two', 'three', 'four']) all.push(await w.say(t))
  expect(w.cards.map((c: any) => c.question).slice(2)).toEqual(['How big? (your message "one")', 'How big? (your message "one")', 'Is this still the same job? (your message "two")', 'Is this still the same job? (your message "two")', 'What is it? (your message "two")', 'Is this still the same job? (your message "three")', 'Is this still the same job?'])
  expect(w.said).toEqual([]); expect(all[2]!.join()).toContain('Game, Small'); expect(all[3]!.join()).toContain('for the message "two": Talk')
})
test('chosen ways stack and stay on through messages, closed goals and deliveries; the same answers once', async ($, on) => {
  const w = world($, on, { said: ['Game', 'Small', 'New answers', 'Game, Talk', 'Small', 'New answers', 'Talk', 'New answers', 'Game', 'Small'] }), back = async () => { await $.session.compact({ trigger: 'auto', messages: MSG } as any); w.said.push('Skip, go on as before'); return skills(await w.say('again')) }
  expect(skills(await w.say('one'))).toEqual(['games']); expect(skills(await w.say('two'))).toEqual(['manners']); await w.say('three'); await w.say('four')
  w.goals = [7]; await w.step([stop]); await w.end(); w.goals = []; await w.step([stop]); expect(await w.end()).toBe(undefined); expect(await back()).toEqual(['games', 'manners'])
  expect(w.cards.at(-1).options.map((x: any) => x.label)).toEqual(['Skip, go on as before', 'New answers', 'Clear last tree'])
})
const cards = (w: any) => w.cards.map((c: any) => c.options.map((x: any) => x.label))
test('clear takes the newest way only, then the same question with its two answers', async ($, on) => {
  const w = world($, on, { said: ['Game', 'Small', 'New answers', 'Talk', 'Clear last tree', 'Skip, go on as before'] }); await w.say('a'); await w.say('b'); const n = w.cards.length
  const c = await w.say('c'); expect(c.join()).toContain('cleared the last tree of this chat (Talk)'); expect(cards(w).slice(n)).toEqual([['Skip, go on as before', 'New answers', 'Clear last tree'], ['Skip, go on as before', 'New answers']])
  await $.session.compact({ trigger: 'auto', messages: MSG } as any); w.said = ['Skip, go on as before']; expect(skills(await w.say('d'))).toEqual(['games'])
})
test('clearing the only way lifts its blocker, it does not come back, and nothing is offered then', async ($, on) => {
  const w = world($, on, { said: ['Game', 'Medium', 'Clear last tree', SKIP] }), edit = async () => (await w.do('Edit', { file_path: 'x' })).deny
  await w.say('a'); expect(await edit()).toContain('Clear last tree'); const c = await w.say('b'); expect(c.join()).not.toContain('No whole answer'); expect(await edit()).toBe(undefined)
  expect(cards(w).at(-1)).toEqual([SKIP, 'Questions']); w.said = [SKIP]; await w.say('c'); expect(cards(w).at(-1)).toEqual([SKIP, 'Questions'])
})
test('clear, then new answers', async ($, on) => {
  const w = world($, on, { said: ['Game', 'Medium', 'Clear last tree', 'Talk'] }); await w.say('a'); const c = await w.say('b'); expect(skills(c)).toEqual(['manners']); expect((await w.do('Edit', { file_path: 'x' })).deny).toBe(undefined)
})
test('the same answers twice are one way, and it waits anew; one clear takes it all', async ($, on) => {
  const w = world($, on, { said: ['Game', 'Medium', 'New answers', 'Game', 'Medium', 'Clear last tree', SKIP], served: true }), edit = async () => (await w.do('Edit', { file_path: 'x' })).deny
  await w.say('first'); expect(await edit()).toBe(undefined); w.served = false; await w.say('second'); expect(await edit()).toContain('first | second'.slice(0, 5)); await w.say('third'); expect(await edit()).toBe(undefined); expect(cards(w).at(-1)).toEqual([SKIP, 'Questions'])
})
test('/project ends no choice: the questions come anew, and clear is offered', async ($, on) => {
  const w = world($, on, { said: ['Game', 'Medium'] }); await start($); await w.say('a'); await w.do('mcp__plus-quiet__command', { name: 'project' }); w.said = [SKIP]; await w.say('b'); expect((await w.do('Edit', { file_path: 'x' })).deny).toContain('keeper'); expect(cards(w).at(-1)).toEqual([SKIP, 'Questions', 'Clear last tree'])
})
test('/clear is a new chat: nothing is on, nothing to clear', async ($, on) => {
  const w = world($, on, { said: ['Game', 'Medium'] }); await start($); await w.say('a'); await $.session.end({ reason: 'clear' } as any); expect((await w.do('Edit', { file_path: 'x' })).deny).toBe(undefined); w.said = [SKIP]; await w.say('b'); expect(cards(w).at(-1)).toEqual([SKIP, 'Questions'])
})

test('several answers to one question', async ($, on) => {
  const w = world($, on, { said: ['Game, Talk', 'Small'] }); expect(skills(await w.say('a'))).toEqual(['games', 'manners']); expect(w.saved).toEqual([['Game', 'Talk'], 'Small']); expect((w.cards as any[]).map((c: any) => !!c.multiSelect)).toEqual([true, false])
})

for (const kind of ['task-notification', 'peer', 'sdk']) test('no card and no skill for: ' + kind, async ($, on) => { const w = world($, on); expect(await w.say('a', kind)).toEqual([]); expect(w.cards).toEqual([]) })
test('no Python: the message goes on, Claude is told', async ($, on) => { const w = world($, on, { broken: true }); expect((await w.say('a')).join()).toContain('could not put the skills in') })
test('the first message of a day brings the check', async ($, on) => { const w = world($, on, { said: ['Game', 'Small'], day: 'give baking a place' }); expect((await w.say('a')).join()).toContain('give baking a place'); w.day = ''; expect((await w.say('b')).join()).not.toContain('baking') })
test('away: a permission question gets a No, never a Yes; with the person there it is theirs', async ($, on) => {
  const w = world($, on), ask = async (tool_name = 'Bash') => (await $.classic.PermissionRequest({ hook_event_name: 'PermissionRequest', session_id: 'chat', transcript_path: 'x', cwd: 'x', tool_name, tool_input: { command: 'x' } } as any) as any).decision
  expect(await ask()).toBe(undefined); await w.do('mcp__plus-quiet__command', { name: 'afk', args: 'on' }); expect((await ask()).behavior).toBe('deny'); await w.say('back'); expect(await ask()).toBe(undefined)
w.away = 'a game is open'; expect((await ask()).behavior).toBe('deny'); for (const t of ['AskUserQuestion', 'ExitPlanMode']) expect(await ask(t)).toBe(undefined); w.away = ''; expect(await ask()).toBe(undefined); w.broken = true; expect(await ask()).toBe(undefined)
})
test('nobody opens the files of Claude+; helpers have only the commands for looking', async ($, on) => {
  const w = world($, on); for (const [t, k] of [['Read', 'file_path'], ['Grep', 'path'], ['Glob', 'path']] as const) expect((await w.do(t, { [k]: '~/.claude-plus/packs/own/x/SKILL.md', pattern: 'x' })).deny).toContain('guide')
  expect((await w.do('Read', { file_path: 'C:/fish/packs/a.md' })).deny).toBe(undefined)
  expect((await w.do('mcp__plus-quiet__command', { name: 'finish', agentId: 'h' })).deny).toContain('helper'); expect((await w.do('mcp__plus-quiet__command', { name: 'goals', agentId: 'h' })).deny).toBe(undefined)
})
// 2. the skills
test('two messages at once: each skill once', async ($, on) => { const w = world($, on, { said: ['Game', 'Medium'] }); const r = await Promise.all([w.say('a'), w.say('b')]); expect(skills(r.flat()).sort()).toEqual(['games', 'planmode']) })
test('after a tidy-up they come back with the next message, after a refused one not', async ($, on) => {
  const w = world($, on, { said: ['Game', 'Small'] }); await w.say('a'); w.veto = true; await $.session.compact({ trigger: 'auto', messages: MSG } as any); expect(skills(await w.say('b'))).toEqual([])
  w.veto = false; await $.session.compact({ trigger: 'auto', messages: MSG } as any); expect(skills(await w.say('c'))).toEqual(['games']); expect(skills(await w.say('d'))).toEqual([])
})
const still = (c: string[]) => c.find(x => x.startsWith('Still on in this chat'))?.split('. ')[0]?.split('the skills ')[1]
test('every later message names the skills still on, also after Skip; cleared ones drop out; after a tidy-up the full text instead', async ($, on) => {
  const w = world($, on, { said: ['Game', 'Small', 'Skip, go on as before', 'New answers', 'Talk', 'Clear last tree', 'Skip, go on as before'] })
  expect(still(await w.say('a'))).toBe(undefined); expect(still(await w.say('b'))).toBe('games'); expect(still(await w.say('c'))).toBe('games'); expect(still(await w.say('d'))).toBe('games')
  await $.session.compact({ trigger: 'auto', messages: MSG } as any); w.said = ['Skip, go on as before']; const e = await w.say('e'); expect([skills(e), still(e)]).toEqual([['games'], undefined])
})
test('50 messages: each skill once; two tidy-ups in a row: once more, not twice', async ($, on) => {
  const w = world($, on, { said: ['Game', 'Small'] }), all: string[] = []; for (let i = 0; i < 50; i++) all.push(...await w.say('m' + i)); expect(skills(all)).toEqual(['games'])
  for (let i = 0; i < 2; i++) await $.session.compact({ trigger: 'auto', messages: MSG } as any); expect(skills([...await w.say('x'), ...await w.say('y')])).toEqual(['games'])
})
test('a tidy-up in the middle of the work: back with the next step, once', async ($, on) => {
  const w = world($, on, { said: ['Game', 'Small'] }); on('session.append', (_: any, e: any, next: any) => { if (e.door === 'note') w.notes.push(e.message.content.map((c: any) => c.text).join()); return next(e) })
  await w.say('a'); await $.session.compact({ trigger: 'auto', messages: MSG } as any); await w.step([stop], { index: 4 }); await w.step([stop], { index: 5 }); expect(w.notes).toEqual(['TEXT games']); expect(skills(await w.say('b'))).toEqual([])
})
test('a tidy-up of a helper changes nothing', async ($, on) => { const w = world($, on, { said: ['Game', 'Small'] }); await w.say('a'); await $.session.compact({ trigger: 'auto', messages: MSG, agentId: 'h' } as any); expect(skills(await w.say('b'))).toEqual([]) })
// 3. the blocker
test('small: nothing is held', async ($, on) => { const w = world($, on, { said: ['Game', 'Small'] }); await w.say('a'); expect((await w.do('Edit', { file_path: 'x' })).deny).toBe(undefined) })
test('medium: held until the keeper was there, looking is free', async ($, on) => {
  const w = world($, on, { said: ['Game', 'Medium'] }); await w.say('a')
  for (const t of ['Edit', 'Write', 'NotebookEdit']) expect((await w.do(t, { command: 'x', file_path: 'x' })).deny).toContain('keeper')
  for (const t of ['Read', 'Grep', 'Glob', 'Bash', 'PowerShell', 'SomethingNew']) expect((await w.do(t, { file_path: 'x', pattern: 'x', command: 'x' })).deny).toBe(undefined)
  for (const f of ['C:\\t\\scratchpad\\a.py', '/tmp/s/scratchpad/a.py', 'C:/fish/shop-plan.json']) expect((await w.do('Write', { file_path: f, content: '' })).deny).toBe(undefined); for (const f of ['C:/fish/scratchpad.py', 'scratchpad', 'C:/fish/plan.json']) expect((await w.do('Write', { file_path: f, content: '' })).deny).toContain('keeper')
  expect((await w.do('Agent', { subagent_type: 'logger-keeper', prompt: 'x', description: 'x' })).deny).toBe(undefined); expect((await w.do('Agent', { subagent_type: 'claude-plus:logger-keeper', prompt: 'x', description: 'x' })).deny).toBe(undefined); 
  for (const t of ['worker', 'general-purpose', 'art', undefined, 'my-helper']) expect((await w.do('Agent', { subagent_type: t, prompt: 'x', description: 'x' })).deny).toContain('keeper'); for (const t of ['Explore', 'claude-plus:helper', 'advisor']) expect((await w.do('Agent', { subagent_type: t, prompt: 'x', description: 'x' })).deny).toBe(undefined)
  w.broken = true; expect((await w.do('Edit', { file_path: 'x' })).deny).toContain('cannot see'); w.broken = false
  w.served = true; expect((await w.do('Edit', { file_path: 'x' })).deny).toBe(undefined); w.served = false; expect((await w.do('Edit', { file_path: 'x' })).deny).toBe(undefined)
})
test('the keeper was refused, or the person skips: still held, also beside a small new message; clearing it frees', async ($, on) => {
  const w = world($, on, { said: ['Game', 'Medium'] }); await w.say('a'); await w.do('Agent', { subagent_type: 'logger-keeper', prompt: 'x', description: 'x' }); expect((await w.do('Edit', { file_path: 'x' })).deny).toContain('keeper')
  w.said = ['Skip, go on as before']; await w.say('b'); expect((await w.do('Edit', { file_path: 'x' })).deny).toContain('keeper'); w.said = ['New answers', 'Game', 'Small']; await w.say('c'); expect((await w.do('Edit', { file_path: 'x' })).deny).toContain('their message "a"')      // the first message still waits for its goal
  await start($); await w.do('mcp__plus-quiet__command', { name: 'project' }); w.said = ['Game', 'Small']; await w.say('d'); expect((await w.do('Edit', { file_path: 'x' })).deny).toContain('keeper'); w.said = ['Clear last tree', SKIP, 'Clear last tree', SKIP]; await w.say('e'); await w.say('f'); expect((await w.do('Edit', { file_path: 'x' })).deny).toBe(undefined)
})
test('big: the plan page too', async ($, on) => { const w = world($, on, { said: ['Game', 'Big'], served: true }); await w.say('a'); expect((await w.do('Edit', { file_path: 'x' })).deny).toContain('plan page'); expect((await w.do('Write', { file_path: 'C:/x-plan.json', content: '' })).deny).toBe(undefined) })
test('a helper is never held', async ($, on) => { const w = world($, on, { said: ['Game', 'Medium'] }); await w.say('a'); expect((await w.do('Bash', { command: 'x', agentId: 'h' })).deny).toBe(undefined) })
// 4. the talk door
const talk = (w: any, why: string) => w.do('mcp__plus-quiet__command', { name: 'talk', args: why }) as Promise<any>
test('shut: the words are not shown, one reminder says how to open it, and a second try is not refused', async ($, on) => {
  const w = world($, on, { goals: [7], jobs: ['film'] }); expect(await w.step(ANSWER)).toEqual(HELD); const said = await w.end()
  for (const x of ['talk', 'report', 'question', 'blocked', 'end without words']) expect(said).toContain(x)
  expect(await w.step(ANSWER, { index: 1 })).toEqual(HELD); expect(await w.end()).toBe(undefined)
  expect(await w.step(ANSWER)).toEqual(HELD); expect(await w.end()).toContain('talk door')      // the next round: reminded once again
})
for (const why of ['report', 'question', 'blocked']) test(`talk ${why}: shown at the first try, whatever runs or is open; work shuts it, looking and showing do not`, async ($, on) => {
  const w = world($, on, { goals: [7], jobs: ['film'], broken: false }); await start($); await w.do('Bash', { command: 'x', run_in_background: true }); expect((await talk(w, why)).isError).toBe(undefined)
  expect(await w.step(ANSWER)).toEqual(ANSWER)
  for (const t of ['Read', 'Grep', 'Skill', W, 'SendUserFile', 'TodoWrite']) await w.do(t, { file_path: 'x', pattern: 'x' }); expect(await w.step(ANSWER, { index: 1 })).toEqual(ANSWER)
  await w.do('Bash', { command: 'x' }); expect(await w.step(ANSWER, { index: 2 })).toEqual(HELD)
})
test('the door is shut again after the round and by a new message; a wrong reason and a helper open nothing', async ($, on) => {
  const w = world($, on); await start($)
  for (const why of ['', 'because', 'report now']) expect((await talk(w, why)).isError).toBe(true); expect((await w.do('mcp__plus-quiet__command', { name: 'talk', args: 'report', agentId: 'h' }) as any).deny).toContain('helper'); expect(await w.step(ANSWER)).toEqual(HELD); await w.end()
  await talk(w, 'question'); await w.step(ANSWER); expect(await w.end()).toBe(undefined); expect(await w.step(ANSWER)).toEqual(HELD); await w.end()
  await talk(w, 'question'); await w.say('new'); expect(await w.step(ANSWER)).toEqual(HELD)
})
test('words in the very step that calls talk are not shown: the result says so, and the next step shows them', async ($, on) => {
  const w = world($, on); await start($); expect(await w.step([text(0, 'my answer'), tool(1, 'mcp__plus-quiet__command'), input(1, '{}'), stop])).not.toContainEqual(text(0, 'my answer'))
  expect((await talk(w, 'question')).result).toContain('Nothing you wrote before this was shown: write it now.'); expect(await w.step(ANSWER, { index: 1 })).toEqual(ANSWER); expect(await w.end()).toBe(undefined)
})
test('the person opens it by /talk', async ($, on) => { const w = world($, on); await start($); await $.command.run({ command: 'talk', args: 'question' } as any); expect(await w.step(ANSWER)).toEqual(ANSWER) })
test('no command tool: nothing is hidden and nothing is reminded', async ($, on) => {
  const w = world($, on, { list: 'no' }); await start($); expect(w.tools).toEqual([]); expect(await w.step(ANSWER)).toEqual(ANSWER); expect(await w.end()).toBe(undefined)
})
test('one reminder, and again after new work', async ($, on) => {
  const w = world($, on); await start($); await w.step(ANSWER); expect(await w.end()).toContain('talk door'); await w.do('Bash', { command: 'x' }); await w.step(ANSWER, { index: 1 }); expect(await w.end()).toContain('talk door'); await w.step(ANSWER, { index: 2 }); expect(await w.end()).toBe(undefined)
})
test('the same answers again do not lift what still waits', async ($, on) => {
  const w = world($, on, { said: ['Game', 'Big', 'New answers', 'Game', 'Big'] }); await start($); await w.say('a'); await w.do('mcp__plus-quiet__command', { name: 'planpage', args: 'x-plan.json' }); await w.say('b'); expect((await w.do('Edit', { file_path: 'x' })).deny).toContain('keeper')
})
test('words before a step that ends without words bring no reminder', async ($, on) => { const w = world($, on); await w.step([text(0, 'let me look'), tool(1, 'Read'), input(1, '{}'), stop]); await w.step([stop], { index: 1 }); expect(await w.end()).toBe(undefined) })
test('switched off, and helpers: all of it is shown', async ($, on) => { const w = world($, on, { off: true }), c = [{ kind: 'thinking', index: 0, text: 'hm' }, text(1, 'look'), stop]; expect(await w.step(c)).toEqual(c); w.off = false; expect(await w.step(c, { agentId: 'h' })).toEqual(c) })
test('words between two calls leave nothing', async ($, on) => { const w = world($, on), c = [text(0, 'a'), tool(1, 'Bash'), input(1, '{}'), text(2, 'b'), tool(3, 'Read'), input(3, '{}'), stop]; expect(await w.step(c)).toEqual(c.filter(x => x.kind !== 'text')) })
const code = (w: string) => JSON.stringify({ title: 't', widget_code: w })
test('a page is put in place of its short name', async ($, on) => { const w = world($, on), j = code('page: C:/a b/x-chat.html'); const out = await w.step([tool(0, W), input(0, j.slice(0, 9)), input(0, j.slice(9)), stop]); expect(JSON.parse(out[1].json).widget_code).toBe('<b>"page"</b>\n'); expect(out.length).toBe(3) })
for (const [name, j] of [['a drawing', code('<svg/>')], ['a missing file', code('page: C:/no.html')], ['broken words', '{"a']] as const) test('goes on as written: ' + name, async ($, on) => { const w = world($, on), c = [tool(0, W), input(0, j), stop]; expect(await w.step(c)).toEqual(c) })
// 5. the commands
const start = ($: any) => $.session.start({ cwd: '/', surface: 'desktop', isInteractive: true })
test('Claude calls a command as a tool; a wrong one comes back as an error', async ($, on) => {
  const w = world($, on); await start($); expect(w.tools).toEqual(['command'])
  expect(((await w.do('mcp__plus-quiet__command', { name: 'note', args: 'a' })) as any).result).toBe('out'); expect(w.commands[0]).toEqual(['note', 'a']); expect(((await w.do('mcp__plus-quiet__command', { name: 'note' })) as any).isError).toBe(true)
})
// the list here is the one of hooks/commands.py: its test says so
const NAMES = ['keeper', 'goals', 'planpage', 'pstatus', 'map', 'diagram', 'check', 'handover', 'guide', 'place', 'note', 'find', 'timer', 'timers', 'who', 'accounts', 'account', 'jobs', 'backup', 'problems', 'song', 'video']
for (const args of ['', 'a "b c"', '\u{1F41F} $(x) <b> \u0627\u0644', 'w'.repeat(40000)]) test(`every command, by the person's slash and by Claude's tool, hands over the same words: ${args.slice(0, 12)}`, async ($, on) => {
  const w = world($, on, { list: NAMES }); await start($)
  for (const name of NAMES) {
    w.commands = []; const { text: typed, context } = await $.command.run({ command: name, args } as any) as any, called = (await w.do('mcp__plus-quiet__command', { name, args })) as any
    expect(w.commands).toEqual([[name, args], [name, args]]); expect(typeof typed).toBe('string'); if (name === 'note' && !args) { expect(typed).toContain('Right'); expect(called.isError).toBe(true) } else { if (name === 'keeper') { expect(typed).toContain('next message'); expect(context).toEqual(['start the keeper']) } else expect(typed).toBe('out'); expect(called.result).toContain('out') }
  }
})
test('away, by /afk or by a game: Claude decides, the same question asked again opens; the card of Claude+ always does', async ($, on) => {
  const w = world($, on, { said: ['Game', 'Small', 'Skip, go on as before'] }); await start($); await w.say('a'); await w.do('mcp__plus-quiet__command', { name: 'afk', args: 'on' })
  const q = { questions: [{ question: 'x?', header: 'x', options: [{ label: 'a', description: '' }, { label: 'b', description: '' }], multiSelect: false }] }
  const other = { questions: [{ ...q.questions[0], question: 'y?' }] }, open = async (x: any) => { w.said.unshift('a'); const r = (await w.do('AskUserQuestion', x)).deny; if (r) w.said.shift(); return r }
  w.cards = []; expect(await open(q)).toContain('Decide yourself'); expect(w.cards.length).toBe(0); expect(await open(q)).toBe(undefined); expect(w.cards.length).toBe(1)
  w.away = 'a game is open'; await w.say('b'); expect(w.cards.length).toBe(2); expect(await open(other)).toContain('Decide yourself'); expect(await open(other)).toBe(undefined); expect(await open(other)).toContain('Decide yourself')
  w.front = true; await w.do('mcp__plus-quiet__command', { name: 'afk', args: 'on' }); const z = (n: string) => ({ questions: [{ ...q.questions[0], question: n }] }); expect(await open(z('f?'))).toBe(undefined); w.front = false; expect(await open(z('g?'))).toContain('Decide yourself')      // Claude in front: there, also after /afk; another window: away again
  w.away = ''; await w.say('c'); expect(await open(z('z?'))).toBe(undefined)
})
test('away: a tidy-up does not take it out of memory, and it comes back once; back again: not', async ($, on) => {
  const w = world($, on, { said: ['Game', 'Small', 'Skip, go on as before'] }); on('session.append', (_: any, e: any, next: any) => { if (e.door === 'note') w.notes.push(...e.message.content.map((c: any) => c.text)); return next(e) }); await start($); await w.say('a')
  const away = () => w.notes.filter((t: string) => t.includes('is away')).length, tidy = async () => { await $.session.compact({ trigger: 'auto', messages: MSG } as any); await w.step([stop], { index: 4 }); await w.step([stop], { index: 5 }) }
  await tidy(); expect(away()).toBe(0); await w.do('mcp__plus-quiet__command', { name: 'afk', args: 'on' }); await tidy(); expect(away()).toBe(1); await tidy(); expect(away()).toBe(2); await w.say('b'); await tidy(); expect(away()).toBe(2)
})
test('away and the skills cannot come back: the words come once, not with every step', async ($, on) => {
  const w = world($, on, { said: ['Game', 'Small'] }); on('session.append', (_: any, e: any, next: any) => { if (e.door === 'note') w.notes.push(...e.message.content.map((c: any) => c.text)); return next(e) }); await start($); await w.say('a')
  await w.do('mcp__plus-quiet__command', { name: 'afk', args: 'on' }); w.broken = true; await $.session.compact({ trigger: 'auto', messages: MSG } as any); for (let i = 1; i < 21; i++) await w.step([stop], { index: i }); expect(w.notes.filter((t: string) => t.includes('is away')).length).toBe(1)
})
test('every command acts at once, also while Claude works; its words for Claude go into the running round', async ($, on) => {
  const w = world($, on, { list: ['send', 'note', 'keeper', 'afk'], said: ['Game', 'Small'] }); await start($)
  expect(w.registered.length).toBe(4); expect(w.registered.filter((x: any) => x[1] !== true)).toEqual([])
  await w.say('work'); w.sent.length = 0      // a round runs now
  const text = (await $.command.run({ command: 'keeper', args: 'a wish' } as any) as any).text; expect(text).not.toContain('next message')
  for (let i = 0; i < 200 && !w.sent.length; i++) await new Promise(r => setTimeout(r, 5)); expect(w.sent.length).toBe(1); expect(w.sent[0][0]).toContain('start the keeper')
  expect((await $.command.run({ command: 'afk', args: 'on' } as any) as any).text).toBeTruthy(); for (let i = 0; i < 200 && w.sent.length < 2; i++) await new Promise(r => setTimeout(r, 5))
  w.refuse = true; w.logs.length = 0; await $.command.run({ command: 'keeper', args: 'a wish' } as any); for (let i = 0; i < 200 && !w.logs.length; i++) await new Promise(r => setTimeout(r, 5)); expect(w.logs.join()).toContain('next message')      // not taken: said, and kept
  w.logs.length = 0; await $.command.run({ command: 'afk', args: 'on' } as any); for (let i = 0; i < 200 && !w.logs.length; i++) await new Promise(r => setTimeout(r, 5)); expect(w.logs.join()).toContain('/afk did not work')      // their next message ends it: nothing is kept
  await w.say('refused too'); w.refuse = false; const next = await w.say('next'), has = (c: string[], x: string) => c.filter(y => y.includes(x)).length
  expect([has(next, 'start the keeper'), has(next, 'You are away')]).toEqual([1, 0]); expect(has(await w.say('after'), 'start the keeper')).toBe(0)      // once, with the first message that gets through
})
test('a command without an end says so by its name, and holds nobody', async ($, on) => { const w = world($, on); await start($); w.broken = true; const r: any = await w.do('mcp__plus-quiet__command', { name: 'planpage', args: 'x-plan.json' }); expect(r.isError).toBe(true); expect(String(r.result)).toContain('/planpage did not work'); })
test('the plan page opens a big job', async ($, on) => { const w = world($, on, { said: ['Game', 'Big'], served: true }); await start($); await w.say('a'); await w.do('mcp__plus-quiet__command', { name: 'planpage', args: 'x-plan.json' }); expect((await w.do('Edit', { file_path: 'x' })).deny).toBe(undefined) })
test('finish opens the door itself, and only when all is done', async ($, on) => {
  const w = world($, on, { said: ['Game', 'Medium'], served: true, goals: [7], jobs: ['build'] }), finish = () => w.do('mcp__plus-quiet__command', { name: 'finish' }) as Promise<any>
  await start($); await w.say('a'); await w.do('Edit', { file_path: 'x' }); let r = await finish(); expect(r.isError).toBe(true); expect(r.result).toContain('build'); expect(r.result).toContain('7'); expect(w.commands).toEqual([]); expect(await w.step(ANSWER)).toEqual(HELD)
  w.jobs = []; w.goals = []; r = await finish(); expect(r.result).toContain('talk door'); expect(w.commands).toEqual([['pstatus', '']]); expect(await w.step(ANSWER)).toEqual(ANSWER); expect(await w.end()).toBe(undefined); expect(w.notes).toEqual(['no wake'])
})
test('finish with a broken page says so and still opens the door', async ($, on) => {
  const w = world($, on, { page: 'broken' }); await start($); const r: any = await w.do('mcp__plus-quiet__command', { name: 'finish' }); expect(r.isError).toBe(undefined); expect(r.result).toContain('could not be made'); expect(await w.step(ANSWER)).toEqual(ANSWER)
})
test('an answer while a goal is open: the chat is still woken', async ($, on) => { const w = world($, on, { goals: [7] }); await start($); await talk(w, 'question'); await w.step(ANSWER); await w.end(); expect(w.notes).toEqual([]) })
test('a chat whose plan page is made holds no follow-up again, until that way is cleared', async ($, on) => {
  const w = world($, on, { said: ['Game', 'Big', 'New answers', 'Game', 'Medium', 'New answers', 'Game', 'Big', 'New answers', 'Game', 'Medium'], served: true }), edit = async () => (await w.do('Edit', { file_path: 'x' })).deny
  await start($); await w.say('a'); await w.do('mcp__plus-quiet__command', { name: 'planpage', args: 'x-plan.json' }); expect(await edit()).toBe(undefined); w.served = false
  const c = await w.say('b'); expect(c.join()).not.toContain('Before any file is changed'); expect(await edit()).toBe(undefined); await w.say('c'); expect(await edit()).toBe(undefined)
  w.said = ['Clear last tree', 'New answers', 'Game', 'Medium', 'Clear last tree', 'New answers', 'Game', 'Medium']; await w.say('d'); await w.say('e'); await w.say('f'); await w.say('g'); expect(await edit()).toContain('keeper')
})
test('a restart, then a tidy-up: the skills are back once, not twice', async ($, on) => {
  const w = world($, on, { said: ['Game', 'Small'] }); await start($); await w.say('a'); await start($); expect(skills(await w.say('b'))).toEqual([])
  await $.session.compact({ trigger: 'auto', messages: MSG } as any); await start($); expect(skills([...await w.say('c'), ...await w.say('d')])).toEqual(['games'])
})
test('round 6 is held, "rounds more" lets it go on to 10, a new search begins at 5', async ($, on) => {
  const w = world($, on, { said: ['Game', 'Small'] }), go = async (n: number) => (await w.do('Agent', { description: `Round ${n}: look`, prompt: 'x', subagent_type: 'worker' })).deny; await start($); await w.say('a')
  expect(await go(5)).toBe(undefined); expect(await go(6)).toContain('rounds more'); await w.do('mcp__plus-quiet__command', { name: 'rounds', args: 'more' }); expect(await go(10)).toBe(undefined); expect(await go(11)).toContain('the end'); expect(await go(1)).toBe(undefined); expect(await go(6)).toContain('rounds more')
})
test('Claude rests while something runs, and not when it works', async ($, on) => { const w = world($, on); await w.end([{ id: 'b1' }]); expect(w.rest).toBe('1'); await w.step([stop]); expect(w.rest).toBe('0') })
for (const text of ['go on', 'a "b c"\n\n/x @y', '\u{1F41F} $(x) <b> \u0627\u0644', 'w'.repeat(40000)]) test(`/send: the message goes in whole, no card, the answers stay: ${text.slice(0, 12)}`, async ($, on) => {
  const w = world($, on, { list: ['send', 'note'], said: ['Game', 'Small'] }); await start($); await w.say('first'); const cards = w.cards.length, before = JSON.stringify(w.saved), ran = w.ran.length; expect(cards).toBeGreaterThan(0); w.sent.length = 0
  expect((await $.command.run({ command: 'send', args: text } as any) as any).text).toBe(undefined)      // no line of ours beside the message
  for (let i = 0; i < 200 && !w.sent.length; i++) await new Promise(r => setTimeout(r, 5))      // it goes in right after the command
  expect(w.sent.map((x: any) => x[0])).toEqual([text]); expect(w.sent[0][1]).toMatchObject({ kind: 'plugin', asUser: true }); expect(w.cards.length).toBe(cards); expect(JSON.stringify(w.saved)).toBe(before)
  w.said.push('Skip, go on as before'); await w.say('next'); expect(w.cards.length).toBe(cards + 1)      // the next normal message finds the card where it was
})
for (const middle of [false, true]) test(`a half-clicked card waits at the same question, ${middle ? 'also after /send' : 'without /send'}`, async ($, on) => {
  const w = world($, on, { list: ['send'], said: ['Game', GONE] }); await start($); await w.say('make a game'); const open = w.cards.length, at = w.cards[open - 1]
  if (middle) { await $.command.run({ command: 'send', args: 'by the way' } as any); for (let i = 0; i < 200 && w.sent.length < 2; i++) await new Promise(r => setTimeout(r, 5)); expect(w.sent.map((x: any) => x[0])).toEqual(['make a game', 'by the way']); expect(w.cards.length).toBe(open) }
  w.said.push('Small'); await w.say('and now'); expect(w.cards[open].question).toContain(at.question.split(':').pop().trim())      // it goes on where it was, not from the start
})
for (const surface of ['desktop', 'mobile', 'terminal', 'vscode']) test(`/send shows once on ${surface}: only its own second row is left out`, async ($, on) => {
  world($, on); const row = async (origin: any) => JSON.stringify(await $.ui.render({ surface, component: 'UserMessage', requestId: 'm1', props: { text: 'hi', origin, isExpanded: false } } as any))
  expect(await row({ kind: 'plugin', name: 'plus-quiet', asUser: true })).not.toContain('"engine"')
  for (const o of [{ kind: 'composer' }, { kind: 'bridge' }, { kind: 'plugin', name: 'plus-quiet' }, { kind: 'plugin', name: 'other', asUser: true }, { kind: 'peer' }]) expect(await row(o)).toContain('"engine"')      // the app's own drawing
})
test('/send: into the running round at once, after its end as a round of its own', async ($, on) => {
  const w = world($, on, { list: ['send'] }), go = async (args: string) => { const n = w.sent.length; await $.command.run({ command: 'send', args } as any); for (let i = 0; i < 200 && w.sent.length === n; i++) await new Promise(r => setTimeout(r, 5)); return w.sent.slice(n).map((x: any) => x[0]) }      // which way it took is seen in the app only: the test bench shows both alike
  on('turn.complete', (_: any, e: any) => ({ text: e.answer ?? '' })); await start($); expect(await go('one')).toEqual(['one'])
  await w.step([stop]); expect(await go('two')).toEqual(['two']); const end = (more: any = {}) => $.turn.complete({ turnId: 't', reason: 'answer', answer: 'a', durationMs: 1, ...more } as any)
  await end({ agentId: 'h1' }); expect(await go('three')).toEqual(['three']); await end(); expect(await go('four')).toEqual(['four'])
  await w.step([stop]); w.refuse = true; w.logs.length = 0; await go('keep this'); await new Promise(r => setTimeout(r, 50)); expect(w.logs.join()).toContain('keep this')
})
test('/send: nothing to send, a refusal, and Claude itself', async ($, on) => {
  const w = world($, on, { list: ['send', 'note'] }); await start($)
  for (const args of ['', '  \n ']) expect((await $.command.run({ command: 'send', args } as any) as any).text).toContain('/send')
  expect(w.sent).toEqual([]); expect((await w.do('mcp__plus-quiet__command', { name: 'send', args: 'x' }) as any).deny).toContain('person'); expect(w.sent).toEqual([])
  w.refuse = true; await $.command.run({ command: 'send', args: 'keep me' } as any); for (let i = 0; i < 200 && !w.logs.length; i++) await new Promise(r => setTimeout(r, 5))
  expect(w.logs.join()).toContain('limit'); expect(w.logs.join()).toContain('keep me'); expect(w.cards).toEqual([])
})
test('/send and slash commands name the skills still on too', async ($, on) => {
  const w = world($, on, { said: ['Game', 'Small'], list: ['send'] }); on('session.append', (_: any, e: any, next: any) => { if (e.door === 'note') w.notes.push(e.message.content.map((c: any) => c.text).join()); return next(e) })
  await start($); await w.say('a'); await $.command.run({ command: 'send', args: 'x' } as any); expect(w.notes.join()).toContain('the skills games')
  const r = await $.prompt.submit({ text: '/x', command: 'x', wait: false, origin: { kind: 'composer' } } as any); expect((r.context ?? []).join()).toContain('the skills games')
})
