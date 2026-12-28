#!/usr/bin/env python3
"""Mapa das aplicações de app/, sem chamada de modelo: inventário, grafo, custo, rota da revisão e retomada.

Uso:
  app_map.py inventory [REPO] [--json]                aplicações de app/ com stack, tipo e raiz
  app_map.py map [REPO] --app NOME [--json]           grava outputs/maintainability/map/<app>.json e .mmd
  app_map.py estimate [REPO] [--app NOME ...] [--model M] [--json]
                                                      tokens e custo estimados do parecer de cada aplicação
  app_map.py route [REPO] (--files F ... | --git RANGE) [--class ferramenta|produto|sensivel] [--model M] [--json]
                                                      segmento de cada arquivo do diff e os revisores que ele chama
  app_map.py run start [REPO] --app NOME ...          abre a execução do /bkhar:maintainability
  app_map.py run done [REPO] --app NOME --report CAMINHO
  app_map.py run show [REPO] [--json]                 o que falta; sai 0 com pendência, 1 sem execução aberta
  app_map.py run discard [REPO]
"""
import argparse
import glob
import io
import json
import os
import re
import subprocess
import sys
import unicodedata
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import risk  # noqa: E402
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'hooks', 'scripts'))
import _gitexe as gitexe  # noqa: E402

for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, 'reconfigure'):
        _stream.reconfigure(encoding='utf-8')

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL_DIR = os.path.join(os.path.dirname(HERE), 'skills', 'bks-maintainability-review')
SKIP_DIRS = {'bin', 'obj', 'node_modules', '.git', '.vs', '.idea', 'TestResults', 'packages', 'dist', 'vendor'}
OTHER_STACKS = (('package.json', 'Node'), ('go.mod', 'Go'), ('pom.xml', 'Java'), ('build.gradle', 'Java'),
                ('composer.json', 'PHP'), ('pyproject.toml', 'Python'), ('requirements.txt', 'Python'))
CRITERIA = {'.NET': 'dotnet.md', 'SQL': 'sql.md'}
DEFAULT_MODEL = 'claude-opus-5-5'
OUTPUT_TOKENS_PER_REPORT = 12000
TOKENS_PER_ROLE = 8000
LONG_METHOD = 30

TYPE_SIGNALS = (
    ('api', re.compile(r'\bWebApplication\b|\bMap(Get|Post|Put|Delete|Patch)\s*\(|\bControllerBase\b')),
    ('worker', re.compile(r'\bBackgroundService\b|\bIHostedService\b|\bServiceBase\b|\bHostFactory\b')),
    ('webservice', re.compile(r'\[ServiceContract|\[OperationContract|\bCoreWCF\b')),
    ('componente', re.compile(r'\[SqlFunction|\[SqlProcedure')),
)
FORBIDDEN_IN_DOMAIN = ('Microsoft.AspNetCore', 'Microsoft.EntityFrameworkCore', 'Dapper', 'Npgsql',
                       'Microsoft.Data.SqlClient', 'System.Data.SqlClient', 'Oracle.ManagedDataAccess',
                       'MySqlConnector', 'MongoDB', 'StackExchange.Redis', 'Confluent.Kafka', 'RabbitMQ',
                       'MediatR')
DB_HINT = re.compile(r'\b(Dapper|Npgsql|SqlClient|EntityFrameworkCore|DbContext|database/sql|pgx|sqlx|gorm)\b')
SQL_OBJECT = re.compile(r'\bCREATE\s+(?:OR\s+(?:ALTER|REPLACE)\s+)?(PROCEDURE|PROC|FUNCTION|VIEW|TABLE|TRIGGER)\s+'
                        r'([\[\]"\w\.]+)', re.I)
SQL_REF = re.compile(r'\b(?:EXEC(?:UTE)?|FROM|JOIN|INTO|UPDATE)\s+([\[\]"\w\.]+)', re.I)
METHOD_SIG = re.compile(r'^\s*(?:\[[^\]]*\]\s*)*(?:public|private|protected|internal)\b[^=;{]*\)\s*'
                        r'(?:where\b[^{]*)?\{?\s*$')
