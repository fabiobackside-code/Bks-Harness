# bks-harness

Harness de engenharia assistida para o Claude Code: o método BKS de Spec-Driven Development em
skills, comandos, agentes, guardas e evals, empacotados como o plugin `bkhar`. Uma equipe de
agentes que conversa com você, não vibe coding.

Documentação e apresentações de apoio, por onde começar:

| Documento | Versão | Para que |
|---|---|---|
| `docs/artefatos/guia/guia-bks-harness.html` | 0.4.0 | Guia para quem chega: o que orienta o agente, o que confere, o que proíbe, o que fica guardado e como se mede |
| `docs/artefatos/treinamento/treinamento-bks-harness.html` | 2.1.0 | Treinamento: instalar, criar o primeiro projeto e rodar o ciclo |
| `docs/artefatos/apresentacao/apresentacao-bks-harness.html` | 3.1.1 | Apresentação: a visão geral em 34 slides |
| `docs/artefatos/atlas/atlas-bks-harness.html` | 3.0.1 | Atlas: a referência completa, com o manual de comandos como Parte X |
| `docs/artefatos/manual/manual-comandos.md` | 2.1.1 | Manual de comandos: cada `/bkhar:*` com passo a passo e exemplo |
| `docs/artefatos/maestri/guia-maestri.html` | 1.1.0 | Guia do Maestri: a equipe em terminais de agente |
| `docs/ARCHITECTURE.md` | — | As decisões estruturais do kit e o porquê de cada uma |
| `docs/regras.md` | gerado | As 59 regras e o sensor que confere cada uma |
| `evals/BASELINE.md` | 2026-11-19 | A linha de base dos evals: o delta de cada skill |
| `CONTRIBUTING.md` | — | Como contribuir com skill, agente, comando ou guarda |

Comandos em inglês, prefixo `bkhar`. Documentação em português do Brasil.

## O kit (base 0.7.0, agora `bkhar` 4.0.1)

Plugin do Claude Code com o kit BKS de **Spec-Driven Development** — o processo que leva uma ideia
de produto até código implementado, passando por PRD, planos, especificações de feature, cenários
de teste e tasks executáveis.

Não e um framework de código. É o processo de trabalho: skills que conduzem o ciclo, comandos que
operam o workbench e agentes com papéis separados.

> **4.0.1.** Correção de segurança: só o kit e as categorias inteiras (`backside`, `private`)
> promovem ao vault ou ao kit e exportam a biblioteca; o `old` não conta em lugar nenhum; a lista de
> bloqueio tem um leitor só, normalizado, que recusa quando não se lê; a consulta não lê página
> exportada de projeto que a regra dos irmãos deixa de fora.

> **4.0.0.** Processo enxuto e segundo cérebro. O projeto anda por `new-project --from` →
> `/bkhar:shape` (o `docs/BRIEF.md`, aprovado uma vez no lugar de PRD, PLAN e ARCH) →
> `/bkhar:feature` (cenários e peças num arquivo) → `/bkhar:loop --wave next`, com três aprovações:
> o BRIEF, cada feature e o fim de cada onda. A equipe consulta projeto, vault, irmãos e skills
> antes de perguntar; a onda roda nos dois modos, com o harness congelado; a experiência volta ao
> vault pelo `retro` e pelo `harvest`. O projeto tem nove pastas, e o `/bkhar:migrate --to 4` leva o
> existente até lá, com a tag `antes-da-4` como volta. A portabilidade fica para a 5.0.0.

