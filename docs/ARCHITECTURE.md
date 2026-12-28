# Arquitetura do bks-harness (plugin bkhar)

## O que este repositório é

Um plugin do Claude Code. Não contém código de aplicação — contém **processo**: instruções que o
agente carrega para conduzir um ciclo de Spec-Driven Development.

A unidade de entrega é o pacote instalável. Antes deste repo, skills, comandos e agentes viviam
soltos em pastas de usuário, sem versão e duplicados entre a instalação global e o vault. O
empacotamento existe para dar a essas peças uma única fonte da verdade, versionada.

## Estrutura

```
.claude-plugin/     manifestos (plugin.json, marketplace.json)
skills/             skills, cada uma com SKILL.md + references/
commands/           slash commands
agents/             subagentes com papel e modelo declarados
scripts/            utilitários chamados pelas skills e comandos (custo, prontidão, ondas, painel, biblioteca)
hooks/              guardas executáveis de regra
providers/          definição de cada provedor de modelo, lida pelo lançador bkhar
evals/              suites de eval das skills, um diretório por caso
docs/               esta documentação
```

## Decisões

### Progressive disclosure nas skills

Cada skill tem um `SKILL.md` de entrada e um diretório `references/` carregado sob demanda. O
`SKILL.md` decide qual referência abrir; o conteúdo pesado não entra no contexto até ser
necessário.

O motivo e custo: uma skill que carrega todas as suas fases a cada invocação paga por instrução
que não vai usar. `bks-sdd` tem sete fases; um comando de status não precisa das outras seis.

`bks-tests` nasceu já neste formato: era um slash command de 2043 linhas que entrava inteiro no
contexto a cada invocação. Virou um `SKILL.md` de 93 linhas — regras inegociaveis, tabela de fases
e ponteiros — com sete referências abertas sob demanda.

Estado atual: `bks-sdd`, `bks-dotnet-solutions` e `bks-typescript-solutions` tem `references/`,
mas o `SKILL.md` ainda concentra as fases. O adelgacamento está planejado para depois das suites
de eval — refactor de skill validada em uso sem rede de teste e aposta, não engenharia.

`bks-go-solutions` nasceu no formato alvo: 222 linhas de entrada — registro de tipos, variáveis,
fluxo, base de aprendizado e checklist — contra 856 do .NET e 716 do TypeScript, com os cinco
prompts especializados em `references/`, abertos um por vez. É a referência de como as outras três
devem ficar.

### O delta de linguagem mora em `bks-standards`, não na skill geradora

As premissas (TXC quando o projeto o adota, Result, calisthenics, pragmatismo token-aware) são método,
não linguagem, e vivem em `bks-standards/references/bks-premises.md`. As skills geradoras
produzem estrutura e apontam para lá.

Go forçou a distinção a ficar explícita, porque é a primeira linguagem do kit que **contradiz** o
padrão-base em pontos concretos: `error` idiomático no lugar de `Result[T]`, imutabilidade por
disciplina sem `record`, interface declarada no consumidor e não no provedor, wiring manual sem
container, e metade do Object Calisthenics chegando por early return em vez de polimorfismo.

Esse delta ficou em `bks-standards/references/go-standards.md`, simétrico ao `dotnet-standards.md`
que já existia — não dentro de `bks-go-solutions`. A alternativa (skill autossuficiente) duplicaria
premissa em duas casas, e premissa duplicada diverge na primeira mudança. `bks-premises.md` ganhou
um aviso no ponto onde o padrão-base é descrito em termos de C#, porque quem lê aquele parágrafo e
gera Go direto produz código que compila e que nenhum programador Go mantém.

### A skill de Go alimenta e consome uma base de aprendizado

`bks-go-solutions` é a primeira skill do kit que **escreve fora do projeto**: a cada geração,
consulta `${BKS_KNOWLEDGE}/wiki/go/` antes e registra depois. As demais só leem referência
estática.

A razão é que Go entrou como stack nova, sem os anos de prática que .NET e TypeScript já têm. O que
se aprende nos primeiros projetos é justamente o que não está em nenhuma referência — e sem
registro, se perde entre uma sessão e outra.

O registro é em duas casas, com papéis distintos, e é o que resolve a confidencialidade: o caso
completo com nomes reais fica em `brain/engineering/` do projeto (repositório fechado, contexto
ligado ao código); a wiki recebe a lição destilada e **anonimizada**. Os projetos de origem são de
domínio bancário — a lição é transversal, o caso não é. A regra de anonimização está no `index.md`
da base e repetida na skill, porque regra que vive num lugar só não sobrevive à pressa.

Quatro classes: padrão, armadilha, trecho e decisão Go vs .NET. A quarta existe para que a escolha
de stack seja revisitável com evidência, e não por impressão.

O risco conhecido é a base encher de trivialidade — página que repete o Effective Go. A contenção
é instrução explícita de só registrar o que custou tempo, e `status: draft` até a lição se repetir
em outro projeto. Se não bastar, o passo seguinte é uma guarda executável, não mais texto.

### Caminhos por variavel de ambiente

Os comandos de workbench referenciavam caminhos absolutos de uma maquina. Num pacote público isso
não funciona e vaza estrutura pessoal.

As referências passaram a `${BKS_VAULT}` e `${BKS_KNOWLEDGE}`. São duas, não mais: cada projeto
guarda sua própria memória, decisão e domínio, e não há hub central a apontar.

As skills não dependem de nenhuma das duas — operam sobre o diretório de trabalho atual, e por
isso servem a qualquer projeto sem configuração. Só dois comandos precisam do vault: `/bkhar:brain` no
modo panorama, que percorre `repos/`, e `/bkhar:new-project`, que cria dentro dele.

### Separação de papéis entre agentes

