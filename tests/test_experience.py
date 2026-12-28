"""Ciclo da experiência sobre um vault de fixture: caso gravado, promovido, consolidado e citado.

Uso: python tests/test_experience.py
"""
import importlib.util
import io
import json
import os
import shutil
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'scripts'))


def load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(ROOT, 'scripts', '%s.py' % name))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


learning, harvest, recall = load('learning'), load('harvest'), load('recall')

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
    path = os.path.join(root, *rel.split('/'))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with io.open(path, 'w', encoding='utf-8', newline='\n') as fh:
        fh.write(text)
    return path


def refused(fn, *args, **kw):
    try:
        fn(*args, **kw)
    except (learning.LearningError, ValueError):
        return True
    return False


PAGE = '''# Experiência — dados

## Casos

- Lista como parâmetro do Dapper no PostgreSQL quebra com IN; use `= ANY(@ids)`. Origem:
  `repos/backside/proj-a/LEARNINGS.md#Lista no Dapper`.
'''

CAVEAT = '''# Experiência — dados

## Casos

- Lista como parâmetro do Dapper no PostgreSQL quebra com IN; use `= ANY(@ids)`. Origem:
  `repos/backside/proj-a/LEARNINGS.md#Lista no Dapper`. Ressalva (2026-12-27): com mais de 30 mil ids,
  o ANY estoura o limite de parâmetros; o proj-b passou a tabela temporária. Origem:
  `repos/backside/proj-b/LEARNINGS.md#ANY com lista grande`.
'''


def top(repo, vault, query):
    docs = recall.corpus(repo, vault, None)
    res = recall.search(docs, query, bl=recall.blocklist(vault))['resultados']
    return res[0] if res else None


def test_types():
    print('\nos quatro tipos pedem a evidência que os prova')
    root = tempfile.mkdtemp()
    try:
        check('sucesso sem commit: recusado', refused(learning.propose, root, 'sucesso', 'r', None, 'o',
                                                      {'teste': 'T'}))
        check('sucesso com hash inválido: recusado', refused(learning.propose, root, 'sucesso', 'r', None, 'o',
                                                             {'commit': 'xyz', 'teste': 'T'}))
        ok = learning.propose(root, 'sucesso', 'Porta antes do adapter', None, 'T-004',
                              {'commit': '2f4f7d6', 'teste': 'ReservaTests'})
        m = learning.meta(ok)
        check('sucesso grava commit, teste e a evidência montada',
              m['commit'] == '2f4f7d6' and m['teste'] == 'ReservaTests' and '2f4f7d6' in m['evidencia'], m)
        check('caso sem causa: recusado', refused(learning.propose, root, 'caso', 'r', None, 'o', {'conserto': 'x'}))
        check('caso que desmente fora de experiencia/: recusado',
              refused(learning.propose, root, 'caso', 'r', None, 'o',
                      {'causa': 'c', 'conserto': 'x', 'contradiz': '../../workbench/profile.md'}))
        check('conceito sem evidência: recusado', refused(learning.propose, root, 'conceito', 'r', '', 'o'))
        check('revertida sem ADR: recusado', refused(learning.propose, root, 'revertida', 'r', 'motivo', 'o', {}))
        rv = learning.propose(root, 'revertida', 'Evitar fila própria', 'caiu pelo custo', 'decisions/ADR-007-fila.md',
                              {'adr': 'ADR-007'})
        check('revertida grava o ADR que caiu', learning.meta(rv)['adr'] == 'ADR-007')
    finally:
        shutil.rmtree(root)


