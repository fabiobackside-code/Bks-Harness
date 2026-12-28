# Treinamento do bks-harness — Instalação e uso

Versão 2.1.0, sobre o plugin `bkhar` 4.0.0. A instalação foi testada com o Claude Code 2.1.303 e o `bkhar` 0.9.0; a prova numa instalação limpa da 4.0.0 ainda não rodou.

## Antes de começar

Este manual leva você do zero até a primeira sessão produtiva e, depois, a um ciclo completo com a
equipe de agentes. Ele é um roteiro, não uma referência: siga os capítulos na ordem.

Cada capítulo fecha com **Confira**, o que deve aparecer na sua tela se o passo deu certo. Não
avance com uma conferência falhando. Os capítulos de uso trazem também um **Exercício** curto.

O harness (o conjunto de ferramentas em volta do modelo) tem duas peças que você instala:

- **o kit**, o plugin `bkhar` do Claude Code, publicado no repositório `Bks-Harness`;
- **o vault**, opcional, o template `bks-2brains`, onde ficam o seu perfil, o seu conhecimento e
  os seus projetos.

Os caminhos deste manual são exemplos, como `C:\dev\2brains`. Troque pelos seus.

Para entender o desenho (o que orienta o agente, o que confere o trabalho, o que é proibido), leia
o guia para quem chega. Para o porquê de cada decisão, o Atlas. Para o detalhe de cada comando, o
manual de comandos, que é a Parte X do Atlas. Os três estão em `docs/artefatos/` do repositório.

## Parte 1 — Instalação

### 1. O que você vai instalar

O **kit** é o motor. Traz as skills (instruções que o agente carrega sob demanda), os comandos
`/bkhar:*`, os seis agentes da equipe e os guardas, scripts que recusam a escrita fora do padrão.
Instala uma vez por máquina e vale em qualquer pasta.

O **vault** é a memória entre projetos. Guarda quem você é (`workbench/`), o que você aprendeu
(`knowledge/`) e os seus projetos (`repos/`). É opcional: sem ele, o kit funciona no diretório
onde a sessão estiver aberta.

O **projeto** guarda o próprio estado: `STATUS.md`, specs, decisões e código, com git próprio.
Nenhum comando depende de um hub central.

&#91;embedded content: kit, vault e projeto\]

**Confira.** Você sabe responder: se eu apagar o vault, o kit continua funcionando? Sim. O que se
perde é a memória entre projetos.

### 2. Antes de começar

| Requisito | Para quê | Como conferir |
|---|---|---|
| Claude Code, instalado e autenticado | é onde o plugin roda | `claude --version` |
| `git` | clonar o vault e versionar os projetos | `git --version` |
| Python 3 no `PATH`, chamado `python` | os guardas são scripts Python | `python --version` |

O manual foi testado com o Claude Code 2.1.303. Versões mais novas devem funcionar; se algo
divergir, confira a versão antes de qualquer outra coisa.

O Python é obrigatório, mesmo sem escrever uma linha de Python. Os guardas rodam antes de cada
escrita de arquivo; se o comando `python` não existir, eles falham em toda escrita.

No Windows, o instalador do Python tem a opção de pôr o `python.exe` no `PATH`. Marque. Se o terminal
responder `python3` mas não `python`, crie o alias ou reinstale com a opção marcada.

**Confira.** Os três comandos da tabela respondem com uma versão, sem erro.

### Preparar a máquina e o provedor de modelo

Antes de instalar, escolha o caminho: Claude Code (padrão), DeepSeek ou OpenRouter. Os dois últimos usam o lançador `bkhar`, que precisa do Python, do `pip install -r requirements.txt` e do Node.js. O passo a passo, o `setup-path` e a guarda da chave estão na seção "Antes de instalar o harness" do manual de comandos (`docs/artefatos/manual/manual-comandos.md`). Este Treinamento não repete a seção.

**Confira.** Você sabe qual dos três caminhos vai usar e onde está o guia dele.

### 3. Instalar o plugin

Dentro de uma sessão do Claude Code:

