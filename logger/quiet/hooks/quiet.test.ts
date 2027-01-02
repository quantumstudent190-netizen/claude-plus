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
  // the notebook's choices, as plus.py keeps them (the real one: test_plus.py); w.keeper(word): the keeper removes those that name it
  w.entries = new Map<string, any>(); let numbers = 0
  w.keeper = (word: string) => { for (const [k, v] of w.entries) if (v.text.includes(word)) w.entries.delete(k) }
  const choices = (i: any) => {
    const keys: string[] = []
    for (const t of i.add) { const same = (a: any) => JSON.stringify(a.map((x: any) => (Array.isArray(x) ? [...x].sort() : x))), old = [...w.entries].find(([, v]) => same(v.answers) === same(t.answers)), k = old?.[0] ?? `chat/${++numbers}`
      w.entries.set(k, { answers: t.answers, text: old ? `${old[1].text} | ${t.text}` : t.text, block: t.block, since: t.since, plan: false }); keys.push(k) }
    for (const [k, v] of w.entries) { if (i.plan) v.plan = true; if (!keys.includes(k) && i.lift?.includes(k)) v.block = [] }
    return { trees: [...w.entries].map(([key, v]) => ({ ...v, key })), keys }
  }
  on('session.start', (_: any, e: any) => ({ cwd: e.cwd })); on('command.register', (_: any, e: any) => { (w.registered ??= []).push([e.name, e.immediate]); return { value: { command: e.name } } }); on('tool.register', (_: any, e: any) => { w.tools.push(e.name); return { value: { tool: e.name } } })
  on('session.id', () => ({ value: 'chat' })); on('session.cwd', () => ({ value: 'C:/fish' }))
  on('fs.exists', (_: any, e: any) => ({ value: w.off === true && way(e).endsWith('/quiet.off') }))
  on('fs.read', (_: any, e: any) => { if (!way(e).endsWith('C:/a b/x-chat.html')) throw new Error('no file'); return { value: '<b>"page"</b>\n' } })
  on('fs.write', (_: any, e: any) => { w.rest = way(e).endsWith('/quiet/chat.rest') ? e.text ?? e.content ?? e.data : w.rest; return { value: undefined } })
  on('process.run', (_: any, e: any) => {
    if (w.broken) throw new Error('no python')
    if (String(e.argv[1]).endsWith('wakemark.py')) { w.notes.push('no wake'); return { value: { exitCode: 0, stdout: '', stderr: '' } } }
    const what = e.argv[2]
    if (what === 'list') return { value: { exitCode: 0, stdout: JSON.stringify(w.list ? Object.fromEntries(w.list.map((n: string) => [n, { hint: '', about: 'x' }])) : { note: { hint: 'T', about: 'writes' }, keeper: { hint: 'W', about: 'goal' }, planpage: { hint: 'F', about: 'plan' }, afk: { hint: '', about: 'away' }, finish: { hint: '', about: 'end' }, rounds: { hint: 'more', about: 'r' } }), stderr: '' } }
    if (what === 'run') { w.commands.push([e.argv[3], e.init?.stdin ?? e.stdin]); if (w.page === 'broken' && e.argv[3] === 'pstatus') return { value: { exitCode: 1, stdout: '', stderr: 'no page' } }; return { value: e.argv[3] === 'note' && !(e.init?.stdin ?? e.stdin) ? { exitCode: 1, stdout: '', stderr: 'Right: /note T' } : { exitCode: 0, stdout: JSON.stringify({ text: 'out', say: e.argv[3] === 'keeper' ? 'start the keeper' : '' }), stderr: '' } } }
    const i = JSON.parse(e.init?.stdin ?? e.stdin)
    const r = what === 'away' ? { why: w.front ? '' : JSON.parse(e.init?.stdin ?? e.stdin).afk ? 'said' : w.away ?? '' } : what === 'daily' ? { say: w.day ?? '' } : what === 'step' ? step(i) : what === 'say' ? { text: i.text.replace('{0}', i.with) } : what === 'open' ? { goals: w.goals, jobs: w.jobs } : what === 'served' ? { served: w.served }
      : what === 'answers' ? (i.answers ? { answers: (w.saved = i.answers) } : { answers: w.saved })
      : what === 'choices' ? (w.unwritten ? { error: 'locked' } : choices(i))
      : { put: [...new Set<string>(i.ways.flatMap((a: any) => WAY[a.join()][0]))].filter((n: string) => !i.loaded.includes(n)).map((n: string) => ({ name: n, text: 'TEXT ' + n })), gone: [], more: [], blocks: i.ways.map((a: any) => WAY[a.join()][1]) }
    return { value: { exitCode: 0, stdout: JSON.stringify({ ...r, now: (w.clock = (w.clock ?? 1767261600.5) + 1) }), stderr: '' } }
  })
  on('tool.call', (_: any, e: any) => {
    if (e.tool === 'AskUserQuestion' && e.questions[0].question.startsWith(FIRST) && w.said[0] && ![SKIP, GONE].includes(w.said[0])) return { result: { questions: e.questions, answers: { [e.questions[0].question]: 'Questions' } } }      // a test that plays answers of the tree wants the questions
    if (e.tool === 'AskUserQuestion') { w.cards.push(e.questions[0]); const a = w.said.shift(); return a ? { result: { questions: e.questions, answers: { [e.questions[0].question]: a } } } : { deny: 'closed' } }
    w.ran.push(e.tool); return { result: e.tool === 'Bash' && e.run_in_background ? { backgroundTaskId: 'b1', stdout: '' } : {} }
  })
  w.logs = []; on('ui.log', (_: any, e: any) => { w.logs.push(e.text ?? String(e)); return { value: undefined } }); on('clock.after', async (_: any, e: any) => { await new Promise(r => setTimeout(r, e.ms)); return { value: undefined } })
  w.sent = []; on('prompt.submit', (_: any, e: any) => { w.sent.push([e.text, e.origin]); return w.refuse ? { drop: 'limit' } : { text: e.text, context: e.context } })
  on('classic.PermissionRequest', () => ({})); on('classic.Stop', () => ({})); on('session.end', (_: any, e: any) => ({ sessionId: e.sessionId ?? 'chat' })); on('session.compact', () => (w.veto ? { skip: 'no' } : { messages: MSG }))
  on('turn.step', async function* (_: any, e: any) { yield* w.chunks ?? [stop]; return { turnId: e.turnId, index: e.index, answer: 'a', toolUses: [], stopReason: 'end_turn', usage: null } })
  w.say = async (t: string, kind = 'composer') => ((await $.prompt.submit({ text: t, wait: false, origin: { kind } })).context ?? []) as string[]
  w.step = async (chunks: any[], more: any = {}) => { w.chunks = chunks; const out: any[] = []; for await (const c of $.turn.step({ turnId: 't', index: 0, model: 'haiku', messageCount: 1, ...more })) out.push(c); return out }
  w.end = async (tasks: any[] = []) => (await $.classic.Stop({ hook_event_name: 'Stop', session_id: 'chat', transcript_path: 'x', cwd: 'x', stop_hook_active: false, background_tasks: tasks })).block
  w.do = async (tool: string, more: any = {}) => $.tool.call({ tool, ...more })
  return w
}
const skills = (c: string[]) => c.filter(x => x.startsWith('TEXT')).map(x => x.slice(5))
const ANSWER = [text(0, 'hid <ans'), text(0, 'wer>Good'), text(0, ' day</answ'), text(0, 'er> hid'), stop]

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
test('the card is closed later: the same as Skip', async ($, on) => { const w = world($, on, { said: ['Game', 'Small'] }); await w.say('a'); expect(await w.say('b')).toEqual([]) })
test('own words on the card reach Claude', async ($, on) => { const w = world($, on, { said: ['a boat'] }); expect((await w.say('a')).join()).toContain('a boat') })
test('after /project or a delivery, skipped: as before, and not a word about a missing answer', async ($, on) => {
  const w = world($, on, { said: ['Game', 'Medium'], served: true }); await start($); await w.say('a'); w.keeper('a'); w.said = ['New answers', '']; expect((await w.say('b')).join()).not.toContain('No whole answer'); expect((await w.do('Edit', { file_path: 'x' })).deny).toBe(undefined)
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
test('chosen ways stack and stay on through messages, closed goals and deliveries: only the keeper ends them, one by one', async ($, on) => {
  const w = world($, on, { said: ['Game', 'Small', 'New answers', 'Game, Talk', 'Small', 'New answers', 'Talk'] }), back = async () => { await $.session.compact({ trigger: 'auto', messages: MSG } as any); w.said.push('Skip, go on as before'); return skills(await w.say('again')) }
  expect(skills(await w.say('one'))).toEqual(['games']); expect(skills(await w.say('two'))).toEqual(['manners']); expect(skills(await w.say('three'))).toEqual([]); expect(w.entries.size).toBe(3)
  w.goals = [7]; await w.step(ANSWER); await w.end(); w.goals = []; await w.step(ANSWER); expect(await w.end()).toBe(undefined); expect(await back()).toEqual(['games', 'manners']); expect(w.entries.size).toBe(3)      // delivered: all still on
  w.keeper('one'); w.keeper('two'); expect(await back()).toEqual(['manners'])      // only "three" is left
  w.keeper('three'); expect(await back()).toEqual(['manners']); expect(w.entries.size).toBe(0)      // all ended: "go on as before" holds the last answers, and no entry comes back
})
test('the same answers twice are one entry, and it waits anew; the keeper ending it frees the change at once', async ($, on) => {
  const w = world($, on, { said: ['Game', 'Medium', 'New answers', 'Game', 'Medium'], served: true }), edit = async () => (await w.do('Edit', { file_path: 'x' })).deny
  await w.say('first'); expect(await edit()).toBe(undefined); w.served = false; await w.say('second'); expect(w.entries.size).toBe(1); expect([...w.entries.values()][0].text).toBe('first | second'); expect(await edit()).toContain('keeper')
  w.keeper('second'); expect(await edit()).toBe(undefined)
})
test('the notebook cannot be written or read: nothing is dropped, and it is written later', async ($, on) => {
  const w = world($, on, { said: ['Game', 'Medium'], unwritten: true }); await w.say('a'); expect((await w.do('Edit', { file_path: 'x' })).deny).toContain('keeper'); expect(w.entries.size).toBe(0)
  w.unwritten = false; expect((await w.do('Edit', { file_path: 'x' })).deny).toContain('keeper'); expect(w.entries.size).toBe(1)
  w.unwritten = true; w.entries.clear(); expect((await w.do('Edit', { file_path: 'x' })).deny).toContain('keeper')      // not readable: it stays
})
test('/project ends no choice: the new answers lift what the earlier ones held back', async ($, on) => {
  const w = world($, on, { said: ['Game', 'Medium'] }); await start($); await w.say('a'); await w.do('mcp__plus-quiet__command', { name: 'project' }); w.said = ['Game', 'Small']; await w.say('b')
  expect(w.entries.size).toBe(2); expect([...w.entries.values()].map((v: any) => v.block)).toEqual([[], []]); expect((await w.do('Edit', { file_path: 'x' })).deny).toBe(undefined)
})
test('after /clear, a skipped card holds again, and /project is still the way out', async ($, on) => {
  const w = world($, on, { said: ['Game', 'Medium'] }), edit = async () => (await w.do('Edit', { file_path: 'x' })).deny; await start($); await w.say('a'); await $.session.end({ reason: 'clear' } as any)
  w.said = [SKIP]; await w.say('b'); expect(await edit()).toContain('keeper'); await w.do('mcp__plus-quiet__command', { name: 'project' }); w.said = ['Game', 'Small']; await w.say('c'); expect(await edit()).toBe(undefined); expect(w.entries.size).toBe(2)
})
test('/project, then the card closed by a newer message: the later answer still lifts', async ($, on) => {
  const w = world($, on, { said: ['Game', 'Medium'] }); await start($); await w.say('a'); await w.do('mcp__plus-quiet__command', { name: 'project' }); w.said = ['Game', GONE]; await w.say('b'); w.said = ['Small', SKIP, SKIP]; await w.say('c')
  expect((await w.do('Edit', { file_path: 'x' })).deny).toBe(undefined); expect(w.entries.size).toBe(2)
})
test('a chat opened again with an empty memory gets its choices back from the notebook', async ($, on) => {
  const w = world($, on, { said: ['Game', 'Medium'] }); await start($); await w.say('a'); await $.session.end({ reason: 'clear' } as any); expect(w.entries.size).toBe(1); expect((await w.do('Edit', { file_path: 'x' })).deny).toBe(undefined)
  w.said = [SKIP]; await w.say('b'); expect((await w.do('Edit', { file_path: 'x' })).deny).toContain('keeper')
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
test('the keeper was refused, or the person skips: still held, also beside a small new message; /project answers all anew', async ($, on) => {
  const w = world($, on, { said: ['Game', 'Medium'] }); await w.say('a'); await w.do('Agent', { subagent_type: 'logger-keeper', prompt: 'x', description: 'x' }); expect((await w.do('Edit', { file_path: 'x' })).deny).toContain('keeper')
  w.said = ['Skip, go on as before']; await w.say('b'); expect((await w.do('Edit', { file_path: 'x' })).deny).toContain('keeper'); w.said = ['New answers', 'Game', 'Small']; await w.say('c'); expect((await w.do('Edit', { file_path: 'x' })).deny).toContain('their message "a"')      // the first message still waits for its goal
  await start($); await w.do('mcp__plus-quiet__command', { name: 'project' }); w.said = ['Game', 'Small']; await w.say('d'); expect((await w.do('Edit', { file_path: 'x' })).deny).toBe(undefined)
})
test('big: the plan page too', async ($, on) => { const w = world($, on, { said: ['Game', 'Big'], served: true }); await w.say('a'); expect((await w.do('Edit', { file_path: 'x' })).deny).toContain('plan page'); expect((await w.do('Write', { file_path: 'C:/x-plan.json', content: '' })).deny).toBe(undefined) })
test('a helper is never held', async ($, on) => { const w = world($, on, { said: ['Game', 'Medium'] }); await w.say('a'); expect((await w.do('Bash', { command: 'x', agentId: 'h' })).deny).toBe(undefined) })
// 4. words
test('all done: only the words between the marks', async ($, on) => { const w = world($, on); expect(await w.step(ANSWER)).toEqual([text(0, 'Good'), text(0, ' day'), stop]); expect(await w.end()).toBe(undefined) })
test('an open goal: hidden, and on with the work', async ($, on) => { const w = world($, on, { goals: [7] }); expect(await w.step(ANSWER)).toEqual([text(0, SIGN), stop]); expect(await w.end()).toContain('open goals: 7') })
test('a running job: hidden', async ($, on) => { const w = world($, on, { jobs: ['film'] }); expect(await w.step(ANSWER)).toEqual([text(0, SIGN), stop]) })
test('something in the background: hidden until it is back', async ($, on) => {
  const w = world($, on); await w.do('Bash', { command: 'x', run_in_background: true }); expect(await w.step(ANSWER)).toEqual([text(0, SIGN), stop]); expect(await w.end([{ id: 'b1' }])).toContain('waiting'); await w.step([text(0, 'waiting'), stop]); expect(await w.end([{ id: 'b1' }])).toBe(undefined)
  await w.say('<task-notification>\n<task-id>b1</task-id>', 'task-notification'); expect((await w.step(ANSWER)).length).toBe(3)
})
// The words are cut before any screen sees them, so one rule holds on the PC, in a terminal and on a phone: whatever stands between the marks comes whole, nothing else.
for (const surface of ['desktop', 'terminal', 'mobile'] as const) for (const [name, inside] of [['empty', ''], ['very long', 'word \u00e9 '.repeat(20000)], ['a table', '| a | b |\n|---|---|\n| `<x>` | 1 < 2 |\n'], ['strange letters', '\u{1F600} \u6f22 \u0627\u0644 \u0000 </answe <answer'], ['code', '```html\n<b>x</b>\n```']] as const)
  test(`an answer on ${surface}: ${name}`, async ($, on) => {
    const w = world($, on); await $.session.start({ cwd: '/', surface, isInteractive: true } as any); const whole = `hid<answer>${inside}</answer>hid`, said = (out: any[]) => out.filter(c => c.kind === 'text').map(c => c.text).join('').replaceAll(SIGN, '')
    for (const n of inside.length > 999 ? [4096] : [1, 3, 7, 4096]) { const cut: any[] = []; for (let i = 0; i < whole.length; i += n) cut.push(text(0, whole.slice(i, i + n))); expect(said(await w.step([...cut, stop]))).toBe(inside) }
  })
test('two answers in one end: both, and nothing between them', async ($, on) => { const w = world($, on); expect((await w.step([text(0, 'x<answer>one</answer>hid<answer>two</answer>y'), stop])).filter((c: any) => c.kind === 'text').map((c: any) => c.text).join('').replaceAll(SIGN, '')).toMatch(/^one\s*two$/) })
test('no Python: the answer is shown', async ($, on) => { const w = world($, on, { broken: true }); expect((await w.step(ANSWER)).length).toBe(3) })
test('no marks: back once, then the marks help', async ($, on) => { const w = world($, on); expect(await w.step([text(0, 'hello'), stop])).toEqual([text(0, SIGN), stop]); expect(await w.end()).toContain('<answer>'); expect((await w.step(ANSWER)).length).toBe(3); expect(await w.end()).toBe(undefined) })
test('three ends without an action: everything is shown', async ($, on) => { const w = world($, on, { goals: [7] }), c = [text(0, 'stuck'), stop]; for (let i = 0; i < 3; i++) { await w.step(c, { index: i }); expect(await w.end()).toBeTruthy() }; expect(await w.step(c, { index: 3 })).toEqual(c); expect(await w.end()).toBe(undefined) })
test('shown once, held again: after an answer and after the third end, also when a notice starts the next round', async ($, on) => {
  const w = world($, on), c = [text(0, 'stuck'), stop], held = [text(0, SIGN), stop], notice = () => w.say('<task-notification>\n<task-id>b1</task-id>', 'task-notification')
  expect((await w.step(ANSWER)).length).toBe(3); expect(await w.end()).toBe(undefined); w.goals = [7]; await notice(); expect(await w.step(ANSWER)).toEqual(held); expect(await w.end()).toContain('open goals')
  for (let round = 0; round < 3; round++) { await w.do('Read', { file_path: 'x' }); for (let i = 0; i < 3; i++) { expect(await w.step(c, { index: i })).toEqual(held); expect(await w.end()).toBeTruthy() } expect(await w.step(c, { index: 3 })).toEqual(c); expect(await w.end()).toBe(undefined); if (round) await notice() }
})
test('the marks never show, whatever is shown', async ($, on) => {
  const w = world($, on, { off: true }), words = async (c: any) => (await w.step(c)).filter((x: any) => x.kind === 'text').map((x: any) => x.text).join('')
  expect(await words(ANSWER)).toBe('hid Good day hid'); expect(await words([text(0, 'a < b <answ'), stop])).toBe('a < b <answ')      // half a mark at the very end is a word
  for (const n of [1, 2, 3, 7]) { const all = 'x <answer>one</answer> y </answer><answer>'; expect(await words([...all.match(new RegExp(`.{1,${n}}`, 'g'))!.map(p => text(0, p)), stop])).toBe('x one y ') }
  w.off = false; w.goals = [7]; for (let i = 0; i < 3; i++) { await w.step([text(0, 'stuck'), stop], { index: i }); await w.end() }; expect(await words(ANSWER)).toBe('hid Good day hid')      // the third end
})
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
test('the end of a medium job: only after finish, and finish only when all is done', async ($, on) => {
  const w = world($, on, { said: ['Game', 'Medium'], served: true, goals: [7] }), finish = () => w.do('mcp__plus-quiet__command', { name: 'finish' }) as Promise<any>
  await start($); await w.say('a'); await w.do('Edit', { file_path: 'x' }); expect((await finish()).isError).toBe(true); w.goals = []
  expect(await w.step(ANSWER)).toEqual([text(0, SIGN), stop]); expect(await w.end()).toContain('finish'); expect((await finish()).result).toMatch(/^(?!.*<answer>).*answer marks/s); expect(w.commands).toEqual([['pstatus', '']])
  expect((await w.step(ANSWER)).length).toBe(3); expect(await w.end()).toBe(undefined); expect(w.notes).toEqual(['no wake'])
})
test('the end: held by a running job and by an open goal, a broken page is said, twice in a row works twice', async ($, on) => {
  const w = world($, on, { said: ['Game', 'Medium'], served: true, jobs: ['build'] }), finish = () => w.do('mcp__plus-quiet__command', { name: 'finish' }) as Promise<any>
  await start($); await w.say('a'); await w.do('Edit', { file_path: 'x' }); let r = await finish(); expect(r.isError).toBe(true); expect(r.result).toContain('build'); expect(w.commands).toEqual([])
  w.jobs = []; w.goals = [7]; r = await finish(); expect(r.isError).toBe(true); expect(r.result).toContain('7'); w.goals = []; w.page = 'broken'; r = await finish(); expect(r.isError).toBe(undefined); expect(r.result).toContain('could not be made'); expect((await w.step(ANSWER)).length).toBe(3)
  w.page = ''; for (let i = 0; i < 2; i++) { r = await finish(); expect(r.isError).toBe(undefined); expect(r.result).toMatch(/^(?!.*<answer>).*answer marks/s) } expect(w.commands.length).toBe(3); expect((await w.step(ANSWER)).length).toBe(3); expect(await w.end()).toBe(undefined)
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
