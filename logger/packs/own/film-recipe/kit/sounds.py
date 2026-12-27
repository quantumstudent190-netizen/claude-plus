"""Small sounds made in code, and the mix with the song. 120 BPM. Loudness at the end: fit.py finish"""
import subprocess
import numpy as np
SR, BEAT = 48000, .5
rng = np.random.default_rng(31); T = lambda d: np.arange(int(d * SR)) / SR
KEY = 220.0                                                  # A; the song's key goes here
def noise(d, lo, hi):
    n = int(d * SR); s = np.fft.rfft(rng.standard_normal(n)); f = np.fft.rfftfreq(n, 1 / SR); s *= 1 / (1 + (lo / np.maximum(f, 1)) ** 4) / (1 + (f / hi) ** 4); x = np.fft.irfft(s, n); return x / np.abs(x).max()
def env(t, a, k): return np.minimum(1, t / a) * np.exp(-t * k)
def click(): t = T(.06); return noise(.06, 1500, 7000) * env(t, .0005, 90) * .5 + np.sin(2 * np.pi * 1900 * t) * env(t, .0005, 120) * .3
def key(i): t = T(.07); return noise(.07, 700 + 90 * (i % 4), 5200) * env(t, .0006, 75) * .45 + np.sin(2 * np.pi * (240 + 15 * (i % 3)) * t) * env(t, .001, 60) * .3
def thud(f=52, d=.7, hard=1): t = T(d); return np.sin(2 * np.pi * (f * t + 1.6 * f * (1 - np.exp(-t * 28)) / 28)) * env(t, .002, 6.5) + noise(d, 60, 2600) * env(t, .0008, 38) * .45 * hard
def bell(semi, d=.9): t = T(d); f = KEY * 4 * 2 ** (semi / 12); return sum(a * np.sin(2 * np.pi * f * p * t) * np.exp(-t * 5 * p ** .7) for p, a in ((1, 1), (2.76, .3), (5.4, .1))) * np.minimum(1, t / .002)
def pluck(semi, d=.5): t = T(d); f = KEY * 2 * 2 ** (semi / 12); return sum(np.sin(2 * np.pi * f * p * t) / p ** 1.5 * np.exp(-t * (7 + 3 * p)) for p in range(1, 7)) * np.minimum(1, t / .002)
def boing(): t = T(.6); return np.sin(2 * np.pi * (170 * t + 9 * np.sin(2 * np.pi * 8 * t) * np.exp(-t * 5) / 2)) * env(t, .003, 7)
def whoosh(d, f=900): t = T(d); return noise(d, f * .5, f * 2.2) * np.sin(np.pi * t / d) ** 2
def step(i): t = T(.09); return noise(.09, 150, 1300 + 200 * (i % 2)) * env(t, .001, 50)
def knock(): t = T(.22); return (np.sin(2 * np.pi * 185 * t) + .5 * np.sin(2 * np.pi * 410 * t)) * env(t, .001, 26) + noise(.22, 200, 2500) * env(t, .0006, 70) * .5
def tick(i): t = T(.04); return np.sin(2 * np.pi * (2100 if i % 2 else 1700) * t) * env(t, .0004, 140)
def back(d): return whoosh(d, 1500)[::-1] * np.linspace(.3, 1, int(d * SR)) 
def steps(at, a, z, n, pan0, pan1, g=.15):
    for i in range(n): k = i / n; at(a + (z - a) * k, step(i), g, pan0 + (pan1 - pan0) * k)
def mix(cues, beats, out, song="none", song_drop=0, drop=0, hush=()):
    """cues: [film beat, sound, loudness, left -1 to right 1]. The song's drop (seconds in the song) lands on film beat drop. hush: [from beat, to beat, how loud the song stays]"""
    n = int(beats * BEAT * SR); fx = np.zeros((n, 2))
    for b, s, g, p in cues:
        i = int(b * BEAT * SR); m = min(len(s), n - i); a = (p + 1) * np.pi / 4
        if i < 0 or m <= 0: raise SystemExit(f"a sound outside the film: beat {b}")
        fx[i:i + m] += (s[:m] * g)[:, None] * np.array([np.cos(a), np.sin(a)]) * 1.2
    mixd = fx.copy()
    if song != "none":
        x = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", song, "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout, np.float32).reshape(-1, 2).astype(float); x *= .16 / np.sqrt((x ** 2).mean())
        lag = int((song_drop - drop * BEAT) * SR); y = np.zeros((n, 2)); a, z = max(0, -lag), min(n, len(x) - lag); y[a:z] = x[a + lag:z + lag]; print("song starts", round(a / SR, 2), "ends", round(z / SR, 2), "film", n / SR)
        e = np.sqrt(np.convolve((fx ** 2).mean(1), np.ones(SR // 12) / (SR // 12), "same")); y *= (1 / (1 + 2.2 * e / .2))[:, None]        # the song steps back a little under the big sounds
        g = np.ones(n); b = np.arange(n) / SR / BEAT
        for lo, hi, v in hush: g = np.minimum(g, 1 - (1 - v) * np.clip(np.minimum((b - lo) * 8, (hi - b) * 4), 0, 1))
        y *= g[:, None]; f = SR // 50; y[:f] *= np.linspace(0, 1, f)[:, None]; y[-SR // 2:] *= np.linspace(1, 0, SR // 2)[:, None] ** 2; mixd += y
    mixd *= .85 / np.abs(mixd).max(); mixd[-480:] *= np.linspace(1, 0, 480)[:, None]
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-", "-c:a", "pcm_s24le", out], input=mixd.astype(np.float32).tobytes(), check=True); print(len(cues), "sounds", round(n / SR, 1), "s")