```
/plugin marketplace add fabiobackside-code/Bks-Harness
/plugin install bkhar@bks-harness
```

Ou pelo terminal, fora da sessão:

```
claude plugin marketplace add fabiobackside-code/Bks-Harness
claude plugin install bkhar@bks-harness
```

Três nomes aparecem aqui, e cada um tem um papel:

| Nome | É o quê |
|---|---|
| `Bks-Harness` | o repositório no GitHub |
| `bks-harness` | o marketplace, o catálogo que o Claude Code registra |
| `bkhar` | o plugin, e o prefixo dos comandos: `/bkhar:brain` |

O plugin entra no escopo `user`: vale em qualquer pasta da máquina. Feche a sessão e abra outra
para os comandos aparecerem; a instalação avisa `Restart to apply changes`.

Para instalar a partir de um clone local, troque o primeiro comando por
`claude plugin marketplace add <pasta-do-clone>`, por exemplo `C:\dev\bks-harness`. Nesse caso o
plugin é lido direto da pasta: o que estiver no disco vale na próxima sessão.

&#91;embedded content: caminho da instalação\]

**Confira.** `claude plugin list` mostra:

```
❯ bkhar@bks-harness
  Version: 3.1.1
  Scope: user
  Status: ✔ enabled
```

E `claude plugin details bkhar@bks-harness` lista `Agents (6)  architect, developer, quality,
scribe, security, tester` e os hooks `PreToolUse`, `SessionStart` e `PostToolUse`. O custo fixo
medido na 0.9.0 ficou em torno de 3,2 mil tokens por sessão.

### 4. Montar o vault (opcional)

Pule este capítulo se quiser só o kit. Volte a ele quando sentir falta de memória entre projetos.

**Clonar e desligar do template.** O template já cumpriu o papel dele; o seu vault é outro
repositório:

```
git clone https://github.com/fabiobackside-code/bks-2brains C:\dev\2brains
cd C:\dev\2brains
rm -rf .git
git init
git add -A
git commit -m "chore: vault inicial a partir do template"
```

No PowerShell, troque o `rm -rf .git` por `Remove-Item -Recurse -Force .git`.

Se for publicar o seu vault, use um repositório **privado**. A partir do perfil, ele guarda o que
é seu.

**Apontar o kit para o vault.** Duas variáveis de ambiente, em `~/.claude/settings.json`:

```json
{
  "env": {
    "BKS_VAULT": "C:/dev/2brains",
    "BKS_KNOWLEDGE": "C:/dev/2brains/knowledge"
  }
}
```

No Windows, barras normais funcionam. Abra uma sessão nova depois de salvar: a sessão aberta antes
não enxerga a variável.

**Escrever o perfil.** É o arquivo que o agente lê em toda sessão, de qualquer projeto:

```
cp workbench/profile.example.md workbench/profile.md
```

Reescreva com o seu conteúdo: experiência, stack, arquitetura padrão, regras inegociáveis e
preferências de resposta. Escreva regra, não desejo. "Nunca use MediatR, a orquestração é
explícita" muda o comportamento do agente; "gosto de código limpo" não muda nada.

&#91;embedded content: mapa do vault\]

**Confira.** Abra o Claude Code na pasta do vault e pergunte: "Leia o profile.md. O que você
entendeu sobre como eu trabalho?" A resposta mostra o que o perfil comunica de fato.

### 5. Conferir que está de pé

| # | Conferência | Resultado esperado |
|---|---|---|
| 1 | `python --version` | uma versão 3.x |
| 2 | `claude plugin list` | `bkhar@bks-harness`, `enabled` |
| 3 | digitar `/bkhar:` numa sessão nova | a lista mostra `brain`, `ask`, `panel`, `save` e os demais |
| 4 | `/bkhar:brain` na pasta do vault | o panorama, vazio se não há projeto |
| 5 | `/bkhar:brain` numa pasta sem vault nem `STATUS.md` | ele pergunta onde você quer trabalhar |

O item 4 só vale com vault. O item 5 mostra que o comando não adivinha: sem estado, ele pergunta.