TYPE_DECL = re.compile(r'\b(class|record|interface|struct|enum)\b')
PUBLIC_TYPE = re.compile(r'^\s*public\s+(?:(?:static|sealed|abstract|partial|readonly)\s+)*'
                         r'(?:class|record|interface|struct|enum)\b', re.M)
SQL_KINDS = {'PROC': 'PROCEDURE'}


class MapError(Exception):
    """Pedido que o mapa não atende: a mensagem diz o que corrigir."""


def now():
    return datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def kebab(name):
    plain = unicodedata.normalize('NFKD', name).encode('ascii', 'ignore').decode('ascii')
    return re.sub(r'[^a-z0-9]+', '-', plain.lower()).strip('-')


def rel(repo, path):
    return os.path.relpath(path, repo).replace(os.sep, '/')


def read_text(path, limit=None):
    try:
        with io.open(path, encoding='utf-8', errors='replace') as fh:
            return fh.read(limit) if limit else fh.read()
    except OSError:
        return ''


def walk(root):
    for base, dirs, files in os.walk(root):
        dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS and not d.startswith('.'))
        for f in sorted(files):
            yield os.path.join(base, f)


def under(path, root):
    try:
        return os.path.commonpath([os.path.abspath(path), os.path.abspath(root)]) == os.path.abspath(root)
    except ValueError:
        return False


def git_commit(repo):
    try:
        out = subprocess.run([gitexe.git(repo), 'rev-parse', '--short', 'HEAD'], cwd=repo, capture_output=True, text=True)
        return out.stdout.strip() or None
    except OSError:
        return None


# ---------------------------------------------------------------- inventário

def _dotnet_types(paths):
    found = []
    for p in paths:
        if p.endswith(('.svc', '.asmx')):
            if 'webservice' not in found:
                found.append('webservice')
            continue
        text = read_text(p, 200000)
        for kind, rx in TYPE_SIGNALS:
            if kind not in found and rx.search(text):
                found.append(kind)
    return found


def _csproj_type(csproj):
    files = [p for p in walk(os.path.dirname(csproj)) if p.endswith(('.cs', '.svc', '.asmx'))]
    kinds = _dotnet_types(files)
    if kinds:
        return kinds[0]
    text = read_text(csproj)
    if '<PackageId>' in text:
        return 'componente'
    return 'biblioteca' if '<OutputType>' not in text else 'indeterminado'


def inventory(repo):
    app_root = os.path.join(repo, 'app')
    if not os.path.isdir(app_root):
        raise MapError('sem app/ em %s: não há aplicação para mapear' % repo)
    files = list(walk(app_root))
    apps, taken = [], []
    for sln in [f for f in files if f.endswith(('.slnx', '.sln'))]:
        root = os.path.dirname(sln)
        if any(under(root, t) for t in taken):
            continue
        parts = [f for f in files if f.endswith('.csproj') and under(f, root)]
        apps.append(_dotnet_app(repo, os.path.splitext(os.path.basename(sln))[0], root, sln, parts))
        taken.append(root)
    for csproj in [f for f in files if f.endswith('.csproj')]:
        if not any(under(csproj, t) for t in taken):
            root = os.path.dirname(csproj)
            apps.append(_dotnet_app(repo, os.path.splitext(os.path.basename(csproj))[0], root, csproj, [csproj]))
            taken.append(root)
    for proj in [f for f in files if f.endswith('.sqlproj')]:
        root = os.path.dirname(proj)
        if not any(under(root, t) for t in taken):
            apps.append(_app(repo, os.path.splitext(os.path.basename(proj))[0], 'SQL', ['sql'], root, proj))
            taken.append(root)
    loose = {}
    for f in files:
        if f.endswith('.sql') and not any(under(f, t) for t in taken):
            parts = rel(app_root, f).split('/')
            loose.setdefault(parts[0] if len(parts) > 1 else '.', []).append(f)
    for top in sorted(loose):
        root = app_root if top == '.' else os.path.join(app_root, top)
        apps.append(_app(repo, 'db-scripts' if top == '.' else top, 'SQL', ['sql'], root, None))
        taken.append(root)
    for f in files:
        root = os.path.dirname(f)
        for marker, stack in OTHER_STACKS:
            if os.path.basename(f) == marker and not any(under(root, t) for t in taken):
                apps.append(_app(repo, os.path.basename(root), stack, [], root, f))
                taken.append(root)
    return sorted(apps, key=lambda a: a['nome'])


