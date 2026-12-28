"""Testes do scripts/migrate4.py: plano, tag, movimentação, absorção pelo BRIEF e bloqueios."""
import importlib.util
import io
import os
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
spec = importlib.util.spec_from_file_location('migrate4', os.path.join(ROOT, 'scripts', 'migrate4.py'))
m4 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m4)

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

checks = 0
failures = []


def check(name, condition, detail=''):
    global checks
    checks += 1
    print('  %s  %s' % ('ok   ' if condition else 'FALHA', name))
    if not condition:
        failures.append(name)
        if detail:
            print('        %s' % (detail,))


def git(repo, *args):
    return subprocess.run(('git', '-C', repo) + args, capture_output=True, text=True, encoding='utf-8')


def write(repo, rel, text='x\n'):
    path = os.path.join(repo, *rel.split('/'))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with io.open(path, 'w', encoding='utf-8', newline='\n') as fh:
        fh.write(text)


def exists(repo, rel):
    return os.path.exists(os.path.join(repo, *rel.split('/')))


OLD = {
    'docs/canonical/.gitkeep': '',
    'docs/canonical/CONTEXT.md': '---\nversion: 3\n---\n# Contexto\n',
    'docs/canonical/PRD-p.md': '---\nstatus: aprovado\n---\n# PRD\n',
    'docs/canonical/AGENTE-p.md': '# Ficha\n',
    'docs/history/.gitkeep': '',
    'docs/history/CONTEXT-v2-2026-12-01.md': '# antigo\n',
    'docs/input/.gitkeep': '',
    'docs/input/scope/.gitkeep': '',
    'docs/input/scope/visao.md': '# Visão\n',
    'docs/input/assets/.gitkeep': '',
    'docs/library/LIBRARY.md': '# catálogo\n',
    'docs/library/site/index.html': '<html></html>\n',
    'docs/library/architecture/ARCH-p.md': '# ARCH\n',
    'docs/library/architecture/models/c4.md': '# C4\n',
    'docs/library/architecture/render/.gitkeep': '',
    'docs/prompts/prompt-canonize-2026-12-01.md': '# critério\n',
    'outputs/PLAN-p.md': '# PLAN\n',
    'outputs/GRAPH-p.json': '{}\n',
    'decisions/ADR-001-banco.md': '# ADR-001\n',
    'specs/features/login.md': '# login\n',
    'specs/tests/.gitkeep': '',
    'specs/tests/TEST-login.md': '# teste\n',
    'brain/domain/.gitkeep': '',
    'app/.gitkeep': '',
}


def project(extra=None):
    repo = tempfile.mkdtemp()
    git(repo, 'init', '-q')
    git(repo, 'config', 'user.email', 't@t')
    git(repo, 'config', 'user.name', 'teste')
    git(repo, 'config', 'core.autocrlf', 'false')
    for rel, text in dict(OLD, **(extra or {})).items():
        write(repo, rel, text)
    git(repo, 'add', '-A')
    git(repo, 'commit', '-q', '-m', 'inicial')
    return repo


def test_without_brief():
    print('\nsem BRIEF aprovado')
    repo = project()
    try:
        head = git(repo, 'rev-parse', 'HEAD').stdout.strip()
        p = m4.plan(repo)
        moves = {x['de']: x['para'] for x in p['mover']}
        removes = {x['arquivo'] for x in p['remover']}
        check('plano sem bloqueio', p['bloqueios'] == [], p['bloqueios'])
        check('plano pede a tag antes-da-4', p['tag'] == 'antes-da-4')
        check('CONTEXT vai para docs/', moves.get('docs/canonical/CONTEXT.md') == 'docs/CONTEXT.md', moves)
        check('PRD vai para docs/ quando não há BRIEF aprovado', moves.get('docs/canonical/PRD-p.md') == 'docs/PRD-p.md')
        check('ficha do agente vai para docs/', moves.get('docs/canonical/AGENTE-p.md') == 'docs/AGENTE-p.md')
        check('PLAN e ARCH ficam sem BRIEF aprovado',
              not {'outputs/PLAN-p.md', 'docs/library/architecture/ARCH-p.md'} & removes and p['notas'], p['notas'])
        check('docs/history sai', {'docs/history/CONTEXT-v2-2026-12-01.md', 'docs/history/.gitkeep'} <= removes)
        check('catálogo e site antigos saem', {'docs/library/LIBRARY.md', 'docs/library/site/index.html'} <= removes)
        check('marcador de pasta antiga ou cheia sai',
              {'docs/input/scope/.gitkeep', 'docs/input/assets/.gitkeep', 'docs/input/.gitkeep',
               'brain/domain/.gitkeep', 'specs/tests/.gitkeep', 'docs/canonical/.gitkeep'} <= removes, removes)
        check('marcador de pasta da estrutura nova, vazia, fica', 'app/.gitkeep' not in removes)
        keep = ('decisions/ADR-001-banco.md', 'specs/features/login.md', 'specs/tests/TEST-login.md',
                'docs/prompts/prompt-canonize-2026-12-01.md', 'docs/library/architecture/models/c4.md',
                'outputs/GRAPH-p.json', 'docs/input/scope/visao.md')
        check('ADR, specs, registro do canonize, modelos e grafo ficam', not set(keep) & removes and not set(keep) & set(moves))
        check('plan não mexe em nada', exists(repo, 'docs/canonical/CONTEXT.md') and
              git(repo, 'tag').stdout.strip() == '')

        m4.apply(repo)
        check('apply põe a tag no commit de antes', git(repo, 'rev-parse', 'antes-da-4^{commit}').stdout.strip() == head)
        old = git(repo, 'show', 'antes-da-4:docs/history/CONTEXT-v2-2026-12-01.md')
        check('a tag devolve o que saiu da árvore', old.returncode == 0 and '# antigo' in old.stdout)
        check('CONTEXT e PRD estão em docs/', exists(repo, 'docs/CONTEXT.md') and exists(repo, 'docs/PRD-p.md'))
        check('docs/canonical e docs/history sumiram',
              not exists(repo, 'docs/canonical') and not exists(repo, 'docs/history'))
        check('o que ficou está intacto', all(exists(repo, k) for k in keep))
        check('apply não commita', git(repo, 'rev-parse', 'HEAD').stdout.strip() == head
              and git(repo, 'status', '--porcelain').stdout.strip() != '')
        git(repo, 'commit', '-q', '-am', 'migra')
        again = m4.plan(repo)
        check('depois do commit, o plano fica só com PLAN e ARCH à espera do BRIEF',
              m4.empty(again) and again['tag'] is None and again['notas'], again)
    finally:
        shutil.rmtree(repo, ignore_errors=True)


