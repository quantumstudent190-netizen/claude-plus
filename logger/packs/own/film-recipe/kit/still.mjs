// node still.mjs [per second] : draws the whole film small and names every stretch where hardly anything moves
import path from 'path';
import { open } from '../scripts/open.mjs';
const fps = +(process.argv[2] || 12), { browser, page } = await open(path.resolve('film.html'), '?render=1');
const d = await page.evaluate(fps => { const c = document.createElement('canvas'); c.width = 320; c.height = 180; const g = c.getContext('2d', { willReadFrequently: true }), out = []; let last = null; for (let t = 0; t < window.DUR - .02; t += 1 / fps) { window.renderAt(t, 1); g.drawImage(document.getElementById('film'), 0, 0, 320, 180); const p = g.getImageData(0, 0, 320, 180).data; if (last) { let n = 0; for (let i = 0; i < p.length; i += 4) if (Math.abs(p[i] - last[i]) + Math.abs(p[i + 1] - last[i + 1]) + Math.abs(p[i + 2] - last[i + 2]) > 24) n++; out.push([t, n / 576]); } last = p; } return out; }, fps);
await browser.close(); let from = null; const bad = []; for (const [t, m] of [...d, [99, 99]]) { if (m < .9) from ??= t - 1 / fps; else if (from !== null) { if (t - from > .3) bad.push(from.toFixed(2) + '-' + t.toFixed(2)); from = null; } }
console.log('share of the picture that changes per step, middle value', d.map(x => x[1]).sort((a, b) => a - b)[d.length >> 1].toFixed(1) + '%'); console.log('hardly moving (under 0.9%) longer than 0.3 s:', bad.join('  ') || 'none');
