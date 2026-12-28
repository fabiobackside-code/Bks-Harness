# Perfis de projeto

Um projeto declara **o que gera**. O perfil determina quais fases se aplicam, quais artefatos
saem, e quais skills o agente carrega.

Isso existe para que um projeto de documentação não receba pergunta sobre banco de dados, e um
projeto de biblioteca não passe por design de tela.

## Como se declara

O `/bkhar:new-project` grava `.bks-profile.json` na raiz do projeto:

```json
{
  "profile": "backend",
  "category": "backside",
  "axes": {
    "output": "md",
    "architecture_renderer": "mermaid",
    "frontend_target": null,
    "rigor": "completo"
  }
}
```

As skills leem esse arquivo. Sem ele, perguntam.

## Os perfis

| Perfil | Para | Não gera |
|---|---|---|
| [`docs`](docs.md) | entrega documental | código |
| [`fullstack`](fullstack.md) | projeto completo faseado | — |
| [`frontend`](frontend.md) | camada visual | backend, banco |
| [`backend`](backend.md) | servidor e dados | interface |
| [`component`](component.md) | biblioteca reusável | aplicação |
| [`infra`](infra.md) | plataforma e entrega | aplicação |
| [`data`](data.md) | dados e analytics | interface |
| [`legacy-docs`](legacy-docs.md) | entender um legado | código — não altera nada |
| [`reengineering`](reengineering.md) | reescrever um legado | — |
| [`agent`](agent.md) | agente de IA (inteligência artificial) em `n8n`, LangGraph ou Claude Agent SDK | interface além do canal do agente |

`reengineering` consome `legacy-docs` como primeira fase. Quem só quer entender o legado para no
primeiro; quem vai reescrever passa pelos dois.

## Os eixos

Valem para vários perfis e são escolhidos junto com ele.

### `output` — formato de saída

| Valor | Gera |
|---|---|
| `md` | markdown apenas |
| `html` | HTML navegavel, exportavel para PDF |

### `architecture_renderer` — como o diagrama e desenhado

Registro extensivel em [`architecture-renderers/`](architecture-renderers/). Cada renderer e um
arquivo; adicionar um novo e criar um arquivo, substituir e trocar o conteúdo.

| Valor | E |
|---|---|
| `mermaid` | nativo, versionavel em texto — **padrão** |
| `archify` | skill externa, HTML interativo com export |
| `togaf` | template documental TOGAF |
| `c4` | C4 model — Context, Container, Component |

Todos aplicam a notação BKS: paleta, semantica de cor e convenção de linha definidas em
`skills/bks-arch/`.

### `frontend_target` — o que a interface e

Vale para `frontend` e `fullstack`.

| Valor | Gera |
|---|---|
| `web` | aplicação web |
| `mobile` | aplicativo movel |
| `both` | os dois, com design compartilhado |

### `rigor` — quanto de disciplina

| Valor | Exige |
|---|---|
| `poc` | protótipo: toda task roda como `ferramenta` (smoke) e a `sensivel` cai para `produto` |
| `mvp` | primeira entrega para o cliente validar: classes normais, e o que se saltou vai para `outputs/SALTOS.md` |
| `completo` | o fluxo inteiro, de desenvolvimento a produção — **padrão** |

`producao`, o nome antigo, é lido como `completo`. O rigor limita a classe de risco da task e nunca
a eleva: em `poc`, nenhuma task roda acima de `produto`. Afrouxar não é eliminar: um protótipo sem
nenhum teste é um protótipo que ninguém consegue avaliar.

### Duas rodadas — `mvp` e depois `completo`

A primeira rodada entrega rápido para o cliente validar. Cada etapa saltada (cenário de borda,
contrato, revisão de segurança) entra em `outputs/SALTOS.md` como item `fix-N`, no formato do
backlog. Validada a entrega, a segunda rodada começa com:

```
python scripts/rigor.py promote . --to completo
/bkhar:tasks --backlog outputs/SALTOS.md
```

O `promote` só sobe de nível, valida o `SALTOS.md` antes de gravar e diz quantos saltos a rodada 2
tem. `python scripts/rigor.py show .` mostra o rigor e os saltos em aberto.

### `agent_runtime` — o motor do agente

Vale só para `agent`: `n8n`, `langgraph-ts`, `langgraph-py` ou `claude-agent-sdk`. Vantagens e
onde cada um se aplica estão em [`agent.md`](agent.md).

## Fases

Cada perfil declara sua sequência. As comuns:

| Fase | O que faz | Comando |
|---|---|---|
| entrada | material bruto entra | `/bkhar:note` |
| consolidação | vira contexto canônico; só com material grande, contraditório ou legado | `/bkhar:canonize` |
| partida | vira o `docs/BRIEF.md`: escopo, fases, arquitetura, suposições e perguntas, aprovado uma vez | `/bkhar:shape` |
| produto | vira PRD; opcional com BRIEF | `/bkhar:prd` |
| arquitetura | vira ARCH, modelos e README; sem BRIEF, aprovada, é portão da especificação | `/bkhar:arch` |
| especificação | com BRIEF, vira `specs/features/<nome>.md` (FEAT, cenários e tasks), aprovado uma vez; sem BRIEF, FEAT, TEST e TASK separados | `/bkhar:feature`; sem BRIEF, `/bkhar:refine`, `/bkhar:spec`, `/bkhar:tasks` |
| implementação | vira código | `/bkhar:loop` |
| revisão | revisão independente | `/bkhar:review` |
| fechamento | STATUS e JOURNAL | `/bkhar:save` |

Um perfil pode pular fases, acrescentar as suas, ou mudar o que uma fase produz. O que cada um faz
está no seu arquivo.

## Acrescentar um perfil

Crie o arquivo seguindo o formato dos existentes: o que gera, o que não gera, as fases, os eixos
que se aplicam, as skills que carrega, e o que o `/bkhar:new-project` deve perguntar.

Nenhuma skill tem a lista de perfis embutida — todas leem este diretório.