def _app(repo, name, stack, kinds, root, entry):
    return {'nome': kebab(name), 'stack': stack, 'tipos': kinds or ['indeterminado'],
            'raiz': rel(repo, root), 'entrada': rel(repo, entry) if entry else None,
            'criterios': CRITERIA.get(stack)}


def _dotnet_app(repo, name, root, entry, parts):
    app = _app(repo, name, '.NET', [], root, entry)
    app['partes'], kinds = [], []
    for csproj in sorted(parts):
        kind = _csproj_type(csproj)
        app['partes'].append({'projeto': rel(repo, csproj), 'tipo': kind})
        if kind not in kinds and kind not in ('indeterminado', 'biblioteca'):
            kinds.append(kind)
    if not kinds and any(p['tipo'] == 'biblioteca' for p in app['partes']):
        kinds = ['componente']
    app['tipos'] = kinds or ['indeterminado']
    return app


def find_app(repo, name):
    for app in inventory(repo):
        if app['nome'] == kebab(name):
            return app
    raise MapError('aplicação %s não está no inventário de app/' % name)


# ---------------------------------------------------------------- mapa

def layer_of(path):
    parts = [p.lower() for p in re.split(r'[\\/]', path)]
    joined = '/'.join(parts)
    if any(p in ('tests', 'test') or p.endswith(('.tests', '.test')) for p in parts):
        return 'teste'
    if 'inbound' in joined:
        return 'adapter-entrada'
    if 'outbound' in joined:
        return 'adapter-saida'
    if any(p in ('ports', 'port') or p.endswith('.ports') for p in parts):
        return 'porta'
    if any(p in ('domain', 'core') or p.endswith('.domain') for p in parts):
        return 'dominio'
    if any(p in ('application', 'usecases') or p.endswith('.application') for p in parts):
        return 'aplicacao'
    if any(p == 'adapters' or p.endswith('.adapters') for p in parts):
        return 'adapter'
    return 'outro'


def long_methods(lines):
    found, i = [], 0
    while i < len(lines):
        line = lines[i]
        if METHOD_SIG.match(line) and not TYPE_DECL.search(line.split('(')[0]):
            depth, opened, j = 0, False, i
            while j < len(lines):
                depth += lines[j].count('{') - lines[j].count('}')
                opened = opened or '{' in lines[j]
                if opened and depth <= 0:
                    break
                if not opened and j > i + 1:
                    break
                j += 1
            if opened and j - i + 1 > LONG_METHOD:
                found.append({'linha': i + 1, 'linhas': j - i + 1})
            i = j + 1 if opened else i + 1
            continue
        i += 1
    return found


def _projects(repo, app):
    projects = {}
    for part in app.get('partes', []):
        path = os.path.join(repo, part['projeto'])
        text = read_text(path)
        name = os.path.splitext(os.path.basename(path))[0]
        refs = [os.path.splitext(os.path.basename(r.replace('\\', '/')))[0]
                for r in re.findall(r'<ProjectReference\s+Include="([^"]+)"', text)]
        projects[name] = {'projeto': part['projeto'], 'tipo': part['tipo'], 'camada': layer_of(name),
                          'referencias': refs, 'pacotes': re.findall(r'<PackageReference\s+Include="([^"]+)"', text),
                          'dir': os.path.dirname(path)}
    return projects


def _project_violations(projects):
    out = []
    for name, proj in sorted(projects.items()):
        for pkg in proj['pacotes']:
            if pkg.startswith('MediatR'):
                out.append({'regra': 'dispatcher', 'onde': proj['projeto'], 'detalhe': pkg})
        for ref in proj['referencias']:
            target = projects.get(ref)
            if proj['camada'] in ('dominio', 'porta') and target and target['camada'].startswith('adapter'):
                out.append({'regra': 'dependencia-invertida', 'onde': proj['projeto'],
                            'detalhe': '%s referencia %s' % (name, ref)})
    return out


