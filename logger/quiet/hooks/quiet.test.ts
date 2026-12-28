import { expect, test } from 'claude-code/testing'

const text = (index: number, text: string) => ({ kind: 'text', index, text }), tool = (index: number, name: string) => ({ kind: 'tool', index, id: 't' + index, name }), input = (index: number, json: string) => ({ kind: 'input', index, json })
const W = 'mcp__visualize__show_widget'
const stop = { kind: 'stop', stopReason: 'end_turn', usage: null }
const way = (e: any) => String(e.path).replaceAll('\\', '/')
const run = async ($: any, on: any, chunks: any[], o: any = {}) => {
  on('session.id', () => { if (o.noId) throw new Error('x'); return { value: 'chat' } as any })
  on('fs.exists', (_: any, e: any) => { if (o.noDisk) throw new Error('x'); return { value: o.quiet === true && way(e).endsWith('/quiet/chat') } as any })
  on('fs.read', (_: any, e: any) => { if (!way(e).endsWith('C:/a b/x-chat.html')) throw new Error('no file'); return { value: '<b>"page"</b>\n' } as any })
  on('turn.step', async function* (_: any, e: any) { yield* chunks; return { turnId: e.turnId, index: e.index, answer: 'a', toolUses: [], stopReason: 'end_turn', usage: null } })
  const out: any[] = []
  for await (const c of $.turn.step({ turnId: 't', index: 0, model: 'haiku', messageCount: 1, ...(o.agentId ? { agentId: o.agentId } : {}) })) out.push(c)
  return out
}
const talk = [{ kind: 'thinking', index: 0, text: 'hm' }, text(1, 'I will '), text(1, 'look'), tool(2, 'Bash'), input(2, '{"command":'), input(2, '"ls"}'), stop]

test('a quiet chat: words are held back, everything else goes on untouched', async ($, on) => { expect(await run($, on, talk, { quiet: true })).toEqual(talk.filter(c => c.kind !== 'text' && c.kind !== 'thinking')) })
test('a quiet chat: a message of words alone leaves one sign without room', async ($, on) => { expect(await run($, on, [text(0, 'all '), text(0, 'done'), { kind: 'thinking', index: 9, text: 'x3' }, stop], { quiet: true })).toEqual([text(0, '\u200B'), stop]) })
test('a quiet chat: a page and then words keep their order', async ($, on) => { const out = await run($, on, [tool(0, W), input(0, '{}'), text(1, 'x'), stop], { quiet: true }); expect(out).toEqual([tool(0, W), input(0, '{}'), text(1, '\u200B'), stop]) })
test('a quiet chat: words between two calls and after them', async ($, on) => {
  const c = [text(0, 'a'), { kind: 'thinking', index: 9, text: 'x1' }, tool(1, 'Bash'), input(1, '{}'), text(2, 'b'), text(2, 'c'), { kind: 'thinking', index: 9, text: 'x2' }, tool(3, 'Read'), input(3, '{}'), stop]
  expect(await run($, on, c, { quiet: true })).toEqual(c.filter(x => x.kind !== 'text' && x.kind !== 'thinking'))
})
test('the gate is open: all of it is shown', async ($, on) => { expect(await run($, on, talk)).toEqual(talk) })
test('a helper is never held back', async ($, on) => { expect(await run($, on, talk, { quiet: true, agentId: 'h' })).toEqual(talk) })
test('no chat number: all of it is shown', async ($, on) => { expect(await run($, on, talk, { quiet: true, noId: true })).toEqual(talk) })
test('no disk: all of it is shown', async ($, on) => { expect(await run($, on, talk, { quiet: true, noDisk: true })).toEqual(talk) })

const hear = async ($: any, on: any, prompt: string, said: any, o: any = {}) => {
  const asked: any[] = [], wrote: any[] = []; let went = 0
  on('model.complete', (_: any, e: any) => { asked.push(e); if (said === 'fault') throw new Error('x'); return { value: said === null ? { isAnswered: false, reason: 'aborted' } : { isAnswered: true, text: said, usage: {} } } as any })
  on('fs.write', (_: any, e: any) => { if (o.noDisk) throw new Error('x'); wrote.push([way(e).split('/').pop(), e.text]); return { value: undefined } as any })
  on('classic.UserPromptSubmit', () => { went++; return {} as any })
  await $.classic.UserPromptSubmit({ hook_event_name: 'UserPromptSubmit', session_id: 'chat', transcript_path: 'x', cwd: 'x', prompt, ...o.more }); expect(went).toBe(1)
  return { asked, wrote }
}
test('goal: only the newest words go to the small model, and its word to the door', async ($, on) => {
  const r = await hear($, on, '<system-reminder>\nsecret note\n</system-reminder>\n<system-reminder>b</system-reminder> build a shed', 'Yes.\n')
  expect(r.wrote).toEqual([['chat.goal', 'yes']]); expect(r.asked[0].prompt).toContain('build a shed'); expect(JSON.stringify(r.asked)).not.toContain('secret note')
})
test('goal: no', async ($, on) => { expect((await hear($, on, 'thanks', 'no')).wrote).toEqual([['chat.goal', 'no']]) })
for (const [name, said] of [['other words', 'Maybe yes'], ['nothing', ''], ['no answer in time', null], ['a fault', 'fault']] as const) test('goal: the door is left alone after ' + name, async ($, on) => { expect((await hear($, on, 'build', said)).wrote).toEqual([]) })
test('goal: a full disk stops nothing', async ($, on) => { await hear($, on, 'build', 'yes', { noDisk: true }) })
for (const p of ['', '<system-reminder>x</system-reminder>', '<task-notification>x', '/compact', '[SYSTEM NOTIFICATION] x']) test('goal: not asked for ' + JSON.stringify(p), async ($, on) => { expect((await hear($, on, p, 'yes')).asked).toEqual([]) })
test('goal: not asked for a helper', async ($, on) => { expect((await hear($, on, 'build', 'yes', { more: { agent_id: 'h' } })).asked).toEqual([]) })

