// opens a film page in a Chrome without a window. CHROME_PATH names another browser
import fs from 'fs'; import path from 'path'; import { pathToFileURL } from 'url'; import puppeteer from 'puppeteer-core';
const E = process.env, WHERE = { win32: [E.PROGRAMFILES, E['PROGRAMFILES(X86)'], E.LOCALAPPDATA].filter(Boolean).flatMap(d => [d + '/Google/Chrome/Application/chrome.exe', d + '/Microsoft/Edge/Application/msedge.exe']), darwin: ['/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', '/Applications/Chromium.app/Contents/MacOS/Chromium', '/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge'], linux: ['google-chrome', 'google-chrome-stable', 'chromium', 'chromium-browser'].map(n => '/usr/bin/' + n) };
export async function open(file, query = '') {
  if (!fs.existsSync(file)) { console.error('REFUSED: no such file: ' + file); process.exit(2); }
  const chrome = [E.CHROME_PATH, ...(WHERE[process.platform] || WHERE.linux)].find(p => p && fs.existsSync(p)); if (!chrome) { console.error('No Chrome found. Install it, or name one in CHROME_PATH.'); process.exit(1); }
  const browser = await puppeteer.launch({ executablePath: chrome, headless: true, protocolTimeout: 600000, args: ['--mute-audio', '--force-color-profile=srgb', ...(process.platform === 'linux' ? ['--no-sandbox'] : [])] }), page = await browser.newPage(), errors = [];
  page.on('pageerror', e => errors.push(String(e.stack || e).slice(0, 600))); page.on('console', m => { if (m.type() === 'error') errors.push(m.text().slice(0, 600)); });
  await page.setViewport({ width: 1920, height: 1080 }); await page.goto(pathToFileURL(path.resolve(file)).href + query);
  await page.waitForFunction('window.ready === true', { timeout: 60000 }).catch(() => errors.push('the page never said that it is ready')); return { browser, page, errors };
}
