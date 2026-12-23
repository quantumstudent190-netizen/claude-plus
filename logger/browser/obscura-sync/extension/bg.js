// Both-way cookie sync with the local Obscura bridge (server.py on 127.0.0.1:8765). Nothing leaves this PC.
import { TOKEN } from './token.js';
const URL_ = 'http://127.0.0.1:8765/sync';
const toObs = c => ({ name: c.name, value: c.value, domain: c.domain.replace(/^\./, ''), path: c.path, secure: c.secure,
  httpOnly: c.httpOnly, sameSite: { lax: 'Lax', strict: 'Strict', no_restriction: 'None' }[c.sameSite] || 'Lax',
  expires: c.session ? null : Math.floor(c.expirationDate), hostOnly: c.hostOnly });
const fromObs = c => ({ url: `http${c.secure ? 's' : ''}://${c.domain}${c.path || '/'}`, name: c.name, value: c.value,
  domain: c.hostOnly ? undefined : c.domain, path: c.path || '/', secure: !!c.secure, httpOnly: !!c.httpOnly,
  sameSite: { Lax: 'lax', Strict: 'strict', None: 'no_restriction' }[c.sameSite] || 'lax',
  expirationDate: c.expires || undefined });
let busy = false, again = false;
async function sync() {
  if (busy) { again = true; return; }
  busy = true;
  try {
    const all = (await chrome.cookies.getAll({})).map(toObs);
    const r = await fetch(URL_, { method: 'POST', headers: { 'X-Token': TOKEN, 'Content-Type': 'application/json' }, body: JSON.stringify(all) });
    const { set = [], remove = [] } = await r.json();          // what changed on the Obscura side
    for (const c of set) try { await chrome.cookies.set(fromObs(c)); } catch (e) {}
    for (const c of remove) try { await chrome.cookies.remove({ url: fromObs(c).url, name: c.name }); } catch (e) {}
  } catch (e) { /* bridge not running: try again later */ }
  busy = false;
  if (again) { again = false; setTimeout(sync, 1000); }
}
let t;
chrome.cookies.onChanged.addListener(() => { clearTimeout(t); t = setTimeout(sync, 3000); });
chrome.alarms.create('sync', { periodInMinutes: 0.5 });
chrome.alarms.onAlarm.addListener(sync);
chrome.runtime.onStartup.addListener(sync);
chrome.runtime.onInstalled.addListener(sync);
