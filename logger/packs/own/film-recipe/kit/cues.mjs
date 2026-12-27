// node cues.mjs : writes the film's own list of sounds to cues.json
import fs from 'fs'; import path from 'path';
import { open } from '../scripts/open.mjs';
const { browser, page, errors } = await open(path.resolve('film.html'), '?render=1'); const c = await page.evaluate(() => window.CUES); fs.writeFileSync('cues.json', JSON.stringify(c)); console.log(c.length, 'cues', errors.length, 'errors'); await browser.close();
