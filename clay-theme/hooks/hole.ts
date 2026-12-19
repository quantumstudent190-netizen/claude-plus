// A real black hole, rendered ONCE and kept in memory, then played on a loop: light bends by the Schwarzschild
// rule (units of the event horizon). The heavy part, tracing each ray around the hole, runs only at the start
// and when the window changes size; it stores where each ray crosses the disk (up to twice: the near disk and
// the far disk lensed over and under the shadow) and the lensed starfield. Each frame then only spins the disk
// over that stored picture, so playing it costs almost nothing.
import { atan, buffer, clamp, cos, dot, exp, floor, fract, length, max, min, mix, normalize, picture, pow, shader, sin, size, smoothstep, sqrt, step, time, vec2, vec3, vec4 } from 'claude-code/shader'

const hash = (v: vec3) => fract(sin(dot(v, vec3(12.9898, 78.233, 45.164))) * 43758.5453)

const stars = (d: vec3) => {
  const g = vec3(d * 160)
  const cell = vec3(floor(g.x), floor(g.y), floor(g.z))
  const h = hash(cell)
  const local = vec3(fract(g.x), fract(g.y), fract(g.z)) - 0.5
  const dotted = smoothstep(0.24, 0.0, length(local)) * step(0.992, h)
  const tint = mix(vec3(1.0, 0.86, 0.72), vec3(0.78, 0.86, 1.0), fract(h * 37.0))
  const neb = 0.5 + 0.5 * sin(d.x * 2.3 + d.y * 3.1 + 1.7) * sin(d.y * 2.7 - d.z * 1.9)
  const glow = vec3(0.85, 0.42, 0.28) * 0.06 * neb * neb + vec3(0.36, 0.26, 0.6) * 0.04 * (1.0 - neb)
  return vec3(tint * dotted * (0.6 + 2.6 * fract(h * 91.0)) + glow)
}

// trace one ray; which = 0: first disk crossing, 1: second crossing, 2: lensed sky (rgb) + caught by the hole (a)
const trace = (uv: vec2, which: number) => {
  const aspect = size.x / max(size.y, 1.0)
  const q = vec2(vec2((uv.x - 0.73) * aspect, uv.y - 0.64) * 1.9)
  const cam = vec3(0.0, 2.1, -19.0)
  let vel = vec3(normalize(vec3(q.x, q.y - 0.11, 1.7)))
  let pos = cam
  const h2 = max(dot(pos, pos) * dot(vel, vel) - dot(pos, vel) * dot(pos, vel), 0.0)
  let hit1 = vec4(0.0)
  let hit2 = vec4(0.0)
  let hits = 0.0
  let caught = 0.0
  for (let i = 0; i < 64; i++) {
    const r = max(length(pos), 0.001)
    if (r < 1.0) { caught = 1.0; break }
    const stepLen = clamp(0.1 * r, 0.03, 1.6)
    const acc = vec3(pos * (-1.5 * h2 / max(pow(r, 5.0), 0.0001)))
    const next = vec3(pos + (vel + acc * stepLen) * stepLen)
    vel = vec3(vel + acc * stepLen)
    if (pos.y * next.y < 0.0) {
      const t = pos.y / (pos.y - next.y)
      const hit = vec3(mix(pos, next, t))
      const rr = length(vec2(hit.x, hit.z))
      if (rr > 2.4 && rr < 12.5) {
        const orbit = normalize(vec3(-hit.z, 0.0, hit.x))
        const beam = clamp(1.0 + 0.62 * dot(orbit, normalize(vel) * -1.0), 0.25, 2.0)
        const rec = vec4(rr, hit.x / rr, hit.z / rr, beam)
        if (hits < 0.5) { hit1 = rec } else if (hits < 1.5) { hit2 = rec }
        hits = hits + 1.0
      }
    }
    pos = next
    if (r > 45.0) { break }
  }
  return which < 0.5 ? hit1 : which < 1.5 ? hit2 : vec4(caught > 0.5 ? vec3(0.0) : stars(normalize(vel)), caught)
}

// the film, made once: where each pixel's ray meets the disk, and the bent sky behind it
const near = buffer({ once: true, float: 32, scale: 0.75 }, p => trace(p.uv, 0.0))
const far = buffer({ once: true, float: 32, scale: 0.75 }, p => trace(p.uv, 1.0))
const sky = buffer({ once: true, scale: 0.75 }, p => trace(p.uv, 2.0))

// each frame: the disk turns over the stored crossings (inner rings faster, as orbits do)
const disk = (h: vec4, spin: number) => {
  const rr = h.x
  const edge = smoothstep(2.6, 3.3, rr) * smoothstep(12.0, 7.5, rr) * step(0.1, rr)
  const ang = atan(h.z, h.y) + spin * 3.0 / max(pow(max(rr, 0.5), 1.5), 0.5)
  const swirl = 0.55 + 0.45 * sin(ang * 3.0 + rr * 2.2) * sin(ang * 7.0 - rr * 3.7 + 1.3)
  const heat = smoothstep(2.6, 11.0, rr)
  const tone = mix(vec3(1.0, 0.95, 0.86), mix(vec3(1.0, 0.62, 0.36), vec3(0.72, 0.24, 0.12), heat), min(heat * 1.6, 1.0))
  const lum = pow(2.8 / max(rr, 0.5), 1.7) * swirl * pow(h.w, 3.0) * 2.2 * edge
  return vec4(tone * lum, clamp(lum, 0.0, 1.0))
}

const view = picture(p => {
  const spin = time * 0.22 + 0.5 * sin(time * 0.05)
  const a = disk(near.sample(p.uv), spin)
  const b = disk(far.sample(p.uv), spin)
  const s = sky.sample(p.uv)
  const col = vec3(a.rgb + (b.rgb + s.rgb * (1.0 - b.a)) * (1.0 - a.a))
  const out = vec3(col / (1.0 + col * 0.35))
  const v = smoothstep(1.25, 0.35, length(p.uv - vec2(0.62, 0.55)))
  return vec4(out * (0.55 + 0.45 * v), 1.0)
})

export default shader({ fps: 30, passes: [near, far, sky, view] })
