// the frame maker: renderAt(second, k) averages k pictures in between, which gives real motion blur
const film = document.getElementById('film'), show = film.getContext('2d', { alpha: false }), one = new OffscreenCanvas(W, H), work = one.getContext('2d', { alpha: false }), sum = new OffscreenCanvas(W, H), total = sum.getContext('2d', { alpha: false, colorType: 'float16' });
c = work;
window.TIME = BEATS / 2;
/** second t, k pictures in between (half a frame of open shutter) */
window.renderAt = (t, k = 8) => { if (k < 2) { frame(t * 2); show.drawImage(one, 0, 0); return; } total.globalCompositeOperation = 'copy'; for (let i = 0; i < k; i++) { frame((t + ((i + .5) / k - .5) * .6 / 60) * 2); total.globalAlpha = 1 / (i + 1); total.drawImage(one, 0, 0); total.globalCompositeOperation = 'source-over'; } show.drawImage(sum, 0, 0); };
Promise.all(Object.values(FONT).map(f => document.fonts.load(`700 40px "${f}"`))).then(() => { renderAt(0, 1); window.ready = true; if (!location.search) { const t0 = performance.now(), go = () => { renderAt(((performance.now() - t0) / 1000) % TIME, 1); requestAnimationFrame(go); }; go(); } });
