// node stills.mjs FILM.html FOLDER BEAT BEAT ...   or FROM-TO:STEP   one picture per beat, small
import path from 'path'; import fs from 'fs'; 
import { open } from './open.mjs';
const [html, dir, ...list] = process.argv.slice(2), beats = list.flatMap(x => { const m = x.match(/^([\d.]+)-([\d.]+):([\d.]+)$/); if (!m) return [+x]; const r = []; for (let b = +m[1]; b <= +m[2] + 1e-6; b += +m[3]) r.push(+b.toFixed(2)); return r; });
fs.mkdirSync(dir, { recursive: true }); const { browser, page, errors } = await open(path.resolve(html), '?render=1'); const t0 = Date.now();
for (const b of beats) { const d = await page.evaluate(b => { window.renderAt(b / 2, 4); const s = new OffscreenCanvas(640, 360), x = s.getContext('2d'); x.imageSmoothingQuality = 'high'; x.drawImage(document.getElementById('film'), 0, 0, 640, 360); return s.convertToBlob({ type: 'image/png' }).then(f => new Promise(r => { const q = new FileReader(); q.onload = () => r(q.result.split(',')[1]); q.readAsDataURL(f); })); }, b); fs.writeFileSync(path.join(dir, String(b.toFixed(2)).padStart(6, '0') + '.png'), Buffer.from(d, 'base64')); }
console.log(beats.length, 'pictures', ((Date.now() - t0) / 1000).toFixed(1) + ' s', 'errors:', errors.length ? errors.slice(0, 4).join('\n') : 'none'); await browser.close(); process.exit(errors.length ? 1 : 0);
