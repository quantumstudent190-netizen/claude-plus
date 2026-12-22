"""How much Claude reads per step, from the real chats: python measure.py [FROM-DATE] [TO-DATE]   (YYYY-MM-DD, UTC, TO not included)
Before mind (2026-12-15 to 12-22, the 25 biggest chats): 11592 steps, average 265810 tokens a step."""
import glob, json, os, sys
a, b = (sys.argv[1:] + ["2026-12-23", "9999"][len(sys.argv) - 1:])[:2]
sizes, seen, first = [], set(), []
for f in glob.glob(os.path.expanduser("~/.claude/projects/*/*.jsonl")):
    new = True
    for line in open(f, encoding="utf-8", errors="ignore"):
        if '"usage"' not in line: continue
        try: d = json.loads(line)
        except ValueError: continue
        m = d.get("message") if isinstance(d, dict) else None
        u = m.get("usage") if isinstance(m, dict) else None
        if not u or m.get("id") in seen: continue
        seen.add(m.get("id")); t = sum(u.get(k) or 0 for k in ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens"))
        if t and a <= d.get("timestamp", "") < b:
            sizes.append(t)
            if new: first.append(t)
        if t: new = False
if not sizes: sys.exit(f"no chat steps from {a} to {b} yet")
sizes.sort(); first.sort()
print(f"{a} to {b}: {len(sizes)} steps, average {sum(sizes) // len(sizes)}, middle {sizes[len(sizes) // 2]}, biggest {sizes[-1]}; "
      f"{len(first)} new chats, middle first step {first[len(first) // 2] if first else '-'} tokens")
