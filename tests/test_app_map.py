"""Testes do scripts/app_map.py: inventário, mapa com violações, estimativa, rota da revisão e retomada.

Uso: python tests/test_app_map.py
"""
import importlib.util
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT = os.path.join(ROOT, 'scripts', 'app_map.py')
spec = importlib.util.spec_from_file_location('app_map', SCRIPT)
am = importlib.util.module_from_spec(spec)
spec.loader.exec_module(am)

failures = []
checks = 0


def check(name, condition, detail=''):
    global checks
    checks += 1
    if condition:
        print('  ok    %s' % name)
    else:
        print('  FALHA %s' % name)
        if detail:
            print('          %s' % detail)
        failures.append(name)


def write(root, rel, text):
    path = os.path.join(root, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with io.open(path, 'w', encoding='utf-8', newline='') as fh:
        fh.write(text)


def csproj(refs=(), pkgs=(), sdk='Microsoft.NET.Sdk'):
    items = ''.join('<ProjectReference Include="..\\%s\\%s.csproj" />' % (r, r) for r in refs)
    items += ''.join('<PackageReference Include="%s" Version="1.0.0" />' % p for p in pkgs)
    return '<Project Sdk="%s"><ItemGroup>%s</ItemGroup></Project>\n' % (sdk, items)


LONG_BODY = '\n'.join('        x += %d;' % i for i in range(40))


def project():
    root = tempfile.mkdtemp(prefix='app-map-')
    base = 'app/Pedidos'
    write(root, 'STATUS.md', '# STATUS\n')
    write(root, base + '/Pedidos.slnx', '<Solution />\n')
    write(root, base + '/Pedidos.Domain/Pedidos.Domain.csproj', csproj(refs=['Pedidos.Adapters.Outbound']))
    write(root, base + '/Pedidos.Domain/Pedido.cs',
          'using System;\nusing Dapper;\nusing Pedidos.Adapters.Outbound;\n'
          'namespace Pedidos.Domain;\npublic record Pedido(Guid Id);\n')
    write(root, base + '/Pedidos.Application/Pedidos.Application.csproj',
          csproj(refs=['Pedidos.Domain'], pkgs=['MediatR']))
    write(root, base + '/Pedidos.Application/Criar.cs',
          'namespace Pedidos.Application;\npublic class Criar\n{\n    public int Run(int x)\n    {\n'
          + LONG_BODY + '\n        return x;\n    }\n}\n')
    write(root, base + '/Pedidos.Adapters.Outbound/Pedidos.Adapters.Outbound.csproj',
          csproj(pkgs=['Dapper']))
    write(root, base + '/Pedidos.Adapters.Outbound/Repo.cs',
          'using Dapper;\nnamespace Pedidos.Adapters.Outbound;\npublic class Repo {}\n')
    write(root, base + '/Pedidos.Adapters.Inbound/Pedidos.Adapters.Inbound.csproj',
          csproj(refs=['Pedidos.Application'], sdk='Microsoft.NET.Sdk.Web'))
    write(root, base + '/Pedidos.Adapters.Inbound/Program.cs',
          'var app = WebApplication.Create();\napp.MapGet("/p", () => 1);\napp.Run();\n')
    write(root, 'app/db/tabelas.sql', 'CREATE TABLE dbo.pedido (id int);\n')
    write(root, 'app/db/procs.sql',
          'CREATE OR ALTER PROCEDURE dbo.listar AS SELECT * FROM dbo.pedido;\n')
    write(root, 'app/front/package.json', '{}\n')
    return root


def run(*args):
    out = subprocess.run([sys.executable, SCRIPT] + list(args), capture_output=True, text=True,
                         encoding='utf-8')
    return out.returncode, out.stdout + out.stderr


def test_inventory():
    print('\ninventário')
    root = project()
    try:
        apps = {a['nome']: a for a in am.inventory(root)}
        check('acha a solução .NET, a pasta SQL e o Node', set(apps) == {'pedidos', 'db', 'front'}, apps)
        check('.NET com tipo api pelo Program.cs', apps['pedidos']['tipos'] == ['api'], apps['pedidos'])
        check('partes da solução listadas', len(apps['pedidos']['partes']) == 4, apps['pedidos'])
        check('SQL solto vira aplicação', apps['db']['stack'] == 'SQL' and apps['db']['criterios'] == 'sql.md')
        check('stack sem critérios marcada', apps['front']['criterios'] is None, apps['front'])
        empty = tempfile.mkdtemp(prefix='app-map-')
        try:
            am.inventory(empty)
            check('sem app/ recusa', False)
        except am.MapError:
            check('sem app/ recusa', True)
        finally:
            shutil.rmtree(empty)
    finally:
        shutil.rmtree(root)


def test_map():
    print('\nmapa')
    root = project()
    try:
        data = am.build_map(root, 'pedidos')
        rules = sorted((v['regra'], v['detalhe']) for v in data['violacoes'])
        check('MediatR acusado como dispatcher', ('dispatcher', 'MediatR') in rules, rules)
        check('domínio referenciando adapter acusado',
              any(r == 'dependencia-invertida' and 'referencia' in d for r, d in rules), rules)
        check('using Dapper no domínio acusado', ('dominio-com-infra', 'using Dapper') in rules, rules)
        check('using de namespace de adapter no domínio acusado',
              ('dependencia-invertida', 'using Pedidos.Adapters.Outbound') in rules, rules)
        check('adapter com Dapper não é violação',
              not any('Repo.cs' in v['onde'] for v in data['violacoes']), data['violacoes'])
        check('método longo medido', data['totais']['metodos_longos'] == 1, data['totais'])
        check('arestas entre projetos', ['Pedidos.Domain', 'Pedidos.Adapters.Outbound'] in data['arestas'])
        out = os.path.join(root, 'outputs', 'maintainability', 'map')
        check('grava .json e .mmd', os.path.isfile(os.path.join(out, 'pedidos.json'))
              and os.path.isfile(os.path.join(out, 'pedidos.mmd')))
        with io.open(os.path.join(out, 'pedidos.mmd'), encoding='utf-8') as fh:
            check('Mermaid começa com graph LR', fh.read().startswith('graph LR'))
        sql = am.build_map(root, 'db')
        check('SQL: objetos e dependência pelo corpo',
              sql['totais']['objetos'] == 2 and ['dbo.listar', 'dbo.pedido'] in sql['arestas'], sql)
        try:
            am.build_map(root, 'front')
            check('stack sem mapa recusa', False)
        except am.MapError:
            check('stack sem mapa recusa', True)
    finally:
        shutil.rmtree(root)


def test_estimate():
    print('\nestimativa')
    root = project()
    try:
        est = am.estimate(root, ['pedidos'])
        row = est['aplicacoes'][0] if est['aplicacoes'] else {}
        check('estima só a aplicação pedida', [r['app'] for r in est['aplicacoes']] == ['pedidos'], est)
        check('preço achado pelo pricing.json ao lado do script', est['preco_conhecido'] and row.get('usd'), est)
        check('entrada inclui a skill', row.get('tokens_entrada', 0) > am.skill_tokens('.NET') > 0, row)
        unknown = am.estimate(root, ['pedidos'], model='modelo-inexistente')
        check('modelo sem preço não inventa custo', unknown['total']['usd'] is None, unknown)
    finally:
        shutil.rmtree(root)


def test_route():
    print('\nrota da revisão')
    root = project()
    try:
        base = 'app/Pedidos/'
        files = [base + 'Pedidos.Adapters.Inbound/Program.cs', base + 'Pedidos.Adapters.Outbound/Repo.cs',
                 base + 'Pedidos.Domain/Pedido.cs', 'README.md']
        res = am.route(root, files, risk_class='sensivel')
        seg = {r['arquivo'].split('/')[-1]: r['segmento'] for r in res['arquivos']}
        check('segmentos por pasta e conteúdo',
              seg == {'Program.cs': 'adapter-entrada', 'Repo.cs': 'adapter-saida-banco',
                      'Pedido.cs': 'dominio', 'README.md': 'documentacao'}, seg)
        check('sensível chama tester, quality, security e architect',
              res['revisores'] == ['tester', 'quality', 'security', 'architect'], res['revisores'])
        prod = am.route(root, files)
        check('classe ausente vale produto: um revisor mais os do segmento',
              prod['classe'] == 'produto' and prod['revisores'] == ['quality', 'security', 'architect'],
              prod['revisores'])
        dom = am.route(root, [base + 'Pedidos.Domain/Pedido.cs'], risk_class='sensivel')
        check('sensível chama security mesmo sem adapter', 'security' in dom['revisores'], dom['revisores'])
        tool = am.route(root, ['scripts/lab.sh', 'docs/lab.md'], risk_class='ferramenta')
        check('ferramenta não chama painel e diz por quê',
              tool['revisores'] == [] and 'fumaça' in tool['nota'] and tool['escrita'], tool)
        write(root, '.bks-profile.json', '{"profile": "backend", "category": "p", "axes": {"rigor": "poc"}}\n')
        poc = am.route(root, files, risk_class='sensivel')
        check('poc limita sensível a produto e diz por quê',
              poc['classe'] == 'produto' and poc['classe_declarada'] == 'sensivel' and 'rigor poc' in poc['nota'],
              poc)
        os.remove(os.path.join(root, '.bks-profile.json'))
        bad = None
        try:
            am.route(root, files, risk_class='baixa')
        except am.MapError as exc:
            bad = str(exc)
        check('classe desconhecida é recusada', bad and 'ferramenta' in bad, bad)
        check('documentação liga a revisão de escrita', res['escrita'])
        check('cada revisor traz o motivo com o arquivo',
              any('Repo.cs' in m for m in res['motivos']['security']), res['motivos'])
        docs = am.route(root, ['docs/x.md'])
        check('só documentação não chama agente', docs['revisores'] == [] and docs['escrita'], docs)
        check('estimativa da revisão sai junto', 'tokens_entrada' in res['estimativa'])
        ts = am.route(root, ['src/routes/pedido.ts', 'src/pedido.repository.ts', 'tests/a.test.ts'])
        check('TypeScript: rota, repositório e teste',
              [r['segmento'] for r in ts['arquivos']] == ['adapter-entrada', 'adapter-saida-banco', 'teste'], ts)
    finally:
        shutil.rmtree(root)


def test_route_git():
    print('\nrota pelo git')
    root = project()
    try:
        git = lambda *a: subprocess.run(['git'] + list(a), cwd=root, capture_output=True, text=True)
        git('init', '-q')
        git('-c', 'user.email=t@t', '-c', 'user.name=t', 'add', '.')
        git('-c', 'user.email=t@t', '-c', 'user.name=t', 'commit', '-qm', 'base')
        write(root, 'app/Pedidos/Pedidos.Domain/Pedido.cs', 'namespace Pedidos.Domain;\n')
        git('-c', 'user.email=t@t', '-c', 'user.name=t', 'commit', '-qam', 'muda')
        code, out = run('route', root, '--git', 'HEAD~1..HEAD', '--json')
        data = json.loads(out) if code == 0 else {}
        check('route --git lê o diff do intervalo', data.get('revisores') == ['quality', 'architect'], out)
        code, out = run('route', root, '--git', 'HEAD~1..HEAD', '--class', 'sensivel', '--json')
        data = json.loads(out) if code == 0 else {}
        check('route --class sensivel monta o painel completo',
              data.get('revisores') == ['tester', 'quality', 'security', 'architect'], out)
        code, out = run('route', root, '--git', 'nao-existe..HEAD')
        check('intervalo inválido sai 1', code == 1 and 'falhou' in out, out)
    finally:
        shutil.rmtree(root, ignore_errors=True)


def test_run():
    print('\nretomada')
    root = project()
    try:
        am.run_start(root, ['pedidos', 'db'])
        check('start abre com as aplicações pendentes', am.pending(am.run_read(root)) == ['pedidos', 'db'])
        try:
            am.run_start(root, ['pedidos'])
            check('start com pendência recusa', False)
        except am.MapError:
            check('start com pendência recusa', True)
        try:
            am.run_done(root, 'pedidos', 'outputs/maintainability/nao-gravado.html')
            check('done sem parecer gravado recusa', False)
        except am.MapError:
            check('done sem parecer gravado recusa', True)
        write(root, 'outputs/maintainability/pedidos_api_2026-12-09.html', '<html></html>')
        am.run_done(root, 'pedidos', 'outputs/maintainability/pedidos_api_2026-12-09.html')
        check('done marca só a aplicação feita', am.pending(am.run_read(root)) == ['db'])
        code, out = run('run', 'show', root)
        check('run show com pendência sai 0', code == 0 and 'pendente' in out, out)
        run('run', 'discard', root)
        code, out = run('run', 'show', root)
        check('run show sem execução sai 1', code == 1, out)
        try:
            am.run_start(root, ['fantasma'])
            check('start fora do inventário recusa', False)
        except am.MapError:
            check('start fora do inventário recusa', True)
    finally:
        shutil.rmtree(root)


def main():
    print('testes do app_map.py')
    for fn in (test_inventory, test_map, test_estimate, test_route, test_route_git, test_run):
        fn()
    print('\n%d verificacoes, %d falhas' % (checks, len(failures)))
    return 1 if failures else 0


if __name__ == '__main__':
    sys.exit(main())