def _cs_files(repo, projects):
    files = []
    for name, proj in sorted(projects.items()):
        nested = [p['dir'] for n, p in projects.items() if n != name and under(p['dir'], proj['dir'])
                  and p['dir'] != proj['dir']]
        for path in walk(proj['dir']):
            if not path.endswith('.cs') or any(under(path, d) for d in nested):
                continue
            text = read_text(path)
            lines = text.splitlines()
            r = rel(repo, path)
            layer = layer_of(r) if layer_of(r) != 'outro' else proj['camada']
            ns = re.search(r'^\s*namespace\s+([\w\.]+)', text, re.M)
            files.append({'arquivo': r, 'projeto': name, 'camada': layer,
                          'namespace': ns.group(1) if ns else None,
                          'usings': re.findall(r'^\s*using\s+(?:static\s+)?([\w\.]+)\s*;', text, re.M),
                          'linhas': len(lines), 'tipos_publicos': len(PUBLIC_TYPE.findall(text)),
                          'metodos_longos': long_methods(lines), 'bytes': len(text.encode('utf-8'))})
    return files


def _using_violations(files):
    ns_layer = {}
    for f in files:
        if f['namespace']:
            ns_layer.setdefault(f['namespace'], set()).add(f['camada'])
    out = []
    for f in files:
        if f['camada'] not in ('dominio', 'porta'):
            continue
        for u in f['usings']:
            if any(u == x or u.startswith(x + '.') for x in FORBIDDEN_IN_DOMAIN):
                out.append({'regra': 'dominio-com-infra', 'onde': f['arquivo'], 'detalhe': 'using ' + u})
            elif any(layer.startswith('adapter') for layer in ns_layer.get(u, ())):
                out.append({'regra': 'dependencia-invertida', 'onde': f['arquivo'], 'detalhe': 'using ' + u})
    return out


def map_dotnet(repo, app):
    projects = _projects(repo, app)
    files = _cs_files(repo, projects)
    totals = {'arquivos': len(files), 'linhas': sum(f['linhas'] for f in files),
              'tipos_publicos': sum(f['tipos_publicos'] for f in files),
              'metodos_longos': sum(len(f['metodos_longos']) for f in files)}
    edges = [[n, r] for n, p in sorted(projects.items()) for r in p['referencias'] if r in projects]
    parts = [{k: v for k, v in dict(p, nome=n).items() if k != 'dir'} for n, p in sorted(projects.items())]
    return {'partes': parts, 'arestas': edges, 'arquivos': files,
            'violacoes': _project_violations(projects) + _using_violations(files), 'totais': totals}


def _sql_name(raw):
    return re.sub(r'[\[\]"]', '', raw).lower()


def map_sql(repo, app):
    objects, files, texts = {}, [], {}
    for path in walk(os.path.join(repo, app['raiz'])):
        if not path.endswith('.sql'):
            continue
        text = read_text(path)
        r = rel(repo, path)
        texts[r] = text
        found = SQL_OBJECT.findall(text)
        for kind, raw in found:
            objects[_sql_name(raw)] = {'tipo': SQL_KINDS.get(kind.upper(), kind.upper()), 'arquivo': r}
        files.append({'arquivo': r, 'linhas': len(text.splitlines()), 'bytes': len(text.encode('utf-8')),
                      'objetos': [_sql_name(raw) for _, raw in found]})
    short = {}
    for full in objects:
        short.setdefault(full.split('.')[-1], []).append(full)
    edges = set()
    for f in files:
        refs = [_sql_name(raw) for raw in SQL_REF.findall(texts[f['arquivo']])]
        for src in f['objetos']:
            for name in refs:
                for t in ([name] if name in objects else short.get(name.split('.')[-1], [])):
                    if t != src:
                        edges.add((src, t))
    totals = {'arquivos': len(files), 'linhas': sum(f['linhas'] for f in files), 'objetos': len(objects)}
    objs = [{'nome': n, 'tipo': o['tipo'], 'arquivo': o['arquivo']} for n, o in sorted(objects.items())]
    return {'objetos': objs, 'arestas': [list(e) for e in sorted(edges)], 'arquivos': files,
            'violacoes': [], 'totais': totals}