Seis subagentes com ferramentas e modelos distintos, não um agente genérico. A separação vale
desde o kit original, que tinha quatro agentes; a equipe da Fase 3 a estendeu (seção "A equipe
conversa, e quem decide é o usuário").

- `security` e `quality` são read-only e rodam em invocação separada. Quem escreveu o código não
  revisa a própria segurança: o viés de quem implementou é saber que o filtro está lá porque o pôs
  nos outros três.
- `scribe` roda em Haiku e só registra o que foi confirmado com evidência. Documentação que infere
  resultado é pior que documentação ausente.
- `architect` não escreve código de produção. Separar quem especifica de quem implementa evita
  spec escrita para caber no que já foi codado. Desde o `decisions/ADR-011` ele tem Bash, limitado
  pelo guarda `architect_bash.py` aos scripts do plugin, ao `git` de leitura e ao `maestri ask`:
  a arquitetura e o plano rodam scripts, e são artefatos dele.
- `developer` implementa uma tentativa do LOOP-4 por vez, contra goals verificáveis (build limpo,
  testes verdes, cenários de teste cobertos).

### Regra precisa de guarda executável

Regra que vive só em texto de instrução não sobrevive a pressa. Um SDK deste kit foi construido
inteiro — quatro fases, vinte e uma tasks — sem `README.md` nem `ARCHITECTURE.md`, e com quase um
terco do código em comentario. A regra existia havia uma semana. Vivia no lugar errado: era lida
na abertura da sessão, e não no ponto onde o trabalho e conferido.

Os guardas em `hooks/` são a resposta. Três deles recusam a escrita, não avisam:

- `no_dispatcher` recusa `MediatR` e equivalentes em `.cs`. Dispatcher esconde a ordem dos passos
  atras de uma convenção de tipo; não da para ler o fluxo sem procurar o handler.
- `comment_budget` recusa bloco acima de 5 linhas e marca de severidade. O que denúncia ensaio
  não e a proporção de comentario no arquivo, e o bloco longo — decisão e trade-off pertencem a
  este documento.
- `dod_docs` recusa a declaração de tipo público enquanto `README.md` e `ARCHITECTURE.md` não
  tiverem sido tocados na mesma leva. Le o working tree do git, não o conteúdo dos documentos:
  o guarda cobra que a documentação entre na mesma passada, não julga se ela ficou boa.

Três escolhas os mantém usaveis. Ignoram arquivo de teste, arquivo fora de repositório git e o
que não e `.cs`. Falha interna libera a escrita — guarda que quebra o fluxo por bug próprio e
desligado em uma semana, e a regra volta a ser intenção. E cada um tem teste em `hooks/tests/`,
pela mesma razão que existe: guarda sem teste também e só intenção.

### Schema dos casos de eval

Os casos vivem em `evals/<caso>/case.yaml` e o `plugin.json` os declara em
`experimental.evals`. O schema é do `claude plugin eval`, não nosso: fora dele o caso não carrega
e não roda.

O schema `1.1` difere do `1.0` em quatro pontos: `prompt` e `max_turns` vivem dentro de
`execution`; todo grader tem `name`; `with_only` não existe mais — `tool_used: Skill` já é tratado
como indicador de disparo, fora da pontuação; e `runs` fica no topo.

Os 18 casos passaram semanas escritos em `1.0` sem carregar. `test_evals` checava se o YAML
parseava e se o `name` batia com o diretório — nada disso falha quando o schema muda. A suíte
passava verde enquanto a suíte de eval estava inteira fora do ar.

Por isso `test_evals` valida contra o schema, e não contra o parser. A regra que só o CLI conhece
precisa de guarda deste lado; senão a próxima mudança de schema volta a passar despercebida até
alguém gastar crédito para descobrir.

Os nomes dos graders são derivados do critério — `sem-mediatr`, `verifica-propriedade` — e não
posicionais. O relatório do CLI os imprime a cada run, e `g1 falhou` não diz o que quebrou.

### O canônico é realimentado pela spec, e a divergência é detectada no `/bkhar:save`

O fluxo documental do kit foi desenhado em mão única: `/bkhar:canonize` consolida `docs/input/` e
`docs/design/` em `docs/canonical/CONTEXT.md`, o `/bkhar:prd` transforma isso em requisito e o `/bkhar:spec`
em FEAT e TEST. Na prática o sentido se inverte depois da primeira entrega: a FEAT aprovada e o
ADR fechado passam a ser a verdade do projeto, e o canônico envelhece sem que nada sinalize.

A correção tem duas metades, e cada uma resolve um problema diferente.

O `/bkhar:canonize` passou a ler `specs/` e `decisions/` como fonte, ao lado de `docs/input/` e
`docs/design/`. Sem isso, reconsolidar não recupera o que foi aprovado — o comando releria o
mesmo material de pesquisa e produziria a mesma versão. A alternativa considerada era uma nota
ponte em `docs/input/notas/`, escrita por quem fechasse a sessão: foi descartada porque a nota é
síntese de segunda mão, e o comando proíbe promover ao canônico o que não tem fonte. Spec
aprovada já é fonte, com caminho e data — não precisa de intermediário.

O `/bkhar:save` detecta a divergência por data de modificação: arquivo em `specs/` ou `decisions/` mais
recente que o `CONTEXT.md` significa canônico defasado. O alerta vai para a seção do que trava no
`STATUS.md`, não só para o relatório da sessão, porque é o `STATUS.md` que o `/bkhar:brain` lê na sessão
seguinte — aviso que morre no fim da sessão não é aviso, é ruído.

O `/bkhar:save` não roda `/bkhar:canonize` sozinho, e esse limite é deliberado. O `/bkhar:canonize` pergunta quando
encontra ambiguidade, e travar o fechamento de sessão numa pergunta de consolidação troca um
débito visível por uma sessão que não fecha. Projeto sem `docs/CONTEXT.md` não recebe
alerta nenhum: nem todo projeto usa o fluxo canônico, e alertar sobre ausência de um arquivo
opcional treina o leitor a ignorar o aviso.

A revisão foi considerada como lugar da detecção e descartada. O `security` do `/bkhar:review` não roda em mudança que
não toca área sensível nem adapter — documentação, justamente — e o agente de revisão é read-only, em
invocação separada, sem o estado da sessão que aprovou a FEAT. Divergência de canônico também não
é achado de segurança em `arquivo:linha`, e diluir o contrato do agente enfraquece o que ele já
faz bem.

A detecção por `mtime` é grosseira de propósito — acusa divergência quando a spec mudou só de
formatação. O falso positivo custa uma reconsolidação; o falso negativo custa um canônico errado
alimentando o próximo `/bkhar:prd`.

### O projeto concreto realimenta a skill que ele referencia

Skill de componente — conceitos, guardas, fundamentos, guidelines — é escrita antes do código que
ela descreve. Enquanto o componente está em construção, o código decide coisas que a skill não
previa, e a skill envelhece em silêncio: quem a carrega numa sessão seguinte aplica a regra velha
com a autoridade de uma regra vigente.

O `/bkhar:canonize` confronta a skill referenciada pelo projeto com o que o projeto concretizou, e
classifica cada divergência. **Aprendizado** é a skill desatualizada: o canônico segue o projeto e
a entrada diz o que muda na skill. **Exceção** é o projeto divergindo de propósito, com a skill
valendo para os outros — e só é exceção com ADR que a registre. Sem ADR, a divergência é pergunta:
chamar de exceção o que ninguém decidiu é o mesmo que deixar a regra cair.

O comando reporta e não edita a skill. A skill mora fora do repositório do projeto — no plugin ou
em `~/.claude/skills/` —, e o `/bkhar:canonize` escreve só no repositório onde roda. A atualização é
de quem mantém a skill, com a entrada do canônico como fonte.

### Os comandos existem só no plugin

`/bkhar:brain`, `/bkhar:save` e os outros nove viviam em duas cópias: `commands/` deste repositório e
`~/.claude/commands/`, instalada à mão. A cópia global venceu a do plugin na resolução de nome, o
que tornava o repositório origem de um comando que não era o executado.

O custo apareceu quando a validação do `/bkhar:save` 0.2.1 rodou contra a cópia errada: o comando
exercitado não tinha a verificação do canônico que a sessão pretendia testar, e a prova registrada
no `JOURNAL.md` não valia.

As cópias divergiram em três eixos. Sete dos onze comandos diferiam só por acentuação. Quatro
divergiam em conteúdo, e nenhum dos dois lados era completo: o `save` do kit tinha o ciclo do
canônico, o global tinha a medição de consumo. O kit carregava dois ponteiros quebrados que a
cópia global não tinha.

A instalação global foi removida em 2026-09-15, depois de migrado o que ela tinha de melhor. Um
comando do método passa a existir só onde o plugin está instalado. A alternativa — manter as duas
com um script de sincronização — foi descartada: sincronizador é peça que alguém tem que lembrar
de rodar, e a duplicação já tinha produzido defeito exatamente por ninguém lembrar.

A medição de consumo saiu do corpo do `/bkhar:save` para `skills/bks-team/references/medicao-consumo.md`
(em `commands/` o validador do plugin o lia como comando), e o
`session_cost.py` resolve o `pricing.json` ao lado de si — validado rodando da cópia instalada
depois de apagada a global.

### Ponteiro para arquivo é verificado

O `test_structure.py` casava referências com `[a-z0-9-]+\.md`, que não alcança nome acentuado.
`checklist-revisão-crítica.md` citado contra `checklist-revisao-critica.md` em disco passava sem
ser visto — o mesmo defeito que `607d5e1` já corrigira uma vez em `documentacao.md`.

A suíte passou a verificar todo caminho entre crases que aponte para dentro do kit. Caminho do
projeto consumidor (`docs/canonical/`, `decisions/`) e molde com placeholder ficam de fora: não
existem neste repositório por definição. Seis ponteiros quebrados apareceram na primeira execução,
incluindo uma das três falhas que a suíte já acusava sem diagnóstico.

### O plugin chama-se `bks`, e o prefixo é assumido

Comando vindo de plugin é sempre namespaceado: a documentação do Claude Code diz que o prefixo
existe para evitar colisão entre plugins e que nenhuma chave de frontmatter o remove. `name:` no
arquivo do comando controla o sufixo, não o prefixo.

Descobriu-se isso depois de apagar a instalação global, quando os comandos passaram a responder
como `bks-sdd-kit:save`. A mesma documentação explica por que a cópia global vencia antes: a
precedência é enterprise > personal > project > plugin, e `~/.claude/commands/` é personal.

Três saídas foram pesadas. Reescrever a documentação para `bks-sdd-kit:` mantinha um prefixo de
dezessete caracteres. Restaurar a cópia pessoal devolvia `/save` puro e com ele a duplicação que
esta sessão eliminou. A escolhida foi encurtar o namespace: o plugin passou a chamar-se `bks`, e
os comandos respondem como `/bks:save`.

O `name` do marketplace continua `bks-sdd-kit`, assim como o repositório — só o nome do plugin
mudou, porque é dele que sai o prefixo. A instalação passa a ser `bks@bks-sdd-kit`.

Em 2026-10-18, a importação do kit para o `bks-harness` trocou o nome do plugin para `bkhar`, e os
comandos passaram a responder como `/bkhar:*`. O raciocínio desta seção continua valendo; só o nome
mudou.

### O tier do modelo e visivel, e o subagente entra na conta

Os quatro agentes ja escolhiam modelo por perfil no frontmatter, mas a escolha era invisivel em
execucao: so quem abrisse o arquivo sabia que o agente de revisao custava Opus. O tier passou a ser
anunciado na primeira linha de cada agente.

A medicao tinha um buraco maior. O `session_cost.py` le o bloco `usage` do transcript, e o
consumo de subagente nao esta la — o transcript do subagente e outro arquivo, sem `usage`. Numa
sessao desta data, tres subagentes consumiram 278.890 tokens que nao entravam em relatorio nenhum.

O dado existe na notificacao de conclusao (`<subagent_tokens>`), e o tipo do agente na chamada da
tool `Agent`; os dois se ligam pelo `tool-use-id`. O script passou a correlacionar os dois e
reportar uso por agente.

O que essa tabela **nao** faz e somar ao custo. A notificacao traz tokens, nao tier — o modelo
exibido e o que o agente declara. Multiplicar token por preco de um tier inferido produziria um
numero com aparencia de medida e fundamento de suposicao.

### Como comparar um tier contra outro

O agente de especificacao (hoje o `architect`) subiu para Opus em 2026-09-15, para medicao. A pergunta que isso abre — Opus paga o
proprio preco na especificacao? — nao se responde lendo duas specs e escolhendo a que soa melhor.
Isso e julgamento, nao medida, e e o mesmo vicio do eval sem delta.

A spec nao e o produto; o produto e a implementacao que ela permitiu. Tres sinais ja existem no
fluxo e sao contaveis:

| Sinal | Onde | O que denuncia |
|---|---|---|
| Tentativas do LOOP-4 | o `/bkhar:loop` registra | spec ambigua faz o `developer` errar e repetir |
| Achados do `security` e do `quality` | `/bkhar:review` produz | spec que nao fechou invariante vira achado |
| FEAT alterada apos aprovada | git | spec que nao aguentou o contato com o codigo |

Compara-se um periodo, nao uma spec: dez FEATs num tier contra dez no outro. O custo aparece no
ledger; o beneficio, nas tres colunas acima. Se o tier mais caro poupa uma rodada de LOOP-4 por
spec, pagou — implementar errado e refazer custa mais que especificar bem.

Isso e indicio, nao experimento: projeto, dominio e complexidade mudam no meio. Serve para
decidir uma linha de frontmatter, nao para publicar conclusao.

### A escrita da documentação tem skill e guarda próprias

A documentação viva dos projetos tropeçava no número do ADR no meio da frase: o leitor tinha de
abrir a decisão para entender o parágrafo. A skill `bks-writing` fixa a regra central, que é
sintetizar a decisão no próprio texto. Quando a decisão ajuda, ela entra numa nota de fim de
parágrafo, com o número só no fim, como rastreio. A skill nasceu do padrão aplicado num projeto
consumidor, sobre quatro documentos de arquitetura e os decks de treinamento, e chegou aqui sem
nome, caminho ou exemplo daquele projeto.

Duas skills públicas sob licença MIT deram insumo: `writing-anti-ai` e `human-writing`. O texto
original de cada uma está em `skills/bks-writing/third-party/`, com a licença e o commit de origem,
e não é instalado como skill. Instaladas, as duas disputariam o gatilho com a `bks-writing` e
aplicariam regras que conflitam com o português técnico, como proibir o travessão. Por isso o
`references/fontes-externas.md` classifica cada regra delas: vale, foi adaptada ou foi descartada.
A suíte estrutural não verifica ponteiro dentro de `third-party/`, que é texto de terceiro sem
edição.

A guarda `writing_guard.py` roda depois da escrita, e não antes, ao contrário das guardas de
código. Frase longa e sigla sem definição têm falso positivo, e um bloqueio antes da escrita
travaria a edição de documento legado. Depois da escrita, o hook devolve ao agente os achados do
trecho escrito e não do arquivo inteiro, e mostra ao usuário o lembrete de rodar o `/bkhar:review`.
O `/bkhar:review` passou a conferir a escrita sempre que a mudança toca documentação viva, sem o
agente de revisão: roda a guarda nos arquivos tocados e dá a nota por dimensão da skill.

O mesmo script roda como linha de comando sobre o arquivo inteiro, e é assim que entra na DoD. A
contagem bate com a da guarda em PowerShell do projeto de origem: 75 achados no documento antes da
reescrita e nenhum depois, com a lista de siglas do projeto em `.bks/siglas-conhecidas.txt`.

Junto com a skill, o comentário de código perdeu o ponteiro para documento. A guarda contra
regressão diz o que quebra se alguém mudar a linha; o `ARCHITECTURE.md` diz na abertura para que
serve, e o comentário não precisa apontar para ele. O `doc-writer`, o `bks-dotnet-solutions`, o
`bks-sdd` e a mensagem do `comment_budget` seguem essa regra.

Além do contrato e da guarda, o código admite duas exceções, de até duas linhas cada: o gotcha não
óbvio (workaround de bug externo, ordem de chamada imposta por biblioteca de terceiro) e a ausência
deliberada de código, que diz o que não está ali e não pode entrar. Nenhum leitor infere do código
o que não foi escrito, e o gotcha não cabe no `ARCHITECTURE.md` porque só vale naquela linha. A
decisão é do Fabio, na auditoria `--deep` do atestado da 3.0.0 (2026-11-20): três guias já abriam
exceções diferentes entre si, e a regra passou a nomear as duas em todos eles.

### A manutenibilidade é um comando próprio, separado do `/bkhar:review`

O `/bkhar:maintainability` avalia cada aplicação de `app/` e gera o documento de fundamentação do
projeto, pela skill `bks-maintainability-review`. Ele não entrou no `/bkhar:review` por três
diferenças. O agente `security` só lê, e o parecer grava HTML. A revisão olha o diff de uma entrega
que toca área sensível ou adapter, e a manutenibilidade olha o `app/` inteiro. Achado crítico da revisão
bloqueia a entrega, e a nota de manutenibilidade orienta a evolução sem bloquear nada.

A saída fica em `outputs/maintainability/` e `outputs/references/`, na raiz do projeto. A skill de
origem gravava ao lado do `.sln`, o que no kit poria relatório dentro de `app/`, no meio do código.

A persona é um desenvolvedor pleno. Quando `BKS_VAULT` está definido, o comando lê o perfil e a
wiki do vault para calibrar o repertório e citar as referências do time. Isso é a única leitura de
vault fora dos comandos de workbench, e é opcional: sem vault, o comando roda com a persona do kit
e diz isso no parecer. A regra de autossuficiência continua valendo, porque o vault melhora o
resultado sem ser condição para ele.

O núcleo da skill não conhece linguagem. Detecção, repertório e critérios de cada stack moram em
`skills/bks-maintainability-review/stacks/`, hoje com .NET e SQL. Java, Node, Go, PHP e Python
entram como arquivo novo, com as mesmas três seções, que a suíte estrutural exige. Aplicação de
stack sem arquivo não é pontuada em silêncio: o comando pergunta se pula ou se avalia só com a
rubrica, com confiança baixa. Cofre de credenciais e OpenShift saíram do núcleo para
`references/criterios-condicionais.md`, que só se aplica quando o código mostra a tecnologia.

O `/bkhar:canonize` sugere o comando no fim quando `app/` tem código. Antes disso, não há aplicação
para avaliar, e a sugestão seria ruído.

Desde a 3.2.0, o comando não descobre as aplicações pelo modelo: o inventário, o mapa de cada
aplicação, a estimativa de custo e o estado da execução saem do `scripts/app_map.py`, e o parecer
sai acompanhado de um backlog `fix-N` (seção seguinte). Execução interrompida retoma com
`--resume`, pulando as aplicações que já têm parecer gravado.

### O mapa da aplicação sai de script, e o backlog é formato de máquina

Antes da 3.2.0, o modelo lia `app/` para descobrir as aplicações, montava o mapa de projetos de
cabeça e marcava quase tudo como **estimado**. Cada parecer gastava tokens para achar o que um
script acha em segundos, e duas execuções podiam ver mapas diferentes do mesmo código. O plano de
melhoria vivia só no HTML, que gente lê e máquina não.

O `scripts/app_map.py` faz a parte sem julgamento, sem chamar modelo:

| Subcomando | O que entrega |
|---|---|
| `inventory` | aplicações de `app/` com stack, tipo e raiz |
| `map --app` | partes, referências, arquivos por camada, totais e violações de premissa, em `outputs/maintainability/map/<app>.json` e `.mmd` |
| `estimate` | tokens e custo do parecer de cada aplicação, pelo `scripts/pricing.json`, antes de gastar |
| `route --git` | segmento de cada arquivo do diff e os revisores que ele chama, com o motivo |
| `run start, done, show, discard` | o estado da execução do `/bkhar:maintainability`, para a retomada |

As violações que o mapa acusa (dispatcher, domínio com infraestrutura, dependência invertida) e os
totais contam como **medidos** no parecer. O mapa cobre .NET e SQL, as stacks com critérios; nas
outras, o modelo volta à árvore de pastas.

O backlog é o plano de melhoria em blocos `fix-N`, com prioridade de P0 a P3, arquivos, local,
correção e verificação. O `scripts/backlog.py` valida o formato e monta ondas sem arquivo
repetido, no teto de quatro itens do loop. Ele liga três comandos: o `/bkhar:maintainability`
grava, o `/bkhar:tasks --backlog` transforma em tasks, e o `/bkhar:review` no modo `autonomous`
grava os bloqueantes no mesmo formato. Task de correção começa conferindo se o achado ainda
existe; se o código já mudou, ela encerra como `nao-reproduz`, que conta como concluída.

A escolha dos revisores pelo `route` tira do Gerente uma decisão que ele tomava lendo o diff. A
"Área sensível" do manifesto continua com ele, porque o script não lê o manifesto.

As seis ideias vieram do plugin `cartographer`, que não foi instalado porque não lê C# nem SQL. O
kit `bks` recebe a mesma evolução por porte manual, em branch e versão próprias, por decisão do
Fabio que emenda a regra de não escrever no kit para esta evolução (`decisions/ADR-022`).

### O plano macro tem comando próprio, entre o PRD e a spec

O perfil `fullstack` declarava o plano macro obrigatório, mas nenhum comando o produzia. A forma
existia, na `plan-structure.md` da skill `bks-sdd`, presa ao fluxo de workspace dela. Na prática, o
projeto `fullstack` saía do `/bkhar:prd` direto para a spec, e o faseamento ficava a cargo de quem
lembrasse de pedi-lo.

O `/bkhar:plan` é a porta de entrada dessa forma dentro do repositório. Lê o PRD, grava
`outputs/PLAN-{projeto}.md` e versiona como o `/bkhar:prd`: a versão anterior vai para
`docs/history/`. Só parte do PRD. Plano que nasce do `CONTEXT.md` pula a etapa em que o escopo
virou requisito, e o faseamento deixa de ter de onde rastrear.

Duas alternativas foram descartadas. Instruir o perfil a "pedir o plano à skill" deixa a regra
numa frase de documento, sem guarda e sem lugar fixo para o arquivo, que é o que já falhava.
Gerar o plano dentro do `/bkhar:prd` mistura o que o produto é com a ordem de construção, e
obriga a regerar o PRD para refasear.

Fora do `fullstack`, o comando roda e avisa que o plano é opcional. Não escreve FEAT, TEST nem
TASK: o plano diz a ordem, e a especificação acontece por fase, nos comandos de spec.

Os templates do esqueleto ganharam guarda na suíte estrutural: comando citado sem o prefixo
`/bkhar:` falha. O `WORKFLOW.md` gerado ainda mandava rodar `/note`, que não existe no plugin.

### A equipe conversa, e quem decide é o usuário

Até a 0.8.0, o `bkhar` tinha quatro executores: recebiam uma tarefa e devolviam um resultado. A
0.9.0 troca isso por uma equipe que pergunta pelo seu ângulo, discorda com fonte e não anda sem a
resposta do usuário. O objetivo é diálogo, não vibe coding.

**Seis papéis no lugar de quatro.** O `planner` se dividiu em `architect` (especificação, tarefas e
decisões) e `tester` (cenários e o teste em código); o `builder` virou `developer`; o `reviewer` virou `security`;
o `quality` é novo. O `scribe` ficou, com o perfil ampliado. O plugin `bks` segue com os agentes
antigos, para não mudar projeto que não migrou.

**O Gerente é protocolo da sessão principal, não subagente.** Subagente do Claude Code não conversa
com o usuário no meio do trabalho nem chama outro subagente, e quem conduz um rito precisa das duas
coisas. A skill `bks-team` diz o que a sessão principal faz em todo rito: abrir, chamar, juntar sem
reescrever, expor o conflito, parar antes de gerar artefato e fechar.

**O painel é independente.** Cada agente recebe a mesma pergunta em invocação separada e paralela,
e nenhum lê a resposta do outro. Posição que viu a outra deixa de ser posição e vira concordância.
A escolha do usuário vira ADR com as opções descartadas, que é o que impede a mesma discussão de
voltar no mês seguinte.

**Rito não grava estado.** Durante um rito, ninguém escreve no `STATUS.md` nem no `JOURNAL.md`; o
Gerente lista o que precisa ser registrado e o `/bkhar:save` grava. A exceção é o ADR do painel,
gravado pelo `scribe` logo depois da escolha, porque decisão não pode esperar o fim da sessão.

**O `tester` é dono do RED (teste escrito antes do código, ainda falhando), e o loop delega ao
`developer`.** O refinamento termina num documento
de cenários; sem dono, o teste em código seria escrito por quem implementa, e a regra de quem
escreve o teste não ser quem o faz passar ficaria só no texto. Por isso o `/bkhar:loop` tem um
passo 0, com o portão "RED confirmado". A sessão principal continua conduzindo o loop (goals,
tentativas, `save`, `BLOQUEIO`) e chama o `developer` uma vez por tentativa: o diálogo com o
usuário fica onde ele é possível, e o tier anunciado no `developer` é o que se paga.

**O `tester` não revisa os próprios testes.** Na revisão ele confere a cobertura dos cenários; a
força das asserções, a fragilidade e os resultados são do `quality`.

**`LEARNINGS.md` mínimo, sem curadoria.** Defeito detectado e resolvido, com evidência, vira caso
no projeto, e o `tester` lê os casos da área antes de escrever teste novo. Fundir, aposentar e
promover caso ao kit é curadoria e fica para a fase da retrospectiva: sem ela o arquivo cresce, e o
filtro por tags segura o custo até lá.

**Sem atalho `@agente`.** No Claude Code, `@` é menção de arquivo. O caminho é o `/bkhar:ask`.

**Checklists fora de `agents/`.** Arquivo dentro de `agents/` aparece como subagente, e os
checklists apareciam como `bkhar:references:*`. Eles moram em `skills/bks-team/references/`.

### A deriva do `STATUS.md` é conferida na abertura da sessão

O `STATUS.md` é a memória curta do projeto, e o `/bkhar:save` é o único caminho que o atualiza.
Commit feito fora do `/bkhar:save` deixa o arquivo para trás sem aviso. Em 2026-11-02 o
`/bkhar:brain` achou o `STATUS.md` do harness em 2026-10-19 com dois commits depois dele, e só
porque a leitura foi atenta.

O `session_memory.py` passou a comparar a data de `Última atualização` com o commit mais recente
que toca a pasta do projeto e com a entrada mais recente do `JOURNAL.md`. Havendo deriva, entra
uma seção no contexto do modelo e um `systemMessage` de uma linha para o usuário. A lógica mora
em `hooks/scripts/_drift.py`; o prefixo `_` a mantém fora da lista de guardas do `hooks.json`.

O `git log` é limitado à pasta (`-- .`) porque projeto do vault sem repositório próprio herdaria
os commits do vault inteiro. Sem linha de data, fora do Git ou com erro, a guarda fica calada.

A ideia vem do `ai-memory` (checagem de contradição sem chamar modelo). O que o harness copia e o
que recusa desse desenho está em `docs/specs/2026-11-02-memoria-design.md`. A principal recusa é a
captura gravada direto na memória: ela contraria o portão de evidência do `LEARNINGS.md`.

### O público recebe uma lista, não uma cópia

O trabalho vive num repositório privado; o público só recebe versão concluída. A cópia é do
`scripts/publish.py`, que parte dos arquivos versionados e deixa sair só o que está na lista
`ALLOW`. Arquivo novo fica de fora até alguém incluí-lo: esquecer custa um arquivo a menos no
público, nunca um vazamento.

Duas recusas protegem o que passa pela lista: caminho da máquina do autor e e-mail que não seja
noreply. O texto que só faz sentido no privado fica num bloco entre ``, que o script remove do Markdown. Assim o README e os artefatos têm uma fonte
só. A alternativa, uma pasta de trabalho no `.gitignore`, vaza com um `git add -f` e tira a versão
do estado do projeto.

O script não faz commit nem push. A publicação chega numa branch `release` do público, e o merge
para a `main`, que é a branch que o marketplace lê, é um pull request do Fabio.

**A contribuição de fora volta ao privado antes da publicação seguinte.** O público aceita pull
request, mas é espelho do privado. Sem guarda, a publicação seguinte apagaria a contribuição (D-3.0-4
e D-3.0-44 no `00-plano.md`).

A guarda funciona assim:

- Cada publicação grava no clone o `.publish-manifest.json`, com o hash de cada arquivo publicado.
  O hash lê CRLF como LF, para o `autocrlf` do checkout não contar como mudança.
- Na publicação seguinte, o script compara o clone com o manifesto. Arquivo que mudou, apareceu
  ou sumiu fora da publicação, e que a saída nova apagaria ou sobrescreveria, é contribuição
  externa. A publicação é recusada, sem apagar nada.
- O `--incoming` gera o patch do que o público recebeu desde o último commit do manifesto. O Fabio
  aplica com `git apply --3way` no privado, revisa e commita. Na rodada seguinte o arquivo já é
  igual ao que sai, e a guarda deixa passar.

O caminho do contribuidor está no `CONTRIBUTING.md`, com o checklist de instrução suspeita: skill,
agente, comando e hook são código que o agente executa.

O CI que vai ao público é o mesmo `guards.yml` do privado. Ele roda com `permissions: contents:
read` e no gatilho `pull_request`, que em PR de fork não recebe segredo. O
`tests/test_public_ci.py` monta a árvore publicada e roda nela cada passo do workflow, como um PR
de fork rodaria. O `build_artefatos --check` pula a fonte que não sai para o público.

O público ganha tag por versão, para quem instala fixar a versão. O script lê a versão do
`plugin.json` e imprime o comando de tag. Quem cria e envia a tag é o Fabio, depois do merge.

### O modo `autonomous` é concedido por script, não por pedido

A 1.0.0 deixa o projeto escolher como é conduzido (`decisions/ADR-003`). O `collaborative` segue
padrão; o `autonomous` só é concedido pelo `scripts/readiness.py`, que confere canônico, PRD, PLAN (plano macro) e
grafo aprovados, nenhuma questão em aberto e a stack no perfil. Agente sem entrada escrita inventa
a entrada, e a prontidão é o portão que impede isso sem chamar modelo.

Os contratos não entram na prontidão: no `autonomous` é a onda de desenho que os produz. Quem
impede a construção de começar sem contrato aprovado é o `consome` da task, conferido pelo
`scripts/wave_graph.py`. FEAT e TEST também ficam de fora, porque o `refine` os escreve no modo
`autonomous`. A pergunta que o agente faria vira linha em `decisions/SUPOSICOES.md`: revisável,
nunca decisão. Dado pessoal, autorização e segredo não se presumem e param em `BLOQUEIO`.

### As ondas saem do grafo, e o estado tem um escritor só

O `/bkhar:plan` grava `outputs/GRAPH-{projeto}.json`: cada task declara `consome`, `produz` e
`arquivos`. As ondas são calculadas, não declaradas: a task vem depois de quem produz o que ela
consome. Duas tasks da mesma onda no mesmo arquivo são recusadas, porque o merge da onda
conflitaria. O teto de 4 tasks simultâneas e o de 4 tentativas são travas provisórias, a medir no
piloto.

O estado vive em `outputs/run/onda-N/T-NNN.json` e só o orquestrador o escreve, pelo
`scripts/run_state.py`, que recusa transição inválida: 5ª tentativa, task não liberada, execução
pausada. A task termina em `passou`, `bloqueada` ou `nao-reproduz`; o último, da task de correção
cujo achado já não existe, libera a cadeia como o `passou`. O motor continua um só (decisão 10 do desenho): o `/bkhar:loop` ganhou o `--wave`, e não
nasceu um `bkhar run`.

### As tasks têm comando próprio, uma por peça, com o RED dentro do loop

O `/bkhar:loop` lia `specs/tasks/TASK-[feature].md`, mas nenhum comando escrevia esse arquivo. A
forma existia na fase 5.3 da skill `bks-sdd`, presa ao workspace dela: outro caminho
(`spec/tasks/`), um arquivo por task e um par Teste e Implementação por peça. Seguido ao pé da
letra, o par faria o loop escrever o RED duas vezes, porque o passo 0 dele já chama o `tester`.

O `/bkhar:tasks` é a porta de entrada dessa forma dentro do repositório. Só roda com o ARCH, a
FEAT e o TEST aprovados, e o `architect` escreve um arquivo por feature, com uma task por peça. Os
IDs `T-NNN` continuam a numeração de `specs/tasks/` e do grafo do plano, porque o ID vira a branch
`task/T-NNN` do `recovery.py`. Cada task carrega os cenários do TEST que o `tester` vai escrever.

O portão precisava de um registro de aprovação que não existia: o `/bkhar:refine` e o
`/bkhar:spec` passaram a gravar `**Status:** Aprovada` na FEAT e no TEST.

Duas alternativas foram descartadas. Alinhar só a skill deixava a regra dependendo de alguém
invocar a `bks-sdd` com o argumento certo, sem portão. Manter o par Teste e Implementação
separava o RED da tentativa que o consome, e o `recovery.py` perderia o portão `red` da task.

### A task se recupera por portão e foto, com trava e retomada humana

Antes, o `developer` não commitava e o primeiro commit da task vinha no `/bkhar:save`. Uma
tentativa ruim ou uma queda do Maestri sujava a árvore com os testes do RED já aprovados, e a task
recomeçava do zero. O `scripts/recovery.py` resolve isso (D-3.0-34 a D-3.0-40 no `00-plano.md`).

A fase é a da task: `spec → red → impl-K → review → integracao`. Cada task tem branch própria,
`task/T-NNN`, aberta no passo 0. No `--wave` esse papel é da `wave/N/T-NNN`. A cadeia
`prd → plan → arch → refine` não entra: cada comando dela já se recupera pelo arquivo aprovado e
commitado.

Portão e tentativa recebem tratamento diferente:

- **Portão** (`spec`, `red`, `review`): é commit na branch da task e passa pelo pre-commit do
  projeto.
- **Tentativa:** é foto fora do histórico, em `refs/bkhar/T-NNN/impl-K`. A foto é um commit de
  árvore montado num índice temporário, para levar também os arquivos novos sem tocar o índice do
  usuário. O placar da tentativa fica no estado.

O estado mora em `.git/bkhar/recovery/T-NNN.json`, fora da árvore, compartilhado entre as
worktrees e intocado pelo reset.

**Trava:** o contador de tentativas só sobe. Na 4ª falha, o `block` grava o
`outputs/BLOQUEIO-T-NNN.md` com o diagnóstico, o placar, as opções de resolução e a seção
`## Retomada`.

**Retomada:** só o usuário destrava. Ele preenche o que mudou e escolhe de onde partir, depois roda
`/bkhar:loop T-NNN --resume`. O ciclo novo zera o contador, e o Dev recebe o texto do usuário com o
placar anterior. A retomada sem informação é recusada. O terceiro bloqueio é terminal e devolve a
task ao `/bkhar:refine`: aí o defeito está na especificação.

**Queda:** o mesmo `--resume` decide pelo estado. Ele volta ao último ponto seguro, e a tentativa
interrompida não conta, porque o teto limita o Dev e não o ambiente. Duas quedas na mesma tentativa
viram bloqueio.

**Integração:** é `merge --no-ff`. A ordem `spec → red → review` fica no histórico como prova do
método, e a task inteira se desfaz com um `revert -m 1`. O squash daria histórico limpo e perderia
essa prova.

O `reset --hard` só roda em `task/*` e `wave/*`, no script e no `secret_guard`. Voltar a um ponto
na branch de trabalho levaria junto o que o usuário commitou nela. O guarda lê o comando por
segmento e acompanha os `cd` anteriores, porque a sessão aberta num diretório pode rodar o `git`
em outro; a remoção recursiva segue a mesma leitura, e `cd .. && rm -rf vizinho` é recusado.

### A métrica recorta o transcript pelas fases da task

A observabilidade da 3.0.0 é arquivo local (D-3.0-1). O `scripts/metrics.py` não pede marcação
manual de fase. Ele junta duas fontes que já existem:

- os eventos do `recovery.py`, cada um com a fase, o estado, o ciclo e a tentativa do momento;
- o transcript da sessão, que tem a hora de cada mensagem.

Cada trecho contínuo de uma fase vira uma janela de tempo. Cada mensagem, notificação de subagente
e pergunta ao usuário entra na janela em que caiu.

A janela tem duração, tokens, custo, tokens por papel, perguntas e resultado. O registro fino vai
para o `outputs/run/metrics/metrics.jsonl`, uma linha por janela, no formato que uma exportação
OpenTelemetry futura consome. A leitura vai para o `METRICAS.md`, com quatro tabelas:

- **por fase:** responde qual fase gasta mais;
- **por classe e fase:** compara o custo do rito de cada classe de risco, entre tasks e projetos;
- **por papel;**
- **onde travou:** bloqueios, ciclos, quedas, fase mais longa e último placar.

O tempo de bloqueio é a espera pelo usuário e entra como fase própria. Retomada de bloqueio conta
como pergunta, ao lado das perguntas da sessão. Mensagem livre do usuário não conta, porque não
distingue resposta de comentário.

A unidade é a task. A sessão sem task já tem a medição do `/bkhar:save`, e misturar as duas
confunde a leitura.

Ficam fora os terminais do Maestri, que têm transcript próprio: medir o `tester` e o `developer`
lá é da validação pós-3.0.0. Em onda, duas tasks podem rodar ao mesmo tempo. A mensagem da sessão
principal nesse intervalo se divide em partes iguais entre as janelas que se sobrepõem.

### O rito segue a classe de risco da peça

Até a 3.2.0, toda task recebia o mesmo rito: RED do `tester`, LOOP-4 com o `developer`, revisão em
painel e sugestões da revisão entrando como escopo da própria task. A `F01` do layan-platform, um
laboratório local sem linha de domínio, mediu o preço disso numa peça de baixo risco:

- 6,6 mil linhas de roteiro de teste contra 1,5 mil de produção, e um roteiro que testava os outros;
- 35% do custo na revisão, com as sugestões reabrindo a task revisada;
- 12 tasks em dez dias sem fechar a feature.

Toda task passa a declarar a classe da peça, e a classe fixa o rito (`decisions/ADR-023`):

| Classe | O que entra | Rito |
|---|---|---|
| `ferramenta` | laboratório, roteiros de banco e de ambiente, compose, CI, scripts internos, documentação | implementação direta, sem arquivo de teste: linter e uma execução registrada no `smoke`; `security` só se a peça tocar segredo ou apagar dado |
| `produto` | blocos de domínio, procedures, BFF (backend for frontend), front | LOOP-4 sem RED antecipado; um revisor |
| `sensivel` | pagamento, saúde, identidade, dado pessoal, autorização | LOOP-4 com RED; painel completo |

Classe ausente vale `produto`, e o estado antigo do `recovery.py`, sem o campo, lê como `produto`.
O `/bkhar:tasks` escreve a classe, e só o usuário a troca.

A classe entra nos três scripts que já decidiam o rito, para a escolha não depender de leitura do
modelo:

- **`recovery.py`:** `begin --class ferramenta` abre a task na fase `smoke`, sem portão `red`. O
  `smoke --cmd` roda o linter e a execução da peça, e o verde vira o commit `smoke(T-NNN)` e
  libera a integração. Portão, tentativa e bloqueio são recusados nessa classe: falha volta ao usuário com o
  placar.
- **`app_map.py route --class`:** monta o painel da classe. Em `produto`, o par `tester` e
  `quality` vira um revisor só; os revisores que o segmento chama continuam, porque a regra de
  injeção do `security` em adapter (`ADR-020`) é sensor de segurança, não custo de rito.
- **`metrics.py`:** cada janela leva a classe, e a fase `smoke` vira `fumaca`.

Sugestão de revisão vira item `fix-N` no backlog, em qualquer classe. Só o bloqueante reabre a
task: era a sugestão que impedia a `T-025` do layan de fechar. Também não existe teste de teste: o
roteiro de teste fica com o linter e com os guardas do kit.

As regras de tamanho e de tempo têm sensor, porque só em texto não seguraram a `F01`
(`decisions/ADR-024`). O `smoke` roda o comando ele mesmo, em vez de aceitar placar declarado, e
interrompe acima de 120 segundos. Até a 3.5.0 ele recusava teste com mais de 1,5 vez as linhas da
peça; a `F01` estava em 4:1. Na 3.6.0 a classe deixou de ter arquivo de teste (`decisions/ADR-030`),
e o `smoke` passou a recusar arquivo de teste novo na task.

O teste leva o nome da peça, nunca o da task. No layan, os roteiros `T-016.sh` a `T-027.sh`
sobreviveram às peças aposentadas e viraram 4 mil linhas de retrabalho. O `smoke` e o portão `red`
recusam arquivo de teste com nome de task, e quem aposenta uma peça apaga o teste dela junto. O
"não existe teste de teste" segue sem sensor próprio; na classe `ferramenta`, a recusa de arquivo
de teste novo o cobre.

Duas alternativas foram descartadas. Manter o rito uniforme faz o custo crescer com o número de
peças, não com o risco delas. Decidir o rito caso a caso, sem classe declarada, transforma cada task
em negociação, e a escolha some do registro.

### O TEST prova regra de negócio, e o RED antecipado é da classe sensível

Os cenários de teste existiam para validar o negócio. Cinco camadas os incharam, cada uma com motivo
próprio:

- a persona do `tester`, que caçava a borda que ninguém pediu;
- o caso de injeção em toda FEAT com texto livre;
- a documentação como cenário;
- o `LEARNINGS.md` gerando teste a cada defeito;
- o RED escrito antes do código por um agente que não vê a implementação.

O `TEST-laboratorio-local.md` do layan chegou a 25 cenários principais, e 11 dos 12 casos do
`LEARNINGS.md` de lá são defeitos do aparato de teste.

O TEST agora tem um cenário por critério de aceite de negócio, as bordas que a FEAT nomeia e um caso
simples por dependência externa parada ou quebrada, que vale em todo projeto
(`decisions/ADR-025`). Documentação volta à definição de pronto. O caso de injeção fica onde texto
livre chega a SQL por um adapter. O `LEARNINGS.md` informa e não gera teste.

O RED antecipado ficou só na classe `sensivel`. Ali, o teste escrito por outro agente antes do
código é a prova independente que paga o custo. Na classe `produto`, o agente imaginava a interface
antes de ela existir, e o resto do fluxo tratava a invenção como especificação: era a fonte mais
provável das alucinações. O `developer` escreve código e testes na mesma tentativa, e o G3 é
auditado pelo Gerente e pelo revisor. O `recovery.py` abre a task `produto` direto na
implementação, com o ponto de partida como portão `red`, para o bloqueio voltar ao início. A foto
aprovada recusa teste com nome de task. Não há meta de cobertura em nenhuma classe: quem julga é o
quality gate do SonarQube no pipeline (seção seguinte).

### O teste cobre o que o projeto entrega, e a régua é o quality gate do SonarQube

No layan-platform, só 28% das 5.116 linhas de teste provavam comportamento da aplicação. O resto
eram roteiros de laboratório em shell, scanners de regra de arquitetura escritos à mão, varredura de
segredo em appsettings, pin de versão de pacote e o `CommentBudgetTests`. Boa parte repetia guarda
que já existia: o `comment_budget` e o `secret_guard` rodam no pre-commit e no CI, e o SonarQube já
mede segredo e manutenibilidade.

O projeto de testes passa a servir só ao código entregue: API, serviço, worker e componente
(`decisions/ADR-030`).

- **Unitário por regra de negócio:** um teste por cenário do `TEST-*.md`.
- **Integração só em adapter de banco ou de fila**, com Testcontainers.
- **Arquitetura num arquivo fixo:** o teste de camadas da stack é copiado como está, sem caso
  acrescentado por decisão do projeto e sem scanner próprio. O que ele não alcança fica com a
  revisão, e a rubrica do `quality` tem a linha `COD-21` para recusar o teste de processo.
- **Regra de processo fica no guarda:** documentação na definição de pronto, comentário no
  `comment_budget`, segredo no `secret_guard`, versão no restore do pipeline.

A régua deixou de ser um número escrito na skill. A meta de 90% empurrava teste de linha em vez de
teste de regra, e na classe `sensivel` era a única exigência objetiva de cobertura. Agora o loop
fecha com build limpo, testes verdes e a cobertura gerada em OpenCover. O quality gate do SonarQube,
no pipeline do pull request e com `sonar.qualitygate.wait=true`, julga a cobertura do código novo,
a duplicação, a manutenibilidade e se há vulnerabilidade ou hotspot aberto.

Duas alternativas foram descartadas. Rodar o SonarQube dentro do loop faria cada tentativa pagar
a análise, e o servidor e o token são do pipeline. Manter um limiar no `.csproj` criaria um segundo
número divergindo do gate. O job do SonarQube não é instalado pelo `install_guards`, porque chave,
servidor e gate são de cada organização.

Na reescrita apareceu um defeito antigo: a `bks-tests` mandava gravar as exclusões no
`sonar-project.properties`, que o SonarScanner for .NET não lê. As exclusões passaram para o passo
`begin` do scanner.

### O rigor do projeto limita a classe da task, e nunca a eleva

O eixo `rigor` tem três níveis: `poc`, `mvp` e `completo`, este o padrão; `producao` é lido como
`completo`. Antes, nenhum comando lia o eixo. Agora ele entra numa tabela só, em `scripts/risk.py`:
em `poc`, a task `produto` roda como `ferramenta` e a `sensivel` como `produto`; em `mvp` e
`completo`, vale a classe declarada (`decisions/ADR-026`). O `recovery.py` e o `app_map.py route`
consultam a tabela, e o estado da task grava a classe declarada, o rigor e a classe efetiva.

Rigor e classe não viraram dois eixos independentes porque a combinação `poc` + `sensivel` ficaria
sem resposta. O teto resolve: o rigor diz quanto o projeto aceita gastar, a classe diz quanto a
peça exige, e vale o menor.

As duas rodadas usam o mesmo motor. A primeira roda em `mvp` e registra o que saltou em
`outputs/SALTOS.md`, no formato `fix-N` do backlog. O `scripts/rigor.py promote` sobe para
`completo`, valida o arquivo e entrega os saltos ao `/bkhar:tasks --backlog`. O `promote` só sobe
de nível.

### O perfil `agent` escolhe o motor pelo eixo `agent_runtime`

Agente de IA (inteligência artificial) tem ficha, ferramentas e limites que o `backend` não
pergunta, e o comportamento se prova por eval, não por teste unitário de texto. O perfil `agent`
trata o eval como cenário do TEST e escolhe o motor num eixo próprio: `n8n`, `langgraph-ts`,
`langgraph-py` ou `claude-agent-sdk` (`decisions/ADR-027`). Um perfil por motor repetiria fases e
régua em quatro arquivos; o eixo guarda só o que muda.

### O projeto pode nascer de uma pasta de contexto, e o canônico lê o `docs/input/` inteiro

O `/bkhar:new-project --from <pasta>` parte do material que já existe em `.md`, `.htm`, `.html` e
`.pdf` (`decisions/ADR-029`). A parte sem modelo é do `scripts/context_intake.py`: inventário com
custo estimado, texto do HTML sem marcação, nome conferido contra `repos/*/` e cópia para
`docs/input/` e `docs/design/`. O modelo lê e preenche a definição do projeto (perfil, categoria,
stack, rigor) com a fonte de cada item, sugere nome só quando falta e grava as lacunas do contexto
em `docs/input/LACUNAS.md`, como pauta. O `/bkhar:canonize` pode rodar em seguida, da raiz do
vault, e o projeto nasce com o `CONTEXT.md`. Copiar e não mover deixa refazer a criação; o PDF não
é extraído no script porque a biblioteca padrão não o lê e o modelo já lê.
O material de contexto é de fora e não é confiável. O inventário ignora link simbólico e junção,
porque um atalho na pasta levaria arquivo de fora (uma chave, por exemplo) para o projeto. A
extração do HTML descarta o texto oculto (`display:none`, `hidden`, `aria-hidden`, `<template>`),
onde caberia instrução escondida para o modelo, e conta os trechos descartados. O `text` entrega
entre marcadores de material não confiável, com um nonce por execução para o material não forjar o
fechamento, e os dois comandos mandam relatar instrução encontrada, nunca segui-la.
Na 3.7.0, o inventário passou a ignorar arquivo de instrução de agente (`CLAUDE.md`, `AGENTS.md`,
`SKILL.md` e afins) e pasta com ponto. Copiado para `docs/input/`, um `CLAUDE.md` da origem seria
carregado pelo Claude Code como instrução sempre que se lesse um arquivo daquela pasta. A saída do
script passou a ser UTF-8, porque o console do Windows em cp1252 trocava o acento do nome do
arquivo e o modelo não conseguia repeti-lo no `--map`.

O filtro de texto oculto é reforço, não fronteira: não resolve seletor de folha de estilo nem
reproduz o navegador inteiro. Quando a folha tem regra de ocultação, ele avisa que pode haver texto
oculto. A fronteira é a regra de tratar o material como dado, com o usuário revendo o que se relata.

O `/bkhar:canonize` lia só quatro subpastas, e as notas do `/bkhar:note` e as histórias do legado
nunca chegavam ao canônico. Agora ele lê o `docs/input/` inteiro, e a suíte estrutural recusa
subpasta citada no kit que ele não nomeie, para a lista não voltar a derivar.
O inventário do canonize parte da raiz do projeto (`{projeto}/docs/input` e `{projeto}/docs/design`),
porque, rodado da raiz do vault no item 7 do `--from`, o caminho relativo apontava para o `docs/`
do vault.

### O rito consulta o segundo cérebro antes de perguntar

Os ritos perguntavam ao usuário o que o vault já respondia. No bks-commerce, pelo menos 6 das 29
perguntas da entrevista tinham resposta no `profile.md`, na wiki ou num projeto irmão. O
run-trainer perguntou de novo o que o poc-treino-harness tinha decidido no mesmo domínio. E o
`/bkhar:canonize` era proibido de ler o `brain/`. A espera entre uma rodada e outra foi a maior
causa de atraso medida nos projetos (`docs/planejamento/4.0.0/00-linha-de-base.md`).

Agora todo rito que pergunta segue o protocolo `skills/bks-team/references/recall-antes-de-perguntar.md`
(`decisions/ADR-033`). Ele vale para o `new-project`, o `canonize`, o `refine`, o `spec` e o PRD
da `bks-sdd`. O `scripts/recall.py` procura a dúvida nesta ordem: o material do projeto, o
`brain/`, o `profile.md`, a wiki e o repertório do vault, os ADRs e casos dos irmãos e as skills.
O que tem fonte vira suposição registrada, com o caminho, a linha, se é reversível e um cenário. A
pergunta fica para o que não tem fonte e é irreversível, até cinco por rodada.

O script não usa modelo. Ele quebra cada arquivo em blocos (parágrafo, item de lista, linha de
tabela), com o título do documento e da seção junto, e pesa cada termo pela raridade no corpo
inteiro. O bloco entra quando cobre pelo menos 30% do peso da consulta, e o resultado se ordena pela
cobertura e, no empate, pela ordem das fontes. A busca é léxica, então acha candidatos e não sabe se
o trecho responde. Por isso o protocolo manda o rito julgar cada trecho e buscar pelos termos-chave,
não pela pergunta inteira. Nas 18 perguntas de preparação do bks-commerce, o lote acusou 13 com
candidato, mas só 4 tinham resposta de fato e 2 tinham precedente útil.

Três escolhas protegem o que sai de um projeto para outro:

- **Irmãos só da mesma categoria e das categorias completas** (`backside`, `private`), as mesmas que
  o `harvest.py` indexa por inteiro. A categoria de cliente (`w3`) só aparece para projeto dela, o
  arquivo morto (`old`) não aparece, e o projeto que o harvest indexa só como conceito (o
  nquantic) não é irmão de ninguém, nem dentro da categoria dele. A página que o `/bkhar:library`
  exportou para a `knowledge/` segue a mesma regra, pela origem `repos/<categoria>/<projeto>` do
  frontmatter; página exportada sem origem que se confira fica fora.
- **Trecho de irmão ou do vault com termo da lista de bloqueio do harvest, ou com dado sensível, é
  suprimido.** O termo é procurado no caminho e no texto, com caixa e espaço normalizados dos dois lados, e o
  script conta quantos suprimiu. A categoria e o nome do projeto também se comparam sem caixa. Lista
  de bloqueio que existe e não se lê tira o vault e os irmãos da busca, com aviso: sem o filtro, a
  busca não segue.
- **A leitura não sai da raiz.** Cada arquivo tem o caminho real conferido contra o caminho real do
  projeto, do vault ou do kit, e link ou junção num diretório do meio não leva para fora.
- **A saída de texto vem entre os marcadores com nonce do `context_intake.py`,** e marcador escrito
  dentro de um trecho é neutralizado. O JSON leva o mesmo aviso. O vault e os irmãos são material
  de terceiros para o rito, e instrução achada num trecho é relatada, nunca seguida. O caminho sai
  sempre relativo ao projeto, ao vault ou ao kit.

O `canonize` deixa de proibir o `brain/`. A guarda contra síntese de segunda mão continua: a
suposição cita a fonte original, e trecho de log ou de índice que aponta para outro arquivo manda
abrir o arquivo apontado.

### Um documento de partida, aprovado uma vez, no lugar da cadeia de quatro

Projeto novo passava por CONTEXT, PRD, PLAN e ARCH, cada um com a sua aprovação, antes da primeira
FEAT. Eram de 7 a 8 portões humanos até o primeiro código, e o icook está parado há 4 meses entre o
CONTEXT e o PRD. Agora o `/bkhar:shape` grava um documento só, o `docs/BRIEF.md`, aprovado uma vez
(`decisions/ADR-034`). Ele traz o contexto, o escopo com critérios de aceite, as fases com a fatia
vertical primeiro, a arquitetura em uma página, as suposições e as perguntas.

O BRIEF (documento de partida) foi feito para ser lido sem abrir outro arquivo. Cada suposição tem fonte, diz se é
reversível e traz um cenário do próprio projeto. Cada pergunta mostra as opções dentro de um caso
concreto e fecha com a recomendação. Suposição irreversível sem fonte não entra: vira pergunta, e
são no máximo cinco.

O BRIEF aprovado é portão do `refine`, do `spec`, do `tasks` e da prontidão do modo autônomo, no
lugar do PRD, do PLAN e do ARCH. Os três e o `canonize` ficaram opcionais, e projeto sem BRIEF segue
a cadeia antiga. O `canonize` entra antes do `shape` em três casos:

- material acima de 80 mil tokens. Os projetos do vault se separam entre 52 mil e 97 mil, sem nenhum
  no meio;
- documentação de legado;
- fontes que se contradizem e que a consulta não resolve.

A defasagem é por versão, não por data. O BRIEF registra a versão do CONTEXT que leu
(`fonte_contexto`) e o último ADR (`adr_ate`). CONTEXT novo ou ADR novo deixam o BRIEF defasado, e o
`save` e o `brain` avisam. O `/bkhar:shape --update` relê só a diferença: a seção "O que mudou
desde" do CONTEXT e os ADRs acima do registrado. Data de arquivo muda com checkout e cópia, e por
isso não serve de sinal.

O `scripts/brief.py` confere sem modelo: a estrutura (`check`), a aprovação, que recusa pergunta sem
decisão (`approve`), a defasagem (`stale`) e quando sugerir o canonize (`deep`). No `check`, a
linha `Decisão:` vazia não é falha: o rascunho circula com a pergunta aberta, e quem cobra é o
`approve`.

A primeira prova, nos BRIEFs do bks-commerce e do run-trainer, mostrou o que faltava, e o rito
passou a cobrir:

- **Projeto em andamento.** O `shape` lê PRD, plano, arquitetura e `STATUS.md`. A fase entregue mantém
  a numeração e começa por `Entregue em AAAA-MM-DD:`, e a fatia vertical é a primeira fase ainda
  por construir.
- **O que o `check` confere a mais.** Cada pergunta tem duas opções e a linha `Decisão:`. Cada fase
  cita critério de aceite (CA) que existe. O `adr_ate` e a `fonte_contexto` não passam do que o projeto tem.
- **O formato do BRIEF no guarda de escrita.** Os ids `S1` e `P1`, a palavra BRIEF e a fonte
  `decisions/ADR-NNN.md:linha` são o formato pedido pelo rito, e o guarda deixa de acusá-los só no
  `docs/BRIEF.md`.
- **A fala do autor como fonte,** citada como `[autor, AAAA-MM-DD]`.
- **A prioridade das perguntas.** Com mais de cinco, entram as que travam a próxima fase.

### A feature sai de uma vez, num arquivo, e a primeira é o esqueleto

Com o BRIEF aprovado, cada feature passava por mais três aprovações: a FEAT, o TEST e as tasks, cada
um num arquivo. A separação deixou passar dois defeitos medidos na 4.0.0. No layan-platform, cinco
tasks entregaram peça que nenhuma outra usava. E havia cenário de teste sem critério de aceite de
origem, provando o que ninguém pediu.

Agora o `/bkhar:feature` grava a FEAT, os cenários e as tasks em `specs/features/<nome>.md`, com um
portão (`decisions/ADR-035`). Com tudo no mesmo arquivo, o `scripts/feature.py` confere as ligações
que três arquivos escondiam:

- **cenário com critério de origem.** Todo cenário diz o critério que prova, e todo critério tem
  cenário. A borda diz a regra, o critério ou a dependência de onde veio;
- **peça com consumidor.** Toda task diz em `Consumida por` a task que a usa, nesta feature ou numa
  anterior, ou o cenário que a prova de ponta a ponta. Peça sem consumidor não entra;
- **a primeira feature é o esqueleto,** o caminho mais curto que anda por todas as camadas da
  arquitetura do BRIEF;
- **o critério e a fase existem no BRIEF.**

O `refine`, o `spec` e o `tasks` viraram apelidos do `/bkhar:feature` em projeto com BRIEF, e o
`/bkhar:loop` lê a task da seção `## Tasks` da feature. Projeto sem BRIEF segue a cadeia antiga sem
mudança. A `bks-sdd` do harness deixou de ter fluxo próprio: é o guia de forma que o `shape` e o
`feature` leem.

### A onda roda nos dois modos, e todo consumo tem papel

Nas 30 tasks do layan-platform, nenhuma janela de execução se sobrepôs a outra. A onda só existia
no `autonomous`, e chegar lá pedia a cadeia inteira aprovada. Agora o `/bkhar:loop --wave next` roda
nos dois modos (`decisions/ADR-038`). No `collaborative`, o usuário decide em três portões por onda:
o início, o RED das tasks sensíveis, confirmado uma vez para a onda inteira, e o fim, com a suíte e
a revisão. O `autonomous` só tira a espera entre eles.

Sem `outputs/GRAPH-{projeto}.json`, o `scripts/wave_graph.py` monta o grafo da tabela de tasks das
features aprovadas: a dependência vem da coluna "Depende de" e os arquivos vêm da lista "Arquivos:"
de cada task. Duas tasks da mesma onda no mesmo arquivo seguem recusadas.

O mesmo projeto tinha 22,7 milhões de tokens sem papel. A notificação de subagente aparece até quatro
vezes no transcript, o agente retomado notifica com outro `tool-use-id`, e o valor da notificação é
acumulado. Agora:

- cada notificação conta uma vez, pela diferença sobre a anterior do mesmo agente;
- o papel sai da chamada ou do `subagents/agent-<id>.meta.json` de qualquer sessão do projeto;
- a sessão principal é o `manager`;
- o subagente que cita a task na descrição fica na janela dela, e sem citação o consumo se divide
  entre as janelas abertas.

O `METRICAS.md` mostra na seção "Paralelo" quantas tasks tiveram janela sobreposta e o maior número
delas rodando ao mesmo tempo.

### O legado vira história e FEAT como está, como entrada do canônico

O `legacy-docs` passou a fechar com histórias de usuário e FEATs com sufixo `-ATUAL`, em
`docs/input/legado/` (`decisions/ADR-028`). Elas ficam em `docs/input/` e não em `specs/`, porque
descrevem o sistema de hoje, defeitos incluídos, e `specs/` é o lugar do sistema novo. O
`/bkhar:canonize` as consolida, e no `reengineering` a diferença entre a FEAT atual e a nova é o que
a reescrita muda.

### Numa linha paralela, só a raiz escreve os compartilhados

Um projeto com várias frentes abre uma sessão por frente. Duas sessões no mesmo checkout se
sobrescrevem, e duas branches que escrevem `STATUS.md`, `JOURNAL.md`, ADR e canônicos geram merge
de reconciliação de texto. O mecanismo nasceu no nquantic e veio no porte da 3.7.0
(`decisions/ADR-031`): a raiz, que é o checkout principal, é a única escritora dos compartilhados.
Cada frente é uma linha, branch `lane/<nome>` num worktree em `.claude/worktrees/<nome>`, e o que
ela mudaria num compartilhado vai para o pacote `docs/lanes/<nome>/DELIVERY.md`.

O `scripts/lanes.py` faz a parte sem modelo, e o `/bkhar:lane` é o único comando, nos dois lados:

- **estado** em `<git-common-dir>/bks-lanes/`, fora do versionamento e visível de todo worktree;
  as travas são diretórios criados com `mkdir`, que é atômico;
- **ciclo da entrega:** `deliver` põe a linha na fila; na vez dela, `prepare` pega a trava de
  entrega e traz a raiz; a raiz roda `receive`, aplica o pacote, commita e roda `received`; a linha
  roda `confirm`, que prova pelo `merge-base --is-ancestor` que o trabalho está na raiz e solta a
  trava;
- **reservas** `file`, `series` e `claim`, para duas linhas não pegarem o mesmo número;
- **trava de recurso** nomeada, com os objetos que cada linha troca.

O que é do projeto vive no bloco `lanes` do `.bks-profile.json`: a branch da raiz, os padrões de
compartilhado, as reservas, os recursos e o checkout parcial. Os padrões de compartilhado já vêm
com `STATUS.md`, `JOURNAL.md`, `CLAUDE.md`, `WORKFLOW.md`, `README.md`, `LEARNINGS.md`,
`decisions/**`, `docs/BRIEF.md`, `docs/CONTEXT.md`, `docs/ARCHITECTURE.md`, `docs/PRD-*.md`,
`docs/AGENTE-*.md` e `docs/canonical/**`. Na 3.4.1, o `/bkhar:save` parava numa linha. Agora grava no
pacote: o parágrafo do STATUS, a entrada do JOURNAL e as decisões vão para as seções do
`DELIVERY.md`.

Linha é o worktree em `.claude/worktrees/` ou numa branch `lane/` ou `linha/`. Um worktree qualquer
não basta, porque a versão do kit e a task do `/bkhar:loop` também usam worktree e escrevem o
próprio registro. Ponteiro de submódulo nunca conta como compartilhado: o que vale ali é o commit
publicado, que o `deliver` e o `prepare` conferem.

Duas alternativas foram descartadas. Um núcleo genérico com gancho de script por projeto faria cada
projeto reescrever reservas e compartilhados. Dois comandos, um por lado, só dobrariam o texto,
porque o script já sabe o papel da sessão.

### O painel escreve só na inbox

O painel (`scripts/dashboard.py`) é Python stdlib, escuta só em `127.0.0.1` e recusa `Host` e
`Origin` de fora, contra DNS rebinding. Ele lê o estado, os transcripts do projeto (o consumo por
modelo, agente e dia vem de `subagents/agent-*.jsonl` e do `meta.json` de cada subagente) e o
perfil. A interação vira pedido em `outputs/run/inbox/`, de tipos fechados, que o orquestrador
aplica entre tentativas e entre tasks (`decisions/ADR-004`). Subagente em execução não recebe
mensagem de fora; a inbox respeita isso em vez de fingir controle em tempo real.

O modelo de cada papel vem do frontmatter do agente. O mapa `models` do `.bks-profile.json`
sobrescreve por projeto, e o Gerente passa o parâmetro `model` em cada chamada. Assim o padrão
fica no kit e a exceção, no projeto que a pediu.

### O aprendizado volta como candidato, e só o usuário promove

Correção do usuário vira proposta em `inbox/proposals/` pelo `scripts/learning.py`; o
`/bkhar:save` a leva ao vault com filtro de dado pessoal e segredo; o `/bkhar:retro` promove a
regra do projeto (`brain/engineering/regras/`), do vault (`workbench/regras/`) ou do kit (à espera
de eval). Captura gravada direto como regra está recusada pelo mesmo motivo da 0.10.0: suspeita
vira fato e o agente passa a citá-la.

O `/bkhar:harvest` consolida as decisões de `repos/` em `knowledge/wiki/experiencia/`. O índice é
script, incremental e sem modelo; a consolidação por tema usa modelo e passa pela lista de
bloqueio. Do `nquantic`, o índice guarda só tema e data, com a chave em hash para o nome do arquivo
não vazar.

O kit fica fora do `repos/` do vault, e até a 3.0.0 o harvest não o lia. O aviso de harvest pendente
do kit sumia sem nenhuma decisão dele ter sido indexada. O índice agora inclui o próprio kit, na
categoria `kit`, apontado como `kit/bks-harness/...`.

A proposta promovida ao kit também parava em `para-eval`, sem caminho até a skill. O
`learning.py apply` fecha o ciclo, com a skill escolhida pelo usuário no `/bkhar:retro`:

- acrescenta a regra à seção `## Histórico de regras` do `SKILL.md`, com a proposta de origem e a
  evidência;
- arquiva a proposta como `aplicada`, com `eval: pendente`.

A medida do delta continua exigida. Sem delta, a regra sai do guia e do histórico.

### A experiência volta ao vault com evidência, e a próxima consulta a cita

Até a 4.0.0, nenhuma experiência de projeto voltou ao vault e foi citada depois. O `learning.py`
não tinha tipo para o que funcionou, para a ideia que se firmou nem para a decisão que caiu. O que
o `/bkhar:retro` levava ao vault parava em `workbench/regras/`, que o harvest não lê. Agora o ciclo
fecha em cinco passos (`decisions/ADR-036`):

1. **o projeto propõe** `sucesso`, `caso`, `conceito` ou `revertida`, cada um com a evidência que o
   prova: commit e teste, causa e correção, o arquivo onde a ideia vale, o ADR que caiu. O
   `/bkhar:save` levanta pelo `learning.py suggest` o que o projeto já registrou;
2. **o usuário promove** no `/bkhar:retro`, e a experiência vai para
   `knowledge/wiki/experiencia/_promovidas/`;
3. **o harvest consolida** a promovida na página do tema, nas seções Funcionou, Casos, Conceitos e
   Evitar, com a origem em cada linha. O `harvest.py pending` e o `consolidated` garantem que nada
   fique de fora ou entre duas vezes;
4. **o próximo projeto consulta:** o `recall.py` lê as páginas na camada `experiencia`, antes do
   resto do conhecimento;
5. **o caso que desmente vira ressalva** na linha que ele contradiz, e a consulta seguinte marca o
   trecho `com ressalva`. A linha não some, porque o caso novo quase sempre desmente uma parte.

Só sai do projeto, para o vault ou para o kit, o que vem do próprio kit ou das categorias inteiras
(`backside`, `private`). O `harvest.project_gate` é a regra única, usada pela promoção ao vault e ao
kit, pela exportação de propostas e pelo `library.export`. O kit pede o mesmo portão que o vault
porque o `apply` grava a regra no `SKILL.md`, que é publicado: termo de projeto de cliente chegaria
ao repositório público. Por isso a promoção ao kit grava a `categoria_origem`, e o `apply` só
aceita proposta da caixa de entrada do kit com categoria que sai do projeto. O campo só confere: a
categoria vem do vault, pela pasta do projeto em `repos/`, e nome ambíguo entre categorias recusa. O `old` é arquivo morto e não conta em lugar nenhum, nem no índice do
harvest. A lista de bloqueio também tem um leitor só, o `harvest.blocklist`, com caixa, forma
Unicode e espaço normalizados, e lista que existe e não se lê recusa em vez de liberar. Pasta sem `repos/` não é vault: o filtro
recusa em vez de seguir sem lista.

### O harness fica congelado enquanto uma onda roda

O plugin é lido direto do disco deste repositório, sem cópia em cache. Editar o harness ou trocar a
branch dele com uma onda em curso num projeto faria a segunda metade das tasks rodar regras
diferentes da primeira, e o relatório da onda misturaria as duas versões. O `run_state.py init`
grava em `outputs/run/run.json` a impressão do harness: o commit e o hash da mudança local
rastreada. O `start` recusa task nova quando a impressão mudou, e o `show` avisa. A impressão só se
renova num `init` sem task em curso, que é o começo da onda seguinte. A guarda não impede editar
o harness; impede que a mudança entre no meio de uma onda.

Todo script e todo guarda chama o git pelo `hooks/scripts/_gitexe.py`, que o procura só nas
entradas absolutas do PATH, fora da pasta atual e do repositório em que vai operar. No Windows, a
busca padrão olha primeiro a pasta de onde o processo foi chamado, e um `git.exe` plantado no
projeto rodaria no lugar do git. O módulo fica em `hooks/scripts/` porque os guardas são copiados
para `.bkhar/guards/` nos projetos, onde `scripts/` não existe; o `install_guards.py` o copia junto.
O `test_gitexe.py` recusa chamada com o nome solto em `scripts/` e em `hooks/scripts/`.

### O projeto tem nove pastas, e o git guarda o que ficou para trás

O esqueleto criava 25 pastas, a maioria com só o marcador de pasta vazia, e achar o que estava
decidido passava por `docs/canonical/`, `docs/library/`, `outputs/` e `decisions/`. Desde o BRIEF,
a pasta `canonical` dizia o contrário do que guardava. A estrutura agora é a do `decisions/ADR-037`:
`docs/` com `BRIEF.md`, `ARCHITECTURE.md`, `CONTEXT.md` (quando o canonize roda), `input/` e
`design/`; `decisions/`, `specs/features/`, `brain/`, `app/` e `outputs/`. Subpasta nasce quando o
material pede, não no esqueleto.

Não há pasta de histórico. Canonize, PRD, plano e arquitetura sobrescrevem a versão anterior e
sobem o número no frontmatter. Cópia na árvore é lida pela busca, pelo canonize e pelo agente como
se valesse, e o git já guarda tudo. O que é gerado fica em `outputs/`: o catálogo e o dashboard da
biblioteca passaram para `outputs/library/`. Os modelos de arquitetura, que são aprovados à mão,
seguem em `docs/library/architecture/`.

Os scripts leem os dois lugares do CONTEXT, `docs/CONTEXT.md` primeiro e `docs/canonical/` depois,
porque os projetos migram um por vez e o plugin é o mesmo para todos. O PRD vale do mesmo jeito em
`docs/` ou no lugar antigo. A leitura dupla sai quando o último projeto passar pelo `migrate --to 4`.

O `scripts/migrate4.py` faz a migração em dois tempos. O `plan` só lê e lista o que move e o que
remove. O `apply` põe a tag `antes-da-4` no commit atual antes de mexer, e por isso recusa com
mudança rastreada pendente ou com arquivo não rastreado numa pasta que sai: esse arquivo não estaria
na tag. PRD, PLAN e ARCH só saem com o BRIEF aprovado, que os absorve; sem ele, o PRD vai para
`docs/` e os outros ficam. ADR, spec entregue e registro do canonize ficam sempre. Rodar de novo
num projeto migrado não faz nada.

### Texto de terceiro entra como lente, não como skill

Os 20 blocos da system-design-skills (MIT) vivem em `skills/bks-arch/third-party/`, como a
`bks-writing` fez antes. Instalados, trariam um orquestrador e um agente concorrendo com o Gerente e
o `architect`. O mapa `references/lentes-system-design.md` liga cada lente do grafo aos blocos que o
`architect` lê, e as premissas do kit prevalecem sobre a recomendação do bloco. A taste-skill fica no
escopo do usuário, fora do kit: o `frontend-design` a usa quando ela existe e segue sem ela.

### A arquitetura é portão, e o modelo sabe quando ficou para trás

Até a 1.0.0, o `/bkhar:arch` documentava depois da spec, sem `status`, e nada o exigia. A
arquitetura passou a ser portão nos dois modos (`decisions/ADR-005`): `prd → plan → arch (aprovado)
→ refine/spec`. O índice `docs/library/architecture/ARCH-{projeto}.md` aponta para um modelo por
arquivo em `models/`, porque cada modelo é aprovado, versionado e marcado como defasado sozinho. A
aprovação é sempre do usuário; no `autonomous`, a prontidão ganhou o nível Arquitetura e toda task de
`desenho` do grafo consome o ARCH, recusada pelo `wave_graph.py` quando não consome.

A defasagem é calculada pelo `scripts/library.py stale`, sem modelo: um documento da arquitetura
está defasado quando uma de suas `fontes` (padrão: ADRs e contratos) tem data posterior ao
`atualizado` dele, ou quando o PLAN passou da versão citada no `baseado_em`. A data vem do
frontmatter, não do arquivo: o checkout do git reescreve a data de modificação. O aviso aparece no
`/bkhar:save`, no `/bkhar:brain` e no fim de cada onda, e não bloqueia; quem bloqueia é a prontidão.

### A biblioteca cataloga por referência

O catálogo `outputs/library/LIBRARY.md` e o dashboard `outputs/library/index.html` são gerados pelo
`scripts/library.py` e versionados, como o HTML do Atlas. Os artefatos ficam onde já estavam: o
`readiness.py`, o grafo, os ritos e os perfis dependem desses caminhos, e mover tudo para dentro da
biblioteca trocaria um lugar de consulta por uma migração. O HTML é determinístico, sem data de
geração, para o `--check` acusar defasagem. O Mermaid vem do jsdelivr com versão fixa; sem rede, o
diagrama aparece como código, e a página continua legível.

A exportação para `knowledge/wiki/projetos/{projeto}/` do vault só roda por comando, porque
escrever no vault é publicar para fora do repositório. Ela reusa o filtro do harvest (lista de
bloqueio e dado sensível) e recusa a exportação inteira com um achado: meia exportação deixa no
vault uma biblioteca que parece completa e não é. O destino tem um `_export.json`, e a página que
saiu do catálogo sai do vault.

### O provedor troca o endereço, não o cliente

DeepSeek e OpenRouter entram pelo lançador `bkhar`, não por adapter próprio (`decisions/ADR-006`).
O motor continua sendo o Claude Code. Os dois provedores oferecem endereço compatível com a
API (interface de programação) da Anthropic, e o Claude Code resolve cada rótulo de modelo por
variável de ambiente. Por isso os arquivos em `agents/` seguem declarando `opus`, `sonnet` ou
`haiku`, e o provedor decide quem responde por cada rótulo.

`providers/` guarda só a definição de cada provedor: endereço, nomes das variáveis e mapa padrão por
rótulo, no formato `version: 1`. A chave e o provedor ativo ficam fora do repositório, porque a
definição é ferramenta e a chave é da máquina. O provedor `claude` tem `env` nulo. Assim o `claude`
direto e o lançador com `claude` ativo rodam com o mesmo ambiente. O campo opcional `env.clear`
lista as variáveis que o lançador deixa vazias no filho; ausente, vale lista vazia. Todo provedor
que pede chave traz `ANTHROPIC_API_KEY` ali. Herdada do shell, ela iria ao endereço de terceiro.

O mapa é por rótulo, não por agente: todos os agentes de um rótulo seguem juntos. O OpenRouter usa
um modelo só para os três rótulos nesta versão. Ollama saiu do escopo por decisão do desenho
da 1.1.0. O `--context` do `bks-sdd` ficou como recurso manual, porque não roda ferramentas nem o
LOOP-4.

### O lançador monta o ambiente e entrega o terminal ao claude

O `bkhar` (`scripts/bkhar.py`) lê o provedor ativo em `~/.bkhar/providers.json`, decifra a chave no
`keyvault` e monta o ambiente do filho a partir da definição em `providers/`. Em seguida inicia o
`claude` com esse ambiente e repassa os argumentos depois de `--`. Sem arquivo de configuração, o
provedor é `claude` e nada muda em relação ao `claude` direto. A chave é cifrada com AES-256-GCM
(cifra autenticada); a chave mestra fica no cofre do sistema operacional, via `keyring`. Dependência ausente faz o `bkhar` recusar qualquer comando, com o nome do pacote que falta; o `claude` direto não é afetado.

O Ctrl+C vai para o `claude`, que decide o que fazer com ele. O lançador ignora a interrupção
enquanto espera o filho e devolve o código de saída dele, sem traceback.

Risco aceito: o `claude` filho repassa o ambiente aos processos que inicia: ferramenta Bash, hooks
e servidores MCP (Model Context Protocol). Esses processos enxergam o `ANTHROPIC_AUTH_TOKEN` em
claro. A cifra protege a chave em disco, não dentro da sessão (`decisions/ADR-006`).

### A skill de design system existe ao lado da taste-skill

A `bks-design-system` escreve e mantém o `DESIGN.md` do projeto (formato Google Labs, validado pelo
`@google/design.md`). Existe porque a marca precisa de uma fonte única que serve ao app web, ao PWA
(aplicação web instalável), ao mobile e aos slides. A taste-skill continua dona da direção de arte
de páginas públicas. Quando há `DESIGN.md`, ela roda com `--keep palette,type`: a marca vem do
arquivo e a skill decide só composição e ritmo. A `frontend-design` lê o `DESIGN.md` antes de gerar
interface. O `DESIGN.md` da Backside vive em `skills/bks-design-system/assets/backside/`.

### O Maestri é a camada visual, e o Gerente continua no comando

Na 3.0.0, cada papel da equipe roda num terminal do Maestri com role, e o Gerente fala com eles por
`maestri ask`. Fora do Maestri, o mesmo protocolo despacha por subagentes, como até a 1.1.0: o
harness não depende do aplicativo para funcionar. O Maestro Mode não é usado, os terminais nascem de
uma partitura salva pelo usuário, e a nota de status do canvas espelha o `STATUS.md`, sem virar uma
segunda memória (`decisions/ADR-008`).

A troca custa o que o subagente dava de graça: contexto novo a cada chamada, ferramentas restritas
por papel e retorno completo ao Gerente. Cada uma tem compensação a provar no piloto, e o `ADR-008`
as lista. Histórico em banco, consumo por agente e perfis de acesso, que a 2.0.0 trazia, ficam sem
equivalente.

### O despacho escolhe o transporte por papel, e a nota de status é gerada

O Gerente segue um protocolo só (skill `bks-team`, seção "Despacho") e escolhe o transporte a cada
chamada: terminal do Maestri quando há `MAESTRI_TERMINAL_ID` e o papel está conectado, subagente
no resto. Assim, a mesma partitura funciona com parte dos terminais fechados, e o harness segue
inteiro fora do Maestri (`decisions/ADR-009`).

A identidade do papel no terminal vem do `claude --agent bkhar:<papel>`, e não do role do Maestri.
O `--agent` aplica as ferramentas e o modelo do `agents/*.md`, a mesma fonte do subagente. O role
abriria o agente num subdiretório, longe do `STATUS.md` e do `.bks-profile.json`.

O retorno completo exige Bash (o agente responde com `maestri ask "manager"`). Por isso só o
`developer` e o `tester` usam o ask back. Os papéis só de leitura não ganham shell para responder:
devolvem a última tela e gravam o que for longo no arquivo do rito. O `--allowedTools` não serve
para isso, porque aprova ferramenta e não a acrescenta.

Contexto novo vem do `/clear` antes de cada rito, e o pedido seguinte carrega o que o papel precisa
ler. A reinjeção do `SessionStart` ajuda, mas o protocolo não depende dela.

A nota do canvas não é escrita por agente. O `scripts/status_note.py` a monta só a partir do
`STATUS.md`, do perfil e de `outputs/run/`, grava `outputs/run/status-canvas.md` e copia o texto
para a nota `status` com nome fixo. Uma nota sem nome fixo é renomeada pela própria primeira linha.
Como a nota é regerada inteira a cada ponto de controle, ela não diverge da fonte nem vira uma
segunda memória.

### A integração com o Maestri é configuração, e o `manager` concentra os comandos delegados

O Maestri entra por um bloco opcional no `.bks-profile.json`, escrito pelo `/bkhar:maestri`, e não
por convenção de nome (`decisions/ADR-010`). O script `scripts/maestri_config.py` é o único que
decide a rota: papel para terminal ou subagente, comando para outro terminal ou para a própria
sessão. Desligar é um campo, e o mapa fica guardado para o próximo `on`. O harness segue sem
dependência do aplicativo.

Os comandos que não chamam a equipe e ocupariam o `manager` rodam noutro terminal. `arch`, `prd`,
`plan` e `shape` vão ao `architect`, porque são artefatos dele. `canonize`, `save` e `maintainability` vão ao
executor `ops`, que não é papel: só executa. Para rodar o `arch` e o `plan`, o `architect` ganhou
Bash, limitado por um guarda do plugin que lê o `agent_type` do evento (`decisions/ADR-011`). O
`tools:` do agente não aceita escopo, e hook no frontmatter de agente de plugin é ignorado; o guarda
em `hooks/` é a única restrição por papel que o Claude Code respeita.

A delegação preserva duas regras. Uma: o usuário decide num lugar só, porque toda pergunta do
terminal delegado volta como gate do `manager`. Outra: o contexto passa por arquivo, já que o
terminal delegado não viu a conversa. O handoff em `outputs/run/handoff/` leva as decisões da
sessão, e o `save` delegado o lê como a conversa que não acompanhou. Enquanto o delegado escreve, o
`manager` não toca no estado do projeto.

### A guarda vale em três camadas, e cada uma só vê o que alcança

Uma regra pode ser conferida em três momentos: antes da ação do agente (hook do Claude Code),
antes do commit (pre-commit) e no remoto (CI). O hook vê comando, leitura e conteúdo escrito, mas
só existe dentro do Claude Code. O pre-commit vale para qualquer editor ou agente, e só vê o que
vai para o commit. O CI pega o que pulou o pre-commit, seja por `--no-verify`, seja por um clone
sem o `core.hooksPath` ativo.

As três chamam o mesmo código. O `scripts/precommit.py` monta, para cada arquivo, o payload que o
hook receberia ao gravá-lo e roda o `secret_guard`, o `no_dispatcher`, o `comment_budget` e o
`dotnet_project`. O CI é
uma casca fina sobre ele, no GitHub Actions ou no GitLab Runner. O `dod_docs` e o `writing_guard`
ficam fora: dependem da leva de trabalho e do estilo do texto, e são de sessão, não de commit.
Não entrou o framework `pre-commit`, que seria um pacote a mais em cada projeto; basta um hook git
de quatro linhas em `.githooks/`.

No projeto, os guardas são uma cópia em `.bkhar/guards/`, com a versão do kit ao lado, instalada
pelo `scripts/install_guards.py`. O runner não tem o plugin nem acesso à máquina do autor, e
baixar do repositório público prenderia o CI à rede. Rodar o script de novo atualiza a cópia. Ele
não sobrescreve hook, `core.hooksPath` nem `.gitlab-ci.yml` alheios: nesses casos, avisa.

O `secret_guard` é deliberadamente simples. O Bash e o PowerShell são lidos por token: qualquer
comando que mencione `.env`, chave ou certificado é recusado, seja qual for o verbo. A lista
extra de raízes onde a escrita é permitida vem da variável `BKHAR_WRITE_ROOTS`, e não do
`.bks-profile.json`: um arquivo dentro do projeto pode ser editado pelo agente que a regra vigia.
O processo do hook herda o ambiente do Claude Code, não o do Bash do agente. Pelo mesmo motivo,
na pasta de configuração do Claude só a memória fica liberada; `settings*.json` e `plugins/` se
editam à mão.

O limite é declarado, não escondido. Fora do Claude Code, a garantia é sobre o que entra no
repositório; ler segredo e apagar em massa só se barram com o hook. A regra de escrita fora do
projeto vigia o Write e o Edit, mas não o Bash, que escreve onde quiser. Ela protege contra
acidente, não contra um agente decidido. Neste repositório, o agente pode editar o próprio
guarda, porque o kit é o plugin. E a `.claude/settings.json` do projeto continua editável: ela
aparece no diff, e bloqueá-la quebraria o uso legítimo.

### O teste de arquitetura lê o código como texto, e cada esqueleto o gera junto

A direção das camadas era conferida só por revisão de modelo. Os esqueletos das três stacks agora
geram um teste de arquitetura junto com o código, cada um na referência
`architecture-tests.md` da sua skill (D-3.0-41 e D-3.0-42 no `00-plano.md`):

- **.NET:** o `LayerDependencyTests` confere o Domain só com `System.*`, a dependência para
  dentro, o span só no pipeline, a ausência de `dynamic` e o SQL só com parâmetro.
- **TypeScript:** o teste no `node --test` traduz as camadas para o layout dos templates (`types/`,
  `modules/` e as pastas de entrada).
- **Go:** o `architecture_test.go` barra contexto importando adapter, adapter importando outro
  adapter e `Result[T]`.

Os três são arquivos fixos: o projeto os copia como estão, sem caso acrescentado por decisão
própria (`decisions/ADR-030`). Nenhum dos três traz pacote novo. Leem o código como texto: o xUnit do projeto, o `typescript` que
o projeto já tem e o `go/parser` da biblioteca padrão. `ArchUnitNET`, `dependency-cruiser` e
`go-arch-lint` veriam o código compilado (IL, a linguagem intermediária do .NET) ou o grafo inteiro, mas cada projeto gerado ganharia uma dependência e
um pedido de aprovação. O limite é declarado: dependência que só aparece por reflexão ou herança
de outro assembly passa. O `using`, o import e o nome qualificado entre camadas, que são a
violação comum, são barrados.

A prova está no `tests/test_arch_sensors.py`. Ele extrai o código de cada referência para um
projeto mínimo e roda o teste da stack. O projeto limpo tem de passar, e cada violação plantada tem
de falhar. É lento e depende de .NET, Node e Go na máquina, por isso fica fora do CI e roda quando
a referência muda.

Na mesma lacuna entraram o guarda `dotnet_project` e a rubrica fixa:

- **`dotnet_project`:** recusa `FluentAssertions`, solution nova em `.sln` e alteração de migration
  que já está no `HEAD`. Novo e existente se medem contra o `HEAD`, então no `--all` do CI só a
  regra do pacote vale.
- **Rubrica:** o `architect` e o `quality` devolvem uma linha por regra que só o julgamento
  confere, com veredito e arquivo:linha. Regra com sensor computacional não entra nela.

### Toda regra tem registro, e o registro diz quem a confere

As regras do kit estavam espalhadas pelas referências do `bks-standards`, pelas skills, pelos ADRs
e pelo `CLAUDE.md` pessoal do autor. Os sensores estavam em `hooks/`, nos scripts e nos papéis de
revisão. Nada ligava uma ponta à outra, e "quantas regras são só intenção?" não tinha resposta. O
caso que motivou a pergunta: uma regra de entrega existiu por uma semana numa memória, e um SDK
inteiro foi construído sem ela.

O `rules.json` liga as duas pontas: uma entrada por enunciado verificável, com `alvo` (código,
documentação, processo, kit), `fonte` e `secao`, e a lista de sensores com tipo, camadas e força.
O texto completo da regra fica só na fonte; o registro guarda uma linha e o ponteiro, para não
criar uma segunda cópia que divirja. A fonte precisa estar no kit e ir para o público. Por isso
as regras do `CLAUDE.md` pessoal que o kit impõe foram trazidas para o `bks-standards`, e as de
fluxo privado ficaram fora.

O `scripts/rules_report.py` valida e gera o `docs/regras.md`, com `--check` na suíte e no CI.
Recusa sensor fantasma (aponta para arquivo inexistente), seção que sumiu da fonte e guarda órfão
(hook declarado que não verifica nenhuma regra). Só conta como sensor o que confere o artefato
produzido. A checagem estrutural que confere se a regra está escrita na skill é integridade do
guia, não sensor. A força separa o sensor direto do indireto (barra um sintoma da violação) e do
de aviso (não recusa). A lista "sem sensor" do relatório é o insumo da lacuna 8.

### A deriva se confere em duas camadas, e a contradição vira proposta

Um guia pode contradizer outro, e o registro de regras não vê isso: ele confere ponteiros, não
sentido. A deriva se confere em duas camadas. A computacional é o `scripts/audit.py`: no kit,
registro de regras, parâmetros repetidos entre guia e sensor (campo `parametros` do `rules.json`)
e o `docs/regras.md`; no projeto, a cópia dos guardas contra o kit, o CI do `git_host` e o
`STATUS.md` contra o `JOURNAL.md` e o git. Roda na suíte e não gasta crédito.

A inferencial é o `/bkhar:audit --deep`, sob demanda e antes de fechar versão. O `audit.py
--dossier <tema>` junta os trechos de um dos oito temas, e o `quality` procura só contradição de
sentido, com os dois `arquivo:linha`. Cada achado vira proposta `tipo: contradicao` pelo
`learning.py`, e só o usuário a fecha: `resolve` quando o guia foi corrigido, `reject` com motivo.
O `audit.py` acusa a que estiver aberta, então "sem contradição aberta" é verificável.

Entre 2026-11-14 e 2026-11-17, o `--deep` achou 36 contradições nos oito temas, todas corrigidas.
A maioria tinha a mesma causa: exemplo ou referência escrita antes de uma
decisão e não revista depois dela. Por isso a rodada se repete depois de mudança grande de modelo,
e não só uma vez.

### A segurança da aplicação gerada tem sensor, e o `security` olha todo adapter

Até a 3.0.1, o kit não cobria injeção nem dependência vulnerável na aplicação que gera. O
`security` só rodava com manifesto e diff em "Área sensível", e nenhum sensor barrava SQL montado
por concatenação. Um adapter de banco com consulta concatenada passava no build, nos testes e na
revisão sem que ninguém olhasse. A 3.1.0 fecha isso em três regras, cada uma com sensor:

- **`SEC-01`, SQL só com parâmetro:** o teste de arquitetura de cada stack ganhou uma checagem.
  São o `Sql_takes_only_parameters` no .NET, o `SQL só com parâmetro` no TypeScript e o
  `TestSqlTakesOnlyParameters` no Go. Recusam SQL interpolado, concatenado com valor ou formatado
  (`string.Format`, `fmt.Sprintf`). Passam o placeholder com parâmetro, o template com tag e o
  `FromSql` do EF Core.
- **`SEC-02`, dependência sem vulnerabilidade conhecida:** os dois templates de CI rodam o
  OSV-Scanner v2.7.1, baixado com checksum conferido. Uma ferramenta lê o lockfile das três
  stacks e falha pelo código de saída. As skills .NET e TypeScript passam a gerar e commitar o
  lockfile; sem lockfile, o job passa com aviso.
- **`SEC-03`, entrada externa revisada:** o `security` ganhou a sexta pergunta, sobre injeção. Ele
  roda em todo diff de adapter de entrada ou de saída de banco, com ou sem manifesto. O
  `commands/review.md` diz como reconhecer o adapter em cada stack, pelas pastas dos testes de
  arquitetura.

O TEST de FEAT que recebe texto livre leva um caso `Segurança` com payload de injeção no destino
do texto. O caso roda contra banco real, por Testcontainers, porque mock de repositório não prova que o
valor chegou ao banco como parâmetro.

O limite do sensor é declarado. SQL montado em mais de um comando (`sql += id`) escapa ao teste,
que lê uma expressão por vez, e fica com a revisão da `SEC-03`. Adapter de saída HTTP, fila ou
arquivo só leva o `security` pela "Área sensível". O preço é mais Opus por revisão: o `security`
roda em todo diff de adapter, não só na área declarada.

A varredura nativa de cada stack (`dotnet list package --vulnerable`, `npm audit`, `govulncheck`)
foi descartada. Pedia detectar a stack, manter três imagens e ler a saída do `dotnet`, que não
falha pelo código de saída. A ação reutilizável do GitHub também ficou fora, porque pede enviar o
relatório para a aba de segurança. Teste contra a aplicação no ar (DAST) e fuzzing ficam para
depois.

### O TXC é padrão opcional, e a skill .NET monta o projeto pelas portas

O TXC do kit veio do empacotamento inicial e nunca rodou num motor: a transação mudava a cada fase
(`HydrateX`, `ApplyY`) enquanto o `bks-premises` a dizia imutável. O kit passou a ensinar o modelo
do motor do NQuantic, sem o bancário (`decisions/ADR-015`): TXC somente leitura criado pela sessão,
envelope por fábrica pura, registro por código, pipeline `[10] → [20] → [40] → [50]` e dado entre
passos como retorno tipado. O modelo está no `txc-guidelines.md` do `bks-sdd`, e os demais guias
apontam para ele.

O TXC é padrão do autor, opcional por projeto: o `.bks-profile.json` declara `txc: "base"`, e sem
o campo os guias de TXC não se aplicam. O projeto escolhe uma forma só, sem mistura
(`decisions/ADR-016`): o padrão direto (entrada → serviço → porta de saída) ou o TXC. As duas
devolvem `PipelineResult<T>`, para a migração não trocar assinatura.

Três pontos da base divergem do motor de propósito. O resultado é `PipelineResult<T>`. O executor
de consulta é `BksQueryExecutor`, porque "direto" ficou para a forma sem TXC. O executor
transacional tem um quarto tipo, `TDecision`: no motor a procedure grava a partir do envelope, e na
base a gravação é por Port, então o `ExecuteAsync` recebe o que o `ApplyRule` decidiu.

O harness é a fonte das skills, e o `prj-bks-kit` não recebe cópia por script
(`decisions/ADR-017`). Sincronizar o kit exigiria levar as cinco skills tocadas pelo TXC, traduzir
`/bkhar:` para `/bks:` e preservar o que só o kit tem; isso manteria dois produtos vivos em
paralelo, e o `bks` não é tocado antes da Fase 7. O TXC novo chega ao kit à mão, numa sessão no
repositório dele.

Na `bks-dotnet-solutions` 3.0, a entrevista pergunta as portas de entrada e de saída, e cada porta
declarada vira um `{Nome}Adapter/`; porta não declarada não gera pasta. Toda lista termina em
"outro", que vira Port com o adapter a especificar, para a skill não escolher biblioteca. O Worker
aceita várias entradas no mesmo processo, e a autenticação é perguntada por porta. O contrato da
base fica em `references/txc-base.md`, e o de cada porta em `references/ports-catalog.md`. A
`bks-typescript-solutions` 3.0 segue o mesmo modelo, só com `txc: "base"`, porque o motor é .NET.

Na `bks-dotnet-solutions` 3.1, o `txc: "motor"` deixa de ser só caminho de migração e vira um
terceiro modo, com regras, templates e checklist próprios. Ele vale quando a persistência é por
stored procedure por transação em PostgreSQL, o caso para o qual o motor foi feito. A skill gera o
consumidor do pacote do `bks-motor-sdk`, não o motor: uma transação por código, sempre no executor
transacional do motor, e o catálogo no banco declara log, idempotência e se a regra mora na
procedure. Por isso o modo não tem `BksDirectExecutor` nem journal, que são peças da base. Misturar
os dois modos no mesmo projeto continua proibido, como entre o padrão direto e o TXC.

A `bks-go-solutions` 2.0 adota o mesmo modelo com duas diferenças, ambas por limite da linguagem.
Não há registro por código: em Go ele obriga um mapa de `any` com asserção de tipo em tempo de
execução, e isso troca erro de compilação por erro de execução. Cada transação vira um
`txc.Op[In, Out]`, montado no `main.go` por `txc.NewTransaction` ou `txc.NewQuery`. O adapter
conhece só a entrada e a saída, nunca os tipos intermediários do domínio. A ficha da transação é
uma struct de funções (`txc.Steps`), porque o compilador não deduz os tipos intermediários a partir
dos métodos de um tipo concreto. O erro segue o `error` idiomático, não `PipelineResult<T>`. O seed
tem construtor não exportado, então o compilador impede o adapter de criar o TXC. A base fica em
`references/go-txc.md`.

## Consumidores

O kit foi extraído de um vault em uso. Os projetos que o consomem continuam sendo a fonte de
validação — mudança de contrato aqui precisa ser verificada contra eles antes de virar versão.
