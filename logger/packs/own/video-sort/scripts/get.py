"""Everything a video says, shows in letters and links to, as text. No picture is looked at by Claude.
python get.py OUTDIR LINK_OR_FILE...   -> OUTDIR/ID/notes.txt for each one; finished ones are skipped
"""
import cv2, difflib, json, os, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import parse_qs, urlsplit
QUIET = {"creationflags": getattr(subprocess, "CREATE_NO_WINDOW", 0), "stdin": subprocess.DEVNULL}
def run(*a, limit=600):
    """A program that hangs is ended with its children and counts as failed."""
    p = subprocess.Popen(a, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf8", errors="replace", env={**os.environ, "PYTHONUTF8": "1"}, **QUIET)
    try: out, err = p.communicate(timeout=limit)
    except subprocess.TimeoutExpired:
        if os.name == "nt": subprocess.run(["taskkill", "/F", "/T", "/PID", str(p.pid)], capture_output=True, **QUIET)
        else: p.kill()
        out, err = "", f"stopped after {limit} s"
    return subprocess.CompletedProcess(a, p.returncode or (1 if err.startswith("stopped after") else 0), out, err)

def name(src):
    if Path(src).is_file(): return Path(src).stem
    u = urlsplit(src); last = (parse_qs(u.query).get("v") or [x for x in u.path.split("/") if x][-1:] or ["video"])[0]
    return re.sub(r"[^\w-]", "_", last)

def facts(src):
    if Path(src).is_file(): return {}
    r = run(sys.executable, "-m", "yt_dlp", "--skip-download", "--ignore-no-formats-error", "--no-playlist", "-J", src)
    try: return json.loads(r.stdout) or {"error": "no caption: empty answer"}
    except ValueError: return {"error": "no caption: " + r.stderr.strip()[-300:]}

def letters(folder, reader):
    """Words shown on the pictures, once each, with the second they first appear."""
    times = {}
    try:
        f = json.loads((folder / "frames.json").read_text(encoding="utf8"))
        for x in f if isinstance(f, list) else f.get("frames", []):
            times[Path(str(x.get("file") or x.get("name") or x.get("path"))).name] = x.get("timestamp", x.get("time", x.get("t")))
    except (OSError, ValueError, AttributeError): pass
    seen, out = [], []
    for pic in sorted((folder / "frames").glob("*.jpg")):
        img = cv2.imread(str(pic)); k = 960 / max(img.shape[:2])
        found, _ = reader(cv2.resize(img, None, fx=k, fy=k) if k < 1 else img, use_cls=False)
        new = []
        for _, text, sure in found or []:
            low = re.sub(r"\W+", "", text.lower())
            if float(sure) < .6 or len(low) < 3 or difflib.get_close_matches(low, seen, 1, .82): continue
            seen.append(low); new.append(text)
        if new: out.append(f"[{times.get(pic.name, pic.stem)}] " + " | ".join(new))
    return "\n".join(out) or "(none found)"

def one(src, outdir):
    d = outdir / name(src); notes = d / "notes.txt"
    if notes.exists(): return notes
    info = facts(src)
    if not (d / "transcript.txt").exists() or not (d / "frames").is_dir():
        r = run(sys.executable, "-m", "claude_real_video", src, "-o", str(d), "--overwrite", "--max-frames", "40", "--whisper-model", "base")
        if r.returncode: info["error"] = (info.get("error", "") + " video: " + (r.stderr or r.stdout).strip()[-300:]).strip()
    d.mkdir(parents=True, exist_ok=True)
    said = (d / "transcript.txt").read_text(encoding="utf8", errors="replace") if (d / "transcript.txt").exists() else ""
    from rapidocr_onnxruntime import RapidOCR
    shown = letters(d, RapidOCR(intra_op_num_threads=2)) if (d / "frames").is_dir() else "(no pictures)"
    caption = info.get("description") or ""
    comments = [c.get("text", "") for c in info.get("comments") or []]
    links = sorted(set(re.findall(r"(?:https?://|github\.com/|www\.)[^\s)\"'<>]+|\b[\w-]+\.(?:com|ai|io|dev|app|org)\b(?:/\S*)?", "\n".join([caption, said, shown, *comments]))))
    text = f"# {name(src)}\nsource: {src}\nby: {info.get('uploader') or '?'}  length: {info.get('duration') or '?'} s\n"
    if info.get("error"): text += f"MISSING: {info['error']}\n"
    text += f"\n## Caption\n{caption or '(none)'}\n\n## Said\n{said.strip() or '(nothing)'}\n\n## Shown in letters\n{shown}\n\n## Links\n" + ("\n".join(links) or "(none)")
    if comments: text += "\n\n## Comments\n" + "\n".join(c[:300] for c in comments[:20])
    notes.write_text(text + "\n", encoding="utf8"); return notes

if __name__ == "__main__":
    if len(sys.argv) < 3: sys.exit(__doc__)
    out = Path(sys.argv[1]); srcs = list(dict.fromkeys(sys.argv[2:])); bad = 0
    def safe(s):
        try: return one(s, out)
        except Exception as e: return f"FAILED {s}: {type(e).__name__}: {e}"
    with ThreadPoolExecutor(2) as pool:                 # two at a time: the PC stays usable
        for r in pool.map(safe, srcs):
            miss = isinstance(r, str) or "\nMISSING:" in r.read_text(encoding="utf8"); bad += miss
            print(("INCOMPLETE " if miss else "ok ") + str(r), flush=True)
    sys.exit(1 if bad else 0)
