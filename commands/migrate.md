---
description: Traz um projeto do kit bks para o bkhar — confere o layout, cria o que falta, troca /bks: por /bkhar: e grava o .bkhar.json. Com --to 4, leva um projeto do bkhar para a estrutura enxuta da 4.0.0, com a tag antes-da-4 como ponto de volta. Não commita.
---

Migre o projeto atual do plugin `bks` para o `bkhar`. Rode com a sessão aberta **na raiz do repo
do projeto** — `${BKS_VAULT}/repos/{categoria}/{projeto}/`. Na raiz do vault, recuse e peça para
abrir a sessão na pasta do projeto.

O layout do projeto não muda: o que muda é quem o lê. Projeto que não passar por aqui continua
funcionando com `/bks:*`; os dois plugins convivem até o fim da migração.

Com `--to 4`, pule para a seção "Para a estrutura da 4.0.0". Projeto ainda no `bks` passa antes
pela migração normal, abaixo, e commita.

## Passo 1 — conferir antes de mexer

1. **Já migrado?** Se existir `.bkhar.json` na raiz, diga que o projeto já foi migrado, mostre o
   conteúdo e pare.
2. **Árvore limpa?** Rode `git status --porcelain`. Com qualquer mudança pendente, pare e peça para
   fechar a sessão com `/bks:save` e commitar antes. Migração em cima de trabalho inacabado mistura
   as duas coisas no mesmo diff.
3. **Layout:** confira cada item e monte a tabela `item · existe · ação`:

| Item | Se faltar |
|---|---|
| `STATUS.md` | cria pelo template |
| `WORKFLOW.md` | cria pelo template, com as fases do perfil |
| `JOURNAL.md` | cria pelo template, com a entrada da migração |
| `.bks-profile.json` | pergunta o perfil (Passo 2) |
| `brain/` | cria a pasta pelo template |
| `specs/features/` | cria a pasta vazia; `specs/tests/` e `specs/tasks/` que já existem ficam |

Mostre a tabela e espere o ok antes de criar qualquer coisa.

## Passo 2 — o que falta

Os templates vêm de `${CLAUDE_PLUGIN_ROOT}/templates/project-skeleton/`. Arquivo que já existe
nunca é sobrescrito, nem para "atualizar o modelo".

**Sem `.bks-profile.json`:** apresente os perfis de `${CLAUDE_PLUGIN_ROOT}/profiles/` com uma linha
cada, como o `/bkhar:new-project` faz, e grave a escolha conforme
`${CLAUDE_PLUGIN_ROOT}/profiles/bks-profile.schema.json`. Leia o `STATUS.md` e o `README.md` do
projeto antes de sugerir: o perfil tem que casar com o que o projeto já gera.

**Com `.bks-profile.json` sem `axes.mode`:** acrescente `"mode": "collaborative"` em `axes`; o
`autonomous` vem depois, pelo `/bkhar:mode`. **Sem `library`:** pergunte se a biblioteca vai ser
exportada para o vault e, com sim, acrescente `"library": {"export": "knowledge/wiki/projetos/{projeto}"}`.
São as únicas chaves que a migração escreve num perfil existente.

## Passo 3 — trocar o prefixo

Troque `/bks:` por `/bkhar:` **só** no `WORKFLOW.md` e no `CLAUDE.md` do projeto. Liste cada
ocorrência (arquivo, linha, trecho) antes de trocar.

Não troque:

- nome de skill (`bks-sdd`, `bks-standards`, `bks-dotnet-solutions`...);
- variáveis `BKS_VAULT`, `BKS_KNOWLEDGE`, `BKS_BRAIN`, `BKS_REPOS`;
- o `JOURNAL.md`, as ADRs em `decisions/` e as specs em `specs/`: são registro do que foi feito
  com o `bks`, e reescrevê-los apaga a história.

## Passo 4 — marcar o projeto

Grave `.bkhar.json` na raiz, mínimo e sem caminho absoluto:

```json
{
  "plugin": "bkhar",
  "migrated_from": "bks",
  "migrated_at": "AAAA-MM-DD"
}
```

O perfil continua no `.bks-profile.json`; o caminho do vault continua na variável `BKS_VAULT`.

Acrescente no topo do `JOURNAL.md` uma entrada com a data de hoje: "Migrado para o bkhar", e em
uma linha o que foi criado no Passo 2.

## Passo 5 — mostrar, não commitar

Não commite. Mostre `git status --short` e `git diff --stat`, e sugira:

```
git add -A
git commit -m "chore: migra para o bks-harness"
```

Depois do commit, o próximo passo é abrir a sessão de novo e rodar `/bkhar:brain` para conferir que
o retomar funciona.

## Para a estrutura da 4.0.0 (`--to 4`)

Leva o projeto à estrutura do `ADR-037`: `docs/` com BRIEF, ARCHITECTURE, CONTEXT, `input/` e
`design/`, sem `docs/canonical/` nem `docs/history/`. O que sai da árvore fica na tag `antes-da-4`.

1. **Conferir.** Se o `WORKFLOW.md` ou o `CLAUDE.md` ainda citam `/bks:`, pare: o projeto migra
   antes para o `bkhar`. Se o `STATUS.md` mostra task em andamento, avise e pergunte se segue.
2. **Plano.** Rode e cole a saída:

   ```
   python ${CLAUDE_PLUGIN_ROOT}/scripts/migrate4.py plan .
   ```

   Com `bloqueio`, pare e diga o que destrava: commitar a mudança pendente, tirar o arquivo não
   rastreado da pasta que sai, ou decidir à mão o destino do que está em subpasta de
   `docs/canonical/`. Sem bloqueio, mostre o plano e **espere o ok**. Com a nota de BRIEF não
   aprovado, diga que PRD, PLAN e ARCH ficam até o `/bkhar:shape` aprovar o BRIEF; depois disso,
   rodar de novo os absorve.
3. **Aplicar.** Com o ok:

   ```
   python ${CLAUDE_PLUGIN_ROOT}/scripts/migrate4.py apply .
   ```

   Ele põe a tag no commit atual e só depois move e remove, com `git mv` e `git rm`. Se havia
   `docs/library/`, regere o catálogo e o dashboard no lugar novo com
   `python ${CLAUDE_PLUGIN_ROOT}/scripts/library.py index .` e `library.py build .`.
4. **Registrar.** No `STATUS.md`, troque os caminhos antigos do mapa de documentos pelos novos. No
   topo do `JOURNAL.md`, uma entrada "Migrado para a estrutura da 4.0.0", com o que saiu e a tag.
   O `CLAUDE.md` e o `WORKFLOW.md` do projeto que citam `docs/canonical/` passam a citar `docs/`.
5. **Mostrar, não commitar.** `git status --short` e o commit sugerido:
   `git commit -m "chore: migra para a estrutura da 4.0.0"`. Para desfazer antes do commit:
   `git restore --source=HEAD --staged --worktree .` e `git tag -d antes-da-4`. Depois do commit,
   `git show antes-da-4:<caminho>` devolve qualquer arquivo que saiu.

## Regras

**Um projeto por vez.** Se pedirem vários, migre o primeiro e pergunte se segue.

**Migração é entre fases, nunca no meio de uma.** Se o `STATUS.md` mostrar task em andamento,
avise em uma linha e pergunte se é para seguir.

**Reversível.** Até o commit, `git checkout -- . && git clean -fd` desfaz tudo; diga isso no
resumo final.

Responda em português do Brasil.
