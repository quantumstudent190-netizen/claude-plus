import { atom, read, update } from 'claude-code'
import type { Register } from 'claude-code'

import type { Answers, Chat, Half, Tree } from '../types'

const PLUS = '~/.claude-plus/'      // setup.py writes the real folder and the real Python here
const PYTHON = 'python'
const PAGE = /^\s*page:\s*(\S.*?)\s*$/

// Claude+ does four things here, each by one rule:
// 1. After a message of the person a card asks what the job is. Its first question has Skip, and closing it at any question skips it too: the message goes straight in. Every message with answers of its own keeps them (a tree).
//    A chosen way is an entry of the notebook and stays on for its chat until the keeper removes it: no message, closed goal or delivery ends it. A card that a newer message closed goes on at the same question.
// 2. The skills of all these answers are put into memory, once until the next tidy-up. Claude is not asked.
// 3. The answers name what must be there before files are changed (the keeper's goal, a plan). Until then Edit and Write are refused; reading, running and trying out stay free, for a plan needs its facts proved by a run.
// 5. The person is away: a permission question is answered with No, so nothing stalls. It is never answered with Yes: that stays with the person.
// 4. Only words between <answer> and </answer> are shown, and only when everything is done: no goal of this chat open, nothing it started still running.
//    What only the person can decide goes through the question card, at any time.

