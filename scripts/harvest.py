#!/usr/bin/env python3
"""Índice das decisões e dos casos de repos/ do vault e do próprio kit, incremental e sem modelo, mais as checagens do harvest.

Uso:
  harvest.py index [VAULT]                 atualiza knowledge/wiki/experiencia/_index.json, com o kit em kit/bks-harness
  harvest.py themes [VAULT] [--json]       contagem por tema, para a consolidação
  harvest.py check --page ARQUIVO [VAULT]  recusa página com termo da lista de bloqueio ou dado sensível
  harvest.py stale REPO [VAULT]            sai 1 quando o projeto tem ADR ou caso mais novo que o índice
  harvest.py pending [VAULT] [--json]      experiência promovida que ainda não entrou numa página
  harvest.py consolidated --file F --page P [VAULT]   marca a promovida como consolidada na página
VAULT padrão: BKS_VAULT.
"""
import glob
import hashlib
import io
import json
import os
import re
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import learning  # noqa: E402

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

KIT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KIT_NAME = 'bks-harness'
FULL = ('backside', 'private')
HISTORY = ('old',)
CONCEPT_ONLY = {'w3': ('nquantic',)}
DATE = re.compile(r'\b(\d{4}-\d{2}-\d{2})\b')
STATUS = re.compile(r'(?i)status\W{0,6}\s*([a-zà-ú-]+)')
STATES = {
    'aceita': 'aceita', 'aceito': 'aceita', 'accepted': 'aceita',
    'proposta': 'proposta', 'proposto': 'proposta', 'proposed': 'proposta',
    'superada': 'superada', 'superado': 'superada', 'superseded': 'superada',
    'substituída': 'superada', 'substituído': 'superada', 'substituida': 'superada',
    'revertida': 'revertida', 'revertido': 'revertida', 'reverted': 'revertida',
    'rejeitada': 'rejeitada', 'rejeitado': 'rejeitada', 'rejected': 'rejeitada', 'recusada': 'rejeitada',
    'depreciada': 'depreciada', 'deprecated': 'depreciada', 'cancelada': 'cancelada',
}


def state(head):
    """Primeiro estado conhecido do cabeçalho; palavra solta depois de 'status' não é estado."""
    return next((STATES[m.group(1).lower()] for m in STATUS.finditer(head) if m.group(1).lower() in STATES), None)
THEMES = (
    ('dados', r'banco|dapper|ef core|\bsql\b|postgres|schema|migration|reposit[óo]rio|oracle|mongo'),
    ('mensageria', r'rabbit|kafka|\bfila|mensageria|consumer'),
    ('seguranca', r'seguran[çc]a|autoriza|autentica|keycloak|segredo|\bpii\b|lgpd'),
    ('observabilidade', r'opentelemetry|telemetria|\blogging\b|\btrace|m[ée]trica|observabilidade'),
    ('teste', r'\bteste|xunit|testcontainers|\btdd\b|\beval'),
    ('api', r'\bapi\b|endpoint|minimal api|\brest\b|grpc|contrato'),
    ('infra', r'docker|kubernetes|deploy|\binfra|\bci\b|openshift'),
    ('frontend', r'react|front|\btela|\bui\b|mobile'),
    ('arquitetura', r'hexagonal|pipeline|\bporta|adapter|dom[íi]nio|\bddd\b|arquitetura|\bsdk\b|sess[ãa]o'),
    ('processo', r'processo|workflow|harness|plugin|m[ée]todo|\bsdd\b'),
)


def index_path(vault):
    return os.path.join(vault, 'knowledge', 'wiki', 'experiencia', '_index.json')


def promoted_dir(vault):
    return os.path.join(vault, 'knowledge', 'wiki', 'experiencia', '_promovidas')


def _full_projects(vault):
    """Projetos cuja experiência entra no vault: os de categoria inteira, o histórico e o kit."""
    out = {learning._slug(KIT_NAME)}
    for cat in FULL + HISTORY:
        for d in glob.glob(os.path.join(vault, 'repos', cat, '*')):
            if os.path.isdir(d):
                out.add(learning._slug(os.path.basename(d)))
    return out


def _promoted(vault):
    """Entradas da experiência que o /bkhar:retro promoveu ao vault, uma por arquivo."""
    out = {}
    allowed = _full_projects(vault)
    for f in sorted(glob.glob(os.path.join(promoted_dir(vault), '*.md'))):
        m = learning.meta(f)
        if learning._slug(m.get('projeto') or '') not in allowed:
            continue
        rule = ' '.join(learning._body(f).replace('#', ' ').split())
        rule = re.sub(r'^Experiência proposta\s*', '', rule)
        if check_page(vault, rule + '\n' + ' '.join(m.values())):
            continue
        key = os.path.relpath(f, vault).replace(os.sep, '/')
        out[key] = {'projeto': m.get('projeto'), 'categoria': 'experiencia', 'tipo': m.get('tipo'),
                    'tema': theme(rule), 'data': m.get('data'), 'titulo': rule[:160],
                    'estado': m.get('status'), 'arquivo': key, 'origem': m.get('origem'),
                    'contradiz': m.get('contradiz'), 'pagina': m.get('pagina'), 'mtime': os.path.getmtime(f)}
    return out