def test_with_brief():
    print('\ncom BRIEF aprovado')
    repo = project({'docs/BRIEF.md': '---\nstatus: aprovado\n---\n# BRIEF\n'})
    try:
        p = m4.plan(repo)
        removes = {x['arquivo'] for x in p['remover']}
        check('PRD, PLAN e ARCH são absorvidos', {'docs/canonical/PRD-p.md', 'outputs/PLAN-p.md',
                                                  'docs/library/architecture/ARCH-p.md'} <= removes, removes)
        check('sem nota de BRIEF pendente', p['notas'] == [], p['notas'])
        m4.apply(repo)
        git(repo, 'commit', '-q', '-am', 'migra')
        check('PRD sai da árvore e fica na tag', not exists(repo, 'docs/PRD-p.md')
              and git(repo, 'show', 'antes-da-4:docs/canonical/PRD-p.md').returncode == 0)
        again = m4.plan(repo)
        check('rodar de novo não faz nada', m4.empty(again) and not again['notas'] and not again['bloqueios'], again)
        check('rodar de novo pelo apply também não', m4.empty(m4.apply(repo)))
    finally:
        shutil.rmtree(repo, ignore_errors=True)


def test_blocks():
    print('\nbloqueios')
    repo = project()
    try:
        write(repo, 'decisions/ADR-001-banco.md', '# mudou\n')
        p = m4.plan(repo)
        check('mudança rastreada pendente bloqueia', any('pendente' in b for b in p['bloqueios']), p['bloqueios'])
        try:
            m4.apply(repo)
            check('apply recusa com bloqueio', False)
        except m4.MigrationError:
            check('apply recusa com bloqueio', True)
        check('apply recusado não põe a tag', git(repo, 'tag').stdout.strip() == '')
        git(repo, 'checkout', '--', '.')

        write(repo, 'docs/history/rascunho.md', '# não rastreado\n')
        check('arquivo não rastreado em pasta que sai bloqueia',
              any('docs/history/rascunho.md' in b for b in m4.plan(repo)['bloqueios']))
        os.remove(os.path.join(repo, 'docs', 'history', 'rascunho.md'))
        write(repo, 'notas-soltas.md', '# fora das pastas da migração\n')
        check('arquivo não rastreado fora das pastas não bloqueia', m4.plan(repo)['bloqueios'] == [])

        write(repo, 'docs/CONTEXT.md', '# já existe\n')
        check('destino que já existe bloqueia', any('docs/CONTEXT.md' in b for b in m4.plan(repo)['bloqueios']))
        os.remove(os.path.join(repo, 'docs', 'CONTEXT.md'))

        write(repo, 'docs/canonical/temas/dados.md', '# tema\n')
        git(repo, 'add', '-A')
        git(repo, 'commit', '-q', '-m', 'tema')
        check('subpasta em docs/canonical pede decisão à mão', any('subpasta' in b for b in m4.plan(repo)['bloqueios']))
        check('CLI sai 1 com bloqueio', m4.main(['plan', repo]) == 1)
    finally:
        shutil.rmtree(repo, ignore_errors=True)


def test_cli():
    print('\ncli')
    check('uso errado sai 2', m4.main([]) == 2 and m4.main(['x']) == 2)
    outside = tempfile.mkdtemp()
    try:
        check('fora de repositório git é recusado', m4.main(['plan', outside]) == 1)
    finally:
        shutil.rmtree(outside)
    repo = project()
    try:
        check('plan limpo sai 0', m4.main(['plan', repo, '--json']) == 0)
    finally:
        shutil.rmtree(repo, ignore_errors=True)


def main():
    for fn in (test_without_brief, test_with_brief, test_blocks, test_cli):
        fn()
    print('\n%d verificacoes, %d falhas' % (checks, len(failures)))
    return 1 if failures else 0


if __name__ == '__main__':
    sys.exit(main())
