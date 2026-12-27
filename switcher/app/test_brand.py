"""The accounts window in the colors of Claude+: every text can be read, in light and dark, and nothing of the old look is left. python test_brand.py"""
import re, struct
from pathlib import Path
HERE = Path(__file__).resolve().parent; css = (HERE / "ui.html").read_text(encoding="utf-8")
def names(rule): return dict(re.findall(r"--([\w-]+):([^;}]+)", re.search(rule + r"\{(.*?)\}", css, re.S)[1]))
def rgb(v, under=None):
    if v[0] == "#": v = v[1:]; v = "".join(c * 2 for c in v) if len(v) == 3 else v; return [int(v[i:i + 2], 16) for i in (0, 2, 4)]
    *c, a = re.findall(r"[\d.]+", v); a = float(a); return [int(x) * a + u * (1 - a) for x, u in zip(c, under)]
def light(c): return sum(w * (x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4) for w, x in zip((.2126, .7152, .0722), (v / 255 for v in c)))
def contrast(a, b): a, b = sorted((light(a), light(b))); return (b + .05) / (a + .05)
dark = names(":root"); bright = {**dark, **names(r"body\.light")}
for look, c in (("dark", dark), ("light", bright)):
    ground = rgb(c["bg"]); tile = rgb(c["glass"], ground)
    for what, over in [("text", ground), ("text", tile), ("mute", ground), ("mute", tile), ("accent-text", ground), ("accent-text", tile), ("on-accent", rgb(c["accent"])), ("on-accent", rgb(c["accent-deep"])), ("on-danger", rgb(c["danger"])), ("danger", ground), ("danger", tile), ("danger", [v * .93 for v in ground])]:
        n = contrast(rgb(c[what], over), over); print(f"{look:5} {what:11} {n:4.1f}"); assert n >= 4.5, (look, what, n)
for f in HERE.glob("*"):
    if f.suffix in (".py", ".html") and f != Path(__file__).resolve(): assert not re.search(r"d97757|b9583a|217 119 87|--clay|claude_logo", f.read_text(encoding="utf-8"), re.I), f.name
b = (HERE / "icon.ico").read_bytes(); n = struct.unpack("<HHH", b[:6])[2]; sizes = {b[6 + 16 * i] or 256 for i in range(n)}; assert {16, 32, 48, 256} <= sizes, sizes
assert (HERE / "icon-32.png").read_bytes()[16:24] == struct.pack(">II", 32, 32)
from api import Api
assert Api.logo(None).startswith("data:image/svg+xml;base64,")
print("brand OK")