def pending(vault):
    return [e for e in _promoted(vault).values() if e['estado'] != 'consolidada']


def consolidated(vault, path, page):
    """Marca a experiência promovida como consolidada na página do tema; recusa caminho fora do lugar."""
    folder = os.path.normcase(os.path.abspath(promoted_dir(vault)))
    target = os.path.abspath(path if os.path.isabs(path) else os.path.join(vault, path))
    if os.path.normcase(os.path.dirname(target)) != folder or not os.path.isfile(target):
        raise ValueError('%s não é experiência promovida em knowledge/wiki/experiencia/_promovidas/' % path)
    rel = page.replace('\\', '/')
    if not learning.PAGE.match(rel) or not os.path.isfile(os.path.join(vault, 'knowledge', 'wiki', *rel.split('/'))):
        raise ValueError('página %r não existe em knowledge/wiki/experiencia/' % page)
    m = learning.meta(target)
    m.update(status='consolidada', pagina=rel, consolidada_em=time.strftime('%Y-%m-%d'))
    learning._write(target, m, learning._body(target))
    return target


def blocklist_path(vault):
    return os.path.join(vault, 'knowledge', 'wiki', 'experiencia', '_bloqueio.txt')


def theme(text):
    low = text.lower()
    return next((name for name, rx in THEMES if re.search(rx, low)), 'geral')


def _read(path):
    with io.open(path, encoding='utf-8', errors='replace') as fh:
        return fh.read()


def _decision_files(proj_dir):
    files = sorted(glob.glob(os.path.join(proj_dir, 'decisions', 'ADR-*.md')))
    learn = os.path.join(proj_dir, 'LEARNINGS.md')
    if os.path.isfile(learn):
        files.append(learn)
    return files


def _rel(vault, path, kit):
    if kit and os.path.normcase(os.path.abspath(path)).startswith(os.path.normcase(os.path.abspath(kit)) + os.sep):
        return 'kit/%s/%s' % (KIT_NAME, os.path.relpath(path, kit).replace(os.sep, '/'))
    return os.path.relpath(path, vault).replace(os.sep, '/')


def sources(vault, kit=None):
    """(caminho, categoria, projeto, historico, conceito) de cada arquivo que entra no índice.

    O kit fica fora do vault; com kit, as decisões dele entram na categoria kit.
    """
    out = [(f, 'kit', KIT_NAME, False, False) for f in _decision_files(kit)] if kit else []
    for cat_dir in sorted(glob.glob(os.path.join(vault, 'repos', '*'))):
        cat = os.path.basename(cat_dir)
        if not os.path.isdir(cat_dir) or (cat not in FULL + HISTORY and cat not in CONCEPT_ONLY):
            continue
        for proj_dir in sorted(glob.glob(os.path.join(cat_dir, '*'))):
            proj = os.path.basename(proj_dir)
            if not os.path.isdir(proj_dir) or (cat in CONCEPT_ONLY and proj not in CONCEPT_ONLY[cat]):
                continue
            for f in _decision_files(proj_dir):
                out.append((f, cat, proj, cat in HISTORY, cat in CONCEPT_ONLY))
    return out


def _key(vault, path, concept, kit=None):
    rel = _rel(vault, path, kit)
    if concept:
        return '%s:%s' % (rel.split('/')[2], hashlib.sha1(rel.encode('utf-8')).hexdigest()[:12])
    return rel


def _parse(path, cat, proj, historic, concept):
    text = _read(path)
    if os.path.basename(path) == 'LEARNINGS.md':
        chunks = re.split(r'(?m)^## ', text)[1:]
        items = [('learning', c.splitlines()[0].strip(), c) for c in chunks
                 if c.strip() and '{{' not in c.splitlines()[0]]
    else:
        title = next((l[2:].strip() for l in text.splitlines() if l.startswith('# ')), os.path.basename(path))
        items = [('adr', title, text)]
    entries = []
    for kind, title, body in items:
        head = '\n'.join(body.splitlines()[:15])
        d = DATE.search(title) or DATE.search(head)
        e = {'projeto': proj, 'categoria': cat, 'tipo': kind, 'tema': theme(title + '\n' + body[:600]),
             'data': d.group(1) if d else None}
        if concept:
            e['conceito'] = True
        else:
            e.update(titulo=title, estado=state(head), arquivo=None)
            if historic:
                e['historico'] = True
        entries.append(e)
    return entries