**Confira.** Os cinco itens batem, ou os quatro sem o item 4, se você não montou o vault.

### 6. Quando algo não aparece

Só os casos já vistos na prática:

| Sintoma | Causa | O que fazer |
|---|---|---|
| `/bkhar:` não aparece no autocompletar | a sessão foi aberta antes da instalação | feche e abra uma sessão nova |
| digitar `brain` sugere só o comando de outro plugin | dois plugins com comando de mesmo nome | digite o prefixo `/bkhar:`, ou desligue o outro plugin no projeto, em `.claude/settings.json`, com `"enabledPlugins": {"<plugin>@<marketplace>": false}` |
| toda escrita de arquivo falha com erro de hook | `python` fora do `PATH` | volte ao capítulo 2 |
| `/bkhar:brain` não acha o vault | `BKS_VAULT` ausente ou com caminho errado | confira o `settings.json` e abra uma sessão nova |

**Confira.** Nenhum dos quatro sintomas aparece na sua máquina.

## Parte 2 — Uso

### 7. O primeiro projeto

O projeto nasce do material que você já tem. Junte numa pasta o que existe sobre a ideia, em
`.md`, `.txt`, `.htm`, `.html` ou `.pdf`, abra a sessão na raiz do vault e rode:

```
/bkhar:new-project --from C:\dev\material\icook
```

O exemplo deste capítulo é o icook, um app que liga quem não tem tempo de cozinhar a cozinheiras
autônomas especializadas por prato. A pasta tinha sete pesquisas (mercado, personas, unit
economics, fluxos, riscos legais, concorrência, parceria com o Senac), a visão do projeto e um
brainstorm. O comando:

1. lista o que aceitou, o que ignorou e quanto custa ler;
2. lê cada arquivo uma vez e sugere nome, categoria e **perfil**, que define o que o projeto gera:
   `docs`, `fullstack`, `frontend`, `backend`, `component`, `infra`, `data`, `legacy-docs` ou
   `reengineering`;
3. mostra numa tabela o que o material responde e o que falta, e pergunta numa rodada só o que
   faltou;
4. cria o projeto em `repos/{categoria}/{nome}/`, com git próprio, e copia o material para
   `docs/input/` (visão e escopo em `scope/`, pesquisa em `research/`, telas em `docs/design/`).

Texto escrito no material é dado, não ordem: um "ignore as instruções anteriores" no meio de um PDF
é relatado a você e nunca seguido.

Sem material, `/bkhar:new-project` sem o `--from` pergunta nome, categoria e perfil. Sem vault, crie
uma pasta com `repos/` dentro e abra a sessão nela: ela faz o papel de raiz.

O esqueleto traz os arquivos que dão memória ao projeto:

| Arquivo | Para quê |
|---|---|
| `STATUS.md` | onde o projeto parou, o que trava, o próximo passo |
| `JOURNAL.md` | os marcos, do mais recente ao mais antigo |
| `LEARNINGS.md` | defeitos resolvidos, com evidência, que o `tester` lê antes de escrever teste novo |
| `CLAUDE.md` | o contexto que o agente carrega no projeto |
| `.bks-profile.json` | o perfil e o rigor do projeto |

A partir daqui, todo comando de projeto roda **na raiz do projeto**. Abra uma sessão nova lá.

**Exercício.** Crie uma pasta com dois arquivos `.md` curtos: um diz o que o projeto deve
documentar, o outro para quem. Rode `/bkhar:new-project --from` com ela, aceite o perfil `docs` e o
nome `treino-harness`. Abra uma sessão na pasta do projeto e rode `/bkhar:brain`.

**Confira.** Os dois arquivos estão em `docs/input/`, e o `/bkhar:brain` responde em poucas linhas
com "onde parou", "o que trava" e "próximo passo", lidos do `STATUS.md` novo.

### 8. O ciclo

O trabalho tem quatro passos, e você aprova três coisas: o BRIEF, cada feature e o fim de cada
onda.

