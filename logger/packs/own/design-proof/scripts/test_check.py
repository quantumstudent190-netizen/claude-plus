"""python test_check.py [WORDS]: every planted fault is caught, a clean page gives none. WORDS = only the cases with these words in their name."""
import subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
try: import playwright
except ImportError: print("left out: playwright is not installed here"); sys.exit()
HEAD = '<!doctype html><html lang="en"><head><meta name="viewport" content="width=device-width"><title>Test</title><style>body{font:16px/1.5 sans-serif;margin:16px;color:#222;background:#fff}%s</style></head><body><main><h1>Send a parcel</h1>%s</main></body></html>'
OK = '<p>Pick a size and pay.</p><form><label for="m">E-mail</label> <input id="m" type="email"> <label><input type="radio" name="s" checked> Small</label> <label><input type="radio" name="s"> Large</label> <button type="button">Send parcel</button></form><p><a href="#x">See all prices</a></p><details id="x"><summary>What is a large parcel?</summary>Up to 10 kg.</details>'
CASES = {  # name: (css, html, words that must be in the answer; None = no FAIL at all)
 "clean": ("", OK, None),
 "clean, sticky bar": ("header{position:sticky;top:0;background:#fff;height:40px}html{scroll-padding-top:50px}", '<header><a href="#x">Prices</a></header>' + OK + "<p>Words here.</p>" * 60, None),
 "clean, own radio look": ("[type=radio]{position:absolute;opacity:0}[type=radio]:focus-visible+span{outline:3px solid #05c}", '<label><input type="radio" name="q" checked><span>Small</span></label> <label><input type="radio" name="q"><span>Large</span></label>', None),
 "covered button": (".c{position:relative}.v{position:absolute;inset:0;z-index:2}", '<div class="c"><button>Pay now</button><div class="v"></div></div>', 'something lies over it'),
 "button switched on by scrolling": ("main{height:3000px}button{position:absolute;top:1500px;pointer-events:none}", '<button id="k">Pay now</button><script>const f=()=>{const m=k.getBoundingClientRect().top/innerHeight;k.style.pointerEvents=m>.6&&m<.95?"auto":"none"};addEventListener("scroll",f);f()</script>', None),
 "covered button on a long page": ("main{height:3000px}.c{position:absolute;top:1500px}.v{position:absolute;inset:0;z-index:2}", '<div class="c"><button>Pay now</button><div class="v"></div></div>', 'something lies over it'),
 "dead button": ("button{pointer-events:none}", "<button>Pay now</button>", 'something lies over it'),
 "pale words": ("p{color:#aaa}", "<p>Pick a size and pay.</p>", "color-contrast"),
 "words on a picture": ("p{background:linear-gradient(#fff,#000)}", "<p>Pick a size and pay.</p>", "CAN'T TELL"),
 "words on a canvas": ("canvas{position:fixed;inset:0;z-index:-1;width:100%;height:100%}p{color:#eee}", '<canvas></canvas><p>Pick a size and pay.</p><script>const c=document.querySelector("canvas"),x=c.getContext("2d");x.fillRect(0,0,999,999)</script>', "Words over a drawn picture"),
 "pale words on a card over a canvas": ("canvas{position:fixed;inset:0;z-index:-1}.k{background:#fff}.k p{color:#bbb}", '<canvas></canvas><div class="k"><p>Pick a size and pay.</p></div>', "FAIL: Elements must meet minimum color"),
 "tiny buttons": ("button{width:12px;height:12px;padding:0;border:0;font-size:8px;margin:0}", '<button aria-label="One">1</button><button aria-label="Two">2</button>', "target-size"),
 "too wide": (".w{width:900px}", '<div class="w">A very wide part</div>', "sideways scroll"),
 "no focus sign": ("a{outline:none!important}", '<a href="#a">See all prices</a>', "no visible sign"),
 "mouse only": (".b{cursor:pointer}", '<div class="b">Buy</div>', "mouse only"),
 "hint is the label": ("", '<input placeholder="Your name">', "only label"),
 "no label": ("", "<input>", "(label)"),
 "vague link": ("", '<a href="#a">Learn more</a>', "says nothing on its own"),
 "endless motion": ("@keyframes s{to{transform:translateX(40px)}}p{animation:s 1s infinite alternate}", "<p>Moving words</p>", "less motion"),
 "jumps": ("", '<div id="t"></div><p>Words that move</p><div style="height:400px;background:#eee"></div><script>setTimeout(()=>{t.style.height="300px"},700)</script>', "jumps while it loads"),
 "clean, more stops come on the way": ("button{margin:8px;min-height:32px}", '<button id="k">Show sizes</button><div id="more"></div><p><a href="#a">See all prices</a></p><script>k.onfocus=()=>{if(!more.children.length)for(let i=1;i<31;i++)more.insertAdjacentHTML("beforeend","<button>Size "+i+"</button> ")}</script>', None),
 "keyboard trap": ("", '<button id="k">Trap</button> <a href="#a">See all prices</a><script>k.onkeydown=e=>{if(e.key=="Tab")e.preventDefault()}</script>', "gets stuck"),
 "keyboard skips": ("", '<button id="k">One</button> <button id="n">Never</button><script>n.onfocus=()=>n.blur();k.onkeydown=e=>{if(e.key=="Tab"){e.preventDefault();z.focus()}}</script><a id="z" href="#a">See all prices</a>', "does not reach it"),
 "program error": ("", "<p>Words</p><script>nope()</script>", "program error"),
 "empty page": None, "missing file": None}
def run(name):
    with tempfile.TemporaryDirectory() as d:
        f = Path(d) / "p.html"; c = CASES[name]
        if name == "empty page": f.write_text("<!doctype html><title>x</title>", encoding="utf8")
        elif c: f.write_text(HEAD % c[:2], encoding="utf8")
        r = subprocess.run([sys.executable, str(Path(__file__).with_name("check.py")), str(f)], capture_output=True, text=True, encoding="utf8"); o = r.stdout
    good = r.returncode == 2 and "could not check" in o if c is None else r.returncode == 0 and "FAIL:" not in o if c[2] is None else c[2] in o
    return name, good, o + r.stderr[-300:]
bad = 0
with ThreadPoolExecutor(3) as ex:
    for name, good, o in ex.map(run, [n for n in CASES if not sys.argv[1:] or any(w in n for w in sys.argv[1:])]): bad += not good; print("ok  " if good else "BAD ", name, "" if good else "\n" + o, flush=True)
sys.exit(bool(bad))
