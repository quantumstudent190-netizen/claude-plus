"""Makes the small files from world.src.js, report.src.js and report.src.css:  python build.py
widget.html  the whole report in one piece: put the data in place of DATA
report.js    the same engine as one file, for loading from a public address; link.html is the short piece for that"""
import base64, hashlib, os, re, subprocess, sys
from pathlib import Path
H = Path(__file__).parent; read = lambda n: (H / n).read_text(encoding="utf8")
css = re.sub(r"\s*([{};])\s*", r"\1", read("report.src.css").replace("\n", " ")); css = re.sub(r":\s+(?=[^{}]*[;}])", ":", css).replace(";}", "}").strip()
(H / "all.tmp.js").write_text("{\n" + read("world.src.js") + read("report.src.js") + "}\n", encoding="utf8")
js = subprocess.run(["bun", "build", "--minify-whitespace", "--minify-syntax", "--minify-identifiers", str(H / "all.tmp.js"), "--no-bundle"], capture_output=True, text=True, encoding="utf8"); (H / "all.tmp.js").unlink()
if js.returncode or "globalThis.pstatus=" not in js.stdout: sys.exit("bun could not shrink the script: " + js.stderr[-500:])
js = js.stdout.strip(); assert "</" not in css and "</script" not in js.lower()
(H / "widget.html").write_text(f'<style>{css}</style><div id="ps"></div><script>{js}\npstatus(DATA)</script>', encoding="utf8", newline="\n")
# report.js carries the parts of three.js it uses, so its one fingerprint covers everything
THREE = Path(os.environ.get("THREE_DIR") or H / "node_modules/three"); assert '"version": "0.188.0"' in (THREE / "package.json").read_text(encoding="utf8"), "another three.js version"
used = sorted(set(re.findall(r"\bT\.([A-Z]\w+)", read("world.src.js")))); entry = H / "three.tmp.js"; entry.write_text(f'import {{ {", ".join(used)} }} from "{(THREE / "build/three.module.js").as_posix()}"; globalThis.pstatus3 = {{ {", ".join(used)} }};', encoding="utf8")
lib = subprocess.run(["bun", "build", "--minify", "--format=iife", str(entry)], capture_output=True, text=True, encoding="utf8"); entry.unlink()
if lib.returncode or "pstatus3" not in lib.stdout: sys.exit("bun could not pack three.js: " + lib.stderr[-500:])
one = "/* three.js 0.188.0, MIT, three.js authors */" + lib.stdout.strip() + "\ndocument.head.appendChild(document.createElement('style')).textContent=" + repr(css) + ";" + js + "\n"
(H / "report.js").write_text(one, encoding="utf8", newline="\n")
mark = "sha384-" + base64.b64encode(hashlib.sha384((H / "report.js").read_bytes()).digest()).decode()
link = H / "link.html"
if not link.exists() or mark not in link.read_text(encoding="utf8"):   # same engine: the public address stays
    link.write_text(f'<div id="ps"></div><script src="ADDRESS/report.js" integrity="{mark}" crossorigin="anonymous"></script><script>pstatus(DATA)</script>', encoding="utf8", newline="\n")
    print("link.html is new: publish report.js, then put its address in place of ADDRESS")
for n in ("widget.html", "report.js", "link.html"): print(n, (H / n).stat().st_size, "bytes")