const sent = async ($: any, on: any, kind: string, o: any = {}) => {
  const wrote: any[] = []; let went = 0
  on('session.id', () => ({ value: 'chat' }) as any)
  on('fs.write', (_: any, e: any) => { if (o.noDisk) throw new Error('x'); wrote.push([way(e).split('/').pop(), e.text]); return { value: undefined } as any })
  on('prompt.submit', (_: any, e: any) => { went++; return { text: e.text } as any })
  await $.prompt.submit({ text: ' hé 日\n😀 lo', wait: false, origin: { kind } }); expect(went).toBe(1)
  return wrote
}
for (const kind of ['composer', 'bridge', 'sdk', 'peer', 'task-notification']) test('sender: the door hears who wrote it: ' + kind, async ($, on) => { expect(await sent($, on, kind)).toEqual([['chat.210728106.who', kind]]) })
test('sender: a full disk stops nothing', async ($, on) => { expect(await sent($, on, 'sdk', { noDisk: true })).toEqual([]) })

const LIST = 'bake: Bread, every kind\ntailor:sew: Socks'
const pick = async ($: any, on: any, said: any, list: any = LIST) => {
  const asked: any[] = [], wrote: any[] = []
  on('model.complete', (_: any, e: any) => { asked.push(e); if (said === 'fault') throw new Error('x'); const s = String(e.system); return { value: said === null ? { isAnswered: false, reason: 'aborted' } : { isAnswered: true, text: s.includes('<skills>') ? said : 'yes', usage: null } } as any })
  on('fs.read', (_: any, e: any) => { if (list === null || !way(e).endsWith('/quiet/chat.skills')) throw new Error('no file'); return { value: list } as any })
  on('fs.write', (_: any, e: any) => { wrote.push([way(e).split('/').pop(), e.text]); return { value: undefined } as any })
  on('classic.UserPromptSubmit', () => ({}) as any)
  await $.classic.UserPromptSubmit({ hook_event_name: 'UserPromptSubmit', session_id: 'chat', transcript_path: 'x', cwd: 'x', prompt: 'socks please' })
  return { asked, fit: wrote.find(w => w[0] === 'chat.fit')?.[1], goal: wrote.find(w => w[0] === 'chat.goal')?.[1] }
}
test('router: names from the list go to the door, made-up ones do not', async ($, on) => { const r = await pick($, on, 'tailor:sew, knit, bake, bake'); expect(r.fit).toBe('tailor:sew\nbake'); expect(r.goal).toBe('yes') })
test('router: none', async ($, on) => { expect((await pick($, on, 'none')).fit).toBe('') })
test('router: no answer in time', async ($, on) => { expect((await pick($, on, null)).fit).toBe(undefined) })
test('router: a fault', async ($, on) => { expect((await pick($, on, 'fault')).fit).toBe(undefined) })
for (const list of [null, '', ' ']) test('router: not asked without a list ' + JSON.stringify(list), async ($, on) => { const r = await pick($, on, 'bake', list); expect(r.fit).toBe(undefined); expect(r.asked.length).toBe(1) })

test('a page is put in place of its short name', async ($, on) => {
  const out = await run($, on, [text(0, 'here'), tool(1, W), input(1, '{"title":"s","widget_'), input(1, 'code":"page: C:/a b/x-chat.html"}'), tool(2, 'Bash'), input(2, '{}'), stop])
  expect(out.map(c => c.kind)).toEqual(['text', 'tool', 'input', 'tool', 'input', 'stop']); expect(JSON.parse(out[2].json)).toEqual({ title: 's', widget_code: '<b>"page"</b>\n' })
})
test('also when the call is the last thing', async ($, on) => { const out = await run($, on, [tool(0, W), input(0, '{"title":"s","widget_code":"page:C:/a b/x-chat.html"}')]); expect(JSON.parse(out[1].json).widget_code).toBe('<b>"page"</b>\n') })
for (const [name, given] of [['a drawing of its own', '{"widget_code":"<svg/>"}'], ['a file that is not there', '{"widget_code":"page: C:/none.html"}'], ['broken words', '{"widget_code":'], ['no drawing at all', '{}']] as const)
  test('goes on as written: ' + name, async ($, on) => { const c = [tool(0, W), input(0, given.slice(0, 5)), input(0, given.slice(5)), stop]; expect(await run($, on, c)).toEqual(c) })
