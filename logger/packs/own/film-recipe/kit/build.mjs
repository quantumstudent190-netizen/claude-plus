// node build.mjs   timeline.json + letters + pencils + film.js + screen -> film.html
import fs from 'fs'; import path from 'path'; import { fileURLToPath } from 'url';
const here = path.dirname(fileURLToPath(import.meta.url)), read = f => fs.readFileSync(path.join(here, f), 'utf8');
fs.writeFileSync(path.join(here, 'film.html'), `<!doctype html><html lang="en"><meta charset="utf-8"><title>Film</title><style>${read('letters.css')}html,body{margin:0;background:#2B0A1B}canvas{display:block;width:100vw;height:auto}</style><canvas id="film" width="1920" height="1080"></canvas><script>const PLAN = ${JSON.stringify(JSON.parse(read('timeline.json')))};\n${read('pencils.js')}\n${read('film.js')}\n${read('screen.js')}</script></html>`);
