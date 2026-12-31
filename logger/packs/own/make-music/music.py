"""Makes songs with ACE Music v1 Flash (full quality) on free private Kaggle notebooks with 2 graphics cards.
  python music.py make NAME songs.json     THE STANDARD WAY: sends, waits, fetches, finishes, measures. About 3 minutes to start, then 70 s per song of 60 s, two at a time
  python music.py finish FILE...           cuts a song that ended and began again, softens a sudden end, sets the loudness for video: FILE-final.wav and .mp3
  python music.py online NAME songs.json [SONG]   spare: the makers' free online copy, about 3 songs a day; they can see the text: ask the user first
songs.json: [{"name", "description", "lyrics" (optional: sections in tags), "duration" (seconds), "seeds": [1, 2], "abc": true (writes a score first)}]
Results: ~/Music/claude-plus/NAME. How to write a good song: skill make-music.
License of the model: songs may be used, also in ads; the maker itself may not be offered as a music service."""
import json, os, re, subprocess, sys, time
from pathlib import Path
sys.path.append(str(Path.home() / ".claude-plus/hooks"))
try: from say import T      # the person's language (hooks/say.py)
except ImportError: T = lambda text, *x: re.sub(r"\{(\d)\}", lambda m: str(x[int(m[1])]), text)
sys.stdout.reconfigure(encoding="utf8", errors="replace")
OUT = Path.home() / "Music/claude-plus"; USER = ""
def user():
    """the Kaggle name of the person who is signed in"""
    import re, shutil
    if os.environ.get("KAGGLE_USERNAME"): return os.environ["KAGGLE_USERNAME"]
    if not shutil.which("kaggle"): sys.exit(T("The kaggle program is missing: pip install kaggle"))
    m = re.search(r"username: *(\S+)", sh("kaggle", "config", "view").stdout)
    if not m or m[1] == "None": sys.exit(T("Not signed in to Kaggle yet: run  kaggle auth login  once (a free account is enough)."))
    return m[1]
