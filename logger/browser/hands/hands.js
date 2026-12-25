// Hands: a hidden browser that really clicks and types: Playwright MCP on Moli, a light browser made for agents (../moli), or else on the Edge or Chrome you already have.
// It uses the same cookies as Obscura, through the local bridge (../obscura-sync/server.py), in both directions.
//   node hands.js             MCP server
//   node hands.js login URL   opens a window once so that you can sign in yourself; close it when done
const fs = require('fs'), path = require('path'), http = require('http'), { spawn } = require('child_process');
const { chromium } = require('playwright'), { createConnection } = require('@playwright/mcp');
const SYNC = process.env.HANDS_SYNC || path.join(__dirname, '..', 'obscura-sync'), PORT = +(process.env.HANDS_PORT || 8765);
const say = (...a) => console.error('hands:', ...a), sleep = ms => new Promise(r => setTimeout(r, ms));

function bridge(what, body = []) {
  return new Promise((ok, no) => {
    const q = http.request({ host: '127.0.0.1', port: PORT, path: '/' + what, method: 'POST', timeout: 8000,
      headers: { 'X-Token': fs.readFileSync(path.join(SYNC, 'token.txt'), 'utf8').trim() } }, r => {
      const b = []; r.on('data', x => b.push(x)).on('end', () => r.statusCode === 200 ? ok(JSON.parse(Buffer.concat(b))) : no(new Error('cookie bridge said ' + r.statusCode))); });
    const s = Buffer.from(JSON.stringify(body)); q.setHeader('Content-Length', s.length);
    q.on('error', no).on('timeout', () => q.destroy(new Error('cookie bridge is silent'))).end(s);
  });
}
let started = 0;
async function shared() {
  try { return await bridge('get'); } catch (e) { if (e.code !== 'ECONNREFUSED' || Date.now() - started < 60000) throw e; }
  started = Date.now();
  const own = path.join(__dirname, '../../python/bin/python3');      // Linux and macOS: the Python that install.sh brought
  spawn(process.platform === 'win32' ? 'pythonw' : fs.existsSync(own) ? own : 'python3', [path.join(SYNC, 'server.py')], { detached: true, stdio: 'ignore', windowsHide: true }).on('error', e => say(e.message)).unref();
  for (let i = 0; ; i++) { await sleep(400); try { return await bridge('get'); } catch (e) { if (i > 20) throw e; } }
}
const key = c => [c.name, c.domain.replace(/^\./, ''), c.path || '/'].join('\n');
const mark = c => c.value + '\n' + Math.floor(c.expires > 0 ? c.expires : 0);
const into = c => ({ name: c.name, value: c.value, domain: (c.hostOnly ? '' : '.') + c.domain.replace(/^\./, ''), path: c.path || '/', expires: c.expires || -1,
  httpOnly: !!c.httpOnly, secure: !!c.secure || c.sameSite === 'None', sameSite: c.sameSite || 'Lax' });
const out = c => ({ name: c.name, value: c.value, domain: c.domain.replace(/^\./, ''), path: c.path, expires: c.expires > 0 ? Math.floor(c.expires) : null,
  httpOnly: c.httpOnly, secure: c.secure, sameSite: c.sameSite, hostOnly: !c.domain.startsWith('.') });

