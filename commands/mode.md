---
description: "Troca o modo de condução do projeto — /bkhar:mode <collaborative|autonomous>. Roda a checagem de prontidão, grava ADR e altera o .bks-profile.json. Sem argumento, mostra o modo atual e a prontidão."
---

Troca o modo de condução do projeto atual. Rode com a sessão aberta **na raiz do repo do
projeto**; na raiz do vault, recuse e peça para abrir a sessão na pasta do projeto.

Uso: `/bkhar:mode` · `/bkhar:mode collaborative` · `/bkhar:mode autonomous`

## Passo 1 — onde o projeto está

1. Leia o `.bks-profile.json`. `axes.mode` ausente vale `collaborative`. O valor antigo (`colaborativo`,
   `autonomo`) vale como o novo (`collaborative`, `autonomous`); ao gravar, use sempre o novo.
2. Rode e cole a saída inteira:

   ```
   python ${CLAUDE_PLUGIN_ROOT}/scripts/readiness.py .
   ```

3. Sem argumento, ou com o modo que o projeto já tem: mostre o modo atual e a saída, e pare.

## Passo 2 — decidir

**Para `autonomous`:**

- Saída 1 (RECUSADA): não troque. Agrupe o que falta por nível e diga, para cada item, o comando que
  o resolve (`/bkhar:shape` ou `/bkhar:shape --update` no nível Brief; `/bkhar:canonize`,
  `/bkhar:prd`, `/bkhar:plan`, `/bkhar:arch` — ou `/bkhar:arch --update` quando o nível Arquitetura
  aponta defasagem — sem BRIEF; ou responder à questão em aberto). Pare.
- Saída 0 (CONCEDIDA): mostre os avisos e o que muda no projeto:
  - `refine` e `spec` sem pergunta ao usuário; cada resposta presumida vai para
    `decisions/SUPOSICOES.md`;
  - portões do usuário: o BRIEF, ou PRD, PLAN e ARCH sem BRIEF (já aprovados), contratos da onda de desenho (em `poc`, a
    revisão sem bloqueante os aprova), entrega final;
  - `/bkhar:loop --wave N` segue de uma onda para a outra sem os três portões do `collaborative`.

  Em `rigor: completo` ou `mvp`, diga que os contratos da onda de desenho continuam com o usuário.

**Para `collaborative`:** a volta é sempre permitida. Se houver onda em curso em `outputs/run/`,
diga que ela termina a task em andamento e para.

Mostre o que vai ser escrito e espere o ok.

## Passo 3 — escrever

1. `axes.mode` no `.bks-profile.json`. Nenhuma outra chave muda.
2. ADR em `decisions/`, pelo template `ADR.md` (precedência: `{repo}/.bks/templates/`, senão
   `${BKS_VAULT}/workbench/templates/`, senão `${CLAUDE_PLUGIN_ROOT}/templates/`), numerado em
   sequência ao maior ADR do projeto. Contexto: o modo anterior e o motivo. Evidência: a saída do
   `readiness.py`.
3. Uma entrada no topo do `JOURNAL.md`: "Modo `{modo}`", com o número do ADR.

Não commite. Mostre `git status --short`.

## Regras

- A troca nunca é silenciosa: sem ADR, não houve troca.
- Não aprove documento para passar na prontidão. Mudar `status: rascunho` para `aprovado` é
  decisão do usuário, no comando que gerou o documento.
- Nenhum modo afrouxa os guardas, o RED antes do código, as 4 tentativas, a proibição de push na
  `main` e o `security` em área sensível ou adapter.

Responda em português do Brasil.
