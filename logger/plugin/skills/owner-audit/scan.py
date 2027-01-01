"""Lists every file of a project and every sign of something it can do. Reads only, never writes in the project.
python scan.py PROJECT OUT.json   then   python scan.py show OUT.json [WORD]"""
import ast, json, os, re, subprocess, sys, warnings

JUNK = {'.git', 'node_modules', '__pycache__', '.codegraph', '.venv', 'venv', '.pytest_cache', '.mypy_cache', '.next',
        '.gradle', '.idea', '.vs', 'target', '.cache', '.svelte-kit', '.wrangler', '.tox'}
SECRET = re.compile(r'(^\.env($|\.)|\.(key|pem|pfx|p12|keystore|jks)$|^id_(rsa|ed25519)|(^|[._-])(token|cookies?|secrets?|credentials?|password)s?\.(txt|json|js|ya?ml)$)', re.I)
CODE = set('.py .js .mjs .cjs .ts .tsx .jsx .rs .go .c .cc .cpp .h .hpp .cs .java .kt .swift .rb .php .lua .luau .sh .bash .ps1 .psm1 .bat .cmd .vbs .fs .vb .dart .scala .ex .exs .zig .gd .html .htm .vue .svelte .css'.split())
BIG = 3_000_000
VERB = re.compile(r'(argv|args?|cmd|command|verb|action|sub|what|op|mode)$', re.I)
MOMENTS = {'PreToolUse', 'PostToolUse', 'PostToolUseFailure', 'UserPromptSubmit', 'Stop', 'SubagentStop', 'SubagentStart', 'SessionStart', 'SessionEnd', 'PreCompact', 'PostCompact', 'Notification'}
WORD = re.compile(r'^[a-z][\w-]{1,40}$', re.I)


