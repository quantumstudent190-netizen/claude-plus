"""Good and bad for one stretch of work, from facts only: never from what Claude says about itself.
score(row, facts, by) gives (number, {reason: part}); None when nothing was done or nothing could be read."""
import sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent)); import senses
WEIGHT = {"done": 1.0, "stopped": -2.0, "failed": -3.0, "repeat": -2.0, "tokens": -.5, "jobfail": -1.0, "busy": -1.0}      # the person's word weighs most: one stop costs as much as two closed goals give
FEW = 10      # fewer actions than this say nothing


def facts(since, until):
    """what the notebook and the job list say; a source that is silent gives None"""
    def failed():
        out = 0
        for j in senses.jobs(): out += j.get("state") in ("failed", "lost") and since <= float(j.get("ended") or j.get("started") or 0) < until
        return out
    return {"done": senses.tried(lambda: senses.notebook("SELECT count(*) FROM goals WHERE done>=? AND done<?", since, until)), "jobfail": senses.tried(failed)}


def score(row, fact, by):
    a = row.get("actions")
    if a is None or a < FEW: return None
    cap = lambda x: max(0., min(3., x)); have = {"done": fact.get("done"), "jobfail": fact.get("jobfail"), "stopped": row.get("stopped")}
    part = {k: cap(v) for k, v in have.items() if v is not None}
    for k in ("failed", "repeat"):
        if row.get(k) is not None: part[k] = row[k] / a      # a share, so more work is no fault
    if row.get("tokens") is not None: part["tokens"] = cap(row["tokens"] / a / 10000)
    if row.get("cpu") is not None: part["busy"] = cap((row["cpu"] - 85) / 15)
    part = {k: WEIGHT[k] * v for k, v in part.items() if k in by}
    return (sum(part.values()), part) if part else None