def _node(name):
    return re.sub(r'[^A-Za-z0-9_]', '_', name)


def mermaid(stack, data, limit=80):
    out = ['graph LR']
    if stack == '.NET':
        for p in data['partes'][:limit]:
            out.append('  %s["%s<br/>%s"]:::%s' % (_node(p['nome']), p['nome'], p['camada'], _node(p['camada'])))
        for a, b in data['arestas']:
            out.append('  %s --> %s' % (_node(a), _node(b)))
        for layer, color in (('dominio', '#2d6a4f'), ('porta', '#40916c'), ('aplicacao', '#1d3557'),
                             ('adapter_entrada', '#9d0208'), ('adapter_saida', '#e85d04'),
                             ('adapter', '#e85d04'), ('teste', '#6c757d'), ('outro', '#495057')):
            out.append('  classDef %s fill:%s,color:#fff' % (layer, color))
    else:
        names = sorted({n for e in data['arestas'] for n in e})[:limit]
        out += ['  %s["%s"]' % (_node(n), n) for n in names]
        out += ['  %s --> %s' % (_node(a), _node(b)) for a, b in data['arestas'] if a in names and b in names]
    return '\n'.join(out) + '\n'


def build_map(repo, name):
    app = find_app(repo, name)
    if app['stack'] == '.NET':
        data = map_dotnet(repo, app)
    elif app['stack'] == 'SQL':
        data = map_sql(repo, app)
    else:
        raise MapError('stack %s sem mapa: o mapa cobre .NET e SQL' % app['stack'])
    data.update(app=app['nome'], stack=app['stack'], tipos=app['tipos'], raiz=app['raiz'],
                gerado_em=now(), commit=git_commit(repo))
    out_dir = os.path.join(repo, 'outputs', 'maintainability', 'map')
    os.makedirs(out_dir, exist_ok=True)
    with io.open(os.path.join(out_dir, app['nome'] + '.json'), 'w', encoding='utf-8', newline='\n') as fh:
        json.dump(data, fh, ensure_ascii=False, indent=1)
    with io.open(os.path.join(out_dir, app['nome'] + '.mmd'), 'w', encoding='utf-8', newline='\n') as fh:
        fh.write(mermaid(app['stack'], data))
    return data


# ---------------------------------------------------------------- custo

def load_price(model):
    try:
        with io.open(os.path.join(HERE, 'pricing.json'), encoding='utf-8') as fh:
            table = json.load(fh)
    except (OSError, ValueError):
        return None
    models = table.get('models', {})
    return models.get(model) or models.get(table.get('aliases', {}).get(model, ''))


def skill_tokens(stack):
    total = 0
    for pattern in ('SKILL.md', 'references/*.md', 'assets/template-parecer.html'):
        for p in glob.glob(os.path.join(SKILL_DIR, pattern)):
            if not p.endswith(('fundamentacao.md', 'catalogo-conceitos.md')):
                total += os.path.getsize(p)
    crit = CRITERIA.get(stack)
    if crit and os.path.isfile(os.path.join(SKILL_DIR, 'stacks', crit)):
        total += os.path.getsize(os.path.join(SKILL_DIR, 'stacks', crit))
    return total // 4


def cost(price, tokens_in, tokens_out):
    if not price:
        return None
    return round((tokens_in * price['input'] + tokens_out * price['output']) / 1000000.0, 2)


CODE_EXT = ('.cs', '.sql', '.csproj', '.slnx', '.sln', '.ts', '.go', '.java', '.php', '.py')


