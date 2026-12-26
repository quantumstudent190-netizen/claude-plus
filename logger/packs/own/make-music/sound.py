"""python sound.py measure SONG...      tempo, the drop, how steady the beat is, how quiet the breath before the drop is
python sound.py level FILE.wav      to -14 LUFS
SONG may be file.wav@104: the BPM that was ordered, for soft songs. Needs numpy and ffmpeg"""
import re, subprocess, sys
from pathlib import Path
try: import numpy as np
except ImportError: sys.exit("numpy is missing: pip install numpy")
SR = 48000
def read(p): return np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", str(p), "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout, np.float32).reshape(-1, 2).astype(np.float64)
def measure(x, order=None):   # order = the BPM asked for: soft songs without drums are easily read 1.5 times too fast
    m, hop, n = x.mean(1), 480, 2048; f = np.lib.stride_tricks.sliding_window_view(np.pad(m, (n // 2, n)), n)[::hop] * np.hanning(n); mag = np.log1p(60 * np.abs(np.fft.rfft(f, axis=1))); on = np.maximum(0, np.diff(mag, axis=0, prepend=mag[:1])).sum(1); on -= np.convolve(on, np.ones(60) / 60, "same"); on = np.maximum(on, 0); fps = SR / hop
    best = max((float(np.abs(np.sum(on * np.exp(-2j * np.pi * np.arange(len(on)) / fps * bpm / 60)))) * np.exp(-.5 * (np.log2(bpm / (order or 125)) / (.12 if order else .35)) ** 2), bpm) for bpm in np.arange(90, 176, .05)); bpm = best[1]; ph = np.sum(on * np.exp(-2j * np.pi * np.arange(len(on)) / fps * bpm / 60)); first = (-np.angle(ph) / 2 / np.pi) % 1 * 60 / bpm; steady = abs(ph) / on.sum()
    e = np.sqrt(np.convolve((x ** 2).mean(1), np.ones(SR // 5) / (SR // 5), "same"))[::480]; db = 20 * np.log10(e + 1e-6); beat = 60 / bpm; grid = np.arange(first, len(m) / SR - 4, beat); grid = grid[(grid > 3) & (grid < len(m) / SR * .62)]
    def jump(t): i = int(t * 100); s = int(beat * 100); return db[i + 12:i + 4 * s].mean() - db[max(0, i - 4 * s):max(1, i - 12)].mean() + .35 * (db[i + 12:i + 4 * s].mean() - db[max(0, i - s):max(1, i - 12)].mean())
    drop = max(grid, key=jump)   # which beat; hi-hats between the beats can shift the grid, so the exact moment is where the bass comes in
    sp = np.fft.rfft(m); sp[np.fft.rfftfreq(len(m), 1 / SR) > 160] = 0; low = np.fft.irfft(sp, len(m)) ** 2; w = SR // 200; low = np.add.reduceat(low, np.arange(0, len(low) - w, w)); c = np.concatenate([[0], np.cumsum(low)]); lo, hi = int((drop - .8 * beat) * 200), int((drop + .8 * beat) * 200); s = int(beat * 200)
    rise = lambda q: np.log((c[min(q + s // 4, len(c) - 1)] - c[q]) / (s // 4) + 1e-7) - np.log((c[q] - c[max(0, q - s)]) / s + 1e-7)
    drop = max(range(max(lo, s), hi), key=rise) / 200 + .025; i = int(drop * 100); return dict(bpm=round(float(bpm), 2), drop=round(float(drop), 3), jump=round(float(jump(drop)), 1), steady=round(float(steady), 2), before=round(float(db[max(0, i - int(beat * 100)):i - 8].min()), 1), after=round(float(db[i + 12:i + 300].mean()), 1), length=round(len(m) / SR, 1))
def level(out, goal=-14):   # loudnorm in one pass can miss by 1 LU: measure, then turn the whole file up or down by the rest (never over -1.5 dB peak)
    log = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(out), "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True, check=True).stderr.split("Summary:")[1]; loud, peak = (float(re.search(k + r":\s+(-?[\d.]+)", log)[1]) for k in ("I", "Peak")); gain = min(goal - loud, -1.5 - peak); new = out.with_name(out.stem + "-level.wav")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(out), "-af", f"volume={gain:.2f}dB", "-c:a", "pcm_s24le", str(new)], check=True); new.replace(out); print(f"loudness {loud} -> {loud + gain:.1f} LUFS")
if __name__ == "__main__":
    if len(sys.argv) < 3: sys.exit(__doc__)
    if sys.argv[1] == "measure":
        for p in sys.argv[2:]: p, _, bpm = p.partition('@'); print(Path(p).name, measure(read(p), float(bpm) if bpm else None), flush=True)
    elif sys.argv[1] == "level": level(Path(sys.argv[2]))
    else: sys.exit(__doc__)
