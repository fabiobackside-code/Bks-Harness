---
description: Apelido do /bkhar:feature em projeto com BRIEF, salvo o --backlog. Sem BRIEF, decompõe uma feature aprovada em tasks — /bkhar:tasks <feature>. O architect lê FEAT, TEST e ARCH e escreve specs/tasks/TASK-[feature].md, uma task por peça, no formato que o /bkhar:loop executa.
---

Ponte entre a especificação e a implementação: do FEAT e do TEST aprovados sai a lista de tasks que
o `/bkhar:loop` executa uma a uma. Rode na raiz do repositório do projeto, uma feature por vez.

## Portão

Antes de tudo, confira, nesta ordem, e pare no primeiro que faltar, dizendo o comando que destrava:

1. Com `docs/BRIEF.md`, este comando é apelido do `/bkhar:feature`: siga
   `${CLAUDE_PLUGIN_ROOT}/commands/feature.md` com o argumento como nome e pare aqui. A feature do
   `/bkhar:feature` já traz as tasks; a origem `--backlog`, abaixo, segue valendo com ou sem BRIEF.
   Sem BRIEF: `docs/library/architecture/ARCH-{projeto}.md` e os modelos em `docs/library/architecture/models/`
   com `status: aprovado` → senão, `/bkhar:arch`.
2. `specs/features/FEAT-[feature].md` com `**Status:** Aprovada` → senão, `/bkhar:refine` ou
   `/bkhar:spec`.
3. `specs/tests/TEST-[feature].md` com `**Status:** Aprovada` → senão, o TEST volta ao `tester`.
4. `specs/tasks/TASK-[feature].md` ainda inexistente → se existir, mostre as tasks e pergunte se
   refaz; task com `Status` diferente de `Pendente` nunca é reescrita.

Vale nos dois modos.

## Passos

1. **Numerar.** O primeiro ID é o maior `T-NNN` encontrado em `specs/tasks/*.md` e em
   `outputs/GRAPH-{projeto}.json`, mais um. O ID vira a branch `task/T-NNN` do `/bkhar:loop`.
2. **Decompor.** Chame o `architect` com o FEAT, o TEST e, conforme a rota, o BRIEF ou o ARCH com
   os modelos que a FEAT cita. Ele
   escreve `specs/tasks/TASK-[feature].md` pelo template `TASK.md` (precedência:
   `{repo}/.bks/templates/`, senao `${BKS_VAULT}/workbench/templates/`, senao
   `${CLAUDE_PLUGIN_ROOT}/templates/`), com estas regras:
   - **uma task por peça**, sem par Teste e Implementação: o teste nasce dentro do `/bkhar:loop`
     (o RED do `tester` na classe `sensivel`, o teste do `developer` na `produto`), e a task
     carrega os cenários que esse teste prova;
   - **padrão TXC** (campo `txc` do `.bks-profile.json`): uma task por peça da ficha de cada
     transação, na ordem `[10]`, `ValidateAsync`, `ApplyRule`, `ExecuteAsync` (com `CancelAsync` se
     houver compensação), `[50]`, registro do código e adapter de entrada; executor de consulta tem
     só `ExecuteAsync` e registro. Em Go, os passos do `txc.Steps` e o construtor do `txc.Op`;
   - **padrão direto**: setup, regra, adapter e integração, uma ação por task;
   - todo cenário do TEST aparece em pelo menos uma task; cenário sem task volta ao `architect`;
   - duas tasks não declaram o mesmo arquivo sem dependência entre elas;
   - **classe de risco** em toda task (`decisions/ADR-023`): `**Classe:** ferramenta | produto |
     sensivel`, com uma linha de motivo. `ferramenta` é laboratório, roteiro de banco e de ambiente,
     compose, CI, script interno e documentação; `produto` é bloco de domínio, procedure, BFF (backend for
     frontend) e front; `sensivel` é pagamento, saúde, identidade, dado pessoal e autorização. Na dúvida,
     `produto`;
   - o arquivo de teste se nomeia pela peça, nunca pela task; a task que aposenta uma peça lista
     o teste dela para apagar (`decisions/ADR-024`);
   - a task se escreve no nível da intenção e do critério verificável: sem contagem de asserções e
     sem a linha a editar. Task `ferramenta` traz o comando que executa a peça e o linter no
     lugar dos cenários do TEST, sem arquivo de teste;
   - definição de pronto da skill `bks-sdd` (seção "Definição de pronto") em toda task.
3. **Conferir.** Liste as tasks, uma linha cada: ID, título, classe, peça, dependência e cenários.
   Diga que cenário do TEST ficou sem task, se algum ficou.
4. **Aprovar.** Pergunte se a lista está aprovada, classes incluídas: o usuário pode trocar a classe
   de qualquer task antes do `/bkhar:loop`. Ajuste volta ao `architect`.
5. **Fechar.** Aprovada, preencha a seção de tasks da FEAT com a mesma tabela, troque o
   `**Status:**` da FEAT para `Em execução` e diga a próxima ação: `/bkhar:loop T-NNN`, pela
   primeira task sem dependência.

NUNCA implemente nem escreva teste nesta etapa.

## Origem: backlog de manutenibilidade — `/bkhar:tasks --backlog <arquivo>`

O backlog `fix-N` gravado pelo `/bkhar:maintainability` (ao lado do parecer, `*.backlog.md`) vira
tasks sem FEAT nem TEST: o item já diz o arquivo, o local, a correção e a verificação. O portão
acima não vale; vale este:

1. `python ${CLAUDE_PLUGIN_ROOT}/scripts/backlog.py check <arquivo> --repo .` sai 0 → senão, mostre
   os problemas e pare. Arquivo citado que não existe mais é o código que andou: diga isso.
2. Mostre os itens, uma linha cada: ID, prioridade, resumo, arquivos. O usuário escolhe quais
   entram (por prioridade, `--only P0,P1`, ou por ID, `--ids fix-1,fix-3`).
3. `backlog.py waves <arquivo> --only ... | --ids ...` mostra as ondas: itens da mesma onda não
   repetem arquivo e podem correr em paralelo.

Cada item escolhido vira uma task em `specs/tasks/TASK-manutencao-<app>.md`, numerada como no passo
1 dos "Passos", com a classe da peça que o item toca, `arquivos` igual ao do item, cenário igual à `verificacao`, a `correcao` como
descrição e o `local` e o ID `fix-N` como origem. Item de onda seguinte depende dos itens da onda
anterior que tocam o mesmo arquivo. O passo 4 (aprovar) vale aqui; o passo 5 não tem FEAT para
fechar: diga a próxima ação, `/bkhar:loop T-NNN`. A task começa conferindo se o achado ainda
existe (`/bkhar:loop`, seção "Task de correção vinda de backlog").

## Modo `autonomous`

Com `axes.mode: autonomous` no `.bks-profile.json`, o passo 4 não espera o usuário: a lista segue
aprovada, e o que o `architect` precisou presumir vai para `decisions/SUPOSICOES.md`. Cenário do
TEST sem task não se presume: para em `outputs/BLOQUEIO-[feature].md`.

## Idioma

O TASK é escrito em português do Brasil correto, com acentuação. Nome de arquivo e ID seguem ASCII.
