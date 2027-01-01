"""python mix.py SONG FX.wav CUES.json OUT.wav LAST [FIRST] : the song, cut to the film, dips for a moment under each sound (like in a game) and comes straight back; -14 LUFS.
FX.wav = - : music only, no sounds and no dips (CUES.json then needs an empty list of cues).
LAST = the film's beat on which the song's own last hit falls. FIRST = the beat of the song on which the film starts (0). The song's tempo must be the film's tempo: anything else is refused.
Prints the song's tempo, the join, how deep the dips are, how fast they end, and every sound that would not be heard over the music."""
import json, subprocess, sys
import numpy as np
SR = 48000; song, fx, cues, out, last = *sys.argv[1:5], int(sys.argv[5]); first = int(sys.argv[6]) if len(sys.argv) > 6 else 0; J = json.load(open(cues)); beat = J['spb'] * SR; n = int(J['seconds'] * SR)
read = lambda p: np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', p, '-ac', '2', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout, np.float32).reshape(-1, 2).astype(float)
x = read(song); m = x.mean(1); H = 240; k = len(m) // H; M = np.abs(np.fft.rfft(m[:k * H].reshape(k, H) * np.hanning(H), axis=1)); on = np.maximum(0, np.diff(np.log1p(20 * M), axis=0)).sum(1); on = np.maximum(0, on - np.convolve(on, np.ones(100) / 100, 'same')); u = np.arange(len(on)) * H / SR
wave = lambda b: (on * np.exp(-2j * np.pi * u * b / 60)).sum(); want = 60 / J['spb']; B = np.arange(want * .8, want * 1.2, .02); bpm = B[np.argmax([abs(wave(b)) + .7 * abs(wave(2 * b)) for b in B])]
if abs(bpm - want) > .25: raise SystemExit(f'the song has {bpm:.2f} beats a minute, the film {want:.2f}: draw the film with BPM={bpm:.2f}')
zero = (-np.angle(wave(want)) / 2 / np.pi) % 1 * beat                       # where the beats lie
low = np.sqrt(np.convolve(m ** 2, np.ones(1200) / 1200, 'same'))
tail = low[-int(6 * SR):]; loud = np.where(tail > tail.max() * .5)[0][-1] + len(low) - int(6 * SR); E = round((loud - zero) / beat)
o = np.array([on[max(0, int((zero + (e * beat)) / H) - 8):int((zero + e * beat) / H) + 9].max() if zero + e * beat < len(m) else 0 for e in range(E - 6, E + 1)]); E = E - 6 + int(np.where(o > .55 * o.max())[0][-1])   # the last strong hit on a beat
start = first + (E - last - first) % 4                                      # bars stay bars across the join
def spec(b): i = int(zero + b * beat); w = m[i:i + int(4 * beat)]; f = np.abs(np.fft.rfft(w * np.hanning(len(w))))[40:12000]; return np.log1p(f[:len(f) // 40 * 40].reshape(-1, 40).mean(1))
cut = E - last - start; assert cut >= 0, 'the song is too short'
j = max(range(8, last - 7, 4), key=lambda j: np.corrcoef(spec(start + j), spec(start + j + cut))[0, 1]) if cut else last; al = np.corrcoef(spec(start + min(j, last - 8)), spec(start + min(j, last - 8) + cut))[0, 1]
p0, c0, c1 = int(zero + start * beat), int(zero + (start + j) * beat), int(zero + (start + j + cut) * beat); f = int(.012 * SR); r = np.linspace(0, np.pi / 2, f)[:, None]
y = np.concatenate([x[p0:c0 - f], x[c0 - f:c0] * np.cos(r) + x[c1 - f:c1] * np.sin(r), x[c1:]]); y = np.pad(y, ((0, max(0, n - len(y))), (0, 0)))[:n]; y[:240] *= np.linspace(0, 1, 240)[:, None]; y[-4800:] *= np.linspace(1, 0, 4800)[:, None]
s = np.zeros((n, 2)) if fx == '-' else read(fx); s = np.pad(s, ((0, max(0, n - len(s))), (0, 0)))[:n]; act = lambda v: np.sqrt(np.mean(np.sort((v ** 2).mean(1)[::50])[-len(v) // 100:])); y *= .16 / act(y); s *= .24 / max(act(s), 1e-9)
# the dip: opens 8 ms before the sound, as deep as the sound is loud, never deeper than DEEP (SOFT for the quiet kinds), closes again in about a tenth of a second
DEEP, SOFT, LOW, q = 6.0, 2.5, float(__import__('os').environ.get('LOW', 18)), 48; e = np.sqrt((s[:n // q * q] ** 2).mean(1).reshape(-1, q).mean(1)); e = np.clip((20 * np.log10(e + 1e-6) + LOW) / 10, 0, 1); g = np.zeros(len(e)); v = 0
cap = np.full(len(e), SOFT / DEEP)                                          # air, words and small landings press the music down a little, only a real hit does it fully
for c in J['cues']:
    if c[1] not in ('cam', 'line', 'gone', 'set', 'flood', 'whirl', 'key'): i = int(c[0] * beat / q); cap[max(0, i - 30):i + 300] = 1
e = np.minimum(e, cap)
for i in range(len(e)): t = e[min(i + 8, len(e) - 1)]; v = v + (t - v) * (.35 if t > v else .05); g[i] = v
gain = 10 ** (-DEEP * g / 20); z = y * np.interp(np.arange(n), np.arange(len(gain)) * q, gain)[:, None] + s
F = [(150, 400), (400, 1000), (1000, 2500), (2500, 6000), (6000, 14000)]; band = lambda v, i: [10 * np.log10(np.sum(np.abs(np.fft.rfft(v[i:i + 5760].mean(1) * np.hanning(len(v[i:i + 5760]))))[int(a * .12):int(b * .12)] ** 2) + 1e-9) for a, b in F]; duck = y * np.interp(np.arange(n), np.arange(len(gain)) * q, gain)[:, None]; weak = []
for c in J['cues']:
    i = max(0, int(c[0] * beat)); over = max(max(a - b for a, b in zip(band(s, i + d), band(duck, i + d))) for d in (0, 2400, 6000, 12000) if i + d + 5760 < n) if i + 5760 < n else 99
    if over < 0: weak.append((round(c[0], 1), c[1], round(over, 1)))
print(f'song {bpm:.2f} beats a minute, beat 0 of the film = beat {start} of the song, last hit = song beat {E} on film beat {last}; join after beat {j}, alike {al:.2f}, {cut} beats taken out')
back = []; deep = -20 * np.log10(gain); i = 0
while i < len(deep) - 1:
    if deep[i] > 3 and deep[i + 1] < deep[i]:
        k2 = i
        while k2 < len(deep) - 1 and deep[k2] > 1 and deep[k2 + 1] <= deep[k2]: k2 += 1
        if deep[k2] <= 1: back.append(k2 - i)
        i = k2 + 1
    else: i += 1
print(f'dips: deepest {deep.max():.1f} dB, on average {deep.mean():.1f} dB, music at full (under 1 dB) {np.mean(deep < 1) * 100:.0f} % of the time, back after {np.median(back) if back else 0:.0f} ms'); print('not heard over the music:', weak or 'none', f'({len(J["cues"])} sounds)')
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', '-', '-af', 'alimiter=limit=.8:attack=3:release=60:level=0,loudnorm=I=-14:TP=-1.5:LRA=11:linear=true', '-ar', str(SR), out], input=z.astype(np.float32).tobytes(), check=True)
r = subprocess.run(['ffmpeg', '-hide_banner', '-i', out, '-af', 'ebur128=peak=true', '-f', 'null', '-'], capture_output=True, text=True).stderr; print(' '.join(l.strip() for l in r[-420:].splitlines() if 'I:' in l or 'Peak:' in l))
