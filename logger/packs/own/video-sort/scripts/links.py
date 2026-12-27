"""Every video link in every chat on this PC, also those sent in the middle of work (they are not stored as normal messages).
python -X utf8 links.py "KNOWN_ID KNOWN_ID ..." 2026-12-23   -> PERSON = the person sent it, NEW = not in your list"""
import json,re,glob,os,sys
R=re.compile(r'https?://(?:www\.|m\.|vm\.|vt\.)?(?:instagram\.com/(?:[\w.]+/)?(?:reels?|p|tv)/([\w-]+)|youtube\.com/(?:watch\?v=|shorts/)([\w-]{11})|youtu\.be/([\w-]{11})|tiktok\.com/([@\w./-]+)|(?:x|twitter)\.com/\w+/status/(\d+)|vimeo\.com/(\d+))')
have,since=set(sys.argv[1].split()),sys.argv[2]
got={}
for f in glob.glob(os.path.expanduser('~/.claude/projects/**/*.jsonl'),recursive=True):
    for l in open(f,encoding='utf8',errors='replace'):
        if 'instagram.com' not in l and 'tiktok' not in l and 'youtu' not in l and '/status/' not in l: continue
        try: m=json.loads(l)
        except: continue
        ts=m.get('timestamp') or ''
        if ts<since: continue
        for x in R.finditer(json.dumps(m,ensure_ascii=False)):
            i=next(g for g in x.groups() if g)
            a=m.get('attachment') or {}
            kind=m.get('type')+':'+str(a.get('type') or m.get('operation') or type((m.get('message') or {}).get('content')).__name__)
            g=got.setdefault(i,{'u':x.group(0),'first':ts,'kinds':{},'files':set()})
            g['first']=min(g['first'],ts); g['kinds'][kind]=g['kinds'].get(kind,0)+1; g['files'].add(os.path.basename(f)[:8]+('S' if 'subagents' in f else ''))
owner=('user:str','queue-operation','attachment:queued_command')
for i,g in sorted(got.items(),key=lambda z:z[1]['first']):
    own=any(k.startswith(owner) for k in g['kinds'])
    print('PERSON' if own else '      ','have' if i in have else 'NEW ',g['first'][:16],g['u'],dict(list(g['kinds'].items())[:5]),sorted(g['files'])[:3])
print(len(got))
