"""Makes the small files from report.src.js and report.src.css:  python build.py
widget.html  the whole report in one piece: put the data in place of DATA
report.js    the same engine as one file, for loading from a public address; link.html is the short piece for that"""
import base64, hashlib, re, subprocess, sys
from pathlib import Path
H = Path(__file__).parent; read = lambda n: (H / n).read_text(encoding="utf8")
css = re.sub(r"\s*([{};])\s*", r"\1", read("report.src.css").replace("\n", " ")); css = re.sub(r":\s+(?=[^{}]*[;}])", ":", css).replace(";}", "}").strip()
js = subprocess.run(["bun", "build", "--minify-whitespace", "--minify-syntax", "--minify-identifiers", str(H / "report.src.js"), "--no-bundle"], capture_output=True, text=True, encoding="utf8")
if js.returncode or "globalThis.pstatus=" not in js.stdout: sys.exit("bun could not shrink the script: " + js.stderr[-500:])
js = js.stdout.strip(); assert "</" not in css and "</script" not in js.lower()
(H / "widget.html").write_text(f'<style>{css}</style><div id="ps"></div><script>{js}\npstatus(DATA)</script>', encoding="utf8", newline="\n")
one = "document.head.appendChild(document.createElement('style')).textContent=" + repr(css) + ";" + js + "\n"
(H / "report.js").write_text(one, encoding="utf8", newline="\n")
mark = "sha384-" + base64.b64encode(hashlib.sha384((H / "report.js").read_bytes()).digest()).decode()
(H / "link.html").write_text(f'<div id="ps"></div><script src="ADDRESS/report.js" integrity="{mark}" crossorigin="anonymous"></script><script>pstatus(DATA)</script>', encoding="utf8", newline="\n")
for n in ("widget.html", "report.js", "link.html"): print(n, (H / n).stat().st_size, "bytes")