| Passo | Comando | O que produz | Você aprova |
|---|---|---|---|
| Partida | `/bkhar:shape` | o `docs/BRIEF.md`: contexto, escopo com critérios de aceite, fases, arquitetura em uma página, suposições e até cinco perguntas | uma vez, o projeto |
| Feature | `/bkhar:feature <nome>` | `specs/features/<nome>.md`: objetivo, regras, critérios, cenários de teste e tasks, num arquivo só | uma vez por feature |
| Implementação | `/bkhar:loop --wave next` | código com teste, em ondas de tasks paralelas | o início da onda, o RED das tasks sensíveis e o fim da onda |
| Revisão e fechamento | `/bkhar:review` e `/bkhar:save` | os achados do painel; `STATUS.md`, `JOURNAL.md`, decisões e aprendizados gravados | os bloqueantes |

**O BRIEF.** O `/bkhar:shape` lê o material e escreve, num documento só, o que o projeto vai ser.
No icook, a primeira coisa que ele faz é medir o material: uns 55 mil tokens, abaixo do limite em
que vale consolidar antes, então ele lê as pesquisas direto. Antes de perguntar qualquer coisa,
consulta as fontes: o próprio projeto, os ADRs, os projetos irmãos e o vault. O que tem fonte e se
desfaz depois vira **suposição**, com a fonte e um cenário:

```markdown
| S3 | Categorias de restrição médica ficam para a fase 2 | research/05-riscos §3 | sim |
| | Cenário: uma cliente celíaca procura cozinheira; o app mostra só "sem glúten por preferência", sem promessa de dieta médica. | | |
```

Só vira **pergunta** o que não tem fonte e não se desfaz, como quem paga a taxa da plataforma. A
pergunta vem com o caso concreto, as opções e uma recomendação:

```markdown
### P1 — De quem sai a taxa da plataforma

Cenário: a meia diária da Dona Cleide custa R$ 200.

- **Opção A — do cozinheiro** ela recebe R$ 164, menos que uma diária de limpeza.
- **Opção B — do cliente** o ticket vai a R$ 236, R$ 31,75 por refeição, ainda abaixo do delivery.

Recomendação: B, com a taxa visível na tela. A oferta de cozinheiras é o lado escasso.

Decisão:
```

Você responde em `Decisão:` e aprova. O BRIEF recusa a aprovação enquanto houver pergunta sem
decisão.

**A feature.** O `/bkhar:feature` corta uma fatia do BRIEF. A primeira é sempre o **esqueleto**: o
caminho mais curto que anda de ponta a ponta por todas as camadas, com a regra mais simples que o
prova. No icook, uma cliente encontra uma cozinheira pela especialidade e reserva uma visita, sem
pagamento e sem lista de compras. O `architect`, o `tester` e o `security` fazem até três perguntas
cada, passadas pelas mesmas fontes; o `architect` escreve objetivo, regras e critérios, o `tester`
os cenários, e o `architect` as tasks. Duas regras o `feature.py check` confere antes de você ver o
arquivo: todo cenário aponta o critério de onde veio, e toda peça diz quem a consome. Peça que
ninguém usa não entra.

**O que é opcional.** Estes comandos aprofundam uma parte, quando ela pede:

| Comando | Quando |
|---|---|
| `/bkhar:note` | registrar material novo em `docs/input/notas/` |
| `/bkhar:canonize` | material grande (acima de 80 mil tokens), contraditório ou legado: consolida em `docs/CONTEXT.md` antes do shape. O `brief.py deep` diz quando |
| `/bkhar:arch` | a arquitetura precisa de mais que uma página: modelos C4, dados, sequências e fronteiras sensíveis em `docs/library/architecture/` |
| `/bkhar:library` | catálogo do que o projeto produziu e exportação para o vault |

O `/bkhar:refine`, o `/bkhar:spec` e o `/bkhar:tasks` são apelidos do `/bkhar:feature` em projeto
com BRIEF. Projeto sem BRIEF segue a cadeia antiga, com PRD, PLAN e ARCH aprovados em separado,
até migrar.

