// The base of a film: its length, a few curves, and the camera and renderer. One frame is the average of many samples,
// each a little apart in time (motion blur), in place (smooth edges) and across the lens (depth blur, soft shadows).
import * as THREE from 'three';
export { THREE };

// BPM: the tempo of the finished song, the one place where it stands (scripts/fit.py reads it here). 120 belongs to the example film.
export const W = 1920, H = 1080, BPM = 120, B = 60 / BPM, BEATS = 60, DUR = B * BEATS;
const LENS = 2400, SHUTTER = 1 / 60, DEG = 180 / Math.PI;

export const clamp = (v, lo = 0, hi = 1) => v < lo ? lo : v > hi ? hi : v;
export const lerp = (from, to, k) => from + (to - from) * k;
export const seg = (v, from, to) => clamp((v - from) / (to - from));
// ioq: slow, fast, slow. in: starts slowly.
export const E = { ioq: k => k < .5 ? 2 * k * k : 1 - 2 * (1 - k) * (1 - k), in: k => k * k * k };
// the same number 0..1 for the same n, every time
export const hash = n => { let h = Math.imul((n | 0) ^ 0x5bd1e995, 0x2c1b3c6d); h ^= h >>> 13; h = Math.imul(h, 0x297a2d39); return ((h ^ (h >>> 16)) >>> 0) / 4294967296; };

export const gl = new THREE.WebGLRenderer({ canvas: document.getElementById('film'), preserveDrawingBuffer: true, powerPreference: 'high-performance' });
gl.setPixelRatio(1); gl.setSize(W, H, false); gl.autoClear = false; gl.shadowMap.enabled = true; gl.shadowMap.type = THREE.PCFShadowMap;

// one unit at distance LENS is one pixel
export const camera = new THREE.PerspectiveCamera(2 * Math.atan(H / 2 / LENS) * DEG, W / H, 40, 9000);
// a view: where the lens is, what it looks at, roll, opening angle (degrees) and aperture (how far the lens samples spread)
export const view = (pos, look, { roll = 0, fov = camera.fov, ap = 0 } = {}) => ({ pos: new THREE.Vector3(...pos), look: new THREE.Vector3(...look), roll, fov, ap });

// the sample being drawn: i of n
export const smp = { i: 0, n: 1 };
const frac = v => v - Math.floor(v);
let pixel = [0, 0], lens = [0, 0];

export function applyView(v) {
  camera.fov = v.fov; camera.up.set(Math.sin(v.roll), Math.cos(v.roll), 0); camera.position.copy(v.pos); camera.lookAt(v.look);
  // move the eye sideways, then shift the picture back so that what it looks at stays put
  const dx = lens[0] * v.ap, dy = lens[1] * v.ap, perUnit = H / 2 / (Math.tan(v.fov / 2 / DEG) * v.pos.distanceTo(v.look));
  camera.translateX(dx); camera.translateY(dy);
  camera.setViewOffset(W, H, pixel[0] - dx * perUnit, pixel[1] + dy * perUnit, W, H);
  camera.updateMatrixWorld();
  return camera;
}

// ---------- one frame from many samples ----------
const half = { type: THREE.HalfFloatType };
const shot = new THREE.WebGLRenderTarget(W, H, { ...half, samples: 4 });
const sum = new THREE.WebGLRenderTarget(W, H, { type: THREE.FloatType, depthBuffer: false });
const flatCam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1), stage = new THREE.Scene(), sheet = new THREE.Mesh(new THREE.PlaneGeometry(2, 2));
sheet.frustumCulled = false; stage.add(sheet);
const adder = new THREE.MeshBasicMaterial({ map: shot.texture, transparent: true, blending: THREE.AdditiveBlending, depthTest: false, depthWrite: false });
export const post = { vig: 0 };      // vig: how much the corners darken
const finish = new THREE.ShaderMaterial({
  depthTest: false, depthWrite: false, uniforms: { map: { value: sum.texture }, vig: { value: 0 }, grain: { value: 0 } },
  vertexShader: 'varying vec2 at; void main() { at = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }',
  fragmentShader: `uniform sampler2D map; uniform float vig, grain; varying vec2 at;
void main() {
  vec3 c = texture2D(map, at).rgb;
  c *= 1.0 - vig * dot(at - 0.5, at - 0.5);
  c = mix(c, 0.9 + 0.1 * tanh((c - 0.9) / 0.1), step(0.9, c));   // bright light bends off softly
  gl_FragColor = vec4(c, 1.0);
  #include <colorspace_fragment>
  gl_FragColor.rgb += (fract(sin(dot(gl_FragCoord.xy + grain, vec2(12.9898, 78.233))) * 43758.5453) - 0.5) / 255.0;   // no bands in soft shades
}`
});
const lay = (material, target) => { sheet.material = material; gl.setRenderTarget(target); gl.render(stage, flatCam); };

// draw(time) draws the whole film at that time into the bound target
export function accumulate(time, n, draw) {
  smp.n = n; adder.opacity = 1 / n;
  gl.setRenderTarget(sum); gl.setClearColor(0, 0); gl.clear();
  const spread = Math.min(1, n / 14);
  for (let i = 0; i < n; i++) {
    smp.i = i;
    const r = Math.sqrt(frac((i + .5) * .618034)) * spread, a = i * 2.399963;
    pixel = n > 1 ? [frac(.5 + i * .754878) - .5, frac(.5 + i * .569840) - .5] : [0, 0];
    lens = n > 1 ? [r * Math.cos(a), r * Math.sin(a)] : [0, 0];
    gl.setRenderTarget(shot); draw(clamp(time + (n > 1 ? ((i + .5) / n - .5) * SHUTTER : 0), 0, DUR - 1e-4));
    lay(adder, sum);
  }
  finish.uniforms.vig.value = post.vig; finish.uniforms.grain.value = Math.floor(time * 60) % 97;
  lay(finish, null);
}
