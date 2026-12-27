// node build.mjs   (run in the film's folder)   src/main.js + letters.css -> film.html
import fs from 'fs'; import path from 'path'; import { build } from 'esbuild';
const here = process.cwd(), r = await build({ entryPoints: [path.join(here, 'src/main.js')], bundle: true, minify: true, format: 'iife', write: false, nodePaths: [path.join(import.meta.dirname, '../node_modules')], legalComments: 'none' });
const css = fs.readFileSync(path.join(here, 'letters.css'), 'utf8'), js = r.outputFiles[0].text.replaceAll('</script', '<\\/script');
fs.writeFileSync(path.join(here, 'film.html'), `<!doctype html><meta charset=utf-8><title>Film</title><style>${css}body{margin:0;background:#000}#film{display:block;width:100vw;height:100vh;object-fit:contain}</style><canvas id=film width=1920 height=1080></canvas><script>${js}</script>`);
console.log('built');