RUN = r'''import json, threading, queue, sys, base64, os, subprocess, time, tarfile, hashlib, urllib.request as u, urllib.error
SONGS = json.loads(%r); OUT = "/kaggle/working"; T0 = time.time(); os.makedirs("/tmp/a", exist_ok=True)
def say(*a): print(f"[{time.time() - T0:.0f}s]", *a, flush=True)
def get(url, to, sha):
    h = hashlib.sha256(); r = u.urlopen(u.Request(url, headers={"User-Agent": "get"}), timeout=120)
    with open(to, "wb") as f:
        while b := r.read(1 << 22): f.write(b); h.update(b)
    if h.hexdigest() != sha: raise SystemExit(f"STOPPED: {to} arrived damaged")
    say("have", to, os.path.getsize(to) >> 20, "MB, sha256 right")
PACK, FILE = "audio-v0.9.9-bin-ubuntu-x64-cuda12.8-colab.tar.gz", "ace-music-v1-flash-f16.gguf"
a = next(a for a in json.load(u.urlopen("https://api.github.com/repos/0xShug0/audio.cpp/releases/tags/v0.9.9"))["assets"] if a["name"] == PACK)
get(a["browser_download_url"], "/tmp/a.tgz", a["digest"].removeprefix("sha256:")); tarfile.open("/tmp/a.tgz").extractall("/tmp/a", filter="data")
R = "audio-cpp/ACE-Music-V1-Flash-GGUF"; m = next(x for x in json.load(u.urlopen(f"https://huggingface.co/api/models/{R}/tree/main")) if x["path"] == FILE)
get(f"https://huggingface.co/{R}/resolve/main/{m['path']}", "/tmp/m.gguf", m["lfs"]["oid"])
exe = next(os.path.join(d, "audiocpp_server") for d, _, n in os.walk("/tmp/a") if "audiocpp_server" in n); os.chmod(exe, 0o755); here = os.path.dirname(exe); cores = os.cpu_count()
cards = subprocess.run("nvidia-smi -L", shell=True, text=True, capture_output=True).stdout.count("GPU "); say(cores, "cores,", cards, "graphics cards")
if not cards: raise SystemExit("STOPPED: Kaggle gave no graphics card")
todo = queue.Queue(); made = []; want = 0
for s in SONGS:
    for seed in s.get("seeds", [1]): todo.put((s, seed)); want += 1
env = dict(os.environ); lacks = sorted({l.split()[0] for l in subprocess.run(["ldd", exe], text=True, capture_output=True).stdout.splitlines() if "not found" in l})
if lacks:   # Kaggle's own CUDA files have another version: NVIDIA's free packages beside them
    say("fetching", lacks); subprocess.run([sys.executable, "-m", "pip", "install", "-q", "--no-deps", "--target", "/tmp/cu", *("nvidia-" + p + "-cu12" for p in ("cublas", "cuda-runtime", "cufft", "curand", "cuda-nvrtc"))], check=True)
    env["LD_LIBRARY_PATH"] = ":".join(sorted({d for d, _, n in os.walk("/tmp/cu") if any(".so" in x for x in n)}) + [env.get("LD_LIBRARY_PATH", "")])
    lacks = [l for l in subprocess.run(["ldd", exe], text=True, capture_output=True, env=env).stdout.splitlines() if "not found" in l]
    if lacks: raise SystemExit(f"STOPPED: still missing {lacks}")
def ask(port, path, body=None, limit=10800):
    try: return json.load(u.urlopen(u.Request(f"http://127.0.0.1:{port}{path}", json.dumps(body).encode() if body else None, {"Content-Type": "application/json"}), timeout=limit))
    except urllib.error.HTTPError as e: raise RuntimeError(f"{e.code}: {e.read()[:900]}")
def sound(x):   # the wav inside an answer, whatever its field is called
    if isinstance(x, str): return base64.b64decode(x.split(",")[-1]) if x.startswith(("UklGR", "data:audio")) else None
    return next((w for v in (x.values() if isinstance(x, dict) else x if isinstance(x, list) else ()) if (w := sound(v))), None)
def shape(x): return {k: shape(v) for k, v in x.items()} if isinstance(x, dict) else [shape(v) for v in x[:2]] if isinstance(x, list) else str(x)[:60]
def work(card):
    port = 8100 + card; t = time.time(); conf = f"/tmp/{port}.json"; log = f"{OUT}/card{card}.log"
    json.dump({"host": "127.0.0.1", "port": port, "backend": "cuda", "device": card, "threads": max(1, cores // cards), "models": [{"id": "ace", "family": "ace_music", "path": "/tmp/m.gguf", "task": "gen", "mode": "offline", "session_options": {"ace_music.perf_mode": "cuda_perf"}}]}, open(conf, "w"))
    p = subprocess.Popen([exe, "--config", conf, "--log"], stdout=open(log, "w"), stderr=subprocess.STDOUT, cwd=here, env=env)
    while True:
        try: ask(port, "/health", limit=5); break
        except Exception:
            if p.poll() is not None or time.time() - t > 600: say(f"FAILED: card {card} did not start:", open(log).read()[-2500:]); p.kill(); return
            time.sleep(1)
    say(f"card {card} ready in {time.time() - t:.0f}s")
    while True:
        try: s, seed = todo.get_nowait()
        except queue.Empty: p.kill(); return
        name = f"{s['name']}-{seed}"; w = f"/tmp/{name}.wav"; t = time.time(); o = {"duration_sec": s.get("duration", 60), "seed": seed, **({"lyrics": s["lyrics"]} if s.get("lyrics") else {}), **({"generate_score": True} if s.get("abc") else {})}
        try:
            r = ask(port, "/v1/tasks/run", {"model": "ace", "request": {"text": s["description"], "seed": seed, "options": o}}); took = time.time() - t; wav = sound(r)
            if not wav: raise RuntimeError(f"no sound in the answer: {shape(r)}")
            open(w, "wb").write(wav); subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", w, f"{OUT}/{name}.flac"], check=True); made.append(name); say(f"{name} made in {took:.0f}s for {o['duration_sec']}s of music, card {card}")
        except Exception as e: say(f"{name} FAILED after {time.time() - t:.0f}s: {e}", open(log).read()[-1200:])
crew = [threading.Thread(target=work, args=(i,)) for i in range(cards)]; [x.start() for x in crew]; [x.join() for x in crew]
print("SONGS MADE", len(made), "of", want, flush=True); raise SystemExit(0 if len(made) == want else 1)
'''
def sh(*a): return subprocess.run(a, text=True, capture_output=True, encoding="utf8", errors="replace")
def push(name, songs):
    songs = json.loads(Path(songs).read_text(encoding="utf8"))
    for s in songs:
        if not s.get("name") or not s.get("description"): sys.exit(T("STOPPED: every song needs a name and a description"))
        if len(s["description"] + s.get("lyrics", "")) > 4096: sys.exit(T("STOPPED: {0}: description and lyrics are over 4096 letters", s['name']))
    set_aside(OUT / name)
    k = OUT / name / "sent"; k.mkdir(parents=True, exist_ok=True); (k / "run.py").write_text(RUN.replace("%r", repr(json.dumps(songs)), 1), encoding="utf8"); compile((k / "run.py").read_text(encoding="utf8"), "run.py", "exec")
    (k / "kernel-metadata.json").write_text(json.dumps({"id": f"{USER}/music-{name}", "title": f"music-{name}", "code_file": "run.py", "language": "python", "kernel_type": "script", "is_private": True, "enable_gpu": True, "enable_internet": True}))
    for _ in range(60):   # both graphics places taken: again every minute, an hour at most
        r = sh("kaggle", "kernels", "push", "-p", str(k), "--accelerator", "NvidiaTeslaT4"); said = r.stdout + r.stderr
        if "successfully" in said: print("sent", name, flush=True); return
        if "aximum" not in said: break
        time.sleep(60)
    sys.exit((T("STOPPED, Kaggle did not take it:") + " ") + said[-600:])
