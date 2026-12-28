---
description: Opcional desde o /bkhar:shape — gera o PRD inicial de um projeto a partir do contexto canônico já consolidado. Ponte entre /bkhar:canonize e /bkhar:spec no fluxo sem BRIEF.
---

**Passo 0 — delegar.** Rode `python ${CLAUDE_PLUGIN_ROOT}/scripts/maestri_config.py delegate . --command prd`.
Com `terminal <nome>`, siga a seção "Delegação de comando" da skill `bks-team` e não execute
os passos abaixo neste terminal. Com `local: <motivo>`, siga normalmente.

Gera um PRD inicial a partir do contexto canônico já consolidado — é a ponte entre /bkhar:canonize e
/bkhar:spec.

É opcional. O caminho padrão é o `/bkhar:shape`, que junta PRD, plano e arquitetura no
`docs/BRIEF.md` com uma aprovação só. Se o projeto já tem `docs/BRIEF.md`, diga isso e pergunte se o
PRD é mesmo necessário antes de seguir: com BRIEF, o PRD não é portão de nada.

Pode rodar na raiz do vault (pergunte QUAL projeto) ou já dentro do repo do projeto.

Pré-requisito: docs/CONTEXT.md existe e está pelo menos com status "rascunho" no
frontmatter. Se não existir, PARE e oriente a rodar /bkhar:canonize primeiro — nunca gere PRD direto
de docs/input/ ou docs/design/.

Faça, nesta ordem:

1. Leia docs/CONTEXT.md (e o PRD anterior em docs/PRD-{projeto}.md, se
   existir, para saber o que já foi decidido e não regredir).

2. Se a skill `bks-sdd` estiver disponível, use a estrutura de PRD dela como referência de
   forma; senão, gere com estas seções: Problema, Objetivo e métrica de sucesso,
   Usuários/personas, Escopo (fora do escopo também), Requisitos funcionais macro (numerados),
   Requisitos não-funcionais, Fases sugeridas (se o escopo for grande), Riscos, Perguntas em
   aberto herdadas do CONTEXT.md que ainda bloqueiam alguma decisão.

3. Todo requisito no PRD tem que rastrear de volta a uma seção do CONTEXT.md — não invente
   requisito sem base no contexto consolidado. Se notar uma lacuna real do CONTEXT.md necessária
   pro PRD, pare e aponte antes de preencher com suposição.

4. Salve em docs/PRD-{projeto}.md, com frontmatter:
   ---
   projeto: {nome}
   version: N
   baseado_em: docs/CONTEXT.md (vN)
   status: rascunho
   atualizado: YYYY-MM-DD
   ---
   (mesma regra de versionamento do /bkhar:canonize: se já existir PRD anterior, sobrescreva e
   incremente a versão; o git guarda a anterior.)

5. Reporte o PRD gerado e o próximo passo: "revise o PRD, feche o que ainda está em aberto, e
   rode /bkhar:spec (na raiz deste repo) para a primeira feature — a partir de agora, /bkhar:spec só deve
   citar docs/CONTEXT.md e docs/PRD-*.md, nunca docs/input/ ou docs/design/ direto."
   No perfil `fullstack`, o próximo passo é /bkhar:plan, que gera o plano macro obrigatório
   antes de qualquer spec.

O PRD e o CONTEXT.md em docs/ são, a partir deste ponto, a ÚNICA fonte que o /bkhar:spec
deve usar. Se um /bkhar:spec futuro citar algo de docs/input/ ou docs/design/ diretamente, isso é
sinal de que o canônico ficou incompleto — rode /bkhar:canonize de novo antes de seguir.