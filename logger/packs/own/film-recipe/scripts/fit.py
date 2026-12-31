"""python fit.py SONG@BPM OUT.wav FILM_DROP FILM_LENGTH [MOMENT|0 [KEEP]]   makes a song fit a film (seconds). The film moves at the song's tempo:
one number, `BPM` in src/core.js; run this in the film's folder and it is read there. The song's speed becomes exactly that, whole bars are repeated or left out before and after the big moment where both sides sound most alike,
MOMENT = which comeback, in seconds at that speed as this program lists them (0 = the strongest);
KEEP = seconds after the big moment that stay as they are (a second stop and hit that shall land on the end card);
so that the big moment lies on FILM_DROP and the song's own last chord ends the film. Then
python fit.py mix SONG.wav SOUNDS.wav MIX.wav   lays the film's sounds over it, at the loudness the owner approved on 2026-12-30: one and a half times the song; the song dips under each, and
python fit.py finish MIX.wav OUT.wav   sets the finished sound to -14 LUFS"""
import os, re, subprocess, sys
import numpy as np
SR, HOP, BPM = 48000, 480, 0      # BPM: the film's, set in ordered()
def read(p, *af): return np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", str(p), *(("-af", ",".join(af)) if af else ()), "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout, np.float32).reshape(-1, 2).astype(float)
def music(p, *af): x = read(p, *af); heard = np.where(np.abs(x).max(1) > 1e-3)[0]; return x[:heard[-1] + 1] if len(heard) else x[:0]      # silence at the end is no music
def spectrum(m, n=2048): p = np.pad(m, (n // 2, n)); w = np.hanning(n); return np.array([np.abs(np.fft.rfft(p[i:i + n] * w)) for i in range(0, len(m), HOP)])
def onsets(s): s = np.log1p(60 * s); o = np.maximum(0, np.diff(s, axis=0, prepend=s[:1])).sum(1); return np.maximum(o - np.convolve(o, np.ones(60) / 60, "same"), 0)
def beat_power(o, bpm): t = np.arange(len(o)) * HOP / SR; return abs(np.sum(o * np.exp(-2j * np.pi * t * bpm / 60))) / (o.sum() + 1e-9)
def ordered(song):
    """SONG@BPM: the speed you ordered. A program cannot tell it from the sound alone (a swinging 80 looks like a 120), so it is said, never guessed"""
    global BPM; name, _, b = song.rpartition("@")
    if not name or not re.fullmatch(r"\d{2,3}(\.\d+)?", b): sys.exit("REFUSED: say the speed you ordered: SONG@BPM, for example song.wav@150")
    film = re.search(r"\bBPM = (\d+(?:\.\d+)?)", open("src/core.js", encoding="utf-8").read()) if os.path.isfile("src/core.js") else None; BPM = float(film[1] if film else b)
    if not film: print(f"no src/core.js here: the film is taken to move at {BPM:g} beats a minute too")
    if not 40 <= BPM <= 240: sys.exit(f"REFUSED: {BPM:g} beats a minute is no speed for a film (40 to 240).")
    if not BPM * .95 <= float(b) <= BPM * 1.05: sys.exit(f"REFUSED: a song of {b} beats a minute does not fit a film of {BPM:g}. The picture follows the song: write BPM = {b} into src/core.js and run this again.")
    return name, float(b)
def speed(o, near):
    """the exact beats a minute, up to 4 % beside the ordered speed; whole and half beats are counted together, so off-beat music is read right"""
    c = np.arange(near * .96, near * 1.04, .02); s = [beat_power(o, b) + beat_power(o, 2 * b) for b in c]; i = int(np.argmax(s)); return float(c[i]), float(s[i])
def loud(x, t, d): a = x[max(0, int(t * SR)):int((t + d) * SR)]; return 20 * np.log10(np.sqrt((a ** 2).mean()) + 1e-6)
def big_moments(x, near=None):
    """(rise in dB, second) of every comeback after a quiet second, strongest first; near = only there, to the exact hundredth"""
    t = np.arange(2, len(x) / SR - 2.1, .01); c = np.concatenate([[0], np.cumsum((x ** 2).mean(1))]); e = lambda a, d: 10 * np.log10((c[((a + d) * SR).astype(int)] - c[(a * SR).astype(int)]) / d / SR + 1e-7)
    short = e(t, .08) - e(t - .08, .08); rise = e(t, 2.) - e(t - 1, 1.) + .5 * short
    if near: return [(0, float(t[int(np.argmax(np.where(abs(t - near) < .3, short, -99)))]))]
    got = []
    for i in np.argsort(-rise):
        if all(abs(t[i] - s) > 2 for _, s in got): got.append((round(float(rise[i]), 1), round(float(t[i]), 2)))
        if len(got) == 4: return got
    return got
def join(x, s, a, z, bars):
    """bars > 0: that many bars go, bars < 0: they come twice; the jump lies between a and z seconds, where 2 beats on both sides are most alike"""
    if not bars: return x, 1.
    B, g = round(SR * 60 / BPM), round(bars * 4 * SR * 60 / BPM); f = np.log1p(20 * s[:, :400]); f = f - f.mean(1, keepdims=True); k = 2 * B // HOP; best = (-9, 0)
    for i in range(int(a * SR) // HOP, int(z * SR) // HOP - max(0, g // HOP), 2):
        j = i + g // HOP
        if i - k // 2 < 0 or j - k // 2 < 0 or max(i, j) + k // 2 > len(f): continue
        p, q = f[i - k // 2:i + k // 2].ravel(), f[j - k // 2:j + k // 2].ravel(); best = max(best, (float(p @ q / (np.linalg.norm(p) * np.linalg.norm(q) + 1e-9)), i))
    if best[0] < 0: raise SystemExit(f"no place for {bars} bars between {a:.1f} and {z:.1f} s")
    i, n = best[1] * HOP, SR // 25; w = np.sin(np.linspace(0, np.pi / 2, n))[:, None]
    return np.concatenate([x[:i], x[i:i + n] * w[::-1] + x[i + g:i + g + n] * w, x[i + g + n:]]), best[0]
def bars_for(have, want, end=False): q = (have - want) / (4 * 60 / BPM); return int(np.ceil(q - .05) if end else np.floor(q + .01))   # the end: the last chord rings out inside the film; the front: rather a little too much
def finish(src, out):
    """the finished mix at -14 LUFS, peaks under -1 dB: louder in small steps through a limiter until it is right"""
    ask = lambda p: float(subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", p, "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True, encoding="utf8").stderr.split("Summary:")[1].split("I:")[1].split("LUFS")[0]); gain = -14 - ask(src)
    for _ in range(6):
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-af", f"volume={gain:.2f}dB,aresample=192000,alimiter=limit=0.8:attack=3:release=80:level=disabled,aresample={SR}", "-c:a", "pcm_s24le", out], check=True); now = ask(out)
        if abs(now + 14) < .15: break
        gain += -14 - now
    print(f"{out}: {now} LUFS")
def mix(song, sounds, out):
    """song and sounds each at their own level (the mean of their loudest hundredth), then the song dips 3 to 5 dB under every sound"""
    loudest = lambda v: float(np.sqrt(np.mean(np.sort((v ** 2).mean(1)[::50])[-max(1, len(v) // 100 // 50):]))) if len(v) else 0
    a, b = loudest(read(song)), loudest(read(sounds))
    if not a or not b: sys.exit(f"REFUSED: there is no sound in {song if not a else sounds}")
    f = f"[0]volume={.16 / a:.6f}[m];[1]volume={.24 / b:.6f},asplit[a][k];[m][k]sidechaincompress=threshold=0.02:ratio=8:attack=5:release=120:mix=0.45[s];[s][a]amix=inputs=2:duration=shortest:normalize=0"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", song, "-i", sounds, "-filter_complex", f, "-c:a", "pcm_f32le", out], check=True); print(f"song at .16, sounds at .24 (they were {a:.2f} and {b:.2f}): {out}")


if __name__ == "__main__":
    if sys.argv[1] == "mix": mix(*sys.argv[2:5]); raise SystemExit
    if sys.argv[1] == "finish": finish(*sys.argv[2:4]); raise SystemExit
    (song, near), out, drop, length = ordered(sys.argv[1]), sys.argv[2], float(sys.argv[3]), float(sys.argv[4]); given = float(sys.argv[5]) if len(sys.argv) > 5 else 0; keep = float(sys.argv[6]) if len(sys.argv) > 6 else 3.9
    x = music(song)
    if len(x) < 12 * SR: sys.exit(f"REFUSED: only {len(x) / SR:.1f} s of music in {song}; 12 s is the least.")
    v, sure = speed(onsets(spectrum(x.mean(1))), near); x = music(song, f"atempo={BPM / v:.6f}") if abs(v / BPM - 1) > .0005 else x
    found = big_moments(x); d = big_moments(x, given)[0][1] if given else found[0][1]; print(f"comebacks (dB, second at {BPM:g} BPM):", found)
    print(f"speed {v:.2f} (sureness {sure:.2f}), big moment at {d:.2f} s of {len(x) / SR:.2f} s; before it {loud(x, d - 1, .9):.0f} dB, after it {loud(x, d, 2):.0f} dB")
    front, back = x[:int(d * SR)], x[int(d * SR):]
    n = bars_for(len(back) / SR, length - drop, True); sb = spectrum(back.mean(1)); back, like = join(back, sb, keep, len(back) / SR - 2.2, n); print(f"after it: {n} bars out, likeness {like:.2f}")
    n = bars_for(len(front) / SR, drop); sf = spectrum(front.mean(1)); front, like = join(front, sf, 2.1, len(front) / SR - 4, n); print(f"before it: {n} bars out, likeness {like:.2f}")
    front = front[len(front) - int(drop * SR):]; k = SR // 50; front[:k] *= np.linspace(0, 1, k)[:, None]
    if (gap := length - drop - len(back) / SR) > .4:   # the last chord rings out into the free time, like in a room
        r = np.random.default_rng(1); m = int(gap * SR); room = r.standard_normal((m, 2)) * np.exp(-np.arange(m) / SR * 4.5 / gap)[:, None]; last = back[-SR // 2:]; size = 2 * SR + m; size = 1 << size.bit_length()
        wet = np.fft.irfft(np.fft.rfft(last, size, axis=0) * np.fft.rfft(room, size, axis=0), size, axis=0)[:SR // 2 + m]; wet = np.fft.irfft(np.fft.rfft(wet, axis=0) / (1 + (np.fft.rfftfreq(len(wet), 1 / SR) / 2500) ** 2)[:, None], len(wet), axis=0)
        wet *= .5 * np.sqrt((last ** 2).mean() / max((wet[SR // 4:SR // 2] ** 2).mean(), 1e-12)) * np.clip(np.arange(len(wet)) / (SR // 4), 0, 1)[:, None] * np.clip((len(wet) - np.arange(len(wet))) / (SR // 4), 0, 1)[:, None]; back = np.concatenate([back, np.zeros((m, 2))]); back[-len(wet):] += wet
    y = np.concatenate([front, back]); over = len(y) / SR - length; print(f"song ends {over:+.2f} s after the film's end"); y = y[:int((length + .5) * SR)]
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-", "-c:a", "pcm_s24le", out], input=y.astype(np.float32).tobytes(), check=True)