def set_aside(o, stays=None):
    """songs of an earlier run under this name go into a folder of their own: they never pass for new ones, and none is lost"""
    old = [f for f in o.glob("*") if f.is_file() and not (stays and stays.exists() and f.samefile(stays))]
    if old:
        to = o / time.strftime("before-%Y%m%d-%H%M%S"); to.mkdir(exist_ok=True)
        for f in old: f.replace(to / f.name)
def wait(name):
    lost = 0
    while True:
        s = sh("kaggle", "kernels", "status", f"{USER}/music-{name}"); t = (s.stdout + s.stderr).lower(); print(t.strip()[-120:], flush=True)
        if any(w in t for w in ("complete", "error\"", "status.error", "cancel")): break
        lost = 0 if "has status" in t else lost + 1
        if lost == 15: sys.exit(T("LOST: no answer from Kaggle for 15 minutes"))
        time.sleep(45)
    o = OUT / name; o.mkdir(parents=True, exist_ok=True); r = sh("kaggle", "kernels", "output", f"{USER}/music-{name}", "-p", str(o)); print(r.stdout[-400:], r.stderr[-300:])
    made = sorted(o.glob("*.flac")); print("songs:", [p.name for p in made] or "NONE", flush=True)
    for l in json.loads(next(o.glob("music-*.log")).read_text(encoding="utf8")) if list(o.glob("music-*.log")) else []:
        if any(w in l["data"] for w in (" made in ", "FAILED", "STOPPED", "Error", "SONGS MADE")): print(l["data"].strip()[:400], flush=True)
    finish(made); return bool(made) and "error" not in t
def make(name, songs):
    if not name.replace("-", "").isalnum(): sys.exit(T("STOPPED: NAME may hold letters, numbers and - only"))
    push(name, songs); time.sleep(20); sys.exit(0 if wait(name) else 1)