def test_suggest():
    print('\no save levanta o que o projeto já registrou')
    root = tempfile.mkdtemp()
    try:
        write(root, 'LEARNINGS.md', '# LEARNINGS\n\n## {{Título}}\n\nmodelo\n\n## Lista no Dapper\n\ncaso\n')
        write(root, 'decisions/ADR-007-fila.md', '# ADR-007 — Fila própria\n\n> Status: superada · 2026-12-01\n')
        write(root, 'decisions/ADR-008-api.md', '# ADR-008 — API\n\n> Status: aceito · 2026-12-01\n')
        found = {(s['tipo'], s['origem']) for s in learning.suggest(root)}
        check('caso do LEARNINGS e ADR superado, sem o modelo e sem o ADR aceito',
              found == {('caso', 'LEARNINGS.md#lista-no-dapper'), ('revertida', 'decisions/ADR-007-fila.md')}, found)
        learning.propose(root, 'caso', 'Lista no Dapper', None, 'LEARNINGS.md#lista-no-dapper',
                         {'causa': 'IN com lista', 'conserto': 'ANY'})
        found = {s['origem'] for s in learning.suggest(root)}
        check('com a proposta feita, o caso sai da sugestão', found == {'decisions/ADR-007-fila.md'}, found)
    finally:
        shutil.rmtree(root)


def test_suggest_is_safe_to_paste():
    print('\no que o suggest imprime se cola no shell sem executar nada')
    root = tempfile.mkdtemp()
    try:
        write(root, 'LEARNINGS.md', '# LEARNINGS\n\n## Falha $(rm -rf ~) `id` "x"\x07\n\ncaso\n')
        s = learning.suggest(root)[0]
        check('origem só com letra, dígito e hífen', s['origem'] == 'LEARNINGS.md#falha-rm-rf-id-x', s['origem'])
        check('título sem caractere de controle', '\x07' not in s['titulo'], repr(s['titulo']))
        check('título sem metacaractere de shell', not any(c in s['titulo'] for c in '$`"\'\\;|&<>'), s['titulo'])
        spec = os.path.join(root, 'proposta.json')
        with io.open(spec, 'w', encoding='utf-8') as fh:
            json.dump({'type': 'case', 'rule': 'Não rode $(id) sem aspas', 'cause': 'c', 'fix': 'f',
                       'origin': s['origem']}, fh)
        check('propose --input grava a proposta com o texto intacto', learning.main(['propose', root, '--input', spec]) == 0)
        made = learning.candidates(root)
        check('a proposta do --input tem a origem da lista', made and learning.meta(made[0])['origem'] == s['origem'], made)
        with io.open(spec, 'w', encoding='utf-8') as fh:
            json.dump({'rule': 'x', 'shell': 'rm'}, fh)
        check('--input com chave estranha é recusado', learning.main(['propose', root, '--input', spec]) != 0)
    finally:
        shutil.rmtree(root)