> **3.7.0.** Linhas paralelas: várias sessões no mesmo projeto, uma por frente, cada uma num
> worktree. Só a raiz escreve nos compartilhados, e a linha entrega um pacote
> (`docs/lanes/<nome>/DELIVERY.md`) que a raiz aplica, uma por vez, pela fila e pela trava de
> entrega. Um comando só, `/bkhar:lane`, sobre o `scripts/lanes.py`, com reservas e travas de recurso
> configuradas no bloco `lanes` do `.bks-profile.json`; o `/bkhar:save` numa linha grava no pacote.
> O `--from` passa a ignorar arquivo de instrução de agente da origem e a sair em UTF-8, e o
> canonize do item 7 inventaria a pasta do projeto.
>
> **3.6.0.** O teste cobre o que o projeto entrega: API, serviço, worker e componente. Regra de
> processo (documentação, comentário, segredo em configuração, pin de versão) fica no guarda, não
> no projeto de testes; o `CommentBudgetTests` sai, e o teste de camadas da stack é um arquivo fixo,
> copiado como está. A classe `ferramenta` fecha pelo linter e por uma execução no `smoke`, que
> recusa arquivo de teste novo. A meta de 90% sai: o loop fecha com a cobertura gerada em OpenCover,
> e o quality gate do SonarQube a julga no pipeline do pull request.
>
> **3.5.0.** O `/bkhar:new-project --from <pasta>` cria o projeto a partir do material de contexto
> que já existe (`.md`, `.htm`, `.html`, `.pdf`): o `scripts/context_intake.py` inventaria com o
> custo de leitura, confere o nome e organiza o material em `docs/input/` e `docs/design/` sem tocar
> a origem. O modelo sugere o nome quando falta e preenche o que o material diz do projeto (perfil,
> stack, categoria, rigor); o resto vira pergunta ou pauta em `docs/input/LACUNAS.md`, e o
> `/bkhar:canonize` pode rodar em seguida para o projeto nascer com o `CONTEXT.md`.
> O `/bkhar:canonize` passa a ler o `docs/input/` inteiro, `notas/` e `legado/` incluídos.
>
> **3.4.1.** O `/bkhar:save` para numa linha paralela (worktree em `.claude/worktrees/` ou branch
> `lane/`/`linha/`), pelo `scripts/lanes.py role`; o porte completo das linhas fica para a 3.6.0. O
> guarda de segredo acompanha os `cd` do comando na remoção recursiva e no `git reset --hard`.
>
> **3.4.0.** O TEST prova regra de negócio: um cenário por critério de aceite, as bordas que a
> FEAT nomeia e um caso por dependência externa parada. O RED antecipado e a cobertura de 90% ficam
> só na classe `sensivel`; na `produto`, o developer escreve código e testes na mesma tentativa. O
> rigor ganha três níveis (`poc`, `mvp`, `completo`), que limitam a classe, e duas rodadas com
> `outputs/SALTOS.md` e o `scripts/rigor.py promote`. Perfil novo `agent`, com o motor no eixo
> `agent_runtime`, e o `legacy-docs` passa a gerar histórias e FEATs do sistema como está.
>
> **3.3.0.** O rito segue a classe de risco da peça: `ferramenta` (laboratório, scripts, CI) é
> implementação direta com teste de fumaça e linter, sem RED nem tentativas; `produto` é LOOP-4 com
> um revisor; `sensivel` é LOOP-4 com painel completo. Sugestão de revisão vai para o backlog
> `fix-N`. O teste leva o nome da peça, e o `recovery.py smoke --cmd` roda a fumaça com teto de
> 120 segundos e de 1,5 vez as linhas da peça.
>
> **3.2.0.** O mapa da aplicação sai de script: o `scripts/app_map.py` faz o inventário, o mapa
> com as violações medidas, a estimativa de custo antes de gastar, a escolha dos revisores pelo
> diff e a retomada do `/bkhar:maintainability --resume`. O parecer ganha o backlog `fix-N`, de P0
> a P3, que o `/bkhar:tasks --backlog` transforma em tasks; no modo `autonomous`, os bloqueantes da
> revisão seguem o mesmo formato, em ondas sem arquivo repetido, e "não reproduz" é desfecho.
>
> **3.1.1.** A `bks-dotnet-solutions` 3.1 ganha o modo TXC `motor` (`txc: "motor"`): gera o
> projeto que consome o pacote do `bks-motor-sdk`, com regras e templates próprios. O modo `base`
> não muda.
>
> **3.1.0.** Segurança da aplicação gerada com sensor: SQL só com parâmetro, barrado por teste de
> arquitetura nas três stacks; dependência sem vulnerabilidade conhecida, pelo OSV-Scanner no CI;
> o `security` em todo diff de adapter; e, no TEST, o caso de payload de injeção contra banco real.
>
> **3.0.1.** Versão final da 3.0: guias e sensores de Harness Engineering, linha de base dos evals,
> o `/bkhar:tasks` e o guia para quem chega (`docs/artefatos/guia/`). A integração com o Maestri
> segue em prova e evolui na 4.0.0. Sem o bloco `maestri` no perfil do projeto, o harness funciona
> como na 1.1.0: papéis por subagente e comandos na própria sessão.

### Instalação

```
/plugin marketplace add fabiobackside-code/Bks-Harness
/plugin install bkhar@bks-harness
```

Em uma linha, no Claude Code 2.1.275 ou mais novo:

```
/plugin install bkhar --marketplace fabiobackside-code/Bks-Harness
```

Para instalar a partir de um clone local: `/plugin marketplace add <pasta-do-clone>` (ex.: `C:\dev\bks-harness`).

O passo a passo completo, do pré-requisito ao primeiro ciclo com a equipe e com o vault opcional,
está no manual de treinamento: [`docs/artefatos/treinamento/treinamento-bks-harness.html`](docs/artefatos/treinamento/treinamento-bks-harness.html),
pronto para imprimir em PDF.

Para usar a equipe em terminais do Maestri, siga o guia:
[`docs/artefatos/maestri/guia-maestri.html`](docs/artefatos/maestri/guia-maestri.html).

### Antes de instalar o harness

Git, Python 3 (com `python -m pip install -r requirements.txt`) e Node.js são os pré-requisitos. O harness roda com a conta do Claude Code ou, pelo lançador `bkhar`, com DeepSeek ou OpenRouter. O guia completo, com o `PATH` e a guarda da chave, está na seção "Antes de instalar o harness" do manual de comandos: [`docs/artefatos/manual/manual-comandos.md`](docs/artefatos/manual/manual-comandos.md).

### O que vem no kit

#### Skills

