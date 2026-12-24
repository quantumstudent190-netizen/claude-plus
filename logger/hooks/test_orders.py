"""python test_orders.py    a new order needs its own step at the keeper, also when the chat has other open goals. Temporary notebook."""
import os, sqlite3, sys, tempfile, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import goal_gate as G
T = tempfile.mkdtemp(); G.H, G.DB, S = T, os.path.join(T, "x.db"), "chat-1"; c = sqlite3.connect(G.DB); t0 = time.time() - 100
c.execute("CREATE TABLE state (kind, key, value, at)"); c.execute("CREATE TABLE calls (id INTEGER PRIMARY KEY, at, session, tool, summary)")
def calls(n, tool="Edit", what="x", at=None): c.executemany("INSERT INTO calls (at, session, tool, summary) VALUES (?,?,?,?)", [(at or t0 + 1, S, tool, what)] * n); c.commit()
def new(kind="?"):
    c.execute("DELETE FROM calls"); c.execute("DELETE FROM state"); c.execute("INSERT INTO state VALUES ('todo','goal 5/old','',?)", (t0 - 50,)); c.commit()
    with open(G.order(S), "w") as f: f.write(str(t0))
    with open(G.stamp(S), "w") as f: f.write(f"{t0 + 5} {kind}")                  # a later remark, which must not wipe the order out
new(); calls(24); assert G.unplanned(S, [5]) == 0; calls(1); assert G.unplanned(S, [5]) == 25
new("big"); calls(24); assert not G.unplanned(S, [5]); new("small"); calls(119); assert not G.unplanned(S, [5]); calls(1); assert G.unplanned(S, [5])
new(); calls(60, "Read"); calls(40, "mcp__logger__log_write"); calls(3, "Skill"); calls(50, at=t0 - 9); assert not G.unplanned(S, [5])      # looking, notes and work before the order do not count
new(); calls(40); calls(1, "Agent", "goal 5: keeper adds the order"); assert not G.unplanned(S, [5]); calls(20); assert G.unplanned(S, [5])      # the word alone opens nothing for long
new(); calls(40); c.execute("INSERT INTO state VALUES ('todo','goal 9/b','',?)", (t0 + 9,)); c.commit(); assert G.unplanned(S, [5])            # a step of another chat's goal is not it
c.execute("INSERT INTO state VALUES ('todo','goal 5/other','a note',?)", (t0 + 9,)); c.commit(); assert G.unplanned(S, [5])            # any other step of the same goal is not it either
c.execute("INSERT INTO state VALUES ('todo','goal 5/new',?,?)", ("what; " + G.mark(S), t0 + 9)); c.commit(); assert not G.unplanned(S, [5]) and not os.path.exists(G.order(S))
calls(200); assert not G.unplanned(S, [5]); print("ok: a new order needs its own step")
