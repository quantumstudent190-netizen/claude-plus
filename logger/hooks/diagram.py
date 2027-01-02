"""All of Claude+ as one diagram. python diagram.py OUT.html
Every box with something under it opens a diagram of its own, down to the single decision. Nothing is typed twice: the questions come from packs/tree.json, the commands from commands.py. A page for the chat: no head, no net, nothing from outside."""
import html, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, HERE)
import commands, say
from say import T


class Raw(str): """a name (skill, program, command): the same in every language"""


def box(name, about="", kids=(), kind="", flow=False): return {"n": name, "d": about, "k": list(kids), "t": kind, "f": flow}
def ask(name, about, ways): return box(name, about, ways, "ask")


def tree():
    with open(os.path.join(ROOT, "packs", "tree.json"), encoding="utf-8") as f: t = json.load(f)
    until = {"keeper": "the keeper writes the goal first", "plan": "the plan page comes first"}
    def way(label, o):
        kids = [box("Put into memory", Raw(", ".join(o["skills"])))] if o["skills"] else []
        if o.get("more"): kids.append(box("Named, loaded when needed", Raw(", ".join(o["more"]))))
        if o.get("block"): kids.append(box("Held back until", [until[b] for b in o["block"]], kind="stop"))
        if o.get("next"): kids.append(question(o["next"]))
        return box(label, "", kids or [box("Nothing more")], "way", True)
    def question(q): x = t["questions"][q]; return ask(x["ask"], "You click one answer", [way(l, o) for l, o in x["options"].items()])
    return question(t["start"])


# what each part does for the person, in their words; a part without a line here stops the diagram
ABOUT = {
    "advisor": "Thinks before a hard decision (Opus). Only reads.", "art": "Makes films, music, sites, design and posts.", "helper": "Does simple work: run, fetch, sort, count (Haiku).",
    "logger-keeper": "Writes the goals, checks them, and closes what is proved.", "worker": "Does real work with a clear end (Sonnet).",
    "folder_guard": "One project folder, one chat that writes.", "logger_guard": "Only the keeper writes goals.", "own_guard": "A change to Claude+ itself asks you first.", "never": "What you forbade does not come back.",
    "prompt_memory": "With your message Claude sees timers, the account and the usage.", "after_compact": "A new or shortened chat gets the rules and the open goals back.", "wake": "Goes on with a chat after a limit or a restart.",
    "helper_end": "A helper that ends leaves nothing running.", "web_route": "Web pages are read by the hidden browser.", "log_calls": "Writes down every action."}


def agents(): return [box(Raw(f[:-3]), ABOUT[f[:-3]]) for f in sorted(os.listdir(os.path.join(ROOT, "plugin", "agents")))]


def whole():
    guard = lambda f: box(Raw(f[:-3].replace("_", " ")), ABOUT[f[:-3]])
    here = lambda *names: [guard(n) for n in names if os.path.isfile(os.path.join(HERE, n))]
    menu = [box(Raw("/" + n), [c[1], Raw(f"/{n} {c[0]}")] if c[0] else c[1]) for n, c in commands.C.items()] + [box(Raw("/" + n), a) for n, (_, a) in commands.INSIDE.items()]
    return [
        box("You write a message", "Only your own messages start this way. Notices and other chats pass by.", kind="start"),
        box("The question card", "What is this job? Your answers decide the skills.", [ask("No answers in this chat yet?", "", [
            box("Yes", "", [ask("Questions first, or start at once?", "", [box("Skip, start at once", "", [box("No skills come along, nothing is held back: Claude starts")], "way", True), box("Questions", "", [tree()], "way", True)])], "way", True),
            box("No", "", [ask("Is this still the same job?", "", [box("Skip, go on as before", "", [box("Everything stays as it was")], "way", True), box("New answers", "", [box("The questions again, for this message"), box("The answers of the messages before it stay")], "way", True), box("Clear last tree", "", [box("Your newest choice goes: its skills and what it held back. Then the same question again")], "way", True), box("You close the card: the same as Skip", "", [box("No skills come along, nothing is held back: Claude starts")], "way", True), box("A new message came before you were done", "", [box("It goes on at the same question, with your next message")], "way", True)])], "way", True)])], flow=True),
        box("Skills into memory", "The program puts them in. Claude is not asked.", [ask("Is the skill still in memory?", "", [
            box("Yes", "", [box("It is not put in again")], "way", True), box("No", "", [box("Its whole text goes in, right after your message")], "way", True),
            box("A tidy-up came", "The old chat was shortened", [box("All of them come back with the next step")], "way", True)])], flow=True),
        box("The blocker", "Nothing is changed too early.", [ask("How big did you say?", "", [
            box("Small", "", [box("Free at once")], "way", True),
            box("Medium", "", [ask("Has the keeper written the goal?", "", [box("Yes", "", [box("Free")], "way", True), box("No", "", [box("Files wait; reading and trying out are free", kind="stop")], "way", True)])], "way", True),
            box("Big", "", [ask("Goal and plan page there?", "", [box("Both", "", [box("Free")], "way", True), box("One is missing", "", [box("Files wait; reading and trying out are free", kind="stop")], "way", True)])], "way", True)])], flow=True),
        box("The work", "Claude works. You see its steps folded, its words stay hidden.", [
            box("Commands", "Done the same way each time, by a program", menu), box("Helpers", "Other models that do a part", agents()),
            box("Guards", "They stop damage", here("folder_guard.py", "logger_guard.py", "own_guard.py", "never.py")),
            box("Around it", "They run by themselves", here("prompt_memory.py", "after_compact.py", "wake.py", "helper_end.py", "web_route.py", "log_calls.py"))]),
        box("The answer", "Claude talks only through the talk door.", [ask("Is the talk door open?", "The command talk: a report, your question, or only you can help", [
            box("Open", "", [box("The words are shown, until Claude goes on working")], "way", True),
            box("Shut", "", [box("The words are not shown; one reminder says how to open it", kind="stop")], "way", True),
            box("Only you can decide", "", [box("A question card, at any time")], "way", True)])], flow=True),
        box("The final report", "Your answer and the status page.", kind="end")]


