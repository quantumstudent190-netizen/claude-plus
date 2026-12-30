"""python score.py OUT.wav : sounds only, no music. Reads cues.json (written by the film itself, cues.mjs).
Each sound = layers: a recorded body (sfx/, CC0) + moving air + a low push, then one shared room, so that all of it sounds like one place."""
import json, re, subprocess, sys
from pathlib import Path
import numpy as np
from scipy.signal import stft, istft, fftconvolve, butter, sosfilt, resample
SR, H = 48000, Path(__file__).resolve().parent; core = (H / 'src/core.js').read_text(encoding='utf-8')      # the film's own numbers: its tempo and its length
BEAT = 60 / float(re.search(r'\bBPM = ([\d.]+)', core)[1]); N = round(int(re.search(r'\bBEATS = (\d+)', core)[1]) * BEAT * SR); rng = np.random.default_rng(7)
ALL, cache = json.loads((H / 'cues.json').read_text()), {}
# Only what matters is heard (SKILL.md, section 7): the most important first; the rest only where 0.9 beat around it is free, and the same kind not again within 5 beats.
# What a film adds of its own counts as important. hum and off belong to one long sound and stay.
RANK = 'slam click ping tick burst stamp fly flood pull flip rollup open sheet stretch whirl spin block land jump shake swish slide pop'.split()
SILENT, NEAR, SAME = {'key', 'pip', 'tilt', 'lift', 'roll'}, .9, 5                 # letters, small settling, the camera
long = lambda n: n.startswith(('hum', 'off')); C = [c for c in ALL if long(c[1])]; heard = []
for c in sorted((c for c in ALL if not long(c[1]) and c[1] not in SILENT), key=lambda c: (RANK.index(c[1]) if c[1] in RANK else -1, c[0])):
    if all(abs(c[0] - o[0]) >= (SAME if c[1] == o[1] else NEAR) for o in heard): heard.append(c)
C = sorted(C + heard, key=lambda c: c[0])
def rec(name, k=0, semi=0.0, cut=None):
    """a recorded sound: take number k of all takes with this name, moved by semitones, starts at its first loud sample"""
    fs = sorted((H / 'sfx').glob(name + '*')); assert fs, name
    f = fs[k % len(fs)]
    if f not in cache:
        x = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', str(f), '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout, np.float32).astype(float); x = x / np.abs(x).max(); cache[f] = x[max(0, int(np.argmax(np.abs(x) > .06)) - 48):]
    x = cache[f]; x = resample(x, max(8, int(len(x) / 2 ** (semi / 12))))
    if cut: x = x[:int(cut * SR)] * np.linspace(1, 0, len(x[:int(cut * SR)])) ** .5
    return x
def air(d, path, peak=.5, wide=.45, sharp=1.6):
    """moving wind: path = the pitch of the wind over time (Hz), loudest at peak (0 to 1)"""
    n = int(d * SR); f, t, Z = stft(rng.standard_normal(n + 4096), SR, nperseg=1024); p = np.interp(np.linspace(0, 1, len(t)), np.linspace(0, 1, len(path)), np.log2(path)); Z = Z * np.exp(-((np.log2(np.maximum(f, 20))[:, None] - p[None, :]) / wide) ** 2 / 2)
    x = istft(Z, SR, nperseg=1024)[1][:n]; u = np.arange(n) / n; e = np.where(u < peak, (u / peak) ** sharp, ((1 - u) / (1 - peak)) ** (sharp * 1.2)); x = x / (np.sqrt((x ** 2).mean()) * 4); return x * e
def low(f0, f1, d, a=.003):
    t = np.arange(int(d * SR)) / SR; f = f1 + (f0 - f1) * np.exp(-t * 18); return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.minimum(1, t / a) * np.exp(-t * 5 / d)
def lay(*ls):
    """layers: (sound, loudness, starts after seconds)"""
    n = max(len(x) + int(s * SR) for x, _, s in ls); y = np.zeros(n)
    for x, g, s in ls: i = int(s * SR); y[i:i + len(x)] += x * g
    return y
