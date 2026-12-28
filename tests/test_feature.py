"""Testes do scripts/feature.py: estrutura, cenário com critério de origem, peça com consumidor e esqueleto.

Uso: python tests/test_feature.py
"""
import importlib.util
import io
import os
import shutil
import sys
import tempfile
from contextlib import redirect_stdout

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
spec = importlib.util.spec_from_file_location('feature', os.path.join(ROOT, 'scripts', 'feature.py'))
ft = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ft)
spec_b = importlib.util.spec_from_file_location('test_brief', os.path.join(ROOT, 'tests', 'test_brief.py'))
tb = importlib.util.module_from_spec(spec_b)
spec_b.loader.exec_module(tb)

failures = []
checks = 0


def check(name, condition, detail=''):
    global checks
    checks += 1
    if condition:
        print('  ok    %s' % name)
    else:
        failures.append(name)
        print('  FALHA %s %s' % (name, detail))


def write(path, content):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with io.open(path, 'w', encoding='utf-8') as f:
        f.write(content)


def read(path):
    with io.open(path, encoding='utf-8') as f:
        return f.read()


def run(*args):
    out = io.StringIO()
    with redirect_stdout(out):
        code = ft.main(list(args))
    return code, out.getvalue()


GOOD = '''---
tipo: feature
nome: vitrine
fase: 1
fatia: esqueleto
status: rascunho
relacionada: []
atualizado: 2026-12-23
---

# vitrine

## Objetivo

A cliente abre a vitrine pelo link do Instagram e vê só a grade que tem estoque.

## Regras de negócio

- R1 — tamanho sem estoque não aparece para escolha.

## Critérios de aceite

- [ ] CA-01 — a cliente vê só a grade com estoque.
- [ ] CA-01.1 — o tamanho esgotado some sem recarregar a página.

## Fora de escopo

- Carrinho e pagamento.

## Cenários

### C1 — grade com estoque

```gherkin
Given a blusa azul tem M com estoque e P esgotado
When  a cliente abre a blusa azul
Then  só o M aparece para escolha
```

**Critério:** CA-01

### C2 — esgota com a página aberta

```gherkin
Given a cliente está na blusa azul com o M à mostra
When  o último M é vendido
Then  o M some da escolha
```

**Critério:** CA-01.1

### Bordas

| # | Situação | Resultado esperado | Tipo | Origem |
|---|---|---|---|---|
| B1 | banco fora do ar | mensagem clara, nada gravado | Resiliência | banco |
| B2 | estoque negativo vindo do painel | tratado como esgotado | Validação | R1 |

## Tasks

| ID | Título | Classe | Peça | Depende de | Consumida por | Cenários | Status |
|---|---|---|---|---|---|---|---|
| T-001 | Consulta de grade | produto | `GradeQuery` | — | T-002 | C1, B1, B2 | Pendente |
| T-002 | Tela da blusa | produto | `ProdutoPage` | T-001 | C1 | C1, C2 | Pendente |

### T-001 — Consulta de grade

**Status:** Pendente
**Classe:** produto — leitura de estoque
**Consumida por:** T-002

Instrução: devolva a grade da peça só com os tamanhos de estoque positivo.

### T-002 — Tela da blusa

**Status:** Pendente
**Classe:** produto — tela da vitrine
**Consumida por:** C1

Instrução: mostre a grade devolvida pela consulta e tire o tamanho que esgotar.
'''