def ending(level, step=.1):
    """level = loudness in dB per step. Where the song really ends: (seconds, why). A song that ended early starts again and is cut: the first silence in the last fifth is the end (an earlier one is a planned breath)."""
    top = sorted(level)[int(len(level) * .9)]; n = len(level); end = n
    while end > 1 and level[end - 1] < top - 35: end -= 1        # silence at the very end is fine
    for i in range(n * 4 // 5, end - 1):
        if max(level[i], level[i + 1]) < top - 28:
            while i > 0 and level[i - 1] < top - 28: i -= 1
            return (i * step + .15, "ended, then began again")
    return (end * step, "ends by itself") if end < n else (n * step, "cut while playing")
def finish(files):
    import math, array
    for f in map(Path, files):
        raw = array.array("f", subprocess.run(["ffmpeg", "-v", "error", "-i", str(f), "-ac", "1", "-ar", "8000", "-f", "f32le", "-"], capture_output=True, check=True).stdout)
        level = [10 * math.log10(sum(x * x for x in raw[i:i + 800]) / 800 + 1e-9) for i in range(0, len(raw) - 799, 800)]; end, why = ending(level); fade = 1.8 if why == "cut while playing" else .12
        cut = f"atrim=0:{end:.2f},afade=t=out:st={end - fade:.2f}:d={fade}:curve=qsin"; loud = "loudnorm=I=-14:TP=-1.5:LRA=11"
        m = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(f), "-af", f"{cut},{loud}:print_format=json", "-f", "null", "-"], capture_output=True, text=True).stderr; m = json.loads(m[m.rindex("{"):m.rindex("}") + 1])
        loud += f":measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}"
        for ext, codec in ((".wav", ["-c:a", "pcm_s24le"]), (".mp3", ["-b:a", "320k"])): subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(f), "-af", f"{cut},{loud}", "-ar", "48000", *codec, "-metadata", "comment=AI-made music (ACE Music v1 Flash)", str(f.with_name(f.stem + "-final" + ext))], check=True)
        m = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(f.with_name(f.stem + "-final.mp3")), "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr; m = m[m.rindex("Summary:"):].split()
        print(T("{0}: {1}; {2}s -> {3}s, {4} LUFS, peak {5} dB", f.name, why, format(len(raw) / 8000, '.1f'), format(end, '.1f'), m[m.index('I:') + 1], m[m.index('Peak:') + 1]), flush=True)
def online(name, songs, only=None):
    import urllib.request as u
    base = "https://ace-music-ace-music-v1-flash.hf.space/gradio_api"; o = OUT / name; o.mkdir(parents=True, exist_ok=True); bad = 0
    todo = json.loads(Path(songs).read_text(encoding="utf8"))
    if not only: set_aside(o, Path(songs))
    for s in todo:
        if only and s["name"] != only: continue
        for seed in s.get("seeds", [1]):
            t = time.time(); to = f"{s['name']}-{seed}"
            try:
                q = u.Request(base + "/call/compose", json.dumps({"data": [s["description"], s.get("lyrics", ""), s.get("duration", 60), seed, bool(s.get("abc")), ""]}).encode(), {"Content-Type": "application/json"})
                eid = json.load(u.urlopen(q, timeout=60))["event_id"]; kind = data = ""
                for line in u.urlopen(f"{base}/call/compose/{eid}", timeout=600):
                    line = line.decode("utf8").strip()
                    if line.startswith("event:"): kind = line[6:].strip()
                    elif line.startswith("data:") and kind in ("complete", "error"): data = line[5:].strip(); break
                if kind != "complete": raise RuntimeError(f"{kind or 'no answer'}: {data[:300]}")
                r = json.loads(data)[0]; url = r.get("flac_url") or r.get("mp3_url"); url = url and (base.removesuffix("/gradio_api") + url if url.startswith("/") else url)
                if not url: raise RuntimeError(f"no song in the answer: {data[:300]}")
                p = o / (to + (Path(url.split("?")[0]).suffix or ".wav")); p.write_bytes(u.urlopen(url, timeout=120).read()); print(T("{0}: made in {1}s, {2} KB", p.name, format(time.time() - t, '.0f'), p.stat().st_size // 1024), flush=True); finish([p])
            except Exception as e: bad += 1; print(T("{0}: FAILED after {1}s: {2}", to, format(time.time() - t, '.0f'), e), flush=True)
    sys.exit(bool(bad))
if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] in (["make"], ["wait"]): USER = user()
    if a and not __import__("shutil").which("ffmpeg"): sys.exit(T("ffmpeg is missing: winget install Gyan.FFmpeg"))
    if len(a) == 3 and a[0] == "make": make(a[1], a[2])
    elif len(a) in (3, 4) and a[0] == "online": online(*a[1:])
    elif len(a) > 1 and a[0] == "finish": finish(a[1:])
    elif len(a) == 2 and a[0] == "wait": sys.exit(0 if wait(a[1]) else 1)
    else: sys.exit(__doc__)