| Skill | Para que serve |
|---|---|
| `bks-sdd` | Ciclo SDD completo: workspace, PRD, projetos, plano macro, feature specs, cenários de teste, tasks e execução |
| `bks-dotnet-solutions` | Geração de soluções .NET com Arquitetura Hexagonal, montadas pelas portas de entrada e de saída, no padrão direto ou no TXC (Transaction Context) |
| `bks-typescript-solutions` | Backends Node.js + TypeScript: API REST, agente LangGraph, worker e consumer; TXC (Transaction Context) quando o projeto declara `txc: "base"` |
| `bks-go-solutions` | Soluções Go: API REST, worker, consumer, CLI e SDK — padrão direto ou TXC (Transaction Context) quando o projeto declara `txc`, por executor tipado; erro idiomático no lugar de `Result[T]` |
| `bks-team` | Protocolo do Gerente: conduz os ritos da equipe, chama cada agente em invocação separada, numera as opções e para antes de gerar artefato |
| `bks-create-plan-tasks` | Decomposição de qualquer trabalho em tasks atomicas otimizadas para consumo de tokens |
| `bks-tests` | Testes do código entregue em qualquer stack; em solution .NET, projeto xUnit único em `tests/`, cobertura em OpenCover e o quality gate do SonarQube no pipeline |
| `bks-standards` | Padrões de engenharia BKS: premissas de codificação, dependências .NET e Go, calisthenics, politica de comentario, SEDA e TCP |
| `bks-arch` | Notação BKS de diagramas: paleta da marca, semantica de cor por tipo de no, convenção de linha — emite para Mermaid, archify, C4 ou TOGAF |
| `api-design` | Contrato de endpoint: semantica HTTP, versionamento, erro, paginação, idempotência |
| `frontend-design` | Interface com identidade própria — estrutura de componente, hierarquia visual, consistência |
| `security-audit` | Revisão de segurança: entrada, autorização, segredo, dado sensivel |
| `debug-assistant` | Do sintoma a causa: reproduzir, capturar em teste, isolar a camada |
| `refactor-guide` | Mudar estrutura sem mudar comportamento, com rede de teste antes |
| `doc-writer` | Docstring, README e comentario — sob o teto de comentario do kit |
| `bks-writing` | Padrão de escrita da documentação viva em PT-BR: decisão sintetizada no texto, abertura pela informação, frase curta, termo definido, lista de muletas |
| `bks-maintainability-review` | Parecer de manutenibilidade por aplicação, nota de 0 a 100 para um dev pleno, e a fundamentação teórica e técnica do projeto; critérios por stack, hoje .NET e SQL |
| `pr-writer` | Titulo e descrição de PR a partir do diff real, não da memória da conversa |

**TXC (Transaction Context)** é o padrão que o autor adota em sistemas com aspecto transacional:
cada operação vira uma transação registrada por código, com idempotência, rastro e compensação, e o
contexto viaja somente leitura. É recomendado para sistema complexo com várias escritas que pedem
essas garantias, e é opcional: o projeto o adota com `"txc": "base"` no `.bks-profile.json`. Sem o
campo, as skills geram o padrão direto (entrada → serviço → porta de saída). O modelo está em
`skills/bks-sdd/references/txc-guidelines.md`.

#### Comandos

| Comando | O que faz |
|---|---|
| `/bkhar:brain` | Retoma a sessão: quem você e, onde parou, próximo passo |
| `/bkhar:new-project` | Cria projeto novo com a estrutura canônica — único ponto de entrada; com `--from <pasta>`, parte do material de contexto, organiza o `docs/input/`, sugere o nome quando falta e aponta lacunas |
| `/bkhar:note` | Escreve nota viva em `docs/input/notas/` do projeto |
| `/bkhar:ingest` | Ingere conhecimento para a base transversal em `knowledge/` do vault, inclusive os seus artigos publicados, registrados como experiência em `knowledge/wiki/experiencia/artigos/` |
| `/bkhar:canonize` | Opcional: consolida o `docs/input/` inteiro e o design num contexto canônico único, quando o material é grande, contraditório ou legado |
| `/bkhar:shape` | Monta e aprova o `docs/BRIEF.md`: escopo, fases, arquitetura em uma página, suposições com fonte e até cinco perguntas |
| `/bkhar:prd` | Opcional com o BRIEF (documento de partida) aprovado: gera o PRD a partir do contexto canônico |
| `/bkhar:plan` | Opcional com o BRIEF: gera o plano macro `outputs/PLAN-{projeto}.md` a partir do PRD — obrigatório no perfil `fullstack` só sem BRIEF |
| `/bkhar:feature` | Feature de uma vez: a equipe consulta as fontes e pergunta com teto; FEAT, cenários e tasks saem em `specs/features/<nome>.md`, com um portão. A primeira é o esqueleto que anda de ponta a ponta |
| `/bkhar:spec` | Apelido do `/bkhar:feature` com BRIEF. Sem ele, caminho direto, sem rito: o `architect` escreve a especificação e o `tester`, os cenários |
| `/bkhar:arch` | Opcional com o BRIEF, que já traz a arquitetura em uma página. Sem ele, portão de arquitetura: com o PLAN aprovado, escreve o índice ARCH e um modelo por arquivo em `docs/library/architecture/`, pela `bks-arch`, para você aprovar; `--update` refaz só o que está defasado |
| `/bkhar:library` | Biblioteca do projeto: catálogo `outputs/library/LIBRARY.md`, dashboard `outputs/library/index.html`, aviso de arquitetura defasada e exportação para `knowledge/` do vault |
| `/bkhar:refine` | Apelido do `/bkhar:feature` com BRIEF. Sem ele, refinamento: a equipe pergunta antes; o `architect` escreve a especificação e o `tester`, os cenários |
| `/bkhar:tasks` | Apelido do `/bkhar:feature` com BRIEF, salvo o `--backlog`. Sem ele, com FEAT e TEST aprovados, o `architect` decompõe a feature em `specs/tasks/TASK-[feature].md`, uma task por peça, cada uma com a classe de risco (`ferramenta`, `produto`, `sensivel`), no formato do `/bkhar:loop` |
| `/bkhar:loop` | O rito segue a classe da task. Em `sensivel`, LOOP-4: o `tester` escreve o teste que falha, o `developer` implementa; em `produto`, o `developer` escreve código e teste dos cenários na tentativa; máximo 4 tentativas. Em `ferramenta`, implementação direta sem arquivo de teste: linter e uma execução da peça, fechada pelo `recovery.py smoke`. Com `--wave N`, nos dois modos, roda a onda do grafo das features aprovadas com até 4 tasks em paralelo, cada uma em worktree; no `collaborative`, para no início, no RED e no fim da onda; o harness fica congelado enquanto ela roda |
| `/bkhar:review` | Revisão pelo painel da classe, cada revisor em invocação separada: nenhum em `ferramenta`; um revisor em `produto`, mais `security` em área sensível ou diff de adapter de entrada ou de banco; `tester`, `quality` e `security` em `sensivel`. Sugestão vai para o backlog `fix-N` |
| `/bkhar:maintainability` | Inventaria `app/`, gera um parecer de manutenibilidade por aplicação em `outputs/maintainability/` e a fundamentação do projeto em `outputs/references/` |
| `/bkhar:ask` | Pergunta direta a um agente da equipe, com resposta que cita a fonte |
| `/bkhar:panel` | Painel: 2 ou 3 agentes respondem sem ver os outros; você escolhe e o `scribe` registra a decisão |
| `/bkhar:retro` | Retrospectiva do aprendizado: você promove cada proposta candidata a regra do projeto, do vault ou do kit, ou a rejeita; a experiência (sucesso, caso, conceito, revertida) sobe ao vault ou ao kit só das categorias `backside` e `private` ou do próprio kit |
| `/bkhar:harvest` | Na raiz do vault: indexa por script os ADRs e o `LEARNINGS.md` de `repos/` e consolida por tema em `knowledge/wiki/experiencia/` |
| `/bkhar:save` | Roteia o resultado da sessão pela regra dos dois lugares e atualiza o `STATUS.md` por seção, só no que a sessão mudou; numa linha paralela, o que iria a compartilhado vai para o `DELIVERY.md` da linha |
| `/bkhar:lane` | Linhas paralelas: na raiz, abre a linha em worktree, reserva números, recebe uma entrega por vez e fecha; na linha, atualiza, trava recurso, entrega o pacote e confirma |
| `/bkhar:status` | Estado da execução em ondas: tasks por onda, o que está liberado, bloqueios, suposições abertas e as linhas paralelas com a fila e as travas; só lê |
| `/bkhar:audit` | Deriva de coerência: no kit, registro de regras e parâmetros entre guia e sensor; no projeto, cópia dos guardas, CI e `STATUS.md`. Com `--deep [tema]`, o `quality` procura contradição de sentido entre guias e cada achado vira proposta para você decidir; só lê |
| `/bkhar:mode` | Troca o modo de condução (`collaborative` ou `autonomous`): roda a checagem de prontidão, grava ADR e altera o `.bks-profile.json` |
| `/bkhar:maestri` | Liga, desliga e confere a integração com o Maestri: grava o bloco `maestri` do `.bks-profile.json`, valida os terminais da equipe e do executor `ops` e diz o que criar quando falta |
| `/bkhar:migrate` | Traz um projeto do `bks` para o `bkhar`: confere o layout, troca o prefixo no `WORKFLOW.md` e no `CLAUDE.md`, grava o `.bkhar.json`; com `--to 4`, leva o projeto à estrutura de nove pastas, com a tag `antes-da-4`; não commita |

