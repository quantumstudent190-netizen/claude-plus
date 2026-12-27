// A small example, and the shape to start from. World: ground at y 950. Words and end card stand in front of the camera.
const SKY = [[0, C.pink], [T('answer', -.5), C.pink], [T('answer', 1.5), C.teal], [T('end'), C.teal]];
const CAM = [[0, 1000, 1.3], [T('answer', -.5), 1240, 1.5]], cam = i => track(CAM[0][i], CAM.slice(1).map(p => [p[0], p[i]]), 7, 1) * (i === 2 ? 1 + .02 * Math.sin(B * .5) : 1); // never quite still
function scene() { c.fillStyle = blend(ramp(SKY), C.wine, .3); c.fillRect(-4000, 950, 9000, 900); const done = T('answer', 2), k = sp(done, 13, .7);
  if (B > done) keep(() => { c.translate(1060, 950); c.scale(1, k); box(-150, -230, 300, 230, 24, C.sun, 1); c.globalAlpha *= 1 - seg(T('end', .1), T('end', .5)); put('Shop', 0, -100, 100, { a: 'center', b: 'middle' }); });
  arrow(1330, 660 + 8 * Math.sin(B * Math.PI) - 60 * Math.max(0, bump(done, .8)), 1.8, '', { claude: 1, press: Math.max(0, bump(done, .5)) }); if (B < T('answer')) arrow(mix(100, 330, sp(-1, 10, 1)), 830, 1.3, '');
  bubble('Build my shop.', 760, 760, -1, T('answer', -.6), C.white, C.wine, { size: 92, tail: -340, lean: -40 }); }
function front() { say(-2, T('answer', -.5), 'You ask.', '', { size: 150 }); say(T('answer', .6), T('end', .3), 'Claude builds.', 'You sleep.', { size: 130 }); }
function frame(b) { B = clamp(b, 0, BEATS); c.setTransform(1, 0, 0, 1, 0, 0); c.globalAlpha = 1; keep(() => { ground(ramp(SKY)); const z = cam(2);  keep(() => { c.translate(960, 950); c.scale(z, z); c.translate(-cam(1), -950); scene(); }); front(); endCard(T('end'), 'Product'); }); }