TUNE = [0, 2, 4, 7, 9, 12, 14, 16]     # a step up for each next one, so a row of things climbs
def sound(n, k):
    """returns the sound, how much of it goes into the room, and how far (seconds) its middle lies after its start: that point sits on the cue"""
    s = TUNE[k % 8]
    if n == 'pop': return lay((rec('impactSoft_medium', k, 4), .4, 0), (air(.16, [700, 2200], .4), .25, 0), (rec('drop_', k, 3 + s * .6), .5, 0), (rec('chip-lay', k, 5), .28, 0)), .22, 0
    if n == 'pip': return lay((rec('impactWood_light', k, 7 + s * .5), .4, 0), (rec('chip-lay', k + 1, 3), .3, .004)), .2, 0
    if n == 'key': return rec('keypress', k * 7 + 3, (k % 3) - 1) * .55, .1, 0
    if n == 'click': return lay((rec('mouseclick', 0), .8, 0), (rec('impactSoft_medium', 1), .5, 0), (low(190, 80, .16), .4, 0)), .2, 0
    if n == 'jump': return lay((air(.36, [500, 1500, 2600], .45), .55, 0), (rec('card-slide', k, 4, .25), .22, .02)), .25, 0
    if n == 'land': return lay((rec('impactSoft_medium', k), .75, 0), (rec('impactWood_medium', k + 1, -4), .4, 0), (low(150, 62, .3), .75, 0)), .22, 0
    if n == 'roll': return lay(*[(rec('impactWood_light', i, 5 + i * .7), .13 + .12 * np.sin(i / 9 * np.pi), (np.arccos(1 - 2 * (i + .5) / 9) / np.pi)) for i in range(9)], (air(1.05, [300, 700, 300], .5), .3, 0)), .2, 0
    if n == 'open': return lay((air(.8, [250, 900, 3200], .35, .6), .7, 0), (low(110, 48, .5), .45, .05)), .3, 0
    if n == 'stretch': return lay((air(.4, [350, 1200, 2200], .6, .35), .6, 0), (rec('card-shove', k), .45, .02)), .22, 0
    if n == 'swish': return air(.5, [700, 2400, 1100], .5, .4), .28, 0
    if n in ('tilt', 'lift'): p = [1800, 700, 220] if n == 'tilt' else [240, 800, 2600]; return lay((air(1.1, p, .4, .6), .75, 0), (rec('card-fan', k), .3, .1), (low(95, 40, .8), .7, .12)), .38, 0
    if n == 'slide': return lay((rec('card-slide', k, (k % 4) - 2), .55, 0), (air(.3, [900, 1800, 900], .4), .22, 0)), .2, 0
    if n == 'block': return lay((rec('impactWood_medium', k, -3 + (k % 3)), .6, 0), (rec('impactSoft_heavy', k), .4, 0), (low(120 + 9 * k, 60, .22), .45, 0)), .25, 0
    if n == 'tick': return lay((rec('switch', k * 5 + 2), .35, 0), (rec('impactGlass_light', k, -5 + s), .32, .01), (rec('impactBell_heavy', 0, 5 + s, .9), .2, .012)), .42, 0
    if n == 'stamp': return lay((rec('impactPlank_medium', k, -2 + (k % 3)), .65, .03), (rec('impactSoft_heavy', k), .6, .03), (low(135, 52, .35), .8, .03), (air(.14, [800, 2500], .8), .25, 0)), .25, .03
    if n == 'burst': return lay((rec('cards-pack-open', 0), .5, 0), (rec('impactPunch_medium', 2), .5, 0), (rec('chips-collide', 1, 5), .3, .05), (rec('chips-handle', 2, 6), .22, .22), (air(.9, [2400, 5000, 1500], .12, .7), .45, 0), (low(120, 45, .5), .7, 0)), .4, 0
    if n in ('flood', 'pull'): p = [180, 700, 2800] if n == 'flood' else [2600, 800, 160]; return lay((air(1.05, p, .5, .7), 1., 0), (rec('card-shove', 1, -5), .4, .2), (low(80, 36, 1.), .9, .3)), .4, .1
    if n == 'whirl': return lay((air(.6, [400, 1300, 700], .5, .35), .4, 0), (rec('chips-handle', k, -2 + 2 * k), .35, .1)), .35, 0
    if n == 'fly': return lay((air(1.7, [160, 500, 3600, 260], .52, .75, 2.6), 1.5, 0), (air(1.5, [90, 160, 80], .5, .4, 2), 1., .05), (rec('chips-collide', 2, -7), .3, .62), (low(70, 32, 1.1), 1., .72)), .5, .1
    if n == 'shake': return lay(*[(air(.24, [500, 1300, 500], .5, .35), .5 * .72 ** i, i * .34) for i in range(4)], *[(rec('impactWood_light', i, -6), .3 * .72 ** i, .12 + i * .34) for i in range(4)]), .3, 0
    if n == 'ping': return lay((rec('impactBell_heavy', 1, 7, 1.6), .42, 0), (rec('impactGlass_light', 1, 0), .25, 0)), .6, 0
    if n == 'sheet': return lay((air(.42, [2200, 900, 300], .75, .5), .7, 0), (rec('card-slide', k + 2, -5), .5, .04), (rec('impactPlank_medium', k + 2, -5), .7, .3), (low(105, 44, .4), .9, .3)), .3, .02
    if n == 'slam': return lay((air(.3, [600, 3000], .92, .6), .4, 0), (rec('impactPunch_medium', k), .8, .27), (rec('impactSoft_heavy', k + 1, -3), .9, .27), (rec('impactPlank_medium', k, -6), .5, .275), (low(150, 38, .7), 1.25, .27)), .4, .27
    if n.startswith('off'): t = np.arange(int(.5 * SR)) / SR; f = 210 * np.exp(-t * 5) + 30; return lay((np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * np.exp(-t * 6) * .12, 1, 0), (rec('switch', 11 + int(n[3]) * 4, -4), .5, 0)), .25, 0
    if n == 'flip': return lay((air(.45, [500, 1900, 700], .5, .45), .6, 0), (rec('card-fan', k, -2 + 2 * k), .45, .05), (rec('card-shove', k), .35, .28)), .28, 0
    if n == 'rollup': return lay((air(.9, [300, 1000, 3800], .75, .4), .7, 0), (rec('card-shuffle', 0, 4, .8), .35, 0), (rec('card-slide', 5, 3), .35, .45)), .3, 0
    if n == 'spin': return lay((air(.35, [500, 1600, 500], .5, .35), .5, 0), (air(.4, [600, 2100, 500], .5, .35), .65, .2)), .32, 0
    raise SystemExit('no sound for: ' + n)