#### Modos de condução, ondas e painel

O projeto escolhe o modo em `axes.mode` do `.bks-profile.json`:

| Modo | Como anda |
|---|---|
| `collaborative` (padrão) | a equipe pergunta e espera você no BRIEF, em cada feature e em três portões por onda: início, RED das tasks sensíveis e fim |
| `autonomous` | a pergunta vira suposição em `decisions/SUPOSICOES.md`; você aprova o BRIEF e as features (sem BRIEF, o PRD, o PLAN e o ARCH), os contratos da onda de desenho (em `rigor: poc`, a revisão sem bloqueante os aprova) e a entrega |

O `/bkhar:mode autonomous` só troca o modo quando `scripts/readiness.py` concede: BRIEF
aprovado, em dia com o CONTEXT e os ADRs e sem pergunta aberta, e a stack no perfil. Sem BRIEF, vale a rota antiga:
canônico, PRD, PLAN e grafo aprovados, ARCH e modelos em dia.
Nos dois modos, o `/bkhar:loop --wave N` roda as ondas do grafo, que sai das features aprovadas
quando não há `outputs/GRAPH-{projeto}.json`. Cada onda tem até 4 tasks em paralelo, cada uma na sua
worktree, e uma task só começa quando o que ela consome está aprovado.

Nenhum modo afrouxa os guardas, o teste escrito antes do código, as 4 tentativas, a proibição de
push na `main` e o `security` em área sensível e em diff de adapter.

O painel acompanha a execução e conversa com ela:

```
python ${CLAUDE_PLUGIN_ROOT}/scripts/dashboard.py .     # http://127.0.0.1:8765
```

Ele mostra as ondas, as tasks e as tentativas ao vivo, os bloqueios, o modelo de cada papel e o
consumo por modelo, agente e dia. Por ele você responde a um bloqueio, pausa ou retoma a onda,
deixa mensagem para a próxima tentativa e troca o modelo de um papel. Tudo vira pedido em
`outputs/run/inbox/`, que o orquestrador aplica no próximo ponto de controle. O painel escuta só em
`127.0.0.1` e não escreve estado.

O modelo de cada papel vem do frontmatter do agente; o mapa `models` do `.bks-profile.json`
sobrescreve por projeto.

#### Equipe em terminais do Maestri