CSS = """#cd{--bg:#E6E9EE;--in:#DDE1E8;--ink:#2C3440;--soft:#535D6C;--line:#8E99A9;--acc:#33567F;--no:#9C2F3A;font:400 15px/1.45 system-ui,sans-serif;color:var(--ink);background:var(--bg);padding:18px;border-radius:18px;overflow-x:auto}
@media (prefers-color-scheme:dark){#cd{--bg:#2A2E35;--in:#23272D;--ink:#E8EBF0;--soft:#B4BCC8;--line:#717B8A;--acc:#A9C6E8;--no:#F2A3A9}}
#cd *{box-sizing:border-box}#cd .bar{display:flex;gap:10px;margin-bottom:14px}#cd button{font:inherit;color:inherit;text-align:left;border:1.5px solid var(--line);border-radius:12px;background:var(--bg);padding:8px 14px;max-width:330px}
#cd button[aria-expanded]{cursor:pointer}#cd button b{display:block;font-weight:600}#cd small{display:block;font-size:13.5px;color:var(--soft)}#cd :focus-visible{outline:2px solid var(--acc);outline-offset:3px}
#cd .col{display:flex;flex-direction:column;align-items:flex-start}#cd .row{display:flex;flex-wrap:wrap;gap:14px;align-items:flex-start}#cd .down{width:2px;height:20px;margin-left:26px;background:var(--line);position:relative}
#cd .down::after{content:"";position:absolute;left:-4px;bottom:0;border:5px solid transparent;border-top-color:var(--line);border-bottom:0}#cd .ask{border-radius:24px;border-color:var(--acc);color:var(--acc)}
#cd .way{border-style:dashed}#cd .stop{border-color:var(--no);color:var(--no)}#cd .start,#cd .end{border-width:3px}#cd .sub{margin:8px 0 4px 14px;padding:14px;border-left:2px solid var(--acc);border-radius:0 14px 14px 0;background:var(--in)}
#cd .sub[hidden]{display:none}#cd button[aria-expanded] b::after{content:" +";color:var(--acc)}#cd button[aria-expanded=true] b::after{content:" \\2212"}"""
JS = """(()=>{const r=document.getElementById('cd'),all=[...r.querySelectorAll('button[aria-expanded]')],set=(b,o)=>{b.setAttribute('aria-expanded',o);b.nextElementSibling.hidden=!o};
r.addEventListener('click',e=>{const b=e.target.closest('button');if(!b)return;if(b.dataset.all)all.forEach(x=>set(x,b.dataset.all==='1'));else if(b.hasAttribute('aria-expanded'))set(b,b.getAttribute('aria-expanded')!=='true')})})()"""


def texts(b):
    """every text of a box and of all under it that has a language"""
    for t in (b["n"], *(b["d"] if isinstance(b["d"], list) else [b["d"]])):
        if t and not isinstance(t, Raw): yield t
    for k in b["k"]: yield from texts(k)


told = lambda x: ". ".join(map(told, x)) if isinstance(x, list) else x if isinstance(x, Raw) else T(x)


def draw(b):
    e = html.escape; words = f"<b>{e(told(b['n']))}</b>" + (f"<small>{e(told(b['d']))}</small>" if b["d"] else ""); cls = f' class="{b["t"]}"' if b["t"] else ""
    if not b["k"]: return f"<div><button{cls}>{words}</button></div>"
    return f'<div><button{cls} aria-expanded="false">{words}</button><div class="sub {"col" if b["f"] else "row"}" hidden>' + ('<div class="down"></div>' if b["f"] else "").join(map(draw, b["k"])) + "</div></div>"


BAR = ("Open all", "Close all")


def page():
    return f'<style>{CSS}</style><div id="cd"><div class="bar"><button data-all="1">{html.escape(T(BAR[0]))}</button><button data-all="0">{html.escape(T(BAR[1]))}</button></div><div class="col">' + '<div class="down"></div>'.join(map(draw, whole())) + f"</div></div><script>{JS}</script>"


if __name__ == "__main__":
    if len(sys.argv) != 2: sys.exit(__doc__)
    t = f"{sys.argv[1]}.{os.getpid()}"
    with open(t, "w", encoding="utf-8", newline="\n") as f: f.write(page())
    os.replace(t, sys.argv[1]); print(T("The diagram is ready: {0}", sys.argv[1]))