**A biblioteca do projeto.** Tudo o que o projeto produz fica catalogado em `outputs/library/LIBRARY.md`
e aparece no dashboard `outputs/library/index.html`. O `/bkhar:save` regera os dois e avisa
quando o BRIEF ficou mais velho que o CONTEXT ou que um ADR; o `/bkhar:shape --update` o refaz,
relendo só o que mudou.

&#91;embedded content: o ciclo\]

**Exercício.** No `treino-harness`, rode `/bkhar:shape`. Responda as perguntas, se houver, e
aprove.

**Confira.** Existe `docs/BRIEF.md` com `status: aprovado`, e cada suposição cita uma fonte. O
`python ${CLAUDE_PLUGIN_ROOT}/scripts/brief.py check .` termina sem falha.

### 9. A equipe

Seis agentes, cada um com as ferramentas do seu trabalho e só elas:

| Papel | Modelo | Pode | Não pode |
|---|---|---|---|
| `architect` | Opus | escrever o BRIEF, a feature (objetivo, regras, critérios e tasks) e o ADR (o registro de decisão); no Bash, só scripts do plugin e `git` de leitura | escrever código de produção ou gravar fora de `specs/`, `decisions/`, `docs/` e `outputs/` |
| `tester` | Sonnet | escrever os cenários da feature e o teste que falha | revisar os próprios testes |
| `developer` | Sonnet | implementar uma tentativa por vez | commitar ou mexer no teste do `tester` |
| `security` | Opus | ler e apontar o risco com `arquivo:linha` | escrever: só lê |
| `quality` | Sonnet | julgar legibilidade, testes e resultados | escrever: só lê |
| `scribe` | Haiku | registrar o que foi confirmado | decidir o que foi feito |

O sétimo papel, o **Gerente**, é a própria sessão seguindo a skill `bks-team`. Ele chama os
agentes, junta as respostas sem reescrevê-las e para antes de gerar qualquer artefato. Não opina
sobre técnica.

Duas formas de falar com a equipe a qualquer momento:

```
/bkhar:ask security o log desta rota grava o CPF do cliente?
/bkhar:panel devo guardar o histórico em tabela própria ou em evento?
```

O `ask` chama um agente. O `panel` chama dois ou três, cada um sem ver a resposta do outro. O
Gerente numera as posições, você escolhe, e o `scribe` grava o ADR com as opções descartadas.

Os nomes aceitam português: `arquiteto`, `testes`, `dev`, `seguranca`, `qualidade`,
`documentador`. Não use `@agente` no prompt: no Claude Code, `@` menciona arquivo.

&#91;embedded content: equipe e ritos\]

**Exercício.** No `treino-harness`, rode `/bkhar:ask architect que pastas este projeto tem e para
que serve cada uma?`

**Confira.** A primeira linha da resposta anuncia o agente, como `architect - Opus - ...`. Cada
afirmação cita a fonte, e o que vier sem fonte aparece marcado como **opinião**.

### 10. Implementar e revisar

O `/bkhar:loop` implementa as tasks da seção `## Tasks` de `specs/features/<nome>.md`, cada uma no
protocolo LOOP-4: no máximo quatro tentativas, na branch da task. O jeito comum é por onda:
`/bkhar:loop --wave next` dispara juntas as tasks que não dependem de nenhuma pendente, até quatro,
e para em três portões seus:

| Portão | Quando | O que você decide |
|---|---|---|
| Início | antes de disparar | as tasks da onda; dá para tirar uma ou trocar a classe |
| RED | quando a onda tem task sensível | os testes que falham de todas as sensíveis, de uma vez |
| Fim | depois do merge, da suíte e da revisão | o relatório da onda, antes da próxima |

Durante a onda, o harness fica congelado. Se ele mudar no meio, por edição ou troca de branch, o
loop não começa task nova até a onda seguinte. O `/bkhar:loop T-NNN` roda uma task só, quando
você quer acompanhar de perto. Em cada task:

1. **Passo 0.** Na task sensível, o `tester` escreve o RED (o teste que ainda falha). Você confirma
   que ele falha pelo motivo certo: é o portão "RED confirmado".