def estimate(repo, names=None, model=DEFAULT_MODEL):
    price = load_price(model)
    wanted = [kebab(n) for n in names] if names else None
    rows = []
    for app in inventory(repo):
        if wanted and app['nome'] not in wanted:
            continue
        code = sum(os.path.getsize(p) for p in walk(os.path.join(repo, app['raiz'])) if p.endswith(CODE_EXT))
        tokens_in = code // 4 + skill_tokens(app['stack'])
        reports = max(1, len(app['tipos']))
        tokens_out = OUTPUT_TOKENS_PER_REPORT * reports
        rows.append({'app': app['nome'], 'stack': app['stack'], 'pareceres': reports,
                     'tokens_entrada': tokens_in, 'tokens_saida': tokens_out,
                     'usd': cost(price, tokens_in, tokens_out)})
    total = {'tokens_entrada': sum(r['tokens_entrada'] for r in rows),
             'tokens_saida': sum(r['tokens_saida'] for r in rows)}
    total['usd'] = cost(price, total['tokens_entrada'], total['tokens_saida'])
    return {'modelo': model, 'preco_conhecido': bool(price), 'aplicacoes': rows, 'total': total}


# ---------------------------------------------------------------- rota da revisão

ROLE_OF = {
    'adapter-entrada': ('security', 'adapter de entrada: SEC-01 e SEC-03'),
    'adapter-saida-banco': ('security', 'adapter de saída de banco: SEC-01 e SEC-03'),
    'porta': ('architect', 'porta é contrato entre camadas'),
    'dominio': ('architect', 'domínio: premissa de agnosticismo'),
    'projeto': ('architect', 'arquivo de projeto muda a fronteira entre partes'),
}
CLASSES = risk.CLASSES
CLASS_NOTE = {
    'ferramenta': 'classe ferramenta: fumaça e linter, sem painel; security só se a peça tocar segredo ou '
                  'apagar dado, conferência do Gerente',
    'produto': 'classe produto: um revisor; troque o quality pelo tester quando o risco é de cobertura',
    'sensivel': 'classe sensível: painel completo',
}


def segment_of(repo, path):
    p = path.replace('\\', '/')
    low = p.lower()
    name = os.path.basename(low)
    if low.endswith('.md') or low.startswith('docs/'):
        return 'documentacao'
    if (re.search(r'(^|/)(tests?|__tests__)/', low) or re.search(r'\.tests?/', low)
            or name.endswith(('_test.go', '.test.ts', '.spec.ts', 'tests.cs'))):
        return 'teste'
    if name.endswith(('.csproj', '.slnx', '.sln', '.props', '.targets')):
        return 'projeto'
    if name.endswith('.sql'):
        return 'sql'
    if name.endswith('.repository.ts'):
        return 'adapter-saida-banco'
    if name.endswith('.ts') and re.search(r'(^|/)(routes|plugins|handlers|consumers|workers|processors|graph)/', low):
        return 'adapter-entrada'
    go = re.search(r'internal/adapter/([^/]+)/', low)
    if go:
        if DB_HINT.search(read_text(os.path.join(repo, p), 100000)):
            return 'adapter-saida-banco'
        return 'adapter-entrada' if re.search(r'http|grpc|consumer|handler', go.group(1)) else 'adapter-saida'
    layer = layer_of(p)
    if layer in ('adapter-saida', 'adapter'):
        return 'adapter-saida-banco' if DB_HINT.search(read_text(os.path.join(repo, p), 100000)) else 'adapter-saida'
    if layer in ('adapter-entrada', 'porta', 'dominio', 'aplicacao'):
        return layer
    return 'codigo'


def changed_files(repo, git_range):
    out = subprocess.run([gitexe.git(repo), 'diff', '--name-only', git_range], cwd=repo, capture_output=True, text=True)
    if out.returncode != 0:
        raise MapError('git diff %s falhou: %s' % (git_range, out.stderr.strip()))
    return [l for l in out.stdout.splitlines() if l.strip()]


