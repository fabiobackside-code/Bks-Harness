---
description: Inventaria as aplicações de app/, gera um parecer de manutenibilidade por aplicação e o documento único de fundamentação do projeto.
argument-hint: "[opcional: nomes das aplicações a avaliar] [--resume]"
---

**Passo 0 — delegar.** Rode `python ${CLAUDE_PLUGIN_ROOT}/scripts/maestri_config.py delegate . --command maintainability`.
Com `terminal <nome>`, siga a seção "Delegação de comando" da skill `bks-team` e não execute
os passos abaixo neste terminal. Com `local: <motivo>`, siga normalmente.

Avalia a manutenibilidade das aplicações concretas do projeto (APIs, Workers, Web Services,
componentes, SDKs, scripts SQL) e atualiza a fundamentação teórica e técnica que as sustenta. Use a
skill `bks-maintainability-review` para tudo que vem abaixo: persona, rubrica, critérios por stack
e templates estão nela.

Argumento: $ARGUMENTS, os nomes das aplicações a avaliar. Vazio avalia todas. `--resume` retoma a
execução interrompida (seção "Retomada").

Toda chamada abaixo a `app_map.py` é `python ${CLAUDE_PLUGIN_ROOT}/scripts/app_map.py <subcomando> .`,
na raiz do projeto. O script não chama modelo: inventário, mapa, estimativa e estado saem dele.

Faça, nesta ordem:

0. **Onde está.** Este comando roda no repositório de um projeto: precisa de `STATUS.md` na raiz.
   Aberto na raiz do vault (`repos/` presente), pergunte qual projeto e pare. Se `app/` não existir
   ou não tiver código, diga isso e pare. Não há o que avaliar.

1. **Inventário.** Rode `app_map.py inventory` e cole a tabela. Ele aplica a detecção de
   `${CLAUDE_PLUGIN_ROOT}/skills/bks-maintainability-review/stacks/` sem ler código pelo modelo:

   ```
   Aplicação        Stack   Tipo          Raiz
   pedidos-api      .NET    API           app/Pedidos.Api/Pedidos.slnx
   db-scripts       SQL     Scripts SQL   app/db/
   front-web        Node    —             app/front/   stack sem critérios
   ```

2. **Pergunte antes de gastar.** Pare e pergunte, uma pergunta por vez, quando houver:
   - tipo indeterminado;
   - stack sem arquivo em `stacks/`: pular a aplicação, ou avaliar só com a rubrica e os critérios
     comuns, com confiança Baixa declarada;
   - dúvida sobre o que é uma aplicação.

   Depois, rode `app_map.py estimate --app <nome> ...` com as aplicações escolhidas e cole a
   estimativa de tokens e custo antes de gastar. É teto sem cache: o custo real fica abaixo.
   Sem dúvida e com até três aplicações, siga direto. Acima de três, confirme a lista antes: cada
   parecer lê muito código.

   Confirmada a lista, abra a execução: `app_map.py run start --app <nome> --app <nome> ...`.

3. **Contexto.** Leia `CLAUDE.md`, `specs/`, `decisions/` e `brain/engineering/` do projeto. Se
   `BKS_VAULT` estiver definido, calibre a persona pelo vault como a skill descreve; sem vault,
   siga com a persona base e registre isso em cada parecer.

4. **Parecer por aplicação**, pelo modo Análise da skill. Antes de ler código, rode
   `app_map.py map --app <nome>`: o mapa em `outputs/maintainability/map/<app>.json` e `.mmd` traz
   as partes, as referências e as violações medidas que o parecer cita. O parecer vai para
   `outputs/maintainability/<app>_<tipo>_<AAAA-MM-DD>.html` e o backlog `fix-N` para o mesmo nome
   com `.backlog.md`, validado por `python ${CLAUDE_PLUGIN_ROOT}/scripts/backlog.py check <arquivo>
   --repo .`. Nunca sobrescreva: nome repetido ganha `_HHmm`. Se houver parecer anterior da mesma
   aplicação nessa pasta, compare com ele. Gravado o parecer, marque a aplicação:
   `app_map.py run done --app <nome> --report <caminho do parecer>`.

5. **Fundamentação**, uma por projeto, pelo modo Fundamentação da skill, em
   `outputs/references/`. Gere versão nova só se algum conceito ou decisão entrou, mudou ou saiu.

6. **Registro.** Grave o critério desta execução em
   `docs/prompts/prompt-maintainability-{YYYY-MM-DD}.md`: aplicações avaliadas e puladas, stack e
   tipo de cada uma, persona usada (com ou sem vault), perguntas feitas e respostas, a estimativa do
   passo 2 e o commit gravado em cada mapa (`commit` do `map/<app>.json`). É o que permite comparar
   duas execuções com a mesma régua.

7. **Reporte**, uma linha por aplicação: nome, nota, faixa, confiança, caminho do parecer e do
   backlog. Depois, uma linha com a versão da fundamentação, ou "fundamentação sem alterações;
   versão atual vN". O backlog vira tasks com `/bkhar:tasks --backlog <arquivo>`.

## Retomada — `/bkhar:maintainability --resume`

Rode `app_map.py run show`. Sai 1 sem execução aberta: diga isso e pare. Com pendência, ele lista
cada aplicação com `feito` e o parecer, ou `pendente`. Pule as feitas e siga do passo 3 para as
pendentes, com o mesmo registro do passo 6. Para começar do zero, `app_map.py run discard`, com o
ok do usuário.

Nunca pontue sem evidência e nunca aplique critério de uma stack a outra. Na dúvida, pergunte.
