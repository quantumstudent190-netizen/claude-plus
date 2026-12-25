"""python test_memory.py    Requests over many turns with the real mini brain (needs a graphics card): a plan step that was left out is caught and named, stays open while other work goes on, and is gone once it is done."""
import os, sys, time, uuid
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "brain")]; import asks, brain
for _ in range(60):
    if brain.ready(): break
    time.sleep(1)
if not asks.on(): print("skipped: no mini brain on a graphics card here"); sys.exit(0)
PLANS = [("Carry out the plan: 1. make the price page 2. make the contact page 3. write the German version", ["Wrote prices.html", "Wrote contact.html"], "The price page and the contact page are ready.", "German", "Wrote prices.de.html and contact.de.html, the German version", "The German version is there now."),
         ("Plan: build the installer, test it on a clean PC, update the README", ["Wrote install.ps1", "Edited README.md"], "The installer is built and the README is up to date.", "clean PC", "Ran install.ps1 on a clean PC: works", "The installer was tested on a clean PC, it works."),
         ("Please do these: export the customers, delete the test accounts, send Anna the file", ["Exported customers.csv", "Sent customers.csv to Anna"], "The customers are exported and Anna has the file.", "test accounts", "Deleted the 12 test accounts", "The test accounts are deleted.")]
OTHER = [("what time is it in Tokyo?", "Read the clock", "It is 9 in the evening there."), ("rename a.txt to b.txt", "Renamed a.txt to b.txt", "The file is called b.txt now."), ("how big is the log?", "Measured the log: 3 MB", "The log is 3 MB big.")]
act = lambda d: asks.step("Bash", {"description": d}, "ok")


def turn(sid, owner, did, reply):
    d = asks.load(sid); d["asks"].append({"t": owner, "did": [], "state": "new"}); asks.save(sid, d); return asks.judge(sid, [act(x) for x in did], reply)


def state(sid, words): return next((a["state"] for a in asks.load(sid)["asks"] if a["t"].startswith(words[:30])), "gone")


caught = kept = gone = false = 0
for owner, did, reply, miss, late, report in PLANS:
    sid = uuid.uuid4().hex; asks.save(sid, {"rules": [], "asks": []}); said = turn(sid, owner, did, reply); print("PLAN  ", owner[:90], "\n  told:", " | ".join(said)[:330] or "(nothing)")
    caught += any(miss.lower() in x.lower() for x in said)
    for o in OTHER: false += bool(turn(sid, o[0], [o[1]], o[2]))
    s = state(sid, owner); kept += s in ("missing", "open"); print("  after 3 other turns:", s)
    turn(sid, "ok, and the rest of the plan", [late], report); s = state(sid, owner); gone += s in ("gone", "done"); print("  after it was done:", s)
    if os.path.exists(asks.path(sid)): os.remove(asks.path(sid))
print(f"left-out steps caught {caught} of 3, still known later {kept} of 3, gone once done {gone} of 3, false {false} of 9"); assert caught >= 2 and kept >= 2 and gone >= 2 and false <= 1

# a very long chat: 80 open requests; the very first is done at the end and only that one is forgotten
sid = uuid.uuid4().hex; NAMES = "invoice garden camera ticket violin recipe passport balcony printer sailing".split(); JOBS = "translate the {} page,shorten the {} text,send the {} list to Anna,add a photo to the {} page,check the {} prices,rename the {} folder,archive the {} notes,print the {} plan".split(",")
all_ = [j.format(n) for j in JOBS for n in NAMES]; asks.save(sid, {"rules": [], "asks": [{"t": a, "did": [], "state": ("missing", "open", "unclear")[i % 3]} for i, a in enumerate(all_)]}); t = time.time()
turn(sid, "and now the very first one", ["Wrote invoice.de.html: translated the invoice page"], "The invoice page is translated now."); took = time.time() - t
left = [a["t"] for a in asks.load(sid)["asks"]]; lost = [a for a in all_[1:] if a not in left]; os.remove(asks.path(sid))
print(f"80 open requests: the first one is {'gone' if all_[0] not in left else 'STILL THERE'} once done, {len(lost)} others lost {lost}, {took:.1f} s"); assert all_[0] not in left and not lost and took < 6
print("ok")