dry, wet = np.zeros((N, 2)), np.zeros((N, 2)); used = {}
def place(at, x, pan, g, room, move=0.):
    i = int(at * SR); a = max(0, -i); x = x[a:]; i = max(0, i); m = min(len(x), N - i); p = np.clip(pan + move * np.linspace(-1, 1, len(x)), -1, 1)[:m]; q = (p * .8 + 1) * np.pi / 4; s = x[:m, None] * np.stack([np.cos(q), np.sin(q)], 1) * g; dry[i:i + m] += s; wet[i:i + m] += s * room
hum = {}
for b, n, pan, g, k in C:
    if n.startswith('hum'): hum[int(n[3])] = [b, pan]; continue
    if n.startswith('off'): hum[int(n[3])].append(b)
    used[n] = used.get(n, -1) + 1; x, room, mid = sound(n, k if k or n in ('pop', 'key', 'tick', 'stamp', 'slam', 'flip', 'sheet', 'slide', 'block', 'pip', 'whirl') else used[n]); place(b * BEAT - mid, x, pan, g, room, {'fly': .0, 'jump': .5, 'swish': -.5, 'roll': .7, 'flood': .5, 'pull': -.5, 'rollup': .6, 'spin': .6}.get(n, 0))
# the three things that still run: each hums and rattles until its own stop, then its pitch falls to nothing
for k, (on, pan, off) in hum.items():
    t = np.arange(int(((off - on) * BEAT + .45) * SR)) / SR; end = (off - on) * BEAT; fall = np.where(t > end, np.exp(-(t - end) * 7), 1); f = [73.4, 98., 123.5][k] * fall * (1 + .012 * np.sin(2 * np.pi * (1.1 + k * .3) * t)); ph = 2 * np.pi * np.cumsum(f) / SR; x = sum(np.sin(ph * h + h) / h ** 1.15 for h in range(1, 9)); x *= (.62 + .38 * np.sin(2 * np.pi * (3.1 + k * .7) * t)) * np.minimum(1, t / .5) * fall
    x = sosfilt(butter(2, 900, 'low', fs=SR, output='sos'), x) * .055; close = 1 + 1.2 * np.exp(-((t + (on - 22.7) * BEAT) / .35) ** 2); place(on * BEAT, x * close, pan, 1, .25, 0)
    for j in range(int(end * 7)): place(on * BEAT + j / 7 + k * .045, rec('rollover', j + k, -6 + 3 * k), pan, .10, .2)
def room(sec, dark, seed):
    r = np.random.default_rng(seed); t = np.arange(int(sec * SR)) / SR; x = r.standard_normal((len(t), 2)) * np.exp(-t * 6.9 / sec)[:, None]; x = sosfilt(butter(2, [180, dark], 'band', fs=SR, output='sos'), x, axis=0); x[:int(.012 * SR)] = 0; return x / np.sqrt((x ** 2).sum(0))
R = room(1.5, 5200, 3); w = np.stack([fftconvolve(wet[:, c], R[:, c])[:N] for c in (0, 1)], 1); y = dry + w * .85
y = sosfilt(butter(2, 28, 'high', fs=SR, output='sos'), y, axis=0); y /= np.abs(y).max() * .42; y = np.tanh(y) ; y[-4800:] *= np.linspace(1, 0, 4800)[:, None]
raw = Path(sys.argv[1]).with_suffix('.raw.wav'); subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', '-', '-c:a', 'pcm_s24le', str(raw)], input=(y * .8).astype(np.float32).tobytes(), check=True)
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(raw), '-af', 'loudnorm=I=-15:TP=-1.5:LRA=11', '-ar', str(SR), sys.argv[1]], check=True); raw.unlink()
print(f"{len(ALL)} sounds asked for, {len(heard)} kept, {len(heard) / (N / SR):.1f} a second (0.4 to 0.9 is right): {', '.join(f'{b:g} {n}' for b, n, *_ in C)}")