def ignored(root):
    """whole folders the project itself keeps out of Git: builds, downloads, data. Counted like JUNK, never walked through: one of them held half a million files"""
    try:
        r = subprocess.run(['git', '-C', root.removeprefix('\\\\?\\'), 'ls-files', '-z', '--others', '--ignored', '--exclude-standard', '--directory'], capture_output=True, timeout=60, stdin=subprocess.DEVNULL, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    except (OSError, subprocess.TimeoutExpired):
        return set()
    return {p[:-1] for p in r.stdout.decode('utf-8', 'replace').split('\0') if p.endswith('/')} if not r.returncode else set()


def count(folder):
    n = 0
    for _, _, f in os.walk(folder):
        n += len(f)
        if n >= 10000:
            return '10000+'
    return n


def files(root):
    out, skipped, closed, kept_out = [], {}, [], ignored(root)
    for d, dirs, names in os.walk(root, onerror=lambda e: closed.append((os.path.relpath(e.filename, root).replace('\\', '/') + '/', e))):
        away = {x for x in dirs if x in JUNK or os.path.relpath(os.path.join(d, x), root).replace('\\', '/') in kept_out}
        for j in sorted(away):
            skipped[os.path.relpath(os.path.join(d, j), root).replace('\\', '/')] = count(os.path.join(d, j))
        dirs[:] = sorted(x for x in dirs if x not in away and not os.path.islink(os.path.join(d, x)))
        out += [os.path.relpath(os.path.join(d, n), root).replace('\\', '/') for n in sorted(names)]
    return out, skipped, closed


def python_signs(src):
    with warnings.catch_warnings():
        warnings.simplefilter('ignore')
        tree = ast.parse(src)
    out, parser = [], {}
    lit = lambda n: n.value if isinstance(n, ast.Constant) and isinstance(n.value, str) else None
    for n in ast.walk(tree):                    # p = x.add_parser("name"): the options of p belong to that command
        if isinstance(n, ast.Assign) and isinstance(n.value, ast.Call) and isinstance(n.value.func, ast.Attribute) and n.value.func.attr == 'add_parser' and n.value.args:
            parser.setdefault(ast.unparse(n.targets[0]), []).append((n.lineno, lit(n.value.args[0])))
    for n in ast.walk(tree):
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.args and lit(n.args[0]):
            help_ = next((lit(k.value) for k in n.keywords if k.arg == 'help'), '') or ''
            if n.func.attr == 'add_parser':
                out.append(('command', lit(n.args[0]), n.lineno, help_))
            if n.func.attr == 'add_argument':
                of = max((x for x in parser.get(ast.unparse(n.func.value), []) if x[0] <= n.lineno), default=(0, ''))[1]
                if of or lit(n.args[0]).startswith('-'):
                    out.append((f'option of {of}' if of else 'option', lit(n.args[0]), n.lineno, help_))
        elif isinstance(n, ast.Compare) and VERB.search(re.sub(r'\[[^\]]*\]$', '', ast.unparse(n.left))):
            for c in n.comparators:
                for e in (c.elts if isinstance(c, (ast.Tuple, ast.List, ast.Set)) else [c]):
                    v = lit(e)
                    if v and (WORD.match(v) or v.startswith('--')):
                        out.append(('command', v, n.lineno, ''))
        elif isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
            doc = (ast.get_docstring(n) or '').replace('\n', ' ')[:300]
            for d in n.decorator_list:
                t = ast.unparse(d)
                if re.search(r'(^|\.)tool\b', t):
                    out.append(('tool', n.name, n.lineno, doc))
                r = re.search(r'\.(route|get|post|put|delete|patch|command)\((?:[\'"]([^\'"]+))?', t)
                if r:
                    out.append(('command' if r[1] == 'command' else 'page', r[2] or n.name, n.lineno, doc))
    return (ast.get_docstring(tree) or '').strip(), out


BUTTON = r'<button[^>]*>\s*(?:<[^>]+>\s*)*([^<>{}\n]{2,60})'
RX = [('option', r'''["'](--[a-z][\w-]+)["']'''), ('command', r'^\s*(?:\|\s*)?"([a-z][\w-]*)"\s*(?:\|[^=\n]*)?=>'),
      ('command', r'''\bcase\s+["']([a-z][\w-]*)["']\s*:'''), ('command', r'''\.(?:command|registerCommand)\(\s*["']([^"']+)'''),
      ('page', r'''\.(?:get|post|put|delete|patch)\(\s*["'](/[^"']*)'''),
      ('command', r'''\b(?:argv|args|cmd|command|verb|action)(?:\[\d\])?\s*===?\s*["']([\w-]+)["']'''),
      ('button', BUTTON), ('label', r'''\b(?:label|title|placeholder|aria-label)\s*[:=]\s*["']([^"'{}<>\n]{2,80})["']''')]


def signs(path, src):
    ext, base, out, first = os.path.splitext(path)[1].lower(), os.path.basename(path), [], ''
    line = lambda i: src.count('\n', 0, i) + 1
    if ext == '.py':
        first, out = python_signs(src)
        out += [('button', m[1].strip(), line(m.start()), '') for m in re.finditer(BUTTON, src)]
    elif ext == '.md':
        m = re.match(r'---\s*\n(.*?)\n---', src, re.S)
        name = m and re.search(r'^name:\s*(.+)$', m[1], re.M)
        about = m and re.search(r'^description:\s*(.+)$', m[1], re.M)
        if about:
            kind = 'skill' if base.lower() == 'skill.md' else 'agent' if '/agents/' in '/' + path else 'command'
            first = about[1][:400]
            out.append((kind, name[1].strip() if name else base[:-3], 1, first))
        else:
            plain = re.sub(r'^```.*?^```', lambda f: re.sub(r'[^\n]', ' ', f[0]), src, flags=re.S | re.M)
            out += [('chapter', h[2].strip(), line(h.start()), '') for h in re.finditer(r'^(#{1,4})[ \t]+(.+)$', plain, re.M)]
    elif ext == '.json':
        data = json.loads(src)
        if isinstance(data, dict):
            first = str(data.get('description', ''))[:300]
            hooks = data.get('hooks')
            for event, groups in (hooks.items() if isinstance(hooks, dict) else ()):
                for g in groups if isinstance(groups, list) else ():
                    for h in (g.get('hooks') or []) if isinstance(g, dict) else ():
                        cmd = str(h.get('command', '')) + ' ' + ' '.join(map(str, h.get('args') or []))
                        hit = re.findall(r'([\w-]+\.(?:py|js|sh|ps1))', cmd)
                        out.append(('hook', f'{event}: {hit[-1] if hit else cmd[:60]}', 1, str(g.get('matcher', ''))))
            out += [('command', k, 1, str(v)[:200]) for key in ('scripts', 'bin') if isinstance(data.get(key), dict) for k, v in data[key].items()]
            if isinstance(data.get('mcpServers'), dict):
                out += [('tool', k, 1, '') for k in data['mcpServers']]
    elif ext in ('.yml', '.yaml') and '.github/workflows' in path:
        m = re.search(r'^name:\s*(.+)$', src, re.M)
        out.append(('robot', m[1].strip() if m else base, 1, ''))
    elif ext in CODE and ext != '.css':
        out += [(k, m[1].strip(), line(m.start()), '') for k, r in RX for m in re.finditer(r, src, re.M)]
    if not first and ext in CODE:
        m = re.match(r'\s*(?:#![^\n]*\n)?\s*((?:(?://|#|--|;)[^\n]*\n)+|/\*.*?\*/|<!--.*?-->|<#.*?#>)', src, re.S)
        first = re.sub(r'(?m)^\s*(//+!?|#+|--+|/\*+|\*/?|<!--|<#)\s?', '', m[1]).strip() if m else ''
    seen, uniq = set(), []
    for k, n, l, t in out:
        if n and n != '__main__' and n not in MOMENTS and not (k in ('button', 'label') and re.search(r'[$?="`]|[({\[]', n)) and (k, n) not in seen:
            seen.add((k, n))
            uniq.append({'kind': k, 'name': n, 'line': l, 'text': t})
    return ' '.join(first.split())[:500], uniq


def scan(root):
    root = os.path.abspath(root)
    if os.name == 'nt' and not root.startswith('\\\\'):
        root = '\\\\?\\' + root                                  # Windows hides every file with more than 259 letters in its path unless it is asked this way
    paths, skipped, closed = files(root)
    rows = [{'path': p, 'size': 0, 'status': 'failed', 'why': f'this folder could not be read: {type(e).__name__}', 'about': '', 'signs': []} for p, e in closed]
    for p in paths:
        full, base, ext = os.path.join(root, p.replace('/', os.sep)), os.path.basename(p), os.path.splitext(p)[1].lower()
        row = {'path': p, 'size': 0, 'status': 'read', 'why': '', 'about': '', 'signs': []}
        rows.append(row)
        try:
            row['size'] = os.path.getsize(full)
            if SECRET.search(base):
                row.update(status='secret', why='may hold a key or password: named, never opened')
                continue
            if row['size'] > BIG:
                row.update(status='named', why='very big file: named, not opened')
                continue
            raw = open(full, 'rb').read()
            wide = raw[:2] in (b'\xff\xfe', b'\xfe\xff')
            if b'\0' in raw[:4000] and not wide:
                row.update(status='named', why='picture, sound, program or data: named, not read')
                continue
            src = raw.decode('utf-16' if wide else 'utf-8-sig', 'replace').replace('\r\n', '\n')
            if ext in CODE and ('.min.' in base or (len(src) > 20000 and max(map(len, src.split('\n'))) > 5000)):
                row.update(status='packed', why='squeezed code made by a program: counted as one thing')
                continue
            row['about'], row['signs'] = signs(p, src)
        except (OSError, SyntaxError, ValueError, RecursionError) as e:
            row.update(status='failed', why=f'could not be read: {type(e).__name__}: {str(e)[:120]}')
    return {'project': os.path.basename(os.path.abspath(root)), 'root': root.removeprefix('\\\\?\\').replace('\\', '/'), 'files': rows, 'skipped': skipped}


def show(inv, word=''):
    for f in inv['files']:
        if word.lower() not in f['path'].lower():
            continue
        print(f"{f['path']}  [{f['status']}] {f['why']}{f['about'][:260]}")
        kinds = {}
        for s in f['signs']:
            kinds.setdefault(s['kind'], []).append(s['name'] + (f" ({s['text'][:110]})" if s['text'] and s['kind'] not in ('skill', 'agent') else ''))
        for k, v in kinds.items():
            print(f'  {k}: ' + ' | '.join(v))


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    if len(sys.argv) >= 3 and sys.argv[1] == 'show':
        show(json.load(open(sys.argv[2], encoding='utf-8')), ' '.join(sys.argv[3:]))
    elif len(sys.argv) == 3 and os.path.isdir(sys.argv[1]):
        inv = scan(sys.argv[1])
        if not inv['files']:
            sys.exit('This folder is empty: nothing to audit.')
        with open(sys.argv[2], 'w', encoding='utf-8') as f:
            json.dump(inv, f, ensure_ascii=False)
        by = {}
        for f in inv['files']:
            by[f['status']] = by.get(f['status'], 0) + 1
        print(len(inv['files']), 'files:', by, '|', sum(len(f['signs']) for f in inv['files']), 'signs of abilities | skipped folders:', inv['skipped'] or 'none')
        for f in inv['files']:
            if f['status'] == 'failed':
                print('FAILED', f['path'], f['why'])
    else:
        sys.exit(__doc__)
