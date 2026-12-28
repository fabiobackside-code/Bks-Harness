"""Testes do scripts/brief.py: estrutura, aprovação, defasagem pelo CONTEXT e pelos ADRs, e sugestão de canonize.

Uso: python tests/test_brief.py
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
spec = importlib.util.spec_from_file_location('brief', os.path.join(ROOT, 'scripts', 'brief.py'))
br = importlib.util.module_from_spec(spec)
spec.loader.exec_module(br)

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
        code = br.main(list(args))
    return code, out.getvalue()


GOOD = '''---
tipo: brief
projeto: loja
versao: 1
status: rascunho
fonte_contexto: v3
adr_ate: 2
atualizado: 2026-12-01
---

# BRIEF — loja

## Contexto

A loja vende moda pelo Instagram e fecha o pedido no WhatsApp; o estoque vive numa planilha que
a dona atualiza à noite [docs/input/scope/visao.md].

## Escopo e critérios de aceite

| Entra | Fica de fora |
|---|---|
| Vitrine com grade cor e tamanho | Marketplace |

- [ ] CA-01 — o cliente vê só a grade com estoque.

## Fases

| Fase | Entrega | Critérios |
|---|---|---|
| 1 | Fatia vertical: vitrine até o pedido | CA-01 |

## Arquitetura

```mermaid
flowchart LR
  vitrine --> api --> banco
```

## Suposições

| # | Suposição | Fonte | Reversível? |
|---|---|---|---|
| S1 | Login pelo Keycloak | workbench/profile.md:12 | não |
|    | Cenário: a dona entra no painel com a conta da agência. | | |
| S2 | Estoque por cor e tamanho | sem fonte | sim |
|    | Cenário: a blusa azul M esgota e a P continua à venda. | | |

## Perguntas

### P1 — Onde roda a consulta de pedido

Cenário: o cliente pergunta no WhatsApp onde está o pedido.

- **Opção A — no painel** a dona consulta e responde.
- **Opção B — no bot** o cliente consulta sozinho.

Recomendação: A, porque a fase 1 não tem bot.

Decisão: {decisao}
'''


def main():
    tmp = tempfile.mkdtemp(prefix='brief-')
    try:
        repo = os.path.join(tmp, 'loja')
        path = os.path.join(repo, 'docs', 'BRIEF.md')

        print('check')
        check('sem BRIEF aponta o /bkhar:shape', any('shape' in p for p in br.check(repo)))
        write(path, GOOD.format(decisao='A'))
        check('BRIEF completo passa', br.check_text(read(path)) == [], br.check_text(read(path)))
        template = read(os.path.join(ROOT, 'templates', 'BRIEF.md'))
        tproblems = br.check_text(template)
        check('modelo sem preencher não passa', any('não preenchido' in p for p in tproblems), tproblems)
        check('modelo tem todas as seções', not any('seção ausente' in p for p in tproblems), tproblems)

        def problems(old, new):
            return br.check_text(GOOD.format(decisao='A').replace(old, new, 1))

        check('seção faltando é acusada', any('## Fases' in p for p in problems('## Fases', '## Etapas')))
        swapped = GOOD.format(decisao='A').replace('## Contexto', '## TMP').replace('## Fases', '## Contexto').replace('## TMP', '## Fases')
        check('seção fora de ordem é acusada', any('ordem' in p for p in br.check_text(swapped)))
        check('sem CA é acusado', any('CA-NN' in p for p in problems('CA-01 —', 'critério —')))
        check('sem diagrama é acusado', any('diagrama' in p for p in problems('```mermaid\nflowchart LR\n  vitrine --> api --> banco\n```', 'vitrine, api e banco.')))
        check('status fora da lista é acusado', any('status' in p for p in problems('status: rascunho', 'status: pronto')))
        check('fonte_contexto inválida é acusada', any('fonte_contexto' in p for p in problems('fonte_contexto: v3', 'fonte_contexto: atual')))
        check('suposição irreversível sem fonte vira pergunta',
              any('S1' in p and 'pergunta' in p for p in problems('workbench/profile.md:12', 'sem fonte')))
        check('suposição sem fonte nenhuma é acusada',
              any('S1' in p and 'sem fonte' in p for p in problems('workbench/profile.md:12', '')))
        check('reversível fora de sim/não é acusado', any('Reversível' in p for p in problems('| não |', '| talvez |')))
        check('suposição sem cenário é acusada',
              any('S2' in p and 'cenário' in p for p in problems('|    | Cenário: a blusa', '| | x: a blusa')))
        check('pergunta sem recomendação é acusada', any('P1' in p and 'recomendação' in p for p in problems('Recomendação:', 'Talvez:')))
        check('pergunta sem cenário é acusada', any('P1' in p and 'cenário' in p for p in problems('Cenário: o cliente', 'Caso: o cliente')))
        many = GOOD.format(decisao='A') + ''.join('\n### P%d — x\n\nCenário: c.\n\nRecomendação: r.\n\nDecisão: d.\n' % i for i in range(2, 7))
        check('mais de cinco perguntas é acusado', any('teto' in p for p in br.check_text(many)))
        check('seção repetida é acusada', any('repetida' in p for p in br.check_text(GOOD.format(decisao='A') + '\n## Perguntas\n\nnada.\n')))
        check('título de pergunta fora do formato é acusado',
              any('fora do formato' in p for p in problems('### P1 — Onde', '## P1 — Onde')) or
              any('fora do formato' in p for p in problems('### P1 — Onde', '#### P 1 — Onde')))
        check('Decisão solta fora de pergunta é acusada',
              any('fora de uma pergunta' in p for p in problems('### P1 — Onde roda a consulta de pedido', 'Decisão: A\n\nOnde roda')))
        check('pergunta com uma opção só é acusada', any('duas opções' in p for p in problems('- **Opção B — no bot** o cliente consulta sozinho.\n', '')))
        check('pergunta sem linha de decisão é acusada', any('Decisão' in p for p in br.check_text(GOOD.format(decisao='A').replace('Decisão: A', ''))))
        check('fase sem CA é acusada', any('não cita' in p for p in problems('vitrine até o pedido | CA-01 |', 'vitrine até o pedido | — |')))
        check('fase entregue sem CA não é acusada', not any('fase 1' in p for p in br.check_text(
              GOOD.format(decisao='A').replace('| 1 | Fatia vertical: vitrine até o pedido | CA-01 |',
                                               '| 0 | Entregue em 2026-12-01: levantamento (`F00`) | — |\n| 1 | Fatia vertical: vitrine até o pedido | CA-01 |'))))
        check('fase com CA inexistente é acusada', any('CA-09' in p for p in problems('vitrine até o pedido | CA-01 |', 'vitrine até o pedido | CA-01, CA-09 |')))
        check('reticências sobradas são acusadas', any('não preenchido' in p for p in problems('Marketplace', '...')))

        write(os.path.join(repo, 'decisions', 'ADR-001-x.md'), '# ADR-001\n')
        check('adr_ate acima do maior ADR é acusado', any('adr_ate' in p for p in br.check(repo)), br.check(repo))
        write(os.path.join(repo, 'decisions', 'ADR-002-pix.md'), '# ADR-002\n')
        write(os.path.join(repo, 'docs', 'canonical', 'CONTEXT.md'), '---\nversion: 2\n---\n# Contexto\n')
        check('fonte_contexto acima do CONTEXT é acusada', any('fonte_contexto' in p for p in br.check(repo)), br.check(repo))
        write(os.path.join(repo, 'docs', 'canonical', 'CONTEXT.md'), '---\nversion: 3\n---\n# Contexto\n')
        check('frontmatter coerente com o projeto passa', br.check(repo) == [], br.check(repo))

        print('approve')
        write(path, GOOD.format(decisao='...'))
        out = br.approve(repo, today='2026-12-23')
        check('pergunta sem decisão impede a aprovação', any('P1' in p for p in out), out)
        check('rascunho com pergunta aberta passa no check', br.check(repo) == [], br.check(repo))
        check('BRIEF recusado não muda', 'status: rascunho' in read(path))
        write(path, GOOD.format(decisao='\nA — painel'))
        check('Decisão vazia com texto na linha de baixo não aprova', any('P1' in p for p in br.approve(repo, today='2026-12-23')))
        write(path, GOOD.format(decisao='A — painel na fase 1'))
        check('aprovação passa com decisão', br.approve(repo, today='2026-12-23') == [])
        text = read(path)
        check('status vira aprovado e data atualiza', 'status: aprovado' in text and 'atualizado: 2026-12-23' in text)
        check('corpo fica intacto', text.split('---\n', 2)[2] == GOOD.format(decisao='A — painel na fase 1').split('---\n', 2)[2])
        check('aprovado continua válido no check', br.check(repo) == [])

        print('stale')
        check('sem CONTEXT nem ADR além do lido está em dia', br.stale(repo) == [])
        write(os.path.join(repo, 'docs', 'canonical', 'CONTEXT.md'), '---\nversion: 3\n---\n# Contexto\n')
        write(os.path.join(repo, 'decisions', 'ADR-002-pix.md'), '# ADR-002\n')
        check('CONTEXT e ADR iguais ao lido estão em dia', br.stale(repo) == [], br.stale(repo))
        write(os.path.join(repo, 'docs', 'canonical', 'CONTEXT.md'), '---\nversion: 4\n---\n# Contexto\n')
        check('CONTEXT mais novo deixa o BRIEF defasado', any('v4' in r for r in br.stale(repo)), br.stale(repo))
        write(os.path.join(repo, 'docs', 'canonical', 'CONTEXT.md'), '---\nversion: "4"\n---\n# Contexto\n')
        check('versão entre aspas conta', any('v4' in r for r in br.stale(repo)), br.stale(repo))
        write(os.path.join(repo, 'docs', 'canonical', 'CONTEXT.md'), '---\nversion: quatro\n---\n# Contexto\n')
        check('versão ilegível deixa o BRIEF defasado', any('legível' in r for r in br.stale(repo)), br.stale(repo))
        write(os.path.join(repo, 'docs', 'canonical', 'CONTEXT.md'), '---\nversion: 3\n---\n# Contexto\n')
        write(os.path.join(repo, 'decisions', 'ADR-003-frete.md'), '# ADR-003\n')
        check('ADR mais novo deixa o BRIEF defasado', any('ADR-003' in r for r in br.stale(repo)), br.stale(repo))
        code, _ = run('stale', repo)
        check('stale defasado sai 1', code == 1)
        empty = os.path.join(tmp, 'vazio')
        os.makedirs(empty)
        check('projeto sem BRIEF não é defasado', br.stale(empty) == [])
        code, out = run('stale', empty)
        check('stale sem BRIEF diz que não há BRIEF', code == 0 and 'sem docs/BRIEF.md' in out, out)

        print('lugar do CONTEXT')
        check('sem docs/CONTEXT.md lê o antigo de docs/canonical',
              br.context_path(repo).replace(os.sep, '/').endswith('docs/canonical/CONTEXT.md'))
        write(os.path.join(repo, 'docs', 'CONTEXT.md'), '---\nversion: 5\n---\n# Contexto\n')
        check('docs/CONTEXT.md vale sobre o antigo', br.context_version(repo) == 5 and any('v5' in r for r in br.stale(repo)),
              br.stale(repo))
        check('a leitura conta o docs/CONTEXT.md', br.reading(repo)['contexto'] > 0, br.reading(repo))
        os.remove(os.path.join(repo, 'docs', 'CONTEXT.md'))

        print('deep')
        os.remove(os.path.join(repo, 'docs', 'canonical', 'CONTEXT.md'))
        reasons, _ = br.deep(repo)
        check('sem material o shape lê direto', reasons == [])
        write(os.path.join(repo, 'docs', 'input', 'scope', 'visao.md'), '# Visão\n\n' + 'palavra ' * 1000)
        reasons, parts = br.deep(repo)
        check('material pequeno não pede canonize', reasons == [] and parts['material'] > 0, (reasons, parts))
        check('leitura soma contexto, specs e decisões', set(parts) == {'material', 'contexto', 'specs', 'decisoes'}
              and parts['decisoes'] > 0, parts)
        write(os.path.join(repo, 'docs', 'design', 'grande.md'), '# Grande\n\n' + 'palavra ' * (br.DEEP_TOKENS * 2))
        reasons, _ = br.deep(repo)
        check('material grande pede canonize', any('tokens' in r for r in reasons), reasons)
        os.remove(os.path.join(repo, 'docs', 'design', 'grande.md'))
        write(os.path.join(repo, 'docs', 'input', 'legado', 'sistema.md'), '# Legado\n')
        reasons, _ = br.deep(repo)
        check('legado pede canonize', any('legado' in r for r in reasons), reasons)
        code, out = run('deep', repo)
        check('deep com motivo sai 1 e sugere o canonize', code == 1 and '/bkhar:canonize' in out, out)
        check('deep mostra a leitura estimada', 'leitura estimada' in out, out)
        os.makedirs(os.path.join(tmp, 'comctx', 'docs', 'canonical'))
        write(os.path.join(tmp, 'comctx', 'docs', 'canonical', 'CONTEXT.md'), '---\nversion: 1\n---\n# C\n')
        write(os.path.join(tmp, 'comctx', 'docs', 'input', 'legado', 'x.md'), '# L\n\n' + 'palavra ' * (br.DEEP_TOKENS * 2))
        check('com CONTEXT o canonize já rodou e não é sugerido de novo', br.deep(os.path.join(tmp, 'comctx'))[0] == [])
        os.remove(os.path.join(tmp, 'comctx', 'docs', 'canonical', 'CONTEXT.md'))
        write(os.path.join(tmp, 'comctx', 'docs', 'CONTEXT.md'), '---\nversion: 1\n---\n# C\n')
        check('com docs/CONTEXT.md também não sugere o canonize', br.deep(os.path.join(tmp, 'comctx'))[0] == [])

        print('cli')
        write(os.path.join(repo, 'docs', 'canonical', 'CONTEXT.md'), '---\nversion: 3\n---\n# Contexto\n')
        check('uso errado sai 2', run('x', repo)[0] == 2 and run('check')[0] == 2)
        code, out = run('check', repo, '--json')
        check('json traz a lista', code == 0 and '"itens": []' in out, out)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    print()
    print('%d verificacoes, %d falhas' % (checks, len(failures)))
    return 1 if failures else 0


if __name__ == '__main__':
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    sys.exit(main())