let ctx, browser, given = new Map(), timer, turn = Promise.resolve();
const sync = () => (turn = turn.then(step).catch(e => say('cookies not synced:', e.message)));
async function step() {
  const me = ctx, seen = given; if (!me) return;           // it can die at any await: what was given to the old browser never counts for the next one
  // a cookie that disappears here is not removed from your browser: a site that signs this one out must not sign you out
  const mine = (await me.cookies()).filter(c => !c.partitionKey && seen.get(key(c)) !== mark(c)).map(out);
  if (mine.length) { await bridge('change', mine); for (const c of mine) seen.set(key(c), mark(c)); }
  const theirs = await shared(), now = Date.now() / 1000, there = new Set(theirs.map(key));
  const fresh = theirs.filter(c => seen.get(key(c)) !== mark(c) && !(c.expires && c.expires < now));
  let bad = 0;
  if (fresh.length) try { await me.addCookies(fresh.map(into)); } catch { for (const c of fresh) try { await me.addCookies([into(c)]); } catch { bad++; } }
  for (const c of fresh) seen.set(key(c), mark(c));
  for (const k of [...seen.keys()]) if (!there.has(k)) {              // signed out in your own browser: signed out here too
    const [name, domain, p] = k.split('\n'); seen.delete(k);
    for (const d of [domain, '.' + domain]) await me.clearCookies({ name, domain: d, path: p }); }
  if (bad) say(bad + ' cookies were refused by the browser');
}
let engine;
const free = () => new Promise(ok => { const s = require('net').createServer().listen(0, '127.0.0.1', () => { const { port } = s.address(); s.close(() => ok(port)); }); });
function moli() {
  const d = path.join(__dirname, '..', 'moli');
  if (fs.existsSync(d)) for (const x of ['.', ...fs.readdirSync(d)]) { const f = path.join(d, x, process.platform === 'win32' ? 'moli.exe' : 'moli'); if (fs.existsSync(f)) return f; }
}
async function light(exe) {
  const port = await free();                                    // it says openly that it is an agent: a site that refuses agents may refuse it
  engine = spawn(exe, ['serve', '--port', port, '--realtime', '--user-agent-suffix', 'ClaudeAgent/1.0 (automated)'], { stdio: 'ignore', windowsHide: true });
  engine.on('error', e => say(e.message));
  for (let i = 0; ; i++) { try { return await chromium.connectOverCDP('http://127.0.0.1:' + port, { timeout: 8000, isLocal: true }); } catch (e) { if (i > 20 || engine.exitCode !== null) { engine.kill(); throw e; } await sleep(200); } }
}
async function open(headless) {
  const exe = headless && !process.env.HANDS_BROWSER && moli();
  if (exe) try { browser = await light(exe); } catch (e) { say('light browser did not start, using Edge or Chrome: ' + e.message.split('\n')[0]); }
  let why;
  if (!browser) for (const channel of [process.env.HANDS_BROWSER, 'msedge', 'chrome', 'chromium'].filter(Boolean))
    try { browser = await chromium.launch({ channel, headless }); break; } catch (e) { why = e; }
  if (!browser) throw new Error('No browser could start: ' + why.message.split('\n')[0]);
  ctx = await browser.newContext({ viewport: headless ? { width: 1280, height: 900 } : null, colorScheme: 'dark' });
  if (engine) await ctx.addInitScript(() => Object.defineProperty(Navigator.prototype, 'webdriver', { get: () => true, configurable: true }));
  browser.on('disconnected', () => { ctx = browser = undefined; given = new Map(); clearInterval(timer); engine?.kill(); engine = undefined; });
  await sync(); timer = setInterval(sync, 5000); return ctx;
}
async function end() { clearInterval(timer); await sync(); if (browser) await browser.close(); engine?.kill(); process.exit(0); }

(async () => {
  if (process.argv[2] === 'login') {
    const c = await open(false), p = await c.newPage(); browser.on('disconnected', () => process.exit(0)); p.on('close', end);
    return p.goto(process.argv[3] || 'about:blank'); }
  let opening;
  const server = await createConnection({ capabilities: ['core'], outputDir: path.join(require('os').tmpdir(), 'claude-hands') }, () => ctx ? Promise.resolve(ctx) : (opening ??= open(true).finally(() => { opening = undefined; })));
  const wire = { async start() {
      let rest = ''; process.stdin.setEncoding('utf8').on('data', d => { const l = (rest + d).split('\n'); rest = l.pop(); for (const x of l) if (x.trim()) { const m = JSON.parse(x);
        if (m.method === 'tools/call' && m.params?.name === 'browser_run_code_unsafe') this.send({ jsonrpc: '2.0', id: m.id, error: { code: -32601, message: 'switched off' } }); else this.onmessage?.(m); } }).on('end', end); },
    async send(m) { if (m.result?.tools) m.result.tools = m.result.tools.filter(t => t.name !== 'browser_run_code_unsafe'); process.stdout.write(JSON.stringify(m) + '\n'); }, async close() { this.onclose?.(); } };
  await server.connect(wire);
  for (const s of ['SIGINT', 'SIGTERM']) process.on(s, end);
})().catch(e => { say(e.message); process.exit(1); });
