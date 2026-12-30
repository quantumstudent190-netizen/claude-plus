// opens a film page in a Chrome without a window. CHROME_PATH names another browser
import fs from 'fs'; import path from 'path'; import { pathToFileURL } from 'url'; import puppeteer from 'puppeteer-core';
const E = process.env, SMALL = (E.LOCALAPPDATA || '') + '/ms-playwright', dirs = d => fs.existsSync(d) ? fs.readdirSync(d) : [];
// Windows: only the small Chrome without windows. A hidden Edge puts its pages into the person's Alt+Tab
const WHERE = { win32: dirs(SMALL).filter(x => x.startsWith('chromium_headless_shell-')).sort((a, b) => b.localeCompare(a, 'en', { numeric: true })).flatMap(x => dirs(`${SMALL}/${x}`).map(y => `${SMALL}/${x}/${y}/chrome-headless-shell.exe`)), darwin: ['/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', '/Applications/Chromium.app/Contents/MacOS/Chromium'], linux: ['google-chrome', 'google-chrome-stable', 'chromium', 'chromium-browser'].map(n => '/usr/bin/' + n) };
export async function open(file, query = '') {
  if (!fs.existsSync(file)) { console.error('REFUSED: no such file: ' + file); process.exit(2); }
  const chrome = [E.CHROME_PATH, ...(WHERE[process.platform] || WHERE.linux)].find(p => p && fs.existsSync(p)); if (!chrome) { console.error(process.platform === 'win32' ? 'No small Chrome here yet. Run once: npx -y playwright install chromium-headless-shell' : 'No Chrome found. Install it, or name one in CHROME_PATH.'); process.exit(1); }
  const browser = await puppeteer.launch({ executablePath: chrome, headless: process.platform === 'win32' ? 'shell' : true, protocolTimeout: 600000, args: ['--mute-audio', '--force-color-profile=srgb', ...(process.platform === 'win32' ? ['--use-angle=d3d11', '--ignore-gpu-blocklist'] : []), ...(process.platform === 'linux' ? ['--no-sandbox'] : [])] }), page = await browser.newPage(), errors = [];
  page.on('pageerror', e => errors.push(String(e.stack || e).slice(0, 600))); page.on('console', m => { if (m.type() === 'error') errors.push(m.text().slice(0, 600)); });
  await page.setViewport({ width: 1920, height: 1080 }); await page.goto(pathToFileURL(path.resolve(file)).href + query);
  await page.waitForFunction('window.ready === true', { timeout: 60000 }).catch(() => errors.push('the page never said that it is ready')); return { browser, page, errors };
}