const NEW: Chat = { seen: false, answers: null, half: [], trees: [], loaded: [], afk: false, owes: false, rounds: 5, running: [], tidied: false }
const chat = atom({ plugin: 'plus-quiet', key: 'chat' } as const, { seen: false, answers: null, half: [], trees: [], loaded: [], afk: false, owes: false, rounds: 5, running: [], tidied: false } as Chat, { shape: 'chat-3' })
let projects = 0      // how often /project was typed: also while a card is open
let unsent: string[] = []      // words of a command the app did not take: they go along with the person's next message
const PERSON = ['composer', 'bridge']
const PLAIN = ['Program or other', 'Program that exists', 'Medium', 'No']      // no whole answer at the first message
// Waits for the goal and the plan: the tools that change files, and helpers that build (those that run are never stopped; those in LOOKS write goals, look or run things). What a command changes no program can tell for sure, so the words of the refusal say that it waits too. The scratchpad is for trying out.
const HOLD = /^(Edit|Write|NotebookEdit)$/, TRY = /[\\/]scratchpad[\\/]/, LOOKS = /(^|:)(logger-keeper|helper|advisor|Explore|Plan|web-fetch|claude-code-guide)$/
// What the app gives back as the answer when a new message closed the card, and when the person did.
const LATER = /^\[User did not answer/, SHUTS = /^\[User dismissed/
// Looking, asking, the task list: no work that needs the command finish at its end.
const FREE = /^(Read|Grep|Glob|LS|ToolSearch|Skill|AskUserQuestion|SendMessage|TodoWrite|Task(Create|Update|List|Get|Stop)|WebFetch|WebSearch|mcp__ccd_turn__update_plan|mcp__logger__\w+|mcp__plus-quiet__\w+)$/

// Claude's own question while the person is away: Claude decides. Truly theirs to decide: asked once more, the same question opens and waits.
const DECIDE = 'The person is away: do not make them choose. Decide yourself, the safest way that does all of it, and note it as "chosen for you". Only if it is crucial that they decide (money, publishing, deleting, something that cannot be undone, or the work would go the wrong way): ask exactly the same question once more. Then it opens and waits for them.'
const HELPERS = ['guide', 'find', 'who', 'goals', 'jobs']      // the rest belongs to the main chat
// The guides of Claude+ come by the command guide: opening its files makes Claude Code ask the person, and nobody needs to.
const OURS = new RegExp(`^${PLUS.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}(plugin/skills|packs)(/|$)`, 'i')

const AWAY = 'The person is away. Ask nothing, not even where a skill says to ask: take the best way yourself, rather too much than something missing, and note it as "chosen for you". Only what is crucial for them to decide: ask it with the question card, twice in the same words, then it waits for them. Paying, publishing or deleting without their yes, passwords and codes still wait.'

let remind = false      // a tidy-up took the words about being away out of memory
const OPEN = '<answer>', SHUT = '</answer>'
const reader = () => {      // gives back the part of a piece that may be shown; a mark may come in many pieces
  let held = '', inside = false
  return (piece: string) => {
    let out = ''; held += piece
    for (;;) {
      const tag = inside ? SHUT : OPEN, at = held.indexOf(tag)
      if (at >= 0) { if (inside) out += held.slice(0, at); held = held.slice(at + tag.length); inside = !inside; continue }
      let keep = Math.min(held.length, tag.length - 1); while (keep && !tag.startsWith(held.slice(-keep))) keep--
      if (inside) out += held.slice(0, held.length - keep)
      held = keep ? held.slice(-keep) : ''
      return out
    }
  }
}

// All words, only without the marks: for the one time everything is shown, and when the quiet chat is switched off. No piece given: what was held back.
const bare = () => {
  let held = ''
  return (piece?: string) => {
    held = (held + (piece ?? '')).replaceAll(OPEN, '').replaceAll(SHUT, '')
    let keep = piece === undefined ? 0 : Math.min(held.length, SHUT.length - 1); while (keep && !OPEN.startsWith(held.slice(-keep)) && !SHUT.startsWith(held.slice(-keep))) keep--
    const out = held.slice(0, held.length - keep); held = keep ? held.slice(-keep) : ''; return out
  }
}

const pointers = (more: string[]) => more.length ? [`More skills for this kind of job. When the moment of one comes, load it with the Skill tool, or read its guide where that is named:\n${more.join('\n')}`] : []

// What is not done yet: open goals, running jobs, things in the background. '' = everything is done.
// The notebook cannot be read: '' too, for silence without a way out is worse.
async function undone($: any): Promise<string> {
  try {
    const r = JSON.parse((await $.process.run([PYTHON, `${PLUS}hooks/plus.py`, 'open'], { stdin: JSON.stringify({ sid: await $.session.id() }), timeoutMs: 20000 })).stdout), { running } = await read($, chat)
    return r.error ? '' : [r.goals.length && `${await tell($, 'open goals')}: ${r.goals.join(', ')}`, r.jobs.length && `${await tell($, 'running jobs')}: ${r.jobs.join(', ')}`, running.length && `${await tell($, 'running in the background')}: ${running.join(', ')}`].filter(Boolean).join('; ')
  } catch { return '' }
}

// Is the person away? They said so (/afk), or the PC tells it: no key, mouse, controller or message for 10 minutes, or a game is open (hooks/places.py). Claude in front and a key or the mouse just used: they are there all the same. It cannot be seen: what they said counts.
async function gone($: any): Promise<boolean> {
  const { afk } = await read($, chat)
  try { return !!JSON.parse((await $.process.run([PYTHON, `${PLUS}hooks/plus.py`, 'away'], { stdin: JSON.stringify({ afk }), timeoutMs: 20000 })).stdout).why } catch { return afk }
}

async function rest($: any, word: string) { try { await $.fs.write(`${PLUS}quiet/${await $.session.id()}.rest`, word) } catch { /* then nobody looks for signs of life */ } }

// A message, from a phone too, is a sign of life for every chat.
async function alive($: any) { try { await $.fs.write(`${PLUS}quiet/said`, '1') } catch { /* then only keys and mouse count */ } }

// A text of ours in the person's language (hooks/say.py). It cannot be asked: English.
async function tell($: any, text: string, fill = ''): Promise<string> {
  try { const r = JSON.parse((await $.process.run([PYTHON, `${PLUS}hooks/plus.py`, 'say'], { stdin: JSON.stringify({ cwd: await $.session.cwd(), text, with: fill }), timeoutMs: 20000 })).stdout); if (r.text) return r.text } catch { /* English */ }
  return text.replace('{0}', fill)
}

// One command of Claude+, for the person's slash and for Claude's tool alike. The table stands in hooks/commands.py.
async function command($: any, name: string, args: string): Promise<{ text: string; say: string; failed: boolean }> {
  if (name === 'afk') {
    const now = args.trim() === 'off' ? false : args.trim() === 'on' || !args.trim() ? true : undefined
    if (now === undefined) return { text: await tell($, 'Right: {0}', '/afk on, /afk off'), say: '', failed: true }
    await update($, chat, v => ({ ...v, afk: now }))
    return now ? { text: await tell($, 'You are away: Claude works alone.'), say: AWAY, failed: false } : { text: await tell($, 'You are back.'), say: '', failed: false }
  }
  if (name === 'project') { projects++; const c = await read($, chat); return { text: c.answers ? await tell($, 'This chat: {0}. Your next message brings the questions again.', c.answers.flat().join(', ')) : await tell($, 'Not asked yet: your next message brings the questions.'), say: '', failed: false, ...(await update($, chat, v => ({ ...v, seen: false, anew: true })), {}) } }
  if (name === 'rounds') {
    if (args.trim() !== 'more') return { text: await tell($, 'Right: {0}', '/rounds more'), say: '', failed: true }
    await update($, chat, v => ({ ...v, rounds: 10 })); return { text: await tell($, 'Up to round 10, then it is the end.'), say: '', failed: false }
  }
  if (name === 'finish') {
    const left = await undone($); if (left) return { text: await tell($, 'Not finished yet: {0}. The keeper closes what is done.', left), say: '', failed: true }
    const r = await command($, 'pstatus', args); await update($, chat, v => ({ ...v, owes: false }))
    if (r.failed) return { ...r, failed: false, say: 'The status page could not be made: say so in one line of the answer, between the answer marks.' }
    return { ...r, say: `${r.say}\nThen the answer, between the answer marks, in a few short sentences.` }
  }
  let r: any
  try { r = await $.process.run([PYTHON, `${PLUS}hooks/commands.py`, 'run', name, await $.session.id()], { stdin: args, timeoutMs: 590000, env: { CLAUDEPLUS_CWD: await $.session.cwd() } }) } catch (x) { return { text: `${await tell($, '{0} did not work.', `/${name}`)} (${String((x as Error)?.message ?? x).slice(0, 300)})`, say: '', failed: true } }      // no end after 590 seconds, or no Python
  if (r.exitCode !== 0) return { text: (r.stderr || r.stdout || await tell($, '{0} did not work.', `/${name}`)).trim().slice(-2000), say: '', failed: true }
  if (name === 'planpage') { await update($, chat, v => ({ ...v, trees: v.trees.map(t => ({ ...t, plan: true })) })); await sync($, { plan: true }) }
  return { ...JSON.parse(r.stdout), failed: false }
}

// Words that a command sends to Claude. Claude works: into the running round, after the tool calls under way; the app takes them only after the command has ended. Else a round of its own, which the app lets start from a command only if it saw a person type it. Gives the reason when they were not taken.
async function enter($: any, busy: () => boolean, text: string, name: string, more: object, lost: (why: unknown) => Promise<string>, wait: boolean): Promise<unknown> {
  const later = (ms: number) => { $.clock.after(ms, async () => { try { const r = await $.prompt.submit({ text, ...more, ...(busy() ? { wait: false } : {}) }) as any; if (r?.drop !== undefined) $.ui.log(await lost(r.drop)) } catch (x) { if (ms < 5000) later(ms * 5); else $.ui.log(await lost(x)) } }) }      // not ended yet: again after 0.25, 1.25 and 6.25 seconds, then it says so
  if (busy()) { later(50); return undefined }
  try { return (await $.prompt.submit({ text, ...more, consent: await tell($, 'Typed: {0}', `/${name}`) }) as any)?.drop } catch (x) { if (!wait) return x ?? 'dropped'; later(50); return undefined }
}

// The notebook holds what was chosen. A way whose entry the keeper removed is dropped here, and only then. One that was not written yet is written, one this chat does not know yet (it was opened again) comes back.
// A way nobody clicked (plain) has no entry. The notebook cannot be reached: everything stays.
async function sync($: any, more: { plan?: boolean; lift?: string[] } = {}) {
  const add = (await read($, chat)).trees.filter(t => !t.plain && !t.key)
  let r: { trees: Tree[]; keys: string[] }
  try { r = JSON.parse((await $.process.run([PYTHON, `${PLUS}hooks/plus.py`, 'choices'], { stdin: JSON.stringify({ sid: await $.session.id(), ...more, add }), timeoutMs: 20000 })).stdout); if (!r.trees) return } catch { return }
  await update($, chat, v => {
    const out = new Map<string, Tree>(), plain: Tree[] = []
    for (const t of v.trees) {
      if (t.plain) { plain.push(t); continue }
      const key = t.key ?? r.keys[add.findIndex(x => x.since === t.since)], e = r.trees.find(x => x.key === key)
      if (e) out.set(e.key!, { ...e, plain: false, free: !e.block.length || (t.since === e.since && t.free), plan: e.plan || (t.since === e.since && t.plan) })
      else if (key === undefined) out.set(`new ${t.since}`, t)
    }
    for (const e of r.trees) if (!out.has(e.key!)) out.set(e.key!, { ...e, plain: false, free: !e.block.length })
    return { ...v, trees: [...plain, ...out.values()].sort((a, b) => a.since - b.since) }
  })
}

// What stands in the way of a change, or nothing.
async function gate($: any, e: any): Promise<string | undefined> {
  if (e.agentId !== undefined) return undefined
  const c = await read($, chat), i = e as any
  const round = e.tool === 'Agent' && /^round (\d+)\b/i.exec(String(i.description ?? ''))      // a search for perfect (skill perfect) starts its helpers as "round N"
  if (round && +round[1]! === 1 && c.rounds !== 5) await update($, chat, v => ({ ...v, rounds: 5 }))
  else if (round && +round[1]! > c.rounds) return c.rounds === 10 ? '10 rounds are over. That is the end: cure what is important, name the rest in the answer.' : '5 rounds are over. Decide now, honestly. Only small points were left: good enough, stop here. Something important still turned up: the command rounds more, then go on, at most to round 10.'
  const file = String(i.file_path ?? i.notebook_path ?? ''); if (e.tool === 'Agent' ? LOOKS.test(String(i.subagent_type)) : !HOLD.test(e.tool) || TRY.test(file) || /-plan\.json$/.test(file)) return undefined
  const waiting = (v: Chat) => v.trees.filter(t => t.block.length && !t.free)
  if (!waiting(c).length) return undefined
  await sync($)      // the keeper may just have removed one
  const now = await read($, chat), held = waiting(now)
  for (const t of held) {
    const whose = now.trees.length > 1 ? ` It is about their message "${t.text.slice(0, 80)}".` : ''
    let r: any
    try { r = JSON.parse((await $.process.run([PYTHON, `${PLUS}hooks/plus.py`, 'served'], { stdin: JSON.stringify({ sid: await $.session.id(), since: t.since }), timeoutMs: 20000 })).stdout) } catch (x) { r = { error: String((x as Error)?.message ?? x) } }
    if (r.error) return `Claude+ cannot see whether the keeper was here (${String(r.error).slice(0, 200)}). Nothing is changed until it can. Tell the person.`
    if (t.block.includes('keeper') && !r.served) return `The person chose a medium or big job: first the keeper writes its goal. Start the agent logger-keeper with their words, copied. Reading, running and trying out in the scratchpad folder are free; a change to files by a command waits too. It is a small job after all: the person types /project and answers anew.${whose}`
    if (t.block.includes('plan') && !t.plan) return `The person chose a big job: first the plan page. Write NAME-plan.json (skill planmode), then the command planpage. Reading, running and trying out in the scratchpad folder are free: prove every fact of the plan that way; a change to files by a command waits too. The page cannot be made: tell the person why; they type /project and answer anew.${whose}`
    await update($, chat, v => ({ ...v, trees: v.trees.map(x => (x.since === t.since ? { ...x, free: true } : x)) }))
  }
  return undefined
}

export const register: Register = on => {
  let spoke = false, hidden = '', told = false, early = '', pushes = 0, resting = false      // of the round that runs now; pushes: ends refused since the last action
  const mine = new Set<string>()      // the commands that are ours in this chat
  const asked = new Set<string>()      // questions that may open: the card of Claude+, and what Claude asks a second time
  let line: Promise<unknown> = Promise.resolve()    // one message after the other, so no skill is put in twice

  on('session.start', async ($, e, next) => {
    const r = await next(e)
    try {
      const list = JSON.parse((await $.process.run([PYTHON, `${PLUS}hooks/commands.py`, 'list'], { timeoutMs: 20000, env: { CLAUDEPLUS_CWD: await $.session.cwd() } })).stdout) as Record<string, { hint: string; about: string; en?: string }>
      for (const [name, c] of Object.entries(list)) try { await $.command.register({ name, description: c.about, ...(c.hint ? { argumentHint: c.hint } : {}), immediate: true }); mine.add(name) } catch { /* the app has a command of this name */ }
      await $.tool.register({ name: 'command', description: `The commands of Claude+: a program does what is done the same way each time. Use them instead of doing it by hand.\n${Object.entries(list).filter(([n]) => n !== 'send').map(([n, c]) => `${n} ${c.hint}: ${c.en ?? c.about}`).join('\n')}`, inputSchema: { type: 'object', properties: { name: { type: 'string', enum: Object.keys(list).filter(n => n !== 'send') }, args: { type: 'string', description: 'as one line, words with spaces in quotes' } }, required: ['name'] } })
    } catch (x) { $.ui.log(`Claude+: ${await tell($, 'no commands in this chat')} (${String((x as Error)?.message ?? x).slice(0, 200)})`) }
    return r
  })
  let busy = false      // Claude works on a round
  on('turn.complete', async ($, e, next) => { if (e.agentId === undefined) busy = false; return next(e) })
  const begin = () => { spoke = told = false; hidden = early = ''; pushes = 0 }      // a message of the person: a new round
  on('command.run', async ($, e, next) => {
    if (!mine.has(e.command)) return next(e)
    if (e.command === 'send') {      // the message goes in as the person's own words. It comes from the add-on, so the card below never sees it and its answers stay as they are
      if (!(e.args ?? '').trim()) return { text: await tell($, 'Right: {0}', '/send ...') }
      begin(); await alive($); await update($, chat, v => ({ ...v, afk: false }))
      const text = e.args, lost = async (why: unknown) => `${await tell($, 'Not sent: {0}', String((why as Error)?.message ?? why).slice(0, 300))}\n\n${text}`
      const drop = await enter($, () => busy, text, 'send', { asUser: true }, lost, true)
      return drop !== undefined ? { text: await lost(drop), isTextDisplayOnly: true } : {}      // no line of ours: only their message shows
    }
    const r = await command($, e.command, e.args ?? '')
    // Claude has a part in it: the words start a turn. The app lets only a command the person typed do that; else Claude reads them with the next message.
    if (r.say) {
      const goes = await tell($, 'Claude goes on with it at your next message.'), words = [r.text, r.say].filter(Boolean).join('\n\n')
      if (await enter($, () => busy, words, e.command, {}, async () => { if (e.command === 'afk') return tell($, '{0} did not work.', '/afk'); unsent.push(words); return goes }, false) !== undefined) return { text: [r.text, goes].filter(Boolean).join('\n'), context: [r.say] }
    }
    return { text: r.text || await tell($, '{0}: Claude has it.', `/${e.command}`) }
  })
  // /send leaves two rows: the line they typed and the message it sent. The second is the same words again: not drawn.
  on('ui.render', { component: 'UserMessage' }, async ($, e, next) => {
    const o = e.props.origin as any
    return o.kind === 'plugin' && o.name === 'plus-quiet' && o.asUser === true ? h($.ui.resolve(e).Box, {}) : next(e)
  })
  on('tool.call', { tool: 'mcp__plus-quiet__command' }, async ($, e) => {
    const i = e as any
    if (i.name === 'send') return { deny: 'Only the person sends messages.' }
    if (e.agentId !== undefined && !HELPERS.includes(String(i.name))) return { deny: `A helper has only these commands: ${HELPERS.join(', ')}.` }
    const r = await command($, String(i.name), String(i.args ?? ''))
    return r.failed ? { result: r.text, isError: true } as any : { result: [r.text, r.say].filter(Boolean).join('\n\n') || 'Done.' }
  })

  on('prompt.submit', async ($, e, next) => {
    const back = [...e.text.matchAll(/<task-id>([\w-]+)<\/task-id>/g)].map(m => m[1]!)
    if (e.origin.kind === 'task-notification' && back.length) await update($, chat, v => ({ ...v, running: v.running.filter(x => !back.includes(x)) }))
    if (!PERSON.includes(e.origin.kind) || e.command) return next(e)
    begin(); busy = true; await alive($)      // the card and the skills belong to the round already
    const plus = async (what: string, input: unknown) => {
      const r = await $.process.run([PYTHON, `${PLUS}hooks/plus.py`, what], { stdin: JSON.stringify({ sid: await $.session.id(), ...(input as object) }), timeoutMs: 20000 })
      const said = JSON.parse(r.stdout); if (said.error && !('answers' in said)) throw new Error(said.error); return said
    }
    const work = line.then(async () => {
      const notes: string[] = [], cwd = await $.session.cwd(), typed = projects; let c = NEW
      await sync($)
      await update($, chat, v => (c = { ...v, afk: false }))      // their message: they are back. Taken from the write itself, so it is never an old copy
      let later = false, skipped = false      // a newer message closed the card; the person skipped it
      const ask = async (question: string, header: string, options: string[], several = false) => { asked.add(question); try { const a: string = await $.ui.ask(question, { header, options, ...(several ? { multiSelect: true as const } : {}) }); later = LATER.test(a); return later || SHUTS.test(a) ? '' : a } catch { return '' } }
      const fresh: { text: string; answers: Answers; plain: boolean }[] = [], me: Half = { text: e.text.slice(0, 4000), answers: null }
      let old = c.trees.filter(t => !t.plain || c.seen), half: Half[] = [], known = c.seen ? c.answers : null      // not seen: /project, the questions come anew. What was chosen stays
      // Every message has its own card, oldest first. A newer message closed one: it and all behind it wait for the next message. The person skipped or closed it: all of it is skipped.
      for (const todo = [...c.half, me]; todo.length; todo.shift()) {
        const t = todo[0]!, of = t === me ? '' : t.text.slice(0, 60)
        if (!t.answers) {
          const { next: q } = await plus('step', { cwd, of, [known ? 'same' : 'first']: true }), said = await ask(q.ask, q.head, q.options)
          if (later) { half = todo; break }
          if (said && !q.options.includes(said)) notes.push(`On the card the person wrote in their own words: ${said}`)
          if (said !== q.options[1]) { skipped = true; if (known && !old.length && !fresh.length) fresh.push({ text: t.text, answers: known, plain: true }); continue }      // after a delivery, "go on as before"
        }
        let s = await plus('step', { cwd, of, answers: t.answers ?? [] }).catch(() => plus('step', { cwd, of }))
        while (s.next) { s = await plus('step', { cwd, of, answers: s.answers, said: await ask(s.next.ask, s.next.head, s.next.options, s.next.several) }); if ('own' in s) break }
        if (!('own' in s)) { known = s.answers; fresh.push({ text: t.text, answers: s.answers, plain: false }); await plus('answers', { cwd, answers: s.answers }); continue }
        if (s.own) { notes.push(`On the card the person wrote in their own words: ${s.own}`); skipped = true; continue }
        todo[0] = { text: t.text, answers: s.answers }; if (later) half = todo; else skipped = true
        break
      }
      if (half.length) skipped = false      // one of them still waits for its answers
      const clicked = fresh.filter(t => !t.plain); if (clicked.length || skipped) old = old.filter(t => !t.plain || (!clicked.length && !t.block.length))      // what held only until the card was answered
      if (!old.length && !fresh.length && skipped && !c.answers) notes.push('The person skipped the card: no skills came along and nothing is held back. Judge yourself how big the job is, and start at once.')
      else if (!old.length && !fresh.length) {
        const answers: Answers = c.answers ?? (await plus('answers', { cwd })).answers ?? PLAIN; fresh.push({ text: e.text.slice(0, 4000), answers, plain: true })
        if (!skipped) notes.push(`No whole answer on the card, so this holds: ${answers.flat().join(', ')}. Say it in one line; /project changes it.`)
      }
      try { const d = (await plus('daily', { cwd })).say; if (d) notes.push(d) } catch { /* tomorrow again */ }
      const r = await plus('skills', { cwd, ways: [...old, ...fresh].map(t => t.answers), loaded: c.loaded })
      if (r.goal) notes.push(r.goal)
      if (r.gone.length) notes.push(`Not on this PC: the skills ${r.gone.join(', ')}.`)
      if (fresh.length || !c.loaded.length) notes.push(...pointers(r.more))
      const trees: Tree[] = fresh.map((t, i) => { const block = t.plain && c.answers ? [] : r.blocks[old.length + i]; return { ...t, block, since: r.now + i / 1000, free: !block.length, plan: false } })
      for (const t of trees) if (!t.plain || t.block.length) notes.push(`${t.plain ? 'It holds' : 'The person chose'}${old.length + trees.length > 1 ? ` for the message "${t.text.slice(0, 80)}"` : ''}: ${t.answers.flat().join(', ')}.${t.block.length ? ` Before any file is changed: ${t.block.includes('keeper') ? 'the logger-keeper writes the goal of this message, its words copied' : ''}${t.block.includes('plan') ? ', then the plan page (command planpage)' : ''}. Until then changes are refused.` : ''}`)
      const kept = new Set(old.map(t => t.since)), anew = !!c.anew && (clicked.length > 0 || skipped)      // answered anew after /project: the earlier ones hold nothing back any more
      await update($, chat, v => ({ ...v, seen: typed === projects, anew: typed !== projects || (!!v.anew && !(clicked.length || skipped)), tidied: false, half, answers: clicked.length ? clicked[clicked.length - 1]!.answers : v.answers, trees: [...v.trees.filter(t => kept.has(t.since)).map(t => (anew ? { ...t, block: [], free: true } : t)), ...trees], loaded: [...new Set([...v.loaded, ...r.put.map((p: any) => p.name)])] }))
      await sync($, { lift: anew ? old.flatMap(t => t.key ?? []) : [] })
      return [...r.put.map((p: any) => p.text), ...notes] as string[]
    })
    line = work.catch(() => {})
    let extra: string[]
    try { extra = await work } catch (x) { extra = [`Claude+ could not put the skills in (${String((x as Error)?.message ?? x).slice(0, 300)}). Tell the person in one line and go on.`] }
    const kept = unsent; unsent = []
    const r = await next({ ...e, context: [...(e.context ?? []), ...extra, ...kept] }); if (r.drop !== undefined) { unsent = [...kept, ...unsent]; if (e.turnId === undefined) busy = false } return r
  })

  on('tool.call', async ($, e, next) => {
    if (e.tool === 'AskUserQuestion' && e.agentId === undefined) {
      const q = ((e as any).questions ?? []).map((x: any) => x.question), again = q.every((x: string) => asked.has(x))
      if (!again && await gone($)) { q.forEach((x: string) => asked.add(x)); return { deny: DECIDE } }
      q.forEach((x: string) => asked.delete(x))      // opened: next time it counts as new
    }
    if (/^(Read|Grep|Glob)$/.test(e.tool) && OURS.test(String((e as any).file_path ?? (e as any).path ?? '').replace(/\\/g, '/'))) return { deny: 'Nobody needs to open the files of Claude+. The command guide SKILL gives the text of a skill, guide SKILL FILE a file beside it.' }
    const deny = await gate($, e)
    if (deny) return { deny }
    const ran = await next(e) as any
    if (e.agentId === undefined) {
      pushes = 0
      if (!FREE.test(e.tool) && !e.tool.endsWith('__show_widget')) await update($, chat, v => (v.trees.some(t => t.block.length) && !v.owes ? { ...v, owes: true } : v))
      const id = ran.result?.backgroundTaskId ?? (ran.result?.status === 'async_launched' ? ran.result.agentId : ran.result?.taskId && e.tool === 'Monitor' ? ran.result.taskId : undefined)
      if (typeof id === 'string') await update($, chat, v => ({ ...v, running: [...new Set([...v.running, id])] }))
    }
    return ran
  }).catch(($, e, next) => (next.called ? next(e) : { deny: 'The blocker of Claude+ failed. Tell the person.' }))

  // Only ever No, and only while the person is away. Else, or when this fails, the question goes to them as always.
  // Two things come along here that are no permission: a question card and the yes to a plan. The card of Claude+ always waits for a click; Claude's own questions are held at the tool call below.
  on('classic.PermissionRequest', async ($, e, next) => {
    const r = await next(e); if (r.decision || ['AskUserQuestion', 'ExitPlanMode'].includes(e.tool_name) || !(await gone($))) return r
    return { ...r, decision: { behavior: 'deny', message: 'The person is away and cannot allow this, so the answer is No. Take another way that needs no permission, never a trick around this one. None: leave this step, go on with the rest, and name it in the answer.' } }
  })

  // A tidy-up takes the skills out of memory, and that the person is away: both come back with the next step, or with the next message.
  on('session.compact', async ($, e, next) => {
    const r = await next(e)
    if (e.agentId === undefined && e.trigger !== 'precompute' && r.skip === undefined) { remind = true; await update($, chat, v => ({ ...v, loaded: [], tidied: true })) }
    return r
  })
  on('session.end', async ($, e, next) => { if (e.reason === 'clear') await update($, chat, () => NEW); return next(e) })

  on('turn.step', async function* ($, e, next) {
    const main = e.agentId === undefined; if (main) busy = true
    if (main && e.index === 0 && !told) { spoke = false; hidden = early = '' }
    if (main && resting) { resting = false; await rest($, '0') }
    if (main) try {
      if ((await read($, chat)).tidied) await sync($)
      const c = await read($, chat)
      if (remind) { remind = false; if (c.afk) await $.session.append({ message: { type: 'user', content: [{ type: 'text', text: AWAY }] } }).catch(() => {}) }      // once, whatever happens to the skills
      if (c.tidied && c.trees.length) {
        const r = JSON.parse((await $.process.run([PYTHON, `${PLUS}hooks/plus.py`, 'skills'], { stdin: JSON.stringify({ sid: await $.session.id(), cwd: await $.session.cwd(), ways: c.trees.map(t => t.answers), loaded: c.loaded }), timeoutMs: 20000 })).stdout)
        await update($, chat, v => ({ ...v, tidied: false, loaded: [...new Set([...v.loaded, ...r.put.map((p: any) => p.name)])] }))
        if (r.put.length) await $.session.append({ message: { type: 'user', content: [...r.put.map((p: any) => p.text), ...pointers(r.more)].map(text => ({ type: 'text', text })) } })
      }
    } catch { /* they come with the next message */ }
    // Only the main chat is quiet. Switched off, or told once already that nothing was shown: everything is shown.
    const quiet = main && !told && !(await $.fs.exists(`${PLUS}quiet.off`).catch(() => true)), shown = reader()
    const call = new Map<number, any[]>()      // the pieces of a show_widget call, held until they are whole
    const stream = next(e)
    async function* page(index: number) {
      const held = call.get(index)!; call.delete(index)
      try {
        const given = JSON.parse(held.map(c => c.json).join('')); const file = PAGE.exec(given.widget_code)
        if (file) { const widget_code = await $.fs.read(file[1]!); held.splice(0, held.length, { ...held[0], json: JSON.stringify({ ...given, widget_code }) }) }
      } catch { /* not a page of ours, or it cannot be read: the call goes on as Claude wrote it */ }
      yield* held
    }
    // The last words of a quiet step become one sign that takes no room: after an end without any sign Claude Code asks for words again.
    let last: any[] | undefined, here = false, may: boolean | undefined
    // May Claude talk now? Asked once a step, when the first words of an answer come.
    const free = async () => { early = await undone($); if (!early && (await read($, chat)).owes) early = 'the end was not checked: the command finish'; return !early }
    const all = bare(); let open: any      // the last piece of words in a step that is not quiet
    for await (const c of stream) {
      if (main && !quiet) {
        if (open && (c.kind !== 'text' || c.index !== open.index)) { const text = all(); if (text) yield { ...open, text }; open = undefined }
        if (c.kind === 'text') { open = c; const text = all(c.text); if (text) yield { ...c, text }; continue }
      }
      if (c.kind === 'input' && call.has(c.index)) { call.get(c.index)!.push(c); continue }
      for (const index of [...call.keys()]) if (call.get(index)!.length) yield* page(index)
      if (quiet && c.kind === 'thinking') continue      // thoughts are words too: some screens (a phone) show them as talk
      if (quiet && c.kind === 'text') {
        let text = shown(c.text); hidden += c.text
        if (text && !(may ??= await free())) text = ''
        if (text) { last = undefined; here = spoke = true; yield { ...c, text }; continue }
        if (!here) last ??= [{ ...c, text: '\u200B' }]
        continue
      }
      if (last && c.kind !== 'tool' && c.kind !== 'stop') { last.push(c); continue }
      if (last) { yield* c.kind === 'tool' ? last.slice(1) : last; last = undefined }
      if (c.kind === 'tool' && c.name.endsWith('__show_widget')) call.set(c.index, [])
      yield c
    }
    for (const index of [...call.keys()]) if (call.get(index)!.length) yield* page(index)
    if (open) { const text = all(); if (text) yield { ...open, text } }
    if (last) yield* last
    return await stream.result
  })

  // The end of a round. Something still runs: Claude is called back, so it may end in silence. Goals open: on with the work.
  // Words without the marks go back once. Three ends in a row without any action between them: everything is shown, so nobody sits before silence.
  on('classic.Stop', async ($, e, next) => {
    const r = await next(e), words = hidden.trim(), alive = (e.background_tasks ?? []).map(t => t.id)
    await update($, chat, v => ({ ...v, running: alive }))
    if (!r.block && alive.length) { resting = true; await rest($, '1') }      // hooks/wake.py looks for signs of life of what runs, only while Claude rests
    if (!r.block && spoke && !alive.length && !(e.session_crons ?? []).length) await $.process.run([PYTHON, `${PLUS}hooks/wakemark.py`, 'off'], { env: { CLAUDE_CODE_SESSION_ID: await $.session.id() }, timeoutMs: 20000 }).catch(() => {})      // all is said and done: nobody needs to wake this chat
    if (r.block) return r
    if (spoke || told || !words || (alive.length && words === 'waiting')) { spoke = told = false; hidden = early = ''; pushes = 0; return r }      // the round is over: the next one is held again, whoever starts it
    if (++pushes > 2) { told = true; return { ...r, block: 'Say now in plain words what stands in the way: this time all of it is shown.' } }
    if (early) return { ...r, block: `Nothing is shown before everything is done (${early}). Go on with the next step. The keeper closes what is finished; the command finish makes the status page. What runs and nobody needs any more: end it. You wait for it: end with the one word waiting, and say your words again when it is back. Only the person can decide something: ask with AskUserQuestion.` }
    return { ...r, block: 'Your words were not shown. What the person should read stands between <answer> and </answer>: write it again so.' }
  })
}