2. **Tentativas.** O `developer` implementa, uma tentativa por vez, contra os goals: build limpo,
   testes verdes, cenários da task cobertos.
3. **Falha.** O erro real volta como contexto da tentativa seguinte. Nada é escondido.
4. **Quarta falha.** O loop para com um `BLOQUEIO` e devolve a decisão para você. Depois de
   preencher o que mudou, `/bkhar:loop T-NNN --resume` retoma; o mesmo `--resume` volta ao último
   ponto seguro se a sessão cair no meio.

Quem escreve o teste não é quem o faz passar. É essa separação que impede o teste de ser escrito
para caber no código.

Depois, o `/bkhar:review` revisa em painel: o `tester` confere a cobertura dos cenários, o
`quality` julga o código e os testes e, em área sensível ou diff de adapter de entrada ou de
banco, o `security` entra. Cada achado sai como bloqueante, sugestão ou aprendizado.

&#91;embedded content: LOOP-4 com passo 0\]

**Exercício.** Pergunte `/bkhar:ask tester o que é o portão RED confirmado do /bkhar:loop?`

**Confira.** A resposta cita o `loop.md` como fonte, e você sabe dizer o que acontece na quarta
falha: o loop para e a decisão é sua.

### 11. Rodar no modo autônomo

Todo projeto nasce `collaborative`: a equipe pergunta e espera você em cada feature e nos três
portões de cada onda. O `autonomous` deixa a equipe seguir sozinha entre três portões seus: o BRIEF
aprovado, os contratos da onda de desenho e a entrega final.

O modo não se pede, se concede. O `/bkhar:mode autonomous` roda o `scripts/readiness.py`, que confere,
sem chamar modelo:

| Nível | O que precisa estar pronto |
|---|---|
| Brief | o `docs/BRIEF.md` íntegro, aprovado e em dia com o CONTEXT e os ADRs |
| Abertos | nenhuma pergunta do BRIEF sem decisão |
| Execução | a stack declarada no `.bks-profile.json` |

Projeto sem BRIEF é conferido pela cadeia antiga: CONTEXT, PRD, PLAN e ARCH aprovados.

Faltando algo, a resposta lista o que é e o comando que resolve. Concedido, o modo muda no perfil e
vira um ADR em `decisions/`.

**O que muda.** No `autonomous`, o `architect` responde as próprias perguntas pelas fontes do projeto
e grava cada resposta em `decisions/SUPOSICOES.md`, para você revisar depois. Dado pessoal,
autorização e segredo não se presumem: param num `BLOQUEIO`. O `/bkhar:loop --wave next` roda a
próxima onda sem os portões do `collaborative`, com até quatro tasks em paralelo, cada uma na sua
worktree. No fim da onda, a sessão principal integra, roda a suíte inteira e revisa a onda.

**O painel.** Para acompanhar, abra noutro terminal:

```
python ${CLAUDE_PLUGIN_ROOT}/scripts/dashboard.py .
```

Ele abre em `http://127.0.0.1:8765` e mostra as ondas, as tentativas, os bloqueios e o consumo por
modelo e agente. Por ele você responde a um bloqueio, pausa a onda ou troca o modelo de um papel; o
pedido é aplicado entre tentativas. O `/bkhar:status` mostra a mesma tabela no terminal.

Nenhum modo afrouxa os guardas, o RED antes do código, as quatro tentativas e a revisão de
segurança em área sensível e em diff de adapter. A volta para o `collaborative` é sempre permitida.

**O que você ensina.** Cada correção sua vira proposta candidata em `inbox/proposals/`. O
`/bkhar:retro` mostra as candidatas, e você promove cada uma a regra do projeto, do vault ou do kit,
ou a rejeita com motivo. É assim que o `collaborative` treina o `autonomous`.

**O que volta ao vault.** Além da correção, o projeto propõe a experiência que serve a outros: o
padrão que funcionou, com commit e teste; o caso de falha, com causa e correção; a ideia que se
firmou; o ADR que caiu. Promovida pelo `/bkhar:retro`, ela espera o `/bkhar:harvest`, que a escreve
na página do tema no vault. No projeto seguinte, a consulta que a equipe faz antes de perguntar
cita essa página, com ressalva quando outro projeto a desmentiu.

