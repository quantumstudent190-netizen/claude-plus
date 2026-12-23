"""What every chat and every helper really spent: the token counts Claude Code writes into its transcripts, at the published
prices, in dollars. Only new lines are read each time; kept in spend.db (names of models, times and amounts: no text)."""
import datetime as D, json, os, re, sqlite3, time

KEEP, FIRST = 8 * 86400, 36 * 3600                                  # seconds kept; how far back the very first look goes
# $ per million tokens: (fresh input, cache read, output). Cache writes: 1.25 x input for 5 minutes, 2 x for an hour. claude.com/pricing, 2026-12
PRICE = {'haiku': (0.1, 0.01, 0.5), 'sonnet': (2, 0.1, 10), 'opus': (4, 0.2, 20), 'fable': (8, 0.2, 40)}
SUMMARY = 9000                                                      # tokens a summary of a full chat takes (recorded ones cost about $0.24 each)
LONG = {'haiku': (100_000, 5)}                                      # above this many input tokens a call costs this many times as much


def kind(text):
    """Which kind a model name (or a helper's type) means; unknown: Sonnet."""
    return next((k for k in PRICE if k in str(text).lower()), 'sonnet')


def dollars(model, u):
    k = kind(model); fresh, read, out = PRICE[k]
    new, hit, made = u.get('input_tokens') or 0, u.get('cache_read_input_tokens') or 0, u.get('cache_creation_input_tokens') or 0
    hour = (u.get('cache_creation') or {}).get('ephemeral_1h_input_tokens') or 0
    usd = (new + 1.25 * (made - hour) + 2 * hour) * fresh + hit * read + (u.get('output_tokens') or 0) * out
    top, times = LONG.get(k, (1e18, 1))
    return usd / 1e6 * (times if new + hit + made > top else 1)


def cost(m):
    """One answer; a call to the built-in advisor inside it is a model of its own, and only the parts name it."""
    u = m['usage']; parts = [p for p in u.get('iterations') or [] if isinstance(p, dict)]
    return sum(dollars(p.get('model') or m.get('model'), p) for p in parts) if any(p.get('type') == 'advisor_message' for p in parts) else dollars(m.get('model'), u)


def read(lines, unseen=False):
    """(id, when, model, $) of every answer in these transcript lines. Claude Code's own calls (a chat summarised when it is
    full) stand in a file of their own: first what was sent, with the model, then what came back, with the usage. `unseen`: this
    chat has no such file, so a summary is counted as the whole chat read from the cache and SUMMARY tokens written."""
    model = 'opus'
    for l in lines:
        if b'"model_call"' not in l and not (unseen and b'"compact_boundary"' in l) and (b'"usage"' not in l or b'"assistant"' not in l): continue
        try:
            d = json.loads(l); m = d.get('message')
            if d.get('subtype') == 'compact_boundary': m = {'id': d['uuid'], 'model': model, 'usage': {'cache_read_input_tokens': d['compactMetadata']['preTokens'], 'output_tokens': SUMMARY}}
            elif d.get('type') == 'assistant': model = m.get('model') or model
            if m is None:
                call = d['attachment']; model = call.get('sent', {}).get('model', model)
                if 'usage' not in call.get('came', {}): continue
                m = {'id': call['came']['requestId'], 'model': model, 'usage': call['came']['usage']}
            if '<' in str(m.get('model')): continue
            yield m['id'], D.datetime.fromisoformat(d['timestamp'].replace('Z', '+00:00')).timestamp(), kind(m.get('model')), cost(m)
        except (ValueError, KeyError, TypeError, AttributeError): pass


def update(home, db, now=None):
    """Read what is new. Returns the open database: table ev (id, t, kind, usd, chat, helper); helper '' = the chat itself."""
    now = now or time.time(); db.parent.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(db, timeout=5)
    c.execute('create table if not exists file (path text primary key, at int)')
    c.execute('create table if not exists ev (id text primary key, t real, kind text, usd real, chat text, helper text)')
    c.execute('create index if not exists ev_t on ev (t)')
    seen, root = dict(c.execute('select path, at from file')), home / 'projects'
    for f in [*root.glob('*/*.jsonl'), *root.glob('*/*/subagents/**/agent-*.jsonl'), *root.glob('*/*/subagents/model-calls/*.jsonl*')]:
        rel = f.relative_to(root); path = rel.as_posix()
        try:
            s = f.stat(); at = seen.get(path, 0)
            if s.st_size == at or path not in seen and now - s.st_mtime > FIRST: continue
            with open(f, 'rb') as g: g.seek(at if at <= s.st_size else 0); at = g.tell(); new = g.read()
        except OSError: continue
        new = new[:new.rfind(b'\n') + 1]                            # a line still being written waits for the next look
        chat, helper = rel.parts[1].removesuffix('.jsonl'), f.stem if f.stem.startswith('agent-') else ''
        got = [(*a, chat, helper) for a in read(new.splitlines(), not helper and not (f.with_suffix('') / 'subagents/model-calls').exists()) if now - a[1] < KEEP]
        try:
            with c:                                                 # the same answer stands on several lines, and again in a copied chat: counted once
                c.executemany('insert into ev values (?,?,?,?,?,?) on conflict (id) do update set usd = max(usd, excluded.usd)', got)
                c.execute('insert into file values (?,?) on conflict (path) do update set at = excluded.at', (path, at + len(new)))
        except sqlite3.OperationalError: break                      # another chat is writing the same news now
    try:
        with c: c.execute('delete from ev where t < ?', (now - KEEP,))
    except sqlite3.OperationalError: pass
    return c


def names(home):
    """{chat id: its name}, for the chats open now."""
    out = {}
    for f in (home / 'sessions').glob('*.json'):
        try: d = json.loads(f.read_text('utf-8')); out[d['sessionId']] = str(d.get('name') or '')[:24]
        except (OSError, ValueError, KeyError, TypeError): pass
    return out


def at_work(home, now, within):
    """[(chat, helper, kind)]: helpers whose transcript was written within so many seconds, in every chat."""
    out, root = [], home / 'projects'
    for f in root.glob('*/*/subagents/**/agent-*.jsonl'):
        try:
            s = f.stat()
            if now - s.st_mtime >= within: continue
            with open(f, 'rb') as g: g.seek(max(0, s.st_size - 200000)); said = re.findall(rb'"model": ?"claude-([a-z]+)', g.read())
        except OSError: continue
        out.append((f.relative_to(root).parts[1], f.stem, kind(said[-1].decode() if said else '')))
    return out