def test_promote_guards():
    print('\na promoção ao vault não sai do lugar nem leva o que não pode')
    vault = tempfile.mkdtemp()
    try:
        a = os.path.join(vault, 'repos', 'backside', 'proj-a')
        n = os.path.join(vault, 'repos', 'w3', 'nquantic')
        for p in (a, n):
            os.makedirs(p)
        write(vault, 'knowledge/wiki/experiencia/_bloqueio.txt', 'cliente-x\n')
        prop = learning.propose(a, 'caso', 'Lista no Dapper', None, 'o', {'causa': 'c', 'conserto': 'f'})
        m = learning.meta(prop)
        m['projeto'] = '../../../../fora'
        learning._write(prop, m, learning._body(prop))
        check('projeto adulterado no frontmatter: recusado', refused(learning.promote, a, prop, 'vault', vault))
        m['projeto'] = 'proj-a'
        learning._write(prop, m, learning._body(prop))
        dest = learning.promote(a, prop, 'vault', vault)
        check('a promovida fica em _promovidas com o projeto do caminho no nome',
              os.path.dirname(dest) == harvest.promoted_dir(vault) and os.path.basename(dest).startswith('proj-a--'), dest)
        loose = os.path.join(a, 'solta.md')
        shutil.copyfile(learning.propose(a, 'caso', 'r', None, 'o', {'causa': 'c', 'conserto': 'f'}), loose)
        check('proposta fora de inbox/proposals/: recusada', refused(learning.promote, a, loose, 'vault', vault))
        w3 = os.path.join(vault, 'repos', 'w3', 'outro')
        os.makedirs(w3)
        wp = learning.propose(w3, 'caso', 'r', None, 'o', {'causa': 'c', 'conserto': 'f'})
        check('categoria que não entra inteira no vault: recusada', refused(learning.promote, w3, wp, 'vault', vault))
        rule = learning.propose(a, 'correcao', 'Contrato do cliente-x pede retry', 'ev', origem='x')
        check('regra do workbench também passa pelo portão do vault',
              refused(learning.promote, a, rule, 'vault', vault))
        check('export também passa pelo portão', learning.export_to_vault(w3, vault)['exportadas'] == [])
        folder = harvest.promoted_dir(vault)
        check('destino com .. fora da pasta do escopo: recusado',
              refused(learning._contained, os.path.join(folder, '..', '..', 'fora.md'), folder))
        check('destino direto na pasta do escopo: aceito', not refused(learning._contained,
                                                                       os.path.join(folder, 'x.md'), folder))
        nq = learning.propose(n, 'caso', 'Timeout no autorizador', None, 'o', {'causa': 'c', 'conserto': 'f'})
        check('projeto só-conceito não promove experiência', refused(learning.promote, n, nq, 'vault', vault))
        check('a proposta recusada continua no inbox', os.path.isfile(nq))
        out = tempfile.mkdtemp()
        try:
            stray = learning.propose(out, 'caso', 'r', None, 'o', {'causa': 'c', 'conserto': 'f'})
            check('projeto fora de repos/ do vault: recusado, não liberado', refused(learning.promote, out, stray, 'vault', vault))
        finally:
            shutil.rmtree(out)
        check('a promovida grava o nome do projeto pelo caminho, não pelo frontmatter',
              learning.meta(dest)['projeto'] == 'proj-a', learning.meta(dest))
        bl = learning.propose(a, 'caso', 'Contrato do cliente-x estourou', None, 'o', {'causa': 'c', 'conserto': 'f'})
        check('termo da lista de bloqueio não vai ao vault', refused(learning.promote, a, bl, 'vault', vault))
        write(vault, 'knowledge/wiki/experiencia/_promovidas/nquantic--x.md',
              '---\ntipo: caso\nprojeto: nquantic\nstatus: promovida\norigem: LEARNINGS.md#segredo\n---\n\n# Experiência proposta\n\nbanco\n')
        write(vault, 'knowledge/wiki/experiencia/_promovidas/proj-a--y.md',
              '---\ntipo: caso\nprojeto: proj-a\nstatus: promovida\norigem: o\n---\n\n# Experiência proposta\n\ncliente-x caiu\n')
        found = harvest.pending(vault)
        check('promovida de projeto fora das categorias inteiras não entra no índice',
              not any(e.get('projeto') == 'nquantic' or e.get('conceito') for e in found), found)
        check('promovida com termo bloqueado não entra no índice',
              not any('cliente-x' in (e.get('titulo') or '') for e in found), found)
    finally:
        shutil.rmtree(vault)


