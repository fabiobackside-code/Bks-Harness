---
description: "Consolida a experiência dos projetos — indexa por script os ADRs e o LEARNINGS.md de repos/ e, por tema, escreve no vault o que foi decidido, descartado e revertido, com ponteiro para a origem. Roda na raiz do vault."
---

Consolida as decisões dos projetos do vault e a experiência que o `/bkhar:retro` promoveu em
`knowledge/wiki/experiencia/`. Rode **na raiz do
vault** (`${BKS_VAULT}`); dentro de um projeto, recuse e oriente.

## Escopo

| Fonte | Como entra |
|---|---|
| `repos/backside/`, `repos/private/` | por inteiro |
| `repos/old/` | fora: arquivo morto não conta como experiência |
| o próprio kit (`${CLAUDE_PLUGIN_ROOT}`) | por inteiro, na categoria `kit`, apontado como `kit/bks-harness/...` |
| `repos/w3/nquantic` | só conceito: tema e data no índice; na página, sem cliente, contrato, endpoint, volume ou dado operacional |
| `knowledge/wiki/experiencia/_promovidas/` | sucesso, caso, conceito e decisão revertida promovidos pelo `/bkhar:retro`, com a origem |
| demais de `repos/w3/` | fora |
| `backup/` | fora |

## Passo 1 — índice, sem modelo

```
python ${CLAUDE_PLUGIN_ROOT}/scripts/harvest.py index .
python ${CLAUDE_PLUGIN_ROOT}/scripts/harvest.py themes .
python ${CLAUDE_PLUGIN_ROOT}/scripts/harvest.py pending .
```

Cole as três saídas. O `pending` lista a experiência promovida que ainda não entrou numa página.
O índice é incremental: só relê o arquivo que mudou.

## Passo 2 — escolher os temas

Mostre os temas com a contagem e pergunte quais consolidar agora. Sem resposta, consolide os temas
com ADR novo desde a última página e os que têm experiência pendente.

## Passo 3 — consolidar, um tema por vez

Leia as entradas do tema no `_index.json` e os ADRs que elas apontam. Escreva
`knowledge/wiki/experiencia/<tema>.md` com:

- o que foi decidido e em quais projetos;
- o que foi descartado, e por quê;
- o que foi revertido ou superado, e pelo quê;
- toda linha com o ponteiro para o ADR de origem (`repos/<categoria>/<projeto>/decisions/ADR-NNN`).

A experiência pendente do tema entra em quatro seções, uma linha por item, com a origem
(`repos/<categoria>/<projeto>/<origem>`):

- `## Funcionou`, do `sucesso`, com o commit e o teste;
- `## Casos`, do `caso`, com a causa e a correção;
- `## Conceitos`, do `conceito`;
- `## Evitar`, da `revertida` e dos ADRs revertidos ou superados, com o porquê.

O caso com `contradiz` não vira linha nova: acrescenta `Ressalva (AAAA-MM-DD):` à linha que ele
desmente, com a condição em que ela falhou e a origem. A linha fica: quem consulta vê as duas.

O ADR do projeto segue fonte; a página só sintetiza. Do `nquantic`, só o conceito, sem ponteiro de
arquivo: "uma decisão do `nquantic` sobre <tema>, em <data>".

## Passo 4 — checar antes de gravar

```
python ${CLAUDE_PLUGIN_ROOT}/scripts/harvest.py check --page knowledge/wiki/experiencia/<tema>.md .
```

Saída 1: a página tem termo da lista de bloqueio (`knowledge/wiki/experiencia/_bloqueio.txt`) ou
dado sensível, e é recusada. Corrija e cheque de novo; nunca edite a lista para a página passar.

Página aprovada, marque cada experiência que entrou nela:

```
python ${CLAUDE_PLUGIN_ROOT}/scripts/harvest.py consolidated --file <promovida> --page experiencia/<tema>.md .
```

Ela sai do `pending`, e o `recall.py` passa a citar a página na camada `experiencia`.

## Fechar

Acrescente a linha do harvest em `knowledge/wiki/log.md` e as páginas novas em
`knowledge/wiki/index.md`. Não commite. Mostre os arquivos tocados.

Responda em português do Brasil.