def index(vault, kit=None):
    path = index_path(vault)
    old = json.loads(_read(path)) if os.path.isfile(path) else {}
    files_old, entries_old = old.get('arquivos', {}), old.get('entradas', {})
    files, entries, reread = {}, {}, 0
    for f, cat, proj, historic, concept in sources(vault, kit):
        fkey = _key(vault, f, concept, kit)
        mtime = os.path.getmtime(f)
        cached = files_old.get(fkey)
        if cached and cached['mtime'] == mtime and all(k in entries_old for k in cached['entradas']):
            files[fkey] = cached
            entries.update({k: entries_old[k] for k in cached['entradas']})
            continue
        reread += 1
        keys = []
        for n, e in enumerate(_parse(f, cat, proj, historic, concept)):
            k = fkey if e['tipo'] == 'adr' else '%s#%d' % (fkey, n + 1)
            if not concept:
                e['arquivo'] = _rel(vault, f, kit)
            e['mtime'] = mtime
            entries[k] = e
            keys.append(k)
        files[fkey] = {'mtime': mtime, 'entradas': keys}
    entries.update(_promoted(vault))
    data = {'atualizado_ts': time.time(), 'arquivos': files, 'entradas': entries}
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with io.open(path, 'w', encoding='utf-8', newline='\n') as fh:
        json.dump(data, fh, ensure_ascii=False, indent=1)
    data['relidos'] = reread
    return data


def themes(vault):
    path = index_path(vault)
    if not os.path.isfile(path):
        return {}
    out = {}
    for e in json.loads(_read(path))['entradas'].values():
        out[e['tema']] = out.get(e['tema'], 0) + 1
    return dict(sorted(out.items(), key=lambda kv: -kv[1]))


def check_page(vault, text):
    hits = []
    bl = blocklist_path(vault)
    if os.path.isfile(bl):
        low = text.lower()
        for term in _read(bl).splitlines():
            term = term.strip()
            if term and not term.startswith('#') and term.lower() in low:
                hits.append('termo bloqueado: %s' % term)
    return hits + learning.scrub(text)


def stale(repo, vault):
    if not vault:
        return False
    files = glob.glob(os.path.join(repo, 'decisions', 'ADR-*.md'))
    learn = os.path.join(repo, 'LEARNINGS.md')
    if os.path.isfile(learn):
        files.append(learn)
    if not files:
        return False
    path = index_path(vault)
    last = json.loads(_read(path)).get('atualizado_ts', 0) if os.path.isfile(path) else 0
    return max(os.path.getmtime(f) for f in files) > last


def main(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)
    as_json = '--json' in args
    args = [a for a in args if a != '--json']
    page = path = None
    for flag in ('--page', '--file'):
        if flag in args:
            i = args.index(flag)
            if i + 1 >= len(args):
                print(__doc__)
                return 2
            if flag == '--page':
                page = args[i + 1]
            else:
                path = args[i + 1]
            del args[i:i + 2]
    if not args or args[0] not in ('index', 'themes', 'check', 'stale', 'pending', 'consolidated'):
        print(__doc__)
        return 2
    cmd, rest = args[0], args[1:]
    if cmd == 'stale':
        repo = os.path.abspath(rest[0] if rest else os.getcwd())
        vault = rest[1] if len(rest) > 1 else os.environ.get('BKS_VAULT')
        pend = stale(repo, vault)
        print('harvest pendente' if pend else 'harvest em dia')
        return 1 if pend else 0
    vault = rest[0] if rest else os.environ.get('BKS_VAULT')
    if not vault or not os.path.isdir(os.path.join(vault, 'repos')):
        print('vault sem repos/: defina BKS_VAULT ou passe o caminho')
        return 2
    if cmd == 'index':
        data = index(vault, KIT_ROOT)
        print('índice: %d entradas, %d arquivo(s) relido(s)' % (len(data['entradas']), data['relidos']))
    elif cmd == 'themes':
        t = themes(vault)
        print(json.dumps(t, ensure_ascii=False) if as_json else '\n'.join('%-16s %d' % kv for kv in t.items()))
    elif cmd == 'pending':
        found = pending(vault)
        if as_json:
            print(json.dumps(found, ensure_ascii=False, indent=1))
        else:
            for e in found:
                print('%-10s %-16s %s  (%s)' % (e['tipo'], e['tema'], e.get('arquivo') or 'conceito',
                                                 e.get('origem') or '—'))
            print('%d experiência(s) promovida(s) sem página' % len(found))
    elif cmd == 'consolidated':
        if not path or not page:
            print('consolidated pede --file e --page')
            return 2
        try:
            print(consolidated(vault, path, page))
        except ValueError as exc:
            print('recusado: %s' % exc)
            return 1
    elif cmd == 'check':
        hits = check_page(vault, _read(page))
        print('\n'.join(hits) or 'página limpa')
        return 1 if hits else 0
    return 0


if __name__ == '__main__':
    sys.exit(main())
