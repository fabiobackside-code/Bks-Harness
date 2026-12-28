---
description: Apelido do /bkhar:feature em projeto com BRIEF. Sem BRIEF, fluxo de especificação direto, sem rito: entrevista sobre o bounded context, o architect gera FEAT-[nome].md e, após aprovação, o tester gera TEST-[nome].md.
---

Fluxo bks-sdd direto, sem o rito de refinamento. O caminho com a equipe perguntando antes da FEAT é
o `/bkhar:refine`; este comando continua existindo como exceção.

## Portão de arquitetura

Antes de tudo, veja qual das duas rotas o projeto segue; vale nos dois modos.

- **Com `docs/BRIEF.md`:** este comando é apelido do `/bkhar:feature`. Siga
  `${CLAUDE_PLUGIN_ROOT}/commands/feature.md` com o argumento como nome da feature e não execute os
  passos abaixo: lá, a FEAT, os cenários e as tasks saem num arquivo, com um portão.
- **Sem BRIEF:** confira `docs/library/architecture/ARCH-{projeto}.md` e os modelos em
  `docs/library/architecture/models/`. Sem o ARCH, ou com ele ou um modelo fora de
  `status: aprovado`, pare e diga para rodar `/bkhar:arch`. O `architect` lê o ARCH e os modelos
  antes de perguntar ou de escrever a FEAT, e a FEAT cita o modelo em que se apoia. Decisão da FEAT
  que contradiz um modelo aprovado não entra: vira ADR e `/bkhar:arch --update`.

Liste o que precisa saber sobre o bounded context, objetivos, entidades, operações, integrações
(TCP? filas? SEDA?) e critérios de aceite VERIFICÁVEIS, e passe cada dúvida pelo protocolo
`${CLAUDE_PLUGIN_ROOT}/skills/bks-team/references/recall-antes-de-perguntar.md`. Entreviste-me só sobre o que sobrar, no máximo cinco perguntas por rodada; o que tiver fonte
entra na FEAT como suposição, com a fonte. Rode este comando com o Claude Code aberto na RAIZ DO
REPO do projeto (não na raiz do vault).

Com as respostas, chame o agente `architect` para gerar FEAT-[nome].md em specs/features/ usando o
template `FEAT.md`, resolvido nesta ordem: `{repo}/.bks/templates/`, senao
`${BKS_VAULT}/workbench/templates/`, senao `${CLAUDE_PLUGIN_ROOT}/templates/`. O cabeçalho da FEAT
leva `Refinamento: não (exceção)`.

Aprovada a FEAT, grave `**Status:** Aprovada` no cabeçalho dela e chame o agente `tester` para gerar
TEST-[nome].md em specs/tests/, só com cenário de regra de negócio e um caso por dependência parada
(`decisions/ADR-025`). Mostre o TEST e pergunte se está aprovado; aprovado, grave
`**Status:** Aprovada` no cabeçalho. Com os dois aprovados, o próximo passo é o
`/bkhar:tasks [nome]`. NUNCA implemente nesta etapa.

## Modo `autonomous`

Com `axes.mode: autonomous`, não há entrevista: o `architect` tira as respostas do PRD, do PLAN e
dos contratos que a task consome, e grava em `decisions/SUPOSICOES.md` o que precisou presumir. A
FEAT leva `Refinamento: autônomo` e segue para o TEST sem portão; FEAT e TEST saem com
`**Status:** Aprovada`. Dado pessoal, autorização e
segredo não se presumem: param em `outputs/BLOQUEIO-[nome].md`.


## Idioma dos artefatos

FEAT, TEST e TASK são escritos em **português do Brasil correto, com acentuação e cedilha**.
Escreva "transação", "negócio", "critérios", "após", "não" — nunca a forma sem acento.
Vale para todo o corpo do documento: objetivo, regras, critérios de aceite, tabelas.

Se os arquivos já existentes do repositório estiverem sem acento, **não imite o defeito**: escreva
correto e avise o usuário em uma linha que o material anterior diverge.

Nome de arquivo, slug e chave de frontmatter seguem ASCII (`FEAT-transacao-execute.md`). O conteúdo,
não.
