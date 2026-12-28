---
description: Feature de uma vez — /bkhar:feature <nome>. A equipe pergunta com teto depois de consultar as fontes; o architect escreve a FEAT, o tester os cenários e o architect as tasks, num arquivo só, specs/features/<nome>.md, com um portão. A primeira feature do projeto é o esqueleto que anda de ponta a ponta.
---

Uso: `/bkhar:feature <nome>`. Rode com a sessão aberta na raiz do repositório do projeto. O nome
vira o arquivo `specs/features/<nome>.md`, em kebab-case.

O comando junta o que o `refine`, o `spec` e o `tasks` faziam em três aprovações: a FEAT, os
cenários de teste e as tasks saem num arquivo só, pelo modelo
`${CLAUDE_PLUGIN_ROOT}/templates/FEATURE.md`, e o usuário aprova uma vez. Depois, o próximo passo é
o `/bkhar:loop` da primeira task sem dependência.

## Portão

Antes de tudo, rode `python ${CLAUDE_PLUGIN_ROOT}/scripts/brief.py check .` e `brief.py stale .`.
Sem BRIEF, BRIEF fora de `status: aprovado` ou check com falha: pare e diga para rodar o
`/bkhar:shape`. Defasado: `/bkhar:shape --update`. Projeto sem BRIEF segue a cadeia antiga
(`/bkhar:refine`, `/bkhar:tasks`).

Arquivo `specs/features/<nome>.md` que já existe: mostre o status e pergunte se refaz. Task com
`Status` diferente de `Pendente` nunca é reescrita.

## Passos

1. **Escolher a fatia.** Leia o BRIEF e diga qual fase e quais CA a feature fecha. Se `specs/features/`
   está vazia, esta é a primeira feature: `fatia: esqueleto`, o caminho mais curto que anda de ponta
   a ponta pelas camadas da arquitetura do BRIEF, com a regra mais simples que o prova. As demais
   são `fatia: incremento`.
2. **Perguntar.** Chame `architect`, `tester` e `security`, cada um em invocação separada e em
   paralelo, com o BRIEF e a fatia. Cada um faz até três perguntas pelo seu ângulo, sem ver as dos
   outros. Agrupe por tema e numere, com quem fez cada uma.
3. **Consultar.** Passe cada pergunta pelo protocolo
   `${CLAUDE_PLUGIN_ROOT}/skills/bks-team/references/recall-antes-de-perguntar.md`. O BRIEF é a
   primeira fonte: suposição dele não volta como pergunta. O que tiver fonte vira suposição com o
   cenário; só sobe ao usuário o irreversível sem fonte, no máximo cinco, numa rodada.
4. **FEAT.** Chame o `architect` com a fatia, as respostas e as suposições. Ele preenche as seções
   Objetivo, Regras de negócio (`R1`, `R2`…), Critérios de aceite e Fora de escopo. Os critérios
   usam o número do BRIEF; o detalhe de um critério ganha sufixo (`CA-08.1`).
5. **Cenários.** Chame o `tester` com a FEAT. Ele escreve `## Cenários`: um `### C<n>` por critério
   de aceite de negócio, com `**Critério:** CA-NN`, e a tabela de bordas com a origem de cada uma
   (a regra, o critério ou a dependência). Só regra de negócio, a borda que as regras nomeiam, um
   caso de resiliência por dependência externa e o de injeção onde texto livre chega a SQL.
6. **Tasks.** Chame o `architect` com a FEAT e os cenários. O primeiro ID é o do
   `python ${CLAUDE_PLUGIN_ROOT}/scripts/feature.py next-id .`. Ele escreve `## Tasks` pelas regras
   do `/bkhar:tasks` (uma task por peça, classe de risco, padrão TXC ou direto, teste com o nome da
   peça, intenção e critério verificável) e mais uma: toda peça diz em `Consumida por` a task que a
   usa, nesta feature ou numa anterior, ou o cenário que a prova de ponta a ponta. Peça sem
   consumidor não entra: ou falta a task que a usa, ou a peça sobra.
7. **Conferir.** Rode `python ${CLAUDE_PLUGIN_ROOT}/scripts/feature.py check . specs/features/<nome>.md`.
   Saída 1: o que ele lista volta a quem escreveu a seção, antes de mostrar ao usuário.
8. **Aprovar.** Mostre a feature inteira: suposições usadas, critérios, cenários e a tabela de tasks
   com as classes. O usuário pode trocar a classe de qualquer task. Com o ok, rode
   `feature.py approve . specs/features/<nome>.md` e diga a próxima ação: `/bkhar:loop T-NNN`, pela
   primeira task sem dependência, ou `/bkhar:loop --wave next` quando duas ou mais não dependem de
   nenhuma.
9. **Fechar.** Liste o que o `/bkhar:save` grava: decisão irreversível que saiu das respostas (ADR),
   suposições e aprendizados dos agentes.

NUNCA implemente nem escreva teste nesta etapa. O rito não grava `STATUS.md` nem `JOURNAL.md`.

## Modo `autonomous`

Com `axes.mode: autonomous`, o passo 3 não sobe pergunta: o `architect` responde pelas fontes e grava
uma linha por resposta em `decisions/SUPOSICOES.md`. Pergunta sobre dado pessoal, autorização ou
segredo não se presume: pare em `outputs/BLOQUEIO-<nome>.md`. O passo 8 roda o `approve` sem
esperar, se o `check` sair 0.

Feature em português do Brasil correto, com acentuação; nome de arquivo e ID em ASCII.
