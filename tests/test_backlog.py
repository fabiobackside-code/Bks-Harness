"""Testes do scripts/backlog.py: formato fix-N, validação e ondas sem arquivo repetido.

Uso: python tests/test_backlog.py
"""
import importlib.util
import io
import os
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT = os.path.join(ROOT, 'scripts', 'backlog.py')
spec = importlib.util.spec_from_file_location('backlog', SCRIPT)
bl = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bl)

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
    return path


def item(fid, sev, files, extra=''):
    return ('```%s\nresumo: achado %s\nseveridade: %s\neixo: A3\narquivos: %s\nlocal: %s:10\n'
            'correcao: extrair o método\nverificacao: o teste do caso passa\n%s```\n'
            % (fid, fid, sev, files, files.split(',')[0].strip(), extra))


def run(*args):
    out = subprocess.run([sys.executable, SCRIPT] + list(args), capture_output=True, text=True,
                         encoding='utf-8')
    return out.returncode, out.stdout + out.stderr


def test_parse():
    print('\nleitura do formato')
    text = ('# Backlog\n\nTexto livre fora do bloco.\n\n```json\n{"x": 1}\n```\n\n'
            + item('fix-1', 'P1', 'app/a.cs, app/b.cs',
                   'descricao: |\n  primeira linha\n    recuada\n  terceira\n'))
    items, problems = bl.parse(text)
    check('lê só o bloco fix-N', len(items) == 1 and not problems, (items, problems))
    it = items[0]
    check('lista de arquivos separada por vírgula', bl.files_of(it) == ['app/a.cs', 'app/b.cs'], it)
    check('valor de várias linhas com `|` perde o recuo comum',
          it.get('descricao') == 'primeira linha\n  recuada\nterceira', repr(it.get('descricao')))
    _, problems = bl.parse('```fix-1\nresumo: x\nsem dois pontos\n```\n')
    check('linha fora de `chave: valor` é problema', any('chave: valor' in p for p in problems), problems)
    _, problems = bl.parse('```fix-1\nresumo: x\n')
    check('bloco sem fechamento é problema', any('fechamento' in p for p in problems), problems)


def test_validate():
    print('\nvalidação')
    items, _ = bl.parse(item('fix-1', 'P1', 'app/a.cs'))
    check('item completo passa', bl.validate(items) == [], bl.validate(items))
    check('arquivo sem bloco é problema', bl.validate([]) == ['nenhum bloco fix-N'])
    cases = (
        ('severidade fora de P0–P3', item('fix-1', 'P5', 'app/a.cs'), 'severidade'),
        ('id repetido', item('fix-1', 'P1', 'app/a.cs') + item('fix-1', 'P2', 'app/b.cs'), 'repetido'),
        ('id fora do formato', item('fix-01', 'P1', 'app/a.cs'), 'formato'),
        ('chave desconhecida', item('fix-1', 'P1', 'app/a.cs', 'prioridade: alta\n'), 'desconhecida'),
        ('obrigatória ausente', '```fix-1\nresumo: x\nseveridade: P1\narquivos: a.cs\n```\n', 'correcao'),
    )
    for name, text, word in cases:
        items, problems = bl.parse(text)
        problems += bl.validate(items)
        check('recusa %s' % name, any(word in p for p in problems), problems)

    root = tempfile.mkdtemp(prefix='backlog-')
    try:
        write(root, 'app/a.cs', 'class A {}\n')
        items, _ = bl.parse(item('fix-1', 'P1', 'app/a.cs'))
        check('com --repo, arquivo existente passa', bl.validate(items, root) == [])
        items, _ = bl.parse(item('fix-1', 'P1', 'app/a.cs, app/sumiu.cs'))
        check('com --repo, arquivo citado que não existe é problema',
              any('sumiu.cs' in p for p in bl.validate(items, root)), bl.validate(items, root))
    finally:
        shutil.rmtree(root)


def test_waves():
    print('\nondas')
    text = (item('fix-1', 'P2', 'app/a.cs') + item('fix-2', 'P0', 'app/a.cs, app/b.cs')
            + item('fix-3', 'P1', 'app/c.cs') + item('fix-4', 'P3', 'app/d.cs')
            + item('fix-5', 'P1', 'app/e.cs') + item('fix-6', 'P1', 'app/f.cs')
            + item('fix-7', 'P1', 'app/g.cs'))
    items, _ = bl.parse(text)
    ids = [[i['id'] for i in w] for w in bl.waves(items)]
    check('ordena por severidade e id', ids[0][0] == 'fix-2', ids)
    check('arquivo repetido vai para a onda seguinte', 'fix-1' in ids[1] and 'fix-1' not in ids[0], ids)
    check('teto de 4 itens por onda', all(len(w) <= bl.MAX_PER_WAVE for w in ids), ids)
    for w in bl.waves(items):
        files = [f for i in w for f in bl.files_of(i)]
        check('onda sem arquivo repetido: %s' % [i['id'] for i in w], len(files) == len(set(files)), files)
    only = [[i['id'] for i in w] for w in bl.waves(items, only=['P0'])]
    check('--only filtra por severidade', only == [['fix-2']], only)
    picked = [[i['id'] for i in w] for w in bl.waves(items, ids=['fix-1', 'fix-4'])]
    check('--ids escolhe os itens', picked == [['fix-1', 'fix-4']], picked)


def test_cli():
    print('\nlinha de comando')
    root = tempfile.mkdtemp(prefix='backlog-')
    try:
        write(root, 'app/a.cs', '')
        good = write(root, 'outputs/b.backlog.md', item('fix-1', 'P1', 'app/a.cs'))
        bad = write(root, 'outputs/ruim.backlog.md', item('fix-1', 'P9', 'app/a.cs'))
        code, out = run('check', good, '--repo', root)
        check('check válido sai 0', code == 0 and 'ok' in out, out)
        code, out = run('check', bad)
        check('check com problema sai 1', code == 1 and 'severidade' in out, out)
        code, out = run('check', os.path.join(root, 'nao-existe.md'))
        check('sem arquivo sai 2', code == 2, out)
        code, out = run('waves', good, '--json')
        check('waves --json devolve a lista de ondas', code == 0 and '"fix-1"' in out, out)
        code, out = run('waves', bad)
        check('waves recusa backlog inválido', code == 1, out)
        code, out = run('waves', good, '--only', 'P7')
        check('waves recusa filtro desconhecido', code == 1, out)
    finally:
        shutil.rmtree(root)


def main():
    print('testes do backlog.py')
    for fn in (test_parse, test_validate, test_waves, test_cli):
        fn()
    print('\n%d verificacoes, %d falhas' % (checks, len(failures)))
    return 1 if failures else 0


if __name__ == '__main__':
    sys.exit(main())