O [Maestri](https://www.themaestri.app) é um aplicativo de área de trabalho para agentes: um
canvas com terminais de agente, notas e conexões, operado pela CLI `maestri`. Com ele, cada papel
da equipe roda no próprio terminal, e você acompanha todos trabalhando ao mesmo tempo, em vez de ver
só o resultado dos subagentes. O Gerente do harness continua no comando: o Maestri mostra e
transporta, e a memória segue nos arquivos do projeto. Testado com o Maestri 0.30.1 para Windows.

Em beta: a integração ainda está em prova num projeto piloto. O passo a passo completo, da
montagem do canvas aos exercícios, está no guia:
[`docs/artefatos/maestri/guia-maestri.html`](docs/artefatos/maestri/guia-maestri.html).

A integração é opcional e vale por projeto. No terminal `manager`, `/bkhar:maestri on` grava o
bloco `maestri` no `.bks-profile.json` e confere se os terminais existem com os nomes do mapa;
`/bkhar:maestri off` desliga e guarda o mapa. Desligada, tudo roda como fora do Maestri.

Ligada, cada papel roda no próprio terminal, criado a partir de uma partitura salva por você:

| Terminal | Comando |
|---|---|
| `manager` | `claude` (ou `bkhar`, para outro provedor) |
| `architect`, `developer`, `tester`, `quality`, `security`, `scribe` | `claude --agent bkhar:<papel>` |
| `ops` (executor) | `claude --model opus` |

Cada terminal se conecta só ao `manager`. O Gerente fala com os papéis por `maestri ask` e limpa a
sessão com `/clear` antes de cada rito. Papel sem terminal conectado cai para subagente. O Maestro
Mode fica desligado.

Os comandos `arch`, `prd` e `plan` rodam delegados no `architect`, e `canonize`, `save` e
`maintainability`, no `ops`. O `architect` tem Bash limitado pelo guarda
`hooks/scripts/architect_bash.py`: scripts do plugin, `git` de leitura e `maestri ask`.

Você chama os comandos no `manager`. Ele entrega o contexto da sessão por arquivo
(`outputs/run/handoff/`), repassa a você toda pergunta do terminal delegado e devolve o resultado.
Você só fala com o `manager`.

O andamento aparece na nota `status` do canvas e na barra lateral (`floor status`):

```
python ${CLAUDE_PLUGIN_ROOT}/scripts/status_note.py sync .
```

O `/bkhar:loop` e o `/bkhar:save` rodam esse comando sozinhos. Ele regera
`outputs/run/status-canvas.md` a partir do `STATUS.md` e do estado das ondas e, no Maestri, copia o
texto para a nota. O arquivo fica fora do git do projeto. Decisões em `decisions/ADR-009` e
`decisions/ADR-010` e `decisions/ADR-011`.

O aprendizado volta como candidato: cada correção sua vira proposta em `inbox/proposals/`, o
`/bkhar:save` a leva ao vault com filtro de dado pessoal e segredo, e só o `/bkhar:retro` a promove
a regra. O `/bkhar:harvest` consolida no vault as decisões de todos os projetos.

#### Arquitetura e biblioteca do projeto

A arquitetura é portão nos dois modos: `prd → plan → arch (aprovado) → refine/spec`. O `/bkhar:arch`
escreve o índice `docs/library/architecture/ARCH-{projeto}.md` e um modelo por arquivo em
`models/` (C4, dados, sequências, fronteiras sensíveis, implantação), desenhados pela notação da
`bks-arch` no motor do perfil, todos em `status: rascunho`. Sem ARCH e modelos aprovados, o
`/bkhar:refine` e o `/bkhar:spec` não começam, e a prontidão do `autonomous` recusa.

Os modelos são artefatos vivos. Cada um declara `atualizado` e, opcionalmente, `fontes`; ADR,
contrato ou PLAN mais novo o deixa defasado. O `/bkhar:save`, o `/bkhar:brain` e o fim de cada onda
avisam, e o `/bkhar:arch --update` refaz só o que ficou para trás.

A biblioteca cataloga por referência tudo o que o projeto produziu — canônicos, arquitetura,
contratos, specs, decisões, ilustrações, histórico — e apresenta no dashboard estático
`outputs/library/index.html`, com os diagramas renderizados e a linha do tempo das specs e do
diário. O `/bkhar:library export` leva a biblioteca para `knowledge/wiki/projetos/{projeto}/` do
vault, com o mesmo filtro de dado sensível do harvest:

```
python ${CLAUDE_PLUGIN_ROOT}/scripts/library.py index|stale|build|export .
```

#### Agentes

| Agente | Papel | Modelo |
|---|---|---|
| `architect` | Guarda o padrão; escreve especificação, tasks e registros de decisão; nunca código de produção | Opus |
| `tester` | Escreve os cenários e o teste que falha antes do código; confere a cobertura | Sonnet |
| `developer` | Implementa uma tentativa do loop por vez contra os testes que falham; não commita | Sonnet |
| `security` | Revisão de segurança independente, só leitura, todo achado com `arquivo:linha` | Opus |
| `quality` | Legibilidade, arquivos de teste e resultados; devolve casos para o `LEARNINGS.md` | Sonnet |
| `scribe` | Registra apenas o que foi confirmado com evidência | Haiku |

### Perfis de projeto

Um projeto declara **o que gera**, e o perfil determina quais fases se aplicam. Um projeto de
documentação não recebe pergunta sobre banco de dados; uma biblioteca não passa por design de tela.

| Perfil | Para |
|---|---|
| `docs` | entrega documental — escopo, arquitetura, apresentação |
| `fullstack` | projeto completo faseado |
| `frontend` | design, mocks, componentes |
| `backend` | API, domínio, persistência |
| `component` | biblioteca, SDK, pacote |
| `infra` | IaC, pipeline, observabilidade |
| `data` | ETL, modelagem, BI |
| `legacy-docs` | entender um legado sem alterá-lo, até as histórias e FEATs do sistema como está |
| `reengineering` | documentar e reescrever um legado |
| `agent` | agente de IA (inteligência artificial) em `n8n`, LangGraph ou Claude Agent SDK |

Quatro eixos atravessam os perfis: formato de saída (`md`/`html`), renderer de arquitetura,
alvo de frontend (`web`/`mobile`/`both`) e rigor (`poc`/`mvp`/`completo`). O rigor limita a classe
de risco da task; `mvp` e depois `completo` são as duas rodadas, com o que saltou em
`outputs/SALTOS.md` e o `scripts/rigor.py promote` na virada. O perfil `agent` tem um quinto eixo,
`agent_runtime`, que escolhe o motor.

O `/bkhar:new-project` grava a escolha em `.bks-profile.json`. Detalhes em
[`profiles/`](profiles/README.md).

### Guardas

O kit instala oito hooks. Os seis primeiros **recusam a ação** quando a regra é violada — a
razão volta no próprio bloqueio, para corrigir e repetir. O `writing_guard` não recusa: a escrita
acontece, e os achados voltam ao agente para correção na mesma passada.

| Guarda | Quando dispara | O que recusa |
|---|---|---|
| `secret_guard` | Read, Grep, Bash, PowerShell, Write e Edit, em qualquer arquivo | ler ou editar `.env`, chave e certificado (`.env.example` passa); gravar chave privada, token ou senha com valor real; `rm -r` e `Remove-Item -Recurse` na raiz, no home ou fora do projeto; `git reset --hard` fora da branch da task (`task/*`, `wave/*`); escrever fora do projeto, do temporário e da pasta do Claude, ou nos `settings*.json` e `plugins/` dessa pasta. Raiz extra vai em `BKHAR_WRITE_ROOTS`; fixture com segredo falso leva `bkhar-allow-secret` na linha |
| `architect_bash` | Bash e escrita do agente `architect` | Bash além dos scripts do plugin, do git de leitura e do `maestri ask`; escrita fora de `specs/`, `decisions/`, `docs/` e `outputs/` |
| `no_dispatcher` | escrita em `.cs` | `MediatR`, `IMediator`, `ISender`, `IRequestHandler<>`, `AddMediatR` e equivalentes — a orquestração BKS é explícita: serviço pela porta no padrão direto, sessão por código no TXC |
| `comment_budget` | escrita em `.cs` | bloco de comentario acima de 5 linhas, marca de severidade e ponteiro para documento ("Ver ARCHITECTURE.md") em comentario |
| `dotnet_project` | escrita em `.csproj`, `.props`, `.sln` e `.cs` de `Migrations/` | `FluentAssertions`; solution nova em `.sln` (o `.sln` que já existe pode ser editado); alteração de migration que já está no `HEAD`, exceto o snapshot do modelo |
| `dod_docs` | escrita em `.cs` que declara tipo público | a escrita, enquanto `README.md` e `ARCHITECTURE.md` não tiverem sido tocados na mesma leva |
| `writing_guard` | depois da escrita em `.md` de documentação viva | nada — devolve ao agente ADR fora da nota de decisão, frase acima de 40 palavras, sigla sem definição, muleta e emoji do trecho escrito, e lembra o usuário de rodar o `/bkhar:review` |
| `session_memory` | inicio de sessão | nada — carrega o `STATUS.md` do projeto, ou o perfil do usuário na raiz do vault, e avisa quando o `STATUS.md` é mais antigo que o último commit ou a última entrada do `JOURNAL.md` |

Os guardas de código (`no_dispatcher`, `comment_budget`, `dod_docs`) ignoram arquivo de teste, arquivo fora de repositório git e qualquer coisa
que não seja `.cs`. O `writing_guard` ignora `STATUS.md`, `JOURNAL.md`, `CLAUDE.md`, ADR,
`CONTEXT*.md`, `docs/prompts/`, `docs/history/`, `docs/input/` e instrução de agente (`skills/`,
`commands/`, `agents/`). Ele também roda como linha de comando sobre arquivos inteiros:
`python hooks/scripts/writing_guard.py <arquivo.md>`, com saída 1 quando há achado. Falha interna de um guarda libera a escrita: regra que quebra o fluxo por bug próprio
deixa de ser usada em uma semana.

Rodar os testes dos guardas:

```
bash hooks/tests/run.sh
```

Os guardas exigem `python` no PATH.

#### Pre-commit e CI

O `secret_guard`, o `no_dispatcher`, o `comment_budget` e o `dotnet_project` também rodam fora do Claude Code: antes de
cada commit e no CI. Para instalar ou atualizar num projeto:

```
python scripts/install_guards.py <dir-do-projeto> --host github|gitlab|none
```

O script copia os guardas para `.bkhar/guards/` com a versão do kit, escreve `.githooks/pre-commit`,
ativa o `core.hooksPath` e põe o CI do host (`.github/workflows/bkhar-guards.yml`, ou o job em
`.bkhar/guards/gitlab-ci.yml` incluído pelo `.gitlab-ci.yml`). Com `none`, só o pre-commit. O
`/bkhar:new-project` roda o script sozinho, com o host do eixo `git_host`. Para conferir o
repositório inteiro à mão: `python .bkhar/guards/precommit.py --all`.

Neste repositório, o pre-commit chama `scripts/precommit.py` direto; ative com
`git config core.hooksPath .githooks` depois de clonar.

### Verificação

Duas suites, que respondem a perguntas diferentes.

**Estrutural** — o arquivo continua integro depois que mexeram nele? Frontmatter, referência que
resolve, comando documentado que existe, guarda declarado que compila. Roda sem modelo:

```
python tests/test_structure.py
bash hooks/tests/run.sh
```

As regras que o kit impõe estão registradas no `rules.json`, cada uma com fonte e sensor. O
relatório `docs/regras.md` diz quantas têm verificação, e de que tipo; mudou o registro, regere com
`python scripts/rules_report.py` (o `--check` confere que está em dia).

Os scripts têm suíte própria, uma por script: `python tests/test_<script>.py` (`readiness`,
`wave_graph`, `run_state`, `dashboard`, `learning`, `harvest`, `library`).

Para contribuir, veja o `CONTRIBUTING.md`: o caminho do pull request e o checklist de instrução
suspeita.

**Comportamental** — a skill ainda decide certo? Recusa MediatR, mantém o projeto de testes em
`src/`, pergunta antes de assumir. Roda o agente de verdade, com braco baseline sem o plugin para
medir o delta:

```
claude plugin eval .
```

Os casos estão em `evals/`. As duas se complementam: a estrutural pega o refactor que quebrou o
arquivo, a de eval pega o refactor que manteve o arquivo valido e perdeu a regra.

### Configuração

Os comandos de workbench (`/bkhar:brain`, `/bkhar:save`, `/bkhar:new-project`, `/bkhar:note`, `/bkhar:canonize`, `/bkhar:prd`,
`/bkhar:review`) operam sobre um vault de projetos. Aponte-o por variavel de ambiente:

| Variavel | Aponta para | Exemplo |
|---|---|---|
| `BKS_VAULT` | Raiz do vault | `C:/dev/2brains` |
| `BKS_KNOWLEDGE` | Base de conhecimento transversal | `${BKS_VAULT}/knowledge` |

São duas. Cada projeto guarda sua própria memória, decisão e domínio — não há hub central a
apontar.

As skills (`bks-sdd`, `bks-dotnet-solutions`, `bks-typescript-solutions`, `bks-go-solutions`,
`bks-create-plan-tasks`, `bks-tests`, `bks-standards`, `bks-arch`, e as sete importadas)
funcionam sem nenhuma configuração — operam sobre o diretório de
trabalho atual.

### O ciclo, em uma passada

```
/bkhar:new-project   cria a estrutura (--from parte da pasta de contexto)
/bkhar:note          material bruto entra em docs/input/
/bkhar:canonize      opcional: vira docs/CONTEXT.md, quando o material pede
/bkhar:shape         vira docs/BRIEF.md: escopo, fases e arquitetura (aprovação 1)
/bkhar:feature       vira uma feature: cenários e peças num arquivo (aprovação 2)
/bkhar:loop          --wave next roda a onda; cada task sob goals, na task/T-NNN
                   (--resume retoma do BLOQUEIO ou depois de uma queda)
/bkhar:review        revisão independente do diff da onda (aprovação 3, no fim)
/bkhar:maintainability  parecer por aplicação e fundamentação
/bkhar:library       catálogo, dashboard e exportação para o vault
/bkhar:save          registra decisões e progresso, regera a biblioteca
```

### Quando a task trava ou a sessão cai

O `/bkhar:loop` abre a `task/T-NNN` no passo 0 e commita cada portão: os testes que falham, escritos
pelo `tester`, e a revisão aprovada. Cada tentativa do `developer` vira uma foto fora do histórico. Na 4ª falha, o loop
para em `outputs/BLOQUEIO-T-NNN.md` e mostra três coisas:

- o diagnóstico e o placar das tentativas;
- as opções de resolução;
- a seção `## Retomada`.

Para seguir, preencha "O que mudou" e "Partir de" (`spec`, `red` ou `impl-K`) e rode:

```
/bkhar:loop T-NNN --resume
```

O mesmo comando retoma depois de uma queda, do último ponto seguro. São no máximo três ciclos por
task; no terceiro bloqueio, a task volta ao `/bkhar:refine`. O estado da task fica visível com
`python scripts/recovery.py show . --task T-NNN`.

Task da classe `ferramenta` não tem portão RED, tentativas nem arquivo de teste: o `begin --class
ferramenta` abre a branch já na fumaça, e o `recovery.py smoke --cmd "<linter> && <execução da
peça>"` roda o comando, mede o tempo e transforma o verde no commit `smoke(T-NNN)`. Ele recusa
arquivo de teste novo e teste com nome de task, e interrompe a execução acima de 120 segundos. Sem `--class`,
a task é `produto`. Em qualquer classe, o teste leva o nome da peça que prova, e o portão red
recusa teste com nome de task.

O `/bkhar:save` mede as tasks por fase com `python scripts/metrics.py build .`. O resultado vai para
`outputs/run/metrics/METRICAS.md`, que diz qual fase gasta mais e onde o fluxo travou, com a tabela
por classe e fase para comparar o custo do rito de cada classe.

### A skill `bks-sdd`

A `bks-sdd` não tem fluxo próprio: é o guia de forma do BRIEF, da FEAT, dos cenários e das tasks,
lido pelo `/bkhar:shape` e pelo `/bkhar:feature`. Ela traz a decomposição por peça no padrão TXC ou
direto, as regras do Gherkin e a definição de pronto de toda task. O fluxo com workspace próprio
(`/bks-sdd --prd`, `--feature`, `--task-run`) saiu do harness e segue só na `bks-sdd` do kit antigo.

### Arquitetura de agentes

O `bkhar` trabalha com uma equipe de sete papéis. Seis são subagentes; o sétimo, o Gerente, é a
sessão principal seguindo a skill `bks-team`, porque subagente não conversa com você no meio do
trabalho nem chama outro subagente. Cada papel tem **as ferramentas do seu trabalho, e só elas**: a
restrição é o desenho, não uma economia.

| Papel | Tipo | Modelo | Ferramentas | O que a restrição impede |
|---|---|---|---|---|
| Gerente | orquestrador | sessão principal | as da sessão | não opina sobre técnica nem escolhe entre agentes |
| `architect` | consultivo | Opus | leitura + escrita, `Bash` limitado por guarda | roda só os scripts do plugin, `git` de leitura e `maestri ask`; escreve especificação e decisão, nunca código |
| `tester` | validador | Sonnet | leitura + escrita + `Bash` | escreve só teste; não revisa os próprios testes |
| `developer` | implementador | Sonnet | leitura + escrita + `Bash` | não commita, não mexe no teste do `tester`, não revisa o próprio código |
| `security` | validador | Opus | **só leitura** | não conserta o que julga; achado vira relato, não commit |
| `quality` | validador | Sonnet | **só leitura** | não conserta o que julga; devolve o defeito resolvido como caso |
| `scribe` | consultivo | Haiku | leitura + escrita | registra o que foi confirmado; não decide o que foi feito |

Quatro consequências desse arranjo:

**Quem escreve o teste não é quem faz o teste passar.** No `/bkhar:loop`, o `tester` escreve o
teste que falha antes da primeira tentativa, e o `developer` implementa contra ele. Na revisão, o
`tester` confere só a cobertura dos cenários; a qualidade dos testes é julgada pelo `quality`.

**A revisão é independente porque não pode agir.** `security` e `quality` sem `Write` não têm como
transformar um achado em correção silenciosa. Quem revisa não conserta; quem conserta não aprova o
próprio conserto.

**O modelo acompanha o julgamento exigido.** Opus onde se julga: segurança e arquitetura, porque
spec errada contamina toda task abaixo dela. Sonnet onde se executa e se confere. Haiku onde se
transcreve evidência.

**A decisão é sua.** Num painel, cada agente responde sem ver os outros, o Gerente numera as
posições e você escolhe; o `scribe` grava a decisão com as opções descartadas.

Os ritos têm comando próprio: `/bkhar:ask` (pergunta a um agente), `/bkhar:panel` (decisão),
`/bkhar:refine` (perguntas antes da especificação) e `/bkhar:review` (revisão em painel). O agente
também pode ser chamado pelo nome, `bkhar:<agente>`. O `@agente` no prompt não serve: no Claude
Code, `@` é menção de arquivo.

Defeito detectado e resolvido, com evidência, vira caso no `LEARNINGS.md` do projeto: o `quality`
identifica, o `/bkhar:save` grava e o `tester` lê os casos da área antes de escrever teste novo.

### Kit e vault, juntos

O kit funciona sozinho — skills, comandos e guardas não leem nada de fora. O que o
[vault](https://github.com/fabiobackside-code/bks-2brains) acrescenta é **memória entre
projetos**, e é daí que vem o ganho maior.

| | Sem vault | Com vault |
|---|---|---|
| Padrão de código | o que o modelo lembra do treinamento | `workbench/` diz como *você* trabalha |
| Decisão técnica | recomeça a cada projeto | `knowledge/wiki/` guarda o que você já concluiu |
| Erro conhecido | repete até doer de novo | registrado, com o sinal que teria avisado |
| Contexto de sessão | o que couber no prompt | `STATUS.md` do projeto, lido pelo `/bkhar:brain` |

#### Por que consome menos

Não é promessa, é mecânica — e é medível no próprio kit:

**Progressive disclosure.** As skills somam 4.584 linhas de entrada e 12.455 em `references/` —
razão de 2,7×. A referência só entra no contexto quando a tarefa a exige. A `bks-tests` carrega
93 linhas e mantém 1.847 disponíveis.

**Estado fora da sessão.** `STATUS.md` e `JOURNAL.md` guardam onde o projeto parou. Retomar custa
a leitura de um arquivo, não a reconstrução do histórico a cada abertura.

**Conhecimento sob demanda.** O acervo do vault é consultado quando a pergunta o exige. Cinquenta
páginas curadas custam menos que quinhentas linhas de instrução carregadas sempre.

#### Por que alucina menos

**A resposta cita fonte que existe.** Quando o agente consulta `knowledge/wiki/`, a afirmação tem
origem conferível em `knowledge/raw/`. O que ele "lembra" do treinamento não tem.

**Os guardas recusam, não avisam.** Um hook que bloqueia a escrita errada não depende de o agente
ter lido a regra. Aviso é sugestão; recusa é garantia.

**A spec precede o código.** FEAT e TEST aprovados antes de implementar dão critério de aceite
verificável. Sem isso, "pronto" é opinião.

O que isto **não** resolve: se a sua wiki estiver errada, o agente erra com confiança e com
citação. Por isso `raw/` é imutável e a página curada tem estado — para dar como conferir de onde
a conclusão veio.

> Os 18 casos de eval do kit medem se cada skill muda a decisão do agente. A baseline com o delta
> entre os braços `with` e `without` ainda não rodou; até lá, o que está escrito aqui é mecanismo,
> não número medido.

### Idioma

Documentação e artefatos gerados em **PT-BR**. Código, nomes de tipo, método e variavel em
**inglês**.

### Licenca

MIT — veja [LICENSE](LICENSE).