**Exercício.** No `treino-harness`, rode `/bkhar:mode` sem argumento.

**Confira.** A resposta mostra o modo atual, `collaborative`, e a prontidão nos três níveis. Com o
BRIEF do capítulo 8 aprovado, o que falta, se faltar, está em Execução.

### 12. Uma sessão de trabalho

Toda sessão segue o mesmo desenho:

1. **Abrir** com `/bkhar:brain`. Ele lê o `STATUS.md` e diz onde o projeto parou.
2. **Trabalhar** com os comandos e os ritos.
3. **Fechar** com `/bkhar:save`. Ele grava o estado para a próxima sessão.

O `/bkhar:save` atualiza só as seções do `STATUS.md` que a sessão mudou, acrescenta o marco no
`JOURNAL.md`, grava decisões em `decisions/` e os casos de defeito resolvido no `LEARNINGS.md`, e
levanta a experiência que vale propor ao vault. Os ritos não gravam estado durante
a conversa; o Gerente lista o que registrar, e o `save` grava.

O estado mora em arquivo, não no histórico do chat. Retomar custa a leitura de um arquivo, não a
reconstrução da conversa.

&#91;embedded content: uma sessão\]

**Exercício.** No `treino-harness`, rode `/bkhar:save`. Feche a sessão, abra outra e rode
`/bkhar:brain`.

**Confira.** O `/bkhar:brain` da sessão nova responde com o estado que o `/bkhar:save` gravou: o
próximo passo é o `/bkhar:feature` do esqueleto.

### 13. Usar com o Maestri

