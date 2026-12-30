// The browser that really clicks and types: Playwright MCP on Gunwale (Windows, ../gunwale-app) or Moli (Linux, macOS, ../moli), or else on another browser: hidden on Windows only the small Chrome without windows, which Playwright brings (once, about 100 MB).
// It uses the same cookies as Obscura, through the local bridge (../obscura-sync/server.py), in both directions.
//   node gunwale.js             MCP server
//   node gunwale.js login URL   opens a window once so that you can sign in yourself; close it when done
const fs = require('fs'), path = require('path'), http = require('http'), { spawn } = require('child_process');
const { chromium } = require('playwright'), { createConnection } = require('@playwright/mcp');
const SYNC = process.env.GUNWALE_SYNC || path.join(__dirname, '..', 'obscura-sync'), PORT = +(process.env.GUNWALE_PORT || 8765);
const say = (...a) => console.error('gunwale:', ...a), sleep = ms => new Promise(r => setTimeout(r, ms));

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
const WIN = process.platform === 'win32', PROFILES = path.join(require('os').tmpdir(), 'claude-gunwale-profiles');
function program(name) {                                         // the copy the installer checked
  const d = path.join(__dirname, '..', name);
  if (fs.existsSync(d)) for (const x of ['.', ...fs.readdirSync(d)]) { const f = path.join(d, x, name + (WIN ? '.exe' : '')); if (fs.existsSync(f) && fs.statSync(f).isFile()) return f; }
}
function gunwale() {
  const f = [path.join(__dirname, '..', 'gunwale-app', 'gunwale.exe'), path.join(process.env.LOCALAPPDATA || '', 'Programs', 'Gunwale', 'gunwale.exe')].find(f => fs.existsSync(f));
  if (!f) throw new Error('gunwale.exe is not here'); return f;
}
function stop() { const e = engine; engine = undefined; if (!e) return; if (e.own) e.stdin.end(); else e.kill(); }     // desk.py ends all of it and deletes the profile
async function connect(port) {
  for (let i = 0; ; i++) { try { return await chromium.connectOverCDP('http://127.0.0.1:' + port, { timeout: 8000, isLocal: true }); } catch (e) { if (i > 100 || !engine || engine.exitCode !== null) { const c = engine?.exitCode; stop(); throw c === 3 ? new Error('Claude runs as administrator') : e; } await sleep(250); } }
}
function start(exe, args, more) { const e = engine = spawn(exe, args, { stdio: 'ignore', windowsHide: true, ...more }); e.on('error', x => { say(x.message); if (engine === e) engine = undefined; }); return e; }
// Windows: a separate copy of Gunwale, never the person's window. A new profile for each run, so chats do not collide and no old cookie comes back.
let runs = 0;
async function strong(hidden) {
  const exe = gunwale(), port = await free(), profile = path.join(PROFILES, process.pid + '-' + ++runs);
  fs.mkdirSync(PROFILES, { recursive: true });
  for (const d of fs.readdirSync(PROFILES)) { try { process.kill(parseInt(d), 0); continue; } catch (e) { if (e.code === 'EPERM') continue; } try { fs.rmSync(path.join(PROFILES, d), { recursive: true, force: true }); } catch {} }
  fs.mkdirSync(path.join(profile, 'config'), { recursive: true });
  fs.writeFileSync(path.join(profile, 'config', 'config.json'), JSON.stringify({ onboardingCompleted: true, updates: { autoCheck: false } }));      // it stays the version we checked
  const env = { ...process.env, MB_PROFILE_DIR: profile, WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS: `--remote-debugging-port=${port} --disable-features=CalculateNativeWinOcclusion` };
  const blank = http.createServer((q, r) => r.end('<title>ready</title>')); await new Promise(ok => blank.listen(0, '127.0.0.1', ok));      // it opens web addresses only
  const first = `http://127.0.0.1:${blank.address().port}/`;
  start('python', [path.join(__dirname, 'desk.py'), hidden ? 'hide' : 'show', profile, exe, first], { env, stdio: ['pipe', 'ignore', 'ignore'], detached: true }).own = true;      // it outlives us for the moment it needs to clean up
  engine.stdin?.on('error', () => {});
  try {
  const b = await connect(port), c = b.contexts()[0], all = c.pages.bind(c), web = p => !p.url().startsWith('https://gunwale.');      // its own toolbar pages are not the agent's tabs
  for (let i = 0; i < 150 && !all().some(p => p.url() === first); i++) await sleep(100);
  c.pages = () => all().filter(web); return b;
  } finally { blank.close(); blank.closeAllConnections(); }
}
// Linux and macOS: Gunwale cannot be driven from outside there. It says openly that it is an agent: a site that refuses agents may refuse it
async function light(exe) {
  const port = await free(); start(exe, ['serve', '--port', port, '--realtime', '--user-agent-suffix', 'ClaudeAgent/1.0 (automated)']); return connect(port);
}
// Playwright's own small Chrome: it has no window at all. A hidden Edge puts its pages into the person's Alt+Tab
const small = () => chromium.executablePath().replace(/chromium-(\d+)[\\/]chrome-win(64)?[\\/]chrome\.exe$/, 'chromium_headless_shell-$1/chrome-headless-shell-win64/chrome-headless-shell.exe');
const fetchSmall = () => new Promise((ok, no) => spawn(process.execPath, [path.join(path.dirname(require.resolve('playwright-core/package.json')), 'cli.js'), 'install', '--only-shell', 'chromium'], { stdio: 'ignore', windowsHide: true })
  .on('error', no).on('exit', c => c ? no(new Error('the small Chrome could not be fetched')) : ok()));