def main():
    tmp = tempfile.mkdtemp(prefix='feature-')
    try:
        repo = os.path.join(tmp, 'loja')
        path = os.path.join(repo, 'specs', 'features', 'vitrine.md')
        write(path, GOOD)

        def problems(old, new, text=GOOD):
            assert old in text, old
            return ft.check_text(text.replace(old, new, 1), repo, path)

        print('estrutura')
        check('feature completa passa', ft.check(repo, path) == [], ft.check(repo, path))
        tp = ft.check_text(read(os.path.join(ROOT, 'templates', 'FEATURE.md')))
        check('modelo sem preencher não passa', any('não preenchido' in p for p in tp), tp)
        check('modelo tem todas as seções', not any('seção ausente' in p for p in tp), tp)
        check('seção faltando é acusada', any('## Tasks' in p for p in problems('## Tasks', '## Tarefas')))
        check('fatia fora da lista é acusada', any('fatia' in p for p in problems('fatia: esqueleto', 'fatia: grande')))
        check('classe fora da lista é acusada', any('classe' in p for p in problems('| Consulta de grade | produto |', '| Consulta de grade | média |')))
        check('task sem bloco é acusada', any('T-002' in p and 'bloco' in p for p in problems('### T-002 — Tela da blusa', 'Tela da blusa')))

        print('cenário sem critério de origem')
        check('cenário sem critério é recusado', any('C1' in p and 'origem' in p for p in problems('**Critério:** CA-01\n', 'Sem critério.\n')))
        check('cenário com critério inexistente é recusado', any('CA-09' in p for p in problems('**Critério:** CA-01\n', '**Critério:** CA-09\n')))
        check('critério sem cenário é acusado', any('CA-01.1' in p and 'sem cenário' in p for p in problems('**Critério:** CA-01.1', '**Critério:** CA-01')))
        check('borda sem origem é recusada', any('B1' in p and 'origem' in p for p in problems('| Resiliência | banco |', '| Resiliência | — |')))
        check('borda com regra inexistente é recusada', any('R7' in p for p in problems('| Validação | R1 |', '| Validação | R7 |')))
        check('cenário sem task é acusado', any('C2' in p and 'sem task' in p for p in problems('| C1, C2 | Pendente |', '| C1 | Pendente |')))
        check('task que cita cenário inexistente é acusada', any('C5' in p for p in problems('| C1, C2 | Pendente |', '| C1, C2, C5 | Pendente |')))

        print('peça sem consumidor')
        check('peça sem consumidor é recusada', any('T-001' in p and 'consumidor' in p for p in problems('| — | T-002 |', '| — | — |')))
        check('consumida por ela mesma é recusada', any('ela mesma' in p for p in problems('| — | T-002 |', '| — | T-001 |')))
        check('consumidor inexistente é recusado', any('T-050' in p for p in problems('| — | T-002 |', '| — | T-050 |')))
        write(os.path.join(repo, 'specs', 'features', 'anterior.md'), '| T-050 | peça anterior |\n')
        check('consumidor numa feature anterior vale', not any('T-050' in p for p in problems('| — | T-002 |', '| — | T-050 |')))
        check('id repetido noutra spec é recusado', any('T-050' in p and 'já existe' in p for p in problems('| T-002 | Tela', '| T-050 | Tela')))
        os.remove(os.path.join(repo, 'specs', 'features', 'anterior.md'))

        print('esqueleto e BRIEF')
        check('primeira feature como incremento é recusada', any('esqueleto' in p for p in problems('fatia: esqueleto', 'fatia: incremento')))
        write(os.path.join(repo, 'specs', 'features', 'FEAT-antiga.md'), '# FEAT antiga\n')
        check('com feature anterior, incremento vale', not any('esqueleto' in p for p in problems('fatia: esqueleto', 'fatia: incremento')))
        os.remove(os.path.join(repo, 'specs', 'features', 'FEAT-antiga.md'))
        write(os.path.join(repo, 'docs', 'BRIEF.md'), tb.GOOD.format(decisao='A'))
        check('CA e fase do BRIEF valem', ft.check(repo, path) == [], ft.check(repo, path))
        bad = GOOD.replace('- [ ] CA-01.1 —', '- [ ] CA-02 —').replace('**Critério:** CA-01.1', '**Critério:** CA-02')
        check('critério que o BRIEF não tem é acusado', any('CA-02' in p and 'BRIEF' in p for p in ft.check_text(bad, repo, path)))
        check('fase que o BRIEF não tem é acusada', any('fase 4' in p for p in problems('fase: 1', 'fase: 4')))

        print('approve e next-id')
        write(path, GOOD.replace('R1 — tamanho', 'R1 — ... tamanho'))
        check('approve recusa com check falho', ft.approve(repo, path, today='2026-12-24') != [] and 'status: rascunho' in read(path))
        write(path, GOOD)
        check('approve passa', ft.approve(repo, path, today='2026-12-24') == [])
        text = read(path)
        check('status aprovada e data', 'status: aprovada' in text and 'atualizado: 2026-12-24' in text)
        check('next-id segue o maior', ft.next_id(repo) == 'T-003', ft.next_id(repo))
        write(os.path.join(repo, 'outputs', 'GRAPH-loja.json'), '{"tasks": [{"id": "T-041"}]}')
        check('next-id lê o grafo', ft.next_id(repo) == 'T-042', ft.next_id(repo))

        print('cli')
        check('uso errado sai 2', run('check', repo)[0] == 2 and run('x')[0] == 2)
        code, out = run('check', repo, path)
        check('check em ordem sai 0', code == 0 and 'em ordem' in out, out)
        code, out = run('next-id', repo, '--json')
        check('next-id em json', code == 0 and 'T-042' in out, out)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    print()
    print('%d verificacoes, %d falhas' % (checks, len(failures)))
    return 1 if failures else 0


if __name__ == '__main__':
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    sys.exit(main())