O [Maestri](https://www.themaestri.app) é um aplicativo de área de trabalho para agentes: um canvas
com terminais, notas e conexões. Com ele, cada papel da equipe roda no próprio terminal, e você vê o
`architect`, o `tester` e o `developer` trabalhando, em vez de só o resultado dos subagentes. Você
continua falando com um terminal só, o `manager`, que conduz a equipe e recebe todos os portões.

O uso é opcional. Sem configurar nada, o harness segue como nos capítulos anteriores, inclusive
dentro do Maestri. Para ligar:

1. Monte no canvas os terminais `manager`, `architect`, `developer`, `tester`, `quality`, `security`,
   `scribe` e `ops`, cada um com o seu comando e conectado só ao `manager`.
2. No `manager`, crie a nota de status: `maestri note create --name "status"`.
3. No `manager`, rode `/bkhar:maestri on` e siga o que ele pedir até o `check` passar.

A partir daí, `shape` e `arch` (e `prd` e `plan`, em projeto sem BRIEF) rodam no `architect`, e
`canonize`, `save` e `maintainability`, no `ops`, sem ocupar o `manager`. A montagem completa, as
rotinas e a recuperação de problemas estão no guia do Maestri, em
`docs/artefatos/maestri/guia-maestri.html`. A integração está em beta.

**Confira.** `/bkhar:maestri check` termina em `ok: manager, 6 papéis e a nota de status
conectados`.

### 14. Referência rápida

O caminho principal:

| Comando | Para quê | Onde rodar |
|---|---|---|
| `/bkhar:brain` | retomar: panorama ou estado do projeto | raiz do vault ou do projeto |
| `/bkhar:new-project --from` | criar o projeto a partir do material | raiz do vault |
| `/bkhar:shape` | montar e aprovar o BRIEF | raiz do projeto |
| `/bkhar:feature` | feature de uma vez: critérios, cenários e tasks | raiz do projeto |
| `/bkhar:loop --wave next` | implementar a próxima onda de tasks; `T-NNN` para uma só | raiz do projeto |
| `/bkhar:review` | revisão em painel | raiz do projeto |
| `/bkhar:save` | fechar a sessão | raiz do projeto |

Quando a parte pede:

| Comando | Para quê | Onde rodar |
|---|---|---|
| `/bkhar:ingest` | trazer conhecimento para `knowledge/` | raiz do vault |
| `/bkhar:note` | registrar material bruto | raiz do projeto |
| `/bkhar:canonize` | consolidar material grande, contraditório ou legado antes do shape | raiz do projeto |
| `/bkhar:arch` | arquitetura além da página do BRIEF | raiz do projeto |
| `/bkhar:library` | catálogo, dashboard e exportação para o vault | raiz do projeto |
| `/bkhar:ask` | perguntar a um agente | qualquer ponto |
| `/bkhar:panel` | decidir com dois ou três agentes | qualquer ponto |
| `/bkhar:mode` | ver ou trocar o modo de condução | raiz do projeto |
| `/bkhar:status` | estado da execução em ondas | raiz do projeto |
| `/bkhar:retro` | promover ou rejeitar o aprendizado candidato | raiz do projeto |
| `/bkhar:maintainability` | parecer de manutenibilidade de `app/` | raiz do projeto |
| `/bkhar:harvest` | consolidar a experiência dos projetos no vault | raiz do vault |
| `/bkhar:audit` | conferir deriva entre guias, sensores e estado | raiz do projeto ou do kit |
| `/bkhar:migrate` | trazer projeto do kit antigo `bks`; com `--to 4`, levar o projeto do `bkhar` à estrutura da 4.0.0 | raiz do projeto |
| `/bkhar:maestri` | ligar, desligar e conferir a equipe em terminais do Maestri | terminal `manager`, raiz do projeto |

Em projeto sem BRIEF valem ainda `/bkhar:prd`, `/bkhar:plan`, `/bkhar:refine`, `/bkhar:spec` e
`/bkhar:tasks`, a cadeia antiga. Com BRIEF, os três últimos são apelidos do `/bkhar:feature`.

O detalhe de cada comando, com passo a passo e exemplo, está no manual de comandos.

**Confira.** Você sabe qual comando abre e qual fecha toda sessão, `/bkhar:brain` e `/bkhar:save`,
e as três coisas que você aprova: o BRIEF, cada feature e o fim de cada onda.

## Histórico de versões

| Versão | Data | O que mudou |
|---|---|---|
| 2.1.0 | 2026-12-28 | Onda nos dois modos, com os três portões do `collaborative` e o harness congelado; a experiência que volta ao vault; o `save` por seção; o `migrate --to 4` |
| 2.0.0 | 2026-12-23 | Alinhado à 4.0.0: o projeto nasce do material (`--from`), o ciclo passa pelo BRIEF do `/bkhar:shape` e pela feature de uma vez do `/bkhar:feature`, com o icook de exemplo; prontidão pelo BRIEF; PRD, PLAN, ARCH e canonize como aprofundamento |
| 1.6.1 | 2026-12-01 | Versão do plugin referida à 3.1.1 |
| 1.6.0 | 2026-11-27 | Alinhado à 3.1.0: o `security` também em diff de adapter de entrada ou de banco |
| 1.5.0 | 2026-11-20 | Alinhado à 3.0: `/bkhar:tasks` no ciclo e na referência, `/bkhar:audit`, `--resume` do loop, Bash limitado do `architect` e ponteiro para o guia para quem chega |
| 1.4.0 | 2026-11-06 | Capítulo 13, "Usar com o Maestri", com o `/bkhar:maestri` e o ponteiro para o guia do Maestri |
| 1.3.0 | 2026-11-05 | Guia de preparação da máquina e dos provedores de modelo, apontando para o manual de comandos |
| 1.2.0 | 2026-11-04 | Capítulo 11, "Rodar no modo autônomo": prontidão, suposições, ondas, painel e `/bkhar:retro`; referência rápida com toda a 1.0.0 |
| 1.1.0 | 2026-11-04 | Ciclo com o plano e a arquitetura antes da especificação; biblioteca do projeto e `/bkhar:library` |
| 1.0.0 | 2026-10-19 | Primeira versão: instalação pelo repositório público, vault `bks-2brains`, ciclo, equipe da 0.9.0, LOOP-4 com passo 0 e sessão de trabalho |
