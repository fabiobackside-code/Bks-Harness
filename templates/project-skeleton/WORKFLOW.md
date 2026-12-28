# WORKFLOW — {{PROJETO}}

> O fluxo de comandos deste projeto. Para saber **onde o projeto está**, leia `STATUS.md`.
>
> Todos os comandos rodam com a sessão aberta na **raiz deste repositório**. Não há comando que
> precise do vault: o projeto é autossuficiente.

---

## Perfil

**{{perfil}}** — {{docs · fullstack · frontend · backend · component · infra · data ·
legacy-docs · reengineering}}

O perfil está em `.bks-profile.json` e determina quais fases se aplicam. O modo de condução
(`collaborative` ou `autonomous`) também; troque com `/bkhar:mode`.

---

## Ciclo

São três aprovações do projeto inteiro: o BRIEF, cada feature e o fim de cada onda.

### 1 · Material

O material do cliente entra em `docs/input/` (pelo `/bkhar:new-project --from`, ou à mão). Telas
e marca vão para `docs/design/`. Subpasta só quando o material pedir.

`/bkhar:note <assunto>` — opcional: nota viva em `docs/input/notas/`, que cresce ao longo dos dias.
Nunca é decisão fechada.

### 2 · BRIEF

`/bkhar:shape` — lê o material e grava `docs/BRIEF.md`: contexto, escopo com critérios de aceite,
fases, arquitetura, suposições e até cinco perguntas. Aprovado uma vez, é a verdade do projeto e
substitui PRD, plano e arquitetura separados.

`/bkhar:canonize` — opcional: quando o material é grande, contraditório ou legado, consolida antes
um `docs/CONTEXT.md`, que o shape passa a ler. Rodar de novo deixa o BRIEF defasado; o
`/bkhar:shape --update` o põe em dia.

`/bkhar:arch` — opcional: modelos de arquitetura que não cabem no BRIEF, em
`docs/library/architecture/`.

### 3 · Feature

`/bkhar:feature <nome>` — grava `specs/features/<nome>.md` de uma vez: a FEAT, os cenários com o
critério de origem e as tasks, uma por peça, com a dependência entre elas. Uma aprovação por
feature. A primeira feature é o esqueleto que sobe o projeto de ponta a ponta.

### 4 · Implementação

`/bkhar:loop --wave next` — roda a próxima onda: as tasks sem dependência pendente, em paralelo.
Cada task segue o LOOP-4, no máximo quatro tentativas contra goals verificáveis (build limpo,
testes verdes, cenários cobertos). Na task sensível, o RED vem antes do código.

`/bkhar:loop T-NNN` — uma task só. `/bkhar:status` mostra a onda em curso.

### 5 · Revisão

`/bkhar:review` — revisão independente, read-only, em invocação separada. Quem escreveu não revisa a
própria segurança.

### 6 · Fechamento

`/bkhar:save` — roteia o resultado da sessão:

| O que | Para onde |
|---|---|
| Decisão de arquitetura ou stack | `decisions/ADR-NNN.md` |
| Feature nova ou alterada | `specs/features/` |
| Onde o projeto parou | `STATUS.md` |
| Marco da sessão | `JOURNAL.md` |
| Defeito resolvido, com evidência | `LEARNINGS.md` |
| Experiência que vale para outros projetos | `inbox/proposals/`, promovida pelo `/bkhar:retro` |
| Catálogo, dashboard e métricas | `outputs/` — gerados, nunca editados à mão |

O `/bkhar:save` avisa quando o BRIEF ficou para trás de um ADR ou do CONTEXT. Quem destrava é o
`/bkhar:shape --update`, numa sessão que possa responder às perguntas que ele levanta.

---

## Onde as coisas estão

| Pasta | O que entra |
|---|---|
| `docs/` | `BRIEF.md`, `ARCHITECTURE.md`, `CONTEXT.md` quando existe, `input/` e `design/` |
| `decisions/` | ADRs; decisão revertida ganha status, não é apagada |
| `specs/features/` | uma feature por arquivo, com cenários e tasks dentro |
| `brain/` | conhecimento do projeto: regra de negócio, padrão técnico local |
| `app/` | o código |
| `outputs/` | só o que é gerado |

Versão antiga não fica na árvore: quem guarda o histórico é o git.

---

## Retomando

Abra a sessão na raiz deste repositório e rode `/bkhar:brain`. Ele lê o `STATUS.md` e diz onde você
parou, o que trava e qual o próximo passo.