def test_cycle():
    print('\nciclo: gravado, promovido, consolidado, citado e ressalvado')
    vault = tempfile.mkdtemp()
    try:
        a = os.path.join(vault, 'repos', 'backside', 'proj-a')
        b = os.path.join(vault, 'repos', 'backside', 'proj-b')
        for p in (a, b):
            os.makedirs(p)
        write(vault, 'knowledge/wiki/experiencia/_bloqueio.txt', '# termos\n')
        query = 'lista parâmetro Dapper PostgreSQL'
        check('antes do ciclo, o proj-b não acha experiência', top(b, vault, query) is None)

        prop = learning.propose(a, 'caso', 'Lista como parâmetro do Dapper no PostgreSQL quebra com IN',
                                None, 'LEARNINGS.md#lista-no-dapper',
                                {'causa': 'IN com lista no Npgsql', 'conserto': '= ANY(@ids)'})
        promoted = learning.promote(a, prop, 'vault', vault)
        check('promovido ao vault vai para experiencia/_promovidas',
              os.path.dirname(promoted) == harvest.promoted_dir(vault), promoted)
        data = harvest.index(vault)
        entry = data['entradas'].get(os.path.relpath(promoted, vault).replace(os.sep, '/'))
        check('o índice do harvest lê a promovida, com tipo e tema',
              entry and entry['tipo'] == 'caso' and entry['tema'] == 'dados', entry)
        check('pendente de consolidação', [e['origem'] for e in harvest.pending(vault)] == ['LEARNINGS.md#lista-no-dapper'])
        check('pendente não aparece para o recall', top(b, vault, query) is None)

        page = write(vault, 'knowledge/wiki/experiencia/dados.md', PAGE)
        check('página limpa no check do harvest', harvest.check_page(vault, PAGE) == [])
        check('consolidated recusa arquivo fora de _promovidas',
              refused(harvest.consolidated, vault, page, 'experiencia/dados.md'))
        check('consolidated recusa página fora de experiencia/',
              refused(harvest.consolidated, vault, promoted, '../profile.md'))
        harvest.consolidated(vault, promoted, 'experiencia/dados.md')
        check('consolidada sai da pendência', harvest.pending(vault) == [])

        hit = top(b, vault, query)
        check('o proj-b recebe a página de experiência citada',
              hit and hit['camada'] == 'experiencia' and hit['fonte'] == 'knowledge/wiki/experiencia/dados.md', hit)
        check('sem ressalva ainda', hit and not hit.get('ressalva'), hit)

        case = learning.propose(b, 'caso', 'ANY com mais de 30 mil ids estoura o limite de parâmetros', None,
                                'LEARNINGS.md#ANY com lista grande',
                                {'causa': 'limite de parâmetros', 'conserto': 'tabela temporária',
                                 'contradiz': 'experiencia/dados.md'})
        promoted_b = learning.promote(b, case, 'vault', vault)
        back = harvest.pending(vault)
        check('o caso que desmente volta pendente, apontando a página', back and back[0]['contradiz'] == 'experiencia/dados.md',
              back)
        write(vault, 'knowledge/wiki/experiencia/dados.md', CAVEAT)
        harvest.consolidated(vault, promoted_b, 'experiencia/dados.md')
        hit = top(b, vault, query)
        check('a consulta seguinte volta com ressalva', hit and hit['camada'] == 'experiencia' and hit.get('ressalva'),
              hit)
    finally:
        shutil.rmtree(vault)


def test_cli():
    print('\nlinha de comando em inglês')
    root = tempfile.mkdtemp()
    vault = tempfile.mkdtemp()
    try:
        rc = learning.main(['propose', root, '--type', 'success', '--rule', 'Porta antes do adapter',
                            '--commit', '2f4f7d6', '--test', 'ReservaTests', '--origin', 'T-004'])
        check('propose --type success sai 0', rc == 0)
        rc = learning.main(['propose', root, '--type', 'case', '--rule', 'r', '--cause', 'c', '--fix', 'f',
                            '--origin', 'o', '--contradicts', 'experiencia/../../x.md'])
        check('--contradicts fora de experiencia/ sai 1', rc == 1)
        check('suggest sai 0', learning.main(['suggest', root]) == 0)
        os.makedirs(os.path.join(vault, 'repos'))
        check('pending sai 0', harvest.main(['pending', vault]) == 0)
        check('consolidated sem --page sai 2', harvest.main(['consolidated', '--file', 'x.md', vault]) == 2)
        check('consolidated de arquivo inexistente sai 1',
              harvest.main(['consolidated', '--file', 'x.md', '--page', 'experiencia/dados.md', vault]) == 1)
    finally:
        shutil.rmtree(root)
        shutil.rmtree(vault)


def main():
    print('testes do ciclo da experiência')
    for fn in (test_types, test_suggest, test_suggest_is_safe_to_paste, test_promote_guards, test_cycle, test_cli):
        try:
            fn()
        except Exception as exc:
            check('%s sem exceção' % fn.__name__, False, repr(exc))
    print('\n%d verificacoes, %d falhas' % (checks, len(failures)))
    return 1 if failures else 0


if __name__ == '__main__':
    sys.exit(main())
