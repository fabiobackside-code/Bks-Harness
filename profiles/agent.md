# Perfil `agent`

Agente de IA (inteligência artificial): um modelo de linguagem que decide, chama ferramentas e entrega um resultado. O perfil
escolhe a arquitetura de execução pelo eixo `agent_runtime` e trata o comportamento do agente como
regra de negócio, provada por eval (caso de entrada com o resultado esperado), não por teste
unitário de texto.

## Gera

- ficha do agente: objetivo, persona, ferramentas, limites, o que ele nunca faz
- contrato de cada ferramenta: entrada, saída, erro e efeito colateral
- arquitetura de execução, conforme o `agent_runtime`
- casos de eval: entrada, ferramenta esperada e resultado aceito, com a régua de aprovação
- guarda de custo (teto de tokens e de chamadas por execução) e de dado pessoal
- observabilidade: rastro de cada execução, com modelo, ferramentas chamadas e custo
- README e ARCHITECTURE

## Não gera

Interface própria além do canal do agente (chat, API, gatilho). Front completo é o perfil
`frontend` ou o `fullstack`.

## As arquiteturas — eixo `agent_runtime`

| Valor | O que é | Vantagens | Onde se aplica melhor |
|---|---|---|---|
| `n8n` | fluxo visual de automação; o agente é um nó `AI Agent` com modelo, memória e ferramentas ligados a ele | entrega rápida, centenas de integrações prontas, aprovação humana antes de ferramenta sensível, workflow exportado em JSON e versionável, auto-hospedável | automação de processo de negócio que integra sistemas (CRM, planilha, e-mail, ERP (sistema de gestão)), time misto com quem não programa, PoC e MVP (produto mínimo viável) de agente |
| `langgraph-ts` | grafo de estado em serviço Node/TypeScript; cada nó é um passo e as arestas decidem o próximo | controle fino do fluxo, estado persistido por checkpointer, pausa para aprovação humana e retomada, mesma stack da skill `bks-typescript-solutions` | agente dentro de produto backend Node, fluxo longo com várias etapas e decisões, quando o time já é TypeScript |
| `langgraph-py` | o mesmo modelo de grafo, no ecossistema Python | as bibliotecas de RAG (busca em documentos para compor a resposta), dados e avaliação nascem em Python primeiro, e o ecossistema LangChain é mais completo ali | agente com RAG pesado, ciência de dados, pipeline de avaliação, time Python |
| `claude-agent-sdk` | o laço de agente do Claude Code embutido na aplicação, em Python ou TypeScript | ferramentas de arquivo, comando e busca prontas, ferramentas próprias por MCP (protocolo de ferramentas do modelo), subagentes, permissões e hooks por ferramenta, sessões retomáveis | agente que trabalha sobre arquivos, código ou documentos, operação assistida com permissão por ferramenta, quando o modelo é Claude e não é preciso grafo explícito |

Misturar é válido e comum: o `n8n` como gatilho e integração, chamando um serviço `langgraph-*` ou
`claude-agent-sdk` que faz o raciocínio. Nesse caso, o eixo guarda o motor do raciocínio, e a
integração entra na arquitetura como componente.

## Classe de risco

Ferramenta do agente que toca dado pessoal, pagamento ou autorização faz a task ser `sensivel`. O
fluxo e o prompt do agente são `produto`. Scripts de carga e de ambiente são `ferramenta`.

## Fases

| Fase | Produz |
|---|---|
| entrada | `docs/input/` |
| consolidação | `docs/canonical/CONTEXT.md` |
| produto | `docs/canonical/PRD-{projeto}.md` — o problema e o resultado que o agente entrega |
| ficha | `docs/canonical/AGENTE-{projeto}.md` — objetivo, persona, ferramentas, limites |
| arquitetura | `docs/library/architecture/ARCH-{projeto}.md` + `models/` — o `agent_runtime` e os componentes |
| especificação | `specs/features/` (comportamento), `specs/tests/` (casos de eval), `specs/tasks/` |
| implementação | `app/` — o workflow do `n8n` em JSON ou o código do serviço |
| eval | o placar dos casos contra o agente rodando |
| revisão | independente |
| fechamento | `STATUS.md`, `JOURNAL.md` |

## Eixos

| Eixo | Vale | Padrão |
|---|---|---|
| `output` | sim | `md` |
| `architecture_renderer` | sim | `mermaid` |
| `frontend_target` | não | — |
| `rigor` | sim | `completo` |
| `agent_runtime` | sim | — (pergunta obrigatória) |

## Skills

`bks-sdd` · `bks-standards` · `bks-arch` · `bks-tests` · `security-audit` · com `langgraph-ts`,
`bks-typescript-solutions` · com `claude-agent-sdk` ou `langgraph-py`, a stack que o usuário
escolher

## O que perguntar na criação

1. Qual `agent_runtime`? Apresente a tabela acima, com vantagens e onde cada um se aplica.
2. Qual modelo de linguagem e provedor?
3. Que ferramentas o agente chama, e alguma delas grava, apaga ou paga?
4. Por onde ele recebe o pedido: chat, API, gatilho agendado, evento?
5. Que dado pessoal passa por ele?