def route(repo, files, model=DEFAULT_MODEL, risk_class='produto'):
    declared = risk_class or risk.DEFAULT_CLASS
    try:
        rigor = risk.rigor_of(repo)
        risk_class = risk.effective_class(declared, rigor)
    except risk.RiskError as exc:
        raise MapError('%s' % exc)
    rows = [{'arquivo': f, 'segmento': segment_of(repo, f)} for f in files]
    roles, reasons = [], {}
    code = any(r['segmento'] != 'documentacao' for r in rows)
    if code and risk_class != 'ferramenta':
        base = ('tester', 'quality', 'security') if risk_class == 'sensivel' else ('quality',)
        for role in base:
            roles.append(role)
            reasons[role] = ['há diff de código, classe %s' % risk_class]
    for r in rows:
        hit = None if risk_class == 'ferramenta' else ROLE_OF.get(r['segmento'])
        if not hit:
            continue
        role, why = hit
        if role not in roles:
            roles.append(role)
        line = '%s (%s)' % (why, r['arquivo'])
        if line not in reasons.setdefault(role, []):
            reasons[role].append(line)
    size = sum(os.path.getsize(os.path.join(repo, r['arquivo'])) for r in rows
               if os.path.isfile(os.path.join(repo, r['arquivo'])))
    tokens_in = (size // 4 + TOKENS_PER_ROLE) * len(roles)
    tokens_out = 3000 * len(roles)
    note = CLASS_NOTE[risk_class]
    if risk_class != declared:
        note = 'rigor %s limita a classe %s a %s; %s' % (rigor, declared, risk_class, note)
    return {'classe': risk_class, 'classe_declarada': declared, 'rigor': rigor, 'nota': note,
            'arquivos': rows, 'revisores': roles,
            'motivos': reasons,
            'escrita': any(r['segmento'] == 'documentacao' for r in rows),
            'estimativa': {'modelo': model, 'tokens_entrada': tokens_in, 'tokens_saida': tokens_out,
                           'usd': cost(load_price(model), tokens_in, tokens_out)}}


# ---------------------------------------------------------------- retomada

def run_path(repo):
    return os.path.join(repo, 'outputs', 'maintainability', 'run.json')


def run_read(repo):
    if not os.path.isfile(run_path(repo)):
        return None
    with io.open(run_path(repo), encoding='utf-8') as fh:
        return json.load(fh)


def run_write(repo, data):
    os.makedirs(os.path.dirname(run_path(repo)), exist_ok=True)
    with io.open(run_path(repo), 'w', encoding='utf-8', newline='\n') as fh:
        json.dump(data, fh, ensure_ascii=False, indent=1)


def pending(data):
    return [a for a, s in data['apps'].items() if s['estado'] != 'feito']


def run_start(repo, names):
    current = run_read(repo)
    if current and pending(current):
        raise MapError('execução de %s com %d pendente(s): retome com run show ou descarte com run discard'
                       % (current['inicio'], len(pending(current))))
    known = {a['nome'] for a in inventory(repo)}
    apps = [kebab(n) for n in names]
    missing = [a for a in apps if a not in known]
    if missing:
        raise MapError('fora do inventário: %s' % ', '.join(missing))
    data = {'inicio': now(), 'commit': git_commit(repo),
            'apps': {a: {'estado': 'pendente', 'parecer': None} for a in apps}}
    run_write(repo, data)
    return data


def run_done(repo, name, report):
    data = run_read(repo)
    app = kebab(name)
    if not data or app not in data['apps']:
        raise MapError('%s não está na execução aberta' % name)
    if not os.path.isfile(os.path.join(repo, report)):
        raise MapError('parecer %s não existe: só conta como feito o que está gravado' % report)
    data['apps'][app] = {'estado': 'feito', 'parecer': report.replace('\\', '/'), 'fim': now()}
    run_write(repo, data)
    return data


# ---------------------------------------------------------------- CLI

def _usd(v):
    return 'US$ %.2f' % v if v is not None else 'preço desconhecido'


def _print_inventory(apps):
    print('%-24s %-7s %-22s %s' % ('Aplicação', 'Stack', 'Tipo', 'Raiz'))
    for a in apps:
        note = '' if a['criterios'] else '   stack sem critérios'
        print('%-24s %-7s %-22s %s%s' % (a['nome'], a['stack'], ', '.join(a['tipos']), a['raiz'], note))


def _cmd_run(repo, sub, args):
    if sub == 'start':
        if not args.app:
            raise MapError('run start pede --app')
        print('execução aberta: %s' % ', '.join(run_start(repo, args.app)['apps']))
    elif sub == 'done':
        if not args.app or not args.report:
            raise MapError('run done pede --app e --report')
        left = pending(run_done(repo, args.app[0], args.report))
        print('pendentes: %s' % (', '.join(left) if left else 'nenhuma, execução completa'))
    elif sub == 'show':
        data = run_read(repo)
        if not data or not pending(data):
            print('sem execução aberta')
            return 1
        if args.json:
            print(json.dumps(data, ensure_ascii=False, indent=1))
        else:
            for a, s in data['apps'].items():
                print('%-24s %s %s' % (a, s['estado'], s.get('parecer') or ''))
    elif sub == 'discard':
        if os.path.isfile(run_path(repo)):
            os.remove(run_path(repo))
        print('execução descartada')
    else:
        raise MapError('run pede start, done, show ou discard')
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description='mapa das aplicações de app/')
    ap.add_argument('cmd', choices=('inventory', 'map', 'estimate', 'route', 'run'))
    ap.add_argument('rest', nargs='*')
    ap.add_argument('--app', action='append')
    ap.add_argument('--files', nargs='+')
    ap.add_argument('--git')
    ap.add_argument('--class', dest='cls', default='produto')
    ap.add_argument('--model', default=DEFAULT_MODEL)
    ap.add_argument('--report')
    ap.add_argument('--json', action='store_true')
    args = ap.parse_args(argv)
    rest = list(args.rest)
    sub = rest.pop(0) if args.cmd == 'run' and rest else None
    repo = os.path.abspath(rest[0]) if rest else os.getcwd()
    try:
        if args.cmd == 'inventory':
            apps = inventory(repo)
            if args.json:
                print(json.dumps(apps, ensure_ascii=False, indent=1))
            else:
                _print_inventory(apps)
        elif args.cmd == 'map':
            if not args.app:
                raise MapError('map pede --app')
            for name in args.app:
                data = build_map(repo, name)
                if args.json:
                    print(json.dumps(data, ensure_ascii=False, indent=1))
                else:
                    print('%s: %s; %d violação(ões) -> outputs/maintainability/map/%s.json e .mmd'
                          % (data['app'], ', '.join('%s %s' % (v, k) for k, v in data['totais'].items()),
                             len(data['violacoes']), data['app']))
        elif args.cmd == 'estimate':
            est = estimate(repo, args.app, args.model)
            if args.json:
                print(json.dumps(est, ensure_ascii=False, indent=1))
            else:
                for r in est['aplicacoes']:
                    print('%-24s %d parecer(es)  ~%d tokens de entrada  ~%d de saída  %s'
                          % (r['app'], r['pareceres'], r['tokens_entrada'], r['tokens_saida'], _usd(r['usd'])))
                t = est['total']
                print('total (%s, teto sem cache): ~%d + ~%d tokens, %s'
                      % (est['modelo'], t['tokens_entrada'], t['tokens_saida'], _usd(t['usd'])))
        elif args.cmd == 'route':
            if not args.files and not args.git:
                raise MapError('route pede --files ou --git')
            res = route(repo, args.files or changed_files(repo, args.git), args.model, args.cls)
            if args.json:
                print(json.dumps(res, ensure_ascii=False, indent=1))
            else:
                for r in res['arquivos']:
                    print('%-22s %s' % (r['segmento'], r['arquivo']))
                print(res['nota'])
                for role in res['revisores']:
                    print('-> %s: %s' % (role, '; '.join(res['motivos'][role])))
                e = res['estimativa']
                print('estimativa: ~%d + ~%d tokens, %s' % (e['tokens_entrada'], e['tokens_saida'], _usd(e['usd'])))
        else:
            return _cmd_run(repo, sub, args)
    except MapError as exc:
        print('app_map: %s' % exc, file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
