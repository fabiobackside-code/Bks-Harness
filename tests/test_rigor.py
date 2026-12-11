"""Testes do scripts/rigor.py e do scripts/risk.py: rigor normalizado, classe limitada e promoção com saltos.

Uso: python tests/test_rigor.py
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
spec = importlib.util.spec_from_file_location('rigor', os.path.join(ROOT, 'scripts', 'rigor.py'))
rigor = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rigor)
risk = rigor.risk

failures = []
checks = 0

SKIP = '''# Saltos da rodada 1

```fix-1
resumo: painel da classe sensível reduzido a um revisor na T-004
severidade: P1
arquivos: app/pagamento.py
local: app/pagamento.py:1
correcao: rodar o painel completo sobre a peça
verificacao: tester, quality e security sem bloqueante
```
'''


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
    with io.open(path, 'w', encoding='utf-8', newline='\n') as fh:
        fh.write(text)


def project(rigor_value):
    root = tempfile.mkdtemp(prefix='bkhar-rigor-')
    write(root, '.bks-profile.json', json.dumps({'profile': 'backend', 'category': 'p',
                                                  'axes': {'rigor': rigor_value}}))
    return root


def refused(fn, *args):
    try:
        fn(*args)
    except risk.RiskError as exc:
        return str(exc)
    return None


def test_classes():
    print('\nclasse efetiva pelo rigor')
    check('poc: produto vira ferramenta', risk.effective_class('produto', 'poc') == 'ferramenta')
    check('poc: sensivel vira produto', risk.effective_class('sensivel', 'poc') == 'produto')
    check('mvp não muda a classe', risk.effective_class('sensivel', 'mvp') == 'sensivel')
    check('completo não muda a classe', risk.effective_class('produto', 'completo') == 'produto')
    check('classe ausente vale produto', risk.effective_class(None, 'completo') == 'produto')
    check('producao vale completo', risk.normalize_rigor('producao') == 'completo')
    check('rigor ausente vale completo', risk.normalize_rigor(None) == 'completo')
    check('rigor desconhecido é recusado', refused(risk.normalize_rigor, 'beta'))
    check('classe desconhecida é recusada', refused(risk.effective_class, 'baixa', 'mvp'))


def test_promote():
    print('\npromoção da rodada 1 para a 2')
    root = project('mvp')
    try:
        write(root, 'outputs/SALTOS.md', SKIP)
        msg = refused(rigor.promote, root, 'completo')
        check('saltos citando arquivo inexistente travam a promoção', msg and 'não existe' in msg, msg)
        write(root, 'app/pagamento.py', 'x = 1\n')
        current, items = rigor.promote(root, 'completo')
        check('promove mvp para completo com os saltos', current == 'mvp' and len(items) == 1, (current, items))
        check('perfil gravado em completo', risk.rigor_of(root) == 'completo')
        check('não rebaixa o rigor', refused(rigor.promote, root, 'mvp'))
    finally:
        shutil.rmtree(root)
    root = project('producao')
    try:
        check('producao já é completo: nada a promover', refused(rigor.promote, root, 'completo'))
        code = rigor.main(['show', root])
        check('show sai 0 sem registro de saltos', code == 0)
    finally:
        shutil.rmtree(root)
    root = project('poc')
    try:
        write(root, 'outputs/SALTOS.md', '# nada pulado\n')
        current, items = rigor.promote(root, 'mvp')
        check('registro sem bloco não trava', current == 'poc' and items == [])
    finally:
        shutil.rmtree(root)


def main():
    print('testes do rigor.py e do risk.py')
    for fn in (test_classes, test_promote):
        try:
            fn()
        except Exception as exc:
            check('%s sem exceção' % fn.__name__, False, repr(exc))
    print('\n%d verificacoes, %d falhas' % (checks, len(failures)))
    return 1 if failures else 0


if __name__ == '__main__':
    sys.exit(main())