async function open(hidden) {
  const moli = !WIN && hidden && program('moli'), own = !process.env.GUNWALE_BROWSER && (WIN ? () => strong(hidden) : moli && (() => light(moli)));
  if (own) try { browser = await own(); } catch (e) { stop(); say('its own browser did not start, using another one: ' + e.message.split('\n')[0]); }
  let why;
  if (!browser) for (const channel of WIN && hidden ? [undefined] : [process.env.GUNWALE_BROWSER, WIN && 'msedge', 'chrome', 'chromium'].filter(Boolean))      // hidden on Windows: only the small Chrome without windows. A hidden Edge puts its pages into Alt+Tab
    try {
      if (!channel && !fs.existsSync(small())) await fetchSmall();
      browser = await chromium.launch(channel ? { channel, headless: hidden } : { executablePath: small() }); break;
    } catch (e) { why = e; }
  if (!browser) throw new Error('No browser could start: ' + why.message.split('\n')[0] + (WIN && hidden ? ' Run once: npx -y playwright install chromium-headless-shell' : ''));
  ctx = engine && WIN ? browser.contexts()[0] : await browser.newContext({ viewport: hidden ? { width: 1280, height: 900 } : null, colorScheme: 'dark' });
  if (engine && !WIN) await ctx.addInitScript(() => Object.defineProperty(Navigator.prototype, 'webdriver', { get: () => true, configurable: true }));
  browser.on('disconnected', () => { ctx = browser = undefined; given = new Map(); clearInterval(timer); stop(); });
  await sync(); timer = setInterval(sync, hidden ? 5000 : 1000); return ctx;
}
async function end() { clearInterval(timer); await sync(); if (browser) await browser.close(); stop(); process.exit(0); }

(async () => {
  if (process.argv[2] === 'login') {
    const c = await open(false), p = await c.newPage(); browser.on('disconnected', () => process.exit(0)); p.on('close', end);
    return p.goto(process.argv[3] || 'about:blank'); }
  let opening;
  const server = await createConnection({ capabilities: ['core'], outputDir: path.join(require('os').tmpdir(), 'claude-gunwale') }, () => ctx ? Promise.resolve(ctx) : (opening ??= open(true).finally(() => { opening = undefined; })));
  const wire = { async start() {
      let rest = ''; process.stdin.setEncoding('utf8').on('data', d => { const l = (rest + d).split('\n'); rest = l.pop(); for (const x of l) if (x.trim()) { const m = JSON.parse(x);
        if (m.method === 'tools/call' && m.params?.name === 'browser_run_code_unsafe') this.send({ jsonrpc: '2.0', id: m.id, error: { code: -32601, message: 'switched off' } }); else this.onmessage?.(m); } }).on('end', end); },
    async send(m) { if (m.result?.tools) m.result.tools = m.result.tools.filter(t => t.name !== 'browser_run_code_unsafe'); process.stdout.write(JSON.stringify(m) + '\n'); }, async close() { this.onclose?.(); } };
  await server.connect(wire);
  for (const s of ['SIGINT', 'SIGTERM']) process.on(s, end);
})().catch(e => { say(e.message); process.exit(1); });
