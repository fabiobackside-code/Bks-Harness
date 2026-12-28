---
tipo: manual
versao: 2.1.1
atualizado: 2026-12-28
---

# Manual de comandos do `bkhar`

Este manual descreve cada comando do plugin `bkhar`: para que serve, onde rodar, o que pergunta e o que grava. O `bkhar` é o antigo kit `bks`, renomeado, e conduz o ciclo de SDD (Spec-Driven Development) dentro do Claude Code.

Todo comando responde com o prefixo do plugin: `/bkhar:brain`, `/bkhar:save`. Os dois plugins, `bks` e `bkhar`, ficam instalados lado a lado até a Fase 7 da migração, e o mesmo comando existe nos dois prefixos, com o mesmo comportamento. Qual usar depende do projeto, como mostra a seção "Dois prefixos convivendo".

| Grupo | Comandos | Onde rodar |
|---|---|---|
| Entrada e vault | `brain`, `new-project`, `ingest` | raiz do vault (`brain` também roda na raiz do repo) |
| Partida: BRIEF e material | `shape`; opcionais `note` e `canonize`; sem BRIEF, `prd` e `plan` | raiz do repo (`shape`, `canonize` e `prd` aceitam a raiz do vault com o projeto) |
| Feature, arquitetura e biblioteca | `feature`; opcionais `arch` e `library`; apelidos `refine`, `spec` e `tasks` | raiz do repo |
| Execução e qualidade | `loop`, `review`, `maintainability`, `status` | raiz do repo |
| A equipe e os ritos | `ask`, `panel` | raiz do repo |
| Fechamento e migração | `save`, `migrate`, `mode`, `retro` | raiz do repo |
| Experiência | `harvest` | raiz do vault |

> Os comandos de projeto escrevem no repositório onde a sessão está aberta. Rodar da pasta errada grava no lugar errado. Na dúvida, abra uma sessão nova na pasta do projeto.

O vault é apontado pela variável `BKS_VAULT`. Neste manual, `${BKS_VAULT}` representa a raiz dele, e `${BKS_VAULT}/repos/{categoria}/{projeto}` é a raiz de um repo de projeto.

## Dois prefixos convivendo

O `bks` atende os projetos que ainda não migraram; o `bkhar` atende os migrados e os novos. Você toca os dois tipos de projeto ao mesmo tempo, cada um com o seu prefixo.

| Situação | Prefixo | Como reconhecer |
|---|---|---|
| Projeto ainda no kit antigo | `/bks:*` | não tem `.bkhar.json` na raiz; o `WORKFLOW.md` cita `/bks:` |
| Projeto migrado | `/bkhar:*` | passou pelo `/bkhar:migrate`: tem `.bkhar.json` e o `WORKFLOW.md` cita `/bkhar:` |
| Projeto novo, depois da Fase 2 | `/bkhar:*` | nasce pelo `/bkhar:new-project` |
| Raiz do vault (`brain`, `new-project`, `ingest`) | qualquer um | os dois leem o mesmo vault; prefira `/bkhar:*` depois da Fase 2 |

Os exemplos deste manual usam `/bkhar:*`. Num projeto não migrado, troque o prefixo por `/bks:` e o resto vale igual. Não misture os dois prefixos na mesma sessão de um projeto: o `STATUS.md` e o `JOURNAL.md` registram o comando usado.

Todos os exemplos usam o mesmo projeto fictício: `pix-comprovante`, categoria `backside`, perfil `backend`, uma API .NET que emite o comprovante de uma transferência Pix.

---

## Antes de instalar o harness

Esta seção prepara a máquina e escolhe de onde vêm os modelos. São três caminhos: o A é o padrão; o B e o C trocam o provedor de modelo. Em todos, o plugin `bkhar` é o mesmo.

| Caminho | Para quem | O que muda |
|---|---|---|
| A · Claude Code | padrão | nada: o `claude` usa a sua conta Anthropic |
| B · DeepSeek | quem usa créditos DeepSeek | o lançador `bkhar` aponta o Claude Code para a API (interface de programação) do DeepSeek |
| C · OpenRouter | quem quer variar de modelo com créditos OpenRouter | o lançador `bkhar` aponta o Claude Code para o OpenRouter, com o modelo que você escolher |

### Pré-requisitos

| Requisito | Para quê | Como conferir |
|---|---|---|
| Git | clonar o repositório do harness | `git --version` |
| Python 3 | scripts do harness e o lançador `bkhar` | `python --version` |
| Node.js | CLI (interface de linha de comando) do `design.md`, chamada por `npx` | `node --version` |

Docker não é pré-requisito da 1.1.0.

Depois de clonar o repositório do harness, instale as dependências do lançador:

```
python -m pip install -r requirements.txt
```

### Caminho A: Claude Code

1. Instale o Claude Code e autentique com `claude`.
2. Instale o plugin `bkhar` (comandos na seção de instalação do Treinamento).
3. Abra uma sessão num projeto e rode `/bkhar:brain`. Se responder com o estado do projeto, está de pé.

O `claude` direto continua funcionando como hoje. Para o lançador não injetar nada, deixe o provedor em `claude`:

```
bkhar provider set claude
```

### Chamar o `bkhar` de qualquer pasta

O lançador vive em `bin/`. Para chamar `bkhar` de qualquer pasta, ponha `bin/` no PATH (a lista de pastas onde o sistema procura executáveis). Um script faz isso, no escopo do usuário, sem duplicar a entrada.

No Windows (PowerShell):

```
powershell -ExecutionPolicy Bypass -File <pasta-do-harness>\bin\setup-path.ps1
```

Em shell POSIX (Linux e macOS):

```
sh <pasta-do-harness>/bin/setup-path.sh
```

Para desfazer: `-Remove` no `.ps1` e `--remove` no `.sh`. Abra um terminal novo depois de rodar.

Sem o script, o equivalente manual: no Windows, acrescente `<pasta-do-harness>\bin` ao PATH do usuário em Configurações, Variáveis de ambiente; em shell POSIX, acrescente ao `~/.bashrc` ou `~/.zshrc` a linha `export PATH="<pasta-do-harness>/bin:$PATH"`.

### Caminho B: DeepSeek

Faça o caminho A e depois configure o provedor:

```
bkhar provider set deepseek
```

Sem `--key`, a chave é pedida sem eco no terminal. Prefira assim: a chave não fica no histórico do shell. `--key <chave>` existe, mas deixa a chave no histórico.

O DeepSeek responde por dois modelos, e os dois raciocinam. A diferença é entre o `deepseek-v4-pro` (o mais forte) e o `deepseek-flash` (o mais rápido e barato). O harness liga cada rótulo de modelo do Claude Code a um deles:

| Rótulo | Modelo padrão | Flag que troca |
|---|---|---|
| `opus` | `deepseek-v4-pro` | `--reasoning <modelo>` |
| `sonnet` e `haiku` | `deepseek-flash` | `--chat <modelo>` |

Flag omitida mantém o padrão. O endereço e os modelos padrão vêm de `providers/deepseek.json`.

### Caminho C: OpenRouter

Faça o caminho A e depois configure o provedor. O modelo é obrigatório e vale para os três rótulos (`opus`, `sonnet` e `haiku`):

```
bkhar provider set openrouter --model <modelo>
```

A chave é pedida sem eco, como no caminho B.

### Usar e conferir

```
bkhar provider show
bkhar
bkhar -- <args do claude>
```

`provider show` mostra o provedor ativo e os modelos, com a chave mascarada. `bkhar` abre o `claude` com o provedor ativo. Tudo depois de `--` vai para o `claude` sem mudança.

### Onde fica a chave

A chave fica cifrada (AES-256-GCM) em `~/.bkhar/providers.json`. A chave mestra que a decifra não fica no arquivo: vive no cofre de credenciais do sistema (Windows Credential Manager, macOS Keychain ou Linux Secret Service), acessado pela biblioteca `keyring`. Nos provedores `deepseek` e `openrouter`, uma `ANTHROPIC_API_KEY` herdada do shell é esvaziada para não vazar para o provedor errado.

A cifra protege a chave em disco. Durante a sessão, a chave decifrada fica no ambiente do `claude`, na variável `ANTHROPIC_AUTH_TOKEN`. Tudo o que o `claude` inicia herda esse ambiente: comandos da ferramenta Bash, hooks e servidores MCP (Model Context Protocol). Instale só hooks e servidores MCP em que você confia.

### Nota: OpenClaude

O OpenClaude é um projeto de terceiros, com vários forks; alguns declaram derivar de código-fonte vazado do Claude Code. O harness não o configura nem o suporta. Um exemplo: <https://github.com/Twigpine/openclaude>. Se for usar, confira a licença antes.

## 1. O ciclo em uma passada

O caminho principal tem quatro passos e três aprovações: o BRIEF, uma vez por projeto, cada
feature e o fim de cada onda.

| Ordem | Comando | Onde | O que acontece |
|---|---|---|---|
| 1 | `/bkhar:brain` | vault ou repo | retoma: panorama dos projetos, ou o estado de um projeto |
| 2 | `/bkhar:new-project --from <pasta>` | vault | cria o repo com a estrutura e o perfil, e copia o material para `docs/input/` |
| 3 | `/bkhar:shape` | repo | o material vira o `docs/BRIEF.md`: contexto, escopo com critérios de aceite, fases, arquitetura em uma página, suposições com fonte e até cinco perguntas; você aprova uma vez |
| 4 | `/bkhar:feature <nome>` | repo | a fatia do BRIEF vira `specs/features/<nome>.md`, com regras, critérios, cenários e tasks; a primeira é o esqueleto que anda de ponta a ponta |
| 5 | `/bkhar:loop --wave next` ou `/bkhar:loop T-NNN` | repo | a onda dispara em paralelo as tasks sem dependência pendente, nos dois modos; no `collaborative`, para no início, no RED das sensíveis e no fim. Em cada task, o rito segue a classe: em `sensivel`, o `tester` escreve o teste que falha e o `developer` implementa; em `produto`, o `developer` escreve código e teste dos cenários; no máximo 4 tentativas; em `ferramenta`, implementação direta, sem arquivo de teste, fechada pelo linter e por uma execução no `smoke` |
| 6 | `/bkhar:review` | repo | revisão pelo painel da classe: nenhum em `ferramenta`, um revisor em `produto`, `tester`, `quality` e `security` em `sensivel` |
| 7 | `/bkhar:save` | repo | roteia decisões e specs, atualiza o `STATUS.md` por seção, acrescenta ao `JOURNAL.md`, regera a biblioteca, avisa o BRIEF defasado e levanta a experiência que volta ao vault |

Quando a parte pede, entram os opcionais:

| Comando | Quando |
|---|---|
| `/bkhar:note` | registrar material novo do autor em `docs/input/notas/` |
| `/bkhar:canonize` | material acima de 80 mil tokens, contraditório ou legado: consolida em `docs/CONTEXT.md`, que o shape lê. O `brief.py deep` diz quando |
| `/bkhar:arch` | a arquitetura precisa de mais que a página do BRIEF: modelos em `docs/library/architecture/` |
| `/bkhar:library` | catálogo e dashboard da biblioteca; com `export`, leva a biblioteca para `knowledge/` do vault |
| `/bkhar:maintainability` | parecer por aplicação de `app/` |

Projeto sem `docs/BRIEF.md` segue a cadeia antiga: `canonize`, `prd`, `plan`, `arch` aprovado como
portão, `refine` ou `spec` e `tasks`. Em projeto com BRIEF, o `refine`, o `spec` e o `tasks` são
apelidos do `/bkhar:feature`. Projeto que veio do kit antigo passa uma vez pelo `/bkhar:migrate`;
projeto do `bkhar` criado antes da 4.0.0 passa uma vez pelo `/bkhar:migrate --to 4`.

O `/bkhar:ingest` fica fora da sequência: alimenta a base de conhecimento do vault a qualquer momento. O `/bkhar:ask` e o `/bkhar:panel` entram em qualquer ponto em que surja uma dúvida ou uma decisão.

Quatro artefatos aparecem em todo o manual. O BRIEF diz o que o projeto vai ser. A feature (`specs/features/<nome>.md`) diz o que construir na fatia e como verificar, com as tasks. A task é a unidade que o `/bkhar:loop` implementa. O RED (teste escrito antes do código, ainda falhando) é o que o `tester` entrega no passo 0 do loop. Na cadeia antiga, a feature se divide em FEAT, TEST e TASK, três arquivos.

---

## 2. Entrada e vault

### `/bkhar:brain`

**Para que serve.** Retoma o trabalho. Na raiz do vault, monta o panorama de todos os projetos. Dentro de um repo, diz onde aquele projeto parou.

**Onde rodar.** Raiz do vault (modo panorama) ou raiz do repo de um projeto (modo projeto).

**Quando usar.** Primeira coisa de toda sessão.

**Pré-requisito.** Nenhum. O comando decide o modo pelo que encontra na pasta.

**O que ele faz, passo a passo.**

1. Descobre o modo: `STATUS.md` na raiz indica modo projeto; `repos/` com categorias indica modo panorama. Sem nenhum dos dois, pergunta onde trabalhar e para.
2. Se `BKS_VAULT` aponta para outra pasta, diz qual das duas está usando.
3. Modo projeto: lê o `STATUS.md`, a entrada mais recente do `JOURNAL.md` e o `.bks-profile.json`, se houver.
4. Modo projeto: responde em até seis linhas com onde parou, o que trava e o próximo passo.
5. Modo panorama: lê `workbench/profile.md` e, de cada projeto em `repos/*/*/`, só o `STATUS.md` e a data do `JOURNAL.md`.
6. Modo panorama: agrupa em ativo (entrada com menos de 30 dias), pausado e sem status, e fecha com uma sugestão de qual projeto seguir.

**O que produz.** Só texto na conversa. Nenhum arquivo.

**Exemplo.**

```
cd ${BKS_VAULT}
/bkhar:brain
→ ${BKS_VAULT} · 1 projeto · 1 ativo

  ATIVO
    pix-comprovante   backside   FEAT de emissão aprovada; TEST em revisão   2026-10-17

→ Pronto para seguir: pix-comprovante (aprovar o TEST da emissão).
→ Para trabalhar nele, abra uma sessão nova em ${BKS_VAULT}/repos/backside/pix-comprovante.

cd ${BKS_VAULT}/repos/backside/pix-comprovante
/bkhar:brain
→ Onde parou: "FEAT de emissão aprovada; TEST em revisão."
→ O que trava: nada.
→ Próximo passo: revisar specs/tests/TEST-emissao-comprovante.md e aprovar.
```

**Cuidados.**

- O panorama pula `repos/old/`, que é arquivo morto.
- O panorama não abre `specs/`, `decisions/` nem código. Para detalhe, entre no projeto.
- Se o `STATUS.md` estiver defasado em relação ao `JOURNAL.md` ou ao git, o comando avisa e oferece atualizar. Ele não atualiza sozinho.
- A partir da raiz do vault, o comando não continua o trabalho de um projeto. Abra a sessão na pasta dele.

### `/bkhar:new-project`

**Para que serve.** Cria um projeto novo com a estrutura canônica e o perfil escolhido. É o único ponto de entrada para começar um projeto.

**Onde rodar.** Raiz do vault, a pasta que contém `repos/`.

**Quando usar.** Ao iniciar um projeto do zero, ou com `--from <pasta>` quando o contexto já existe em arquivos.

**Pré-requisito.** Saber o nome, a categoria e o que o projeto vai gerar; com `--from`, uma pasta com o material de um projeto só.

**O que ele faz, passo a passo.**

1. Pergunta, numa única rodada, o nome (vira o diretório, em kebab-case), a categoria e o perfil.
2. Lê `profiles/{perfil}.md` e pergunta só os eixos e as questões que o perfil usa.
3. Mostra caminho, perfil e eixos, e espera o aceite. Nada é criado antes disso.
4. Copia o esqueleto para `${BKS_VAULT}/repos/{categoria}/{nome}/` e preenche os arquivos iniciais.
5. Roda `git init`, instala os guardas (`scripts/install_guards.py`, com o host do `git_host`) e faz o primeiro commit com a estrutura e os guardas.
6. Informa, em até cinco linhas, onde criou, qual perfil e o primeiro comando a rodar.

**Com `--from <pasta>`.** A pasta traz `.md`, `.txt`, `.htm`, `.html` e `.pdf`, em qualquer subpasta. Antes do passo 1:

1. `scripts/context_intake.py scan` mostra os aceitos, o custo estimado de leitura, os ignorados e os duplicados. Acima de 100 mil tokens, o comando pergunta se lê tudo.
2. O modelo lê o material (HTML pelo `context_intake.py text`, sem marcação). Se você deu o nome ou o material nomeia o projeto, ele só confere se está livre (`context_intake.py names`); senão, sugere três.
3. Monta as lacunas em dois blocos, cada item `coberto`, `parcial` ou `ausente` com a fonte. No bloco da definição do projeto (perfil, categoria, stack, rigor e eixos do perfil), o que o material responde vira sugestão. No bloco do contexto ficam as seções do canônico.
4. Numa rodada só, você confirma nome, categoria e perfil e responde só o que a definição deixou em aberto.
5. Na criação, o material é organizado na estrutura do projeto: `scope`, `interviews`, `research` e `assets` em `docs/input/`, e o que é tela ou protótipo em `docs/design/`. O `context_intake.py copy` copia sem sobrescrever e sem tocar a origem, e os dois blocos viram `docs/input/LACUNAS.md`.
6. Depois do primeiro commit, o comando oferece rodar o `/bkhar:canonize` sobre o projeto novo, da raiz do vault, para ele nascer com o `docs/CONTEXT.md`.

Os perfis disponíveis:

| Perfil | Gera |
|---|---|
| `docs` | escopo, arquitetura, apresentação, sem código |
| `fullstack` | projeto completo faseado: docs, design, front, back, banco, infra |
| `frontend` | design, mocks, componentes, integração |
| `backend` | API, domínio, persistência, scripts |
| `component` | biblioteca, SDK, pacote |
| `infra` | infraestrutura como código, pipeline, observabilidade |
| `data` | ETL (extração, transformação e carga), modelagem, BI (inteligência de negócio) |
| `legacy-docs` | documentar um legado, sem alterá-lo, até as histórias e FEATs do sistema como está em `docs/input/legado/` |
| `reengineering` | documentar e reescrever um legado |
| `agent` | agente de IA (inteligência artificial): `n8n`, LangGraph em TypeScript ou Python, Claude Agent SDK |

Os eixos que o perfil pode perguntar:

| Eixo | Valores | Padrão |
|---|---|---|
| `output` | `md`, `html` | `md` |
| `architecture_renderer` | `mermaid`, `archify`, `togaf`, `c4` | `mermaid` |
| `frontend_target` | `web`, `mobile`, `both` | `web`, só em `frontend` e `fullstack` |
| `rigor` | `poc`, `mvp`, `completo` | `completo`; `producao` dos projetos antigos vale `completo`. Em `poc`, nenhuma task roda acima de `produto` |
| `agent_runtime` | `n8n`, `langgraph-ts`, `langgraph-py`, `claude-agent-sdk` | sem padrão, só no perfil `agent`; o comando mostra vantagens e onde cada um se aplica |
| `git_host` | `github`, `gitlab`, `none` | `github`; decide o CI dos guardas, e `none` instala só o pre-commit |

**O que produz.** Em `${BKS_VAULT}/repos/{categoria}/{nome}/`:

- `.bks-profile.json` com perfil, categoria e eixos
- `STATUS.md` com fase de levantamento e a primeira ação concreta
- `WORKFLOW.md` só com as fases do perfil
- `JOURNAL.md` com a entrada "Projeto criado"
- `README.md` e `CLAUDE.md` a partir dos templates `PROJECT-README.md` e `REPO-CLAUDE.md`
- as pastas do esqueleto: `app/`, `brain/`, `decisions/`, `docs/`, `outputs/`, `specs/`
- `.bkhar/guards/` com a cópia dos guardas, `.githooks/pre-commit` e o CI do host
- o repositório git com o primeiro commit

Os templates são resolvidos primeiro em `${BKS_VAULT}/workbench/templates/` e, na falta, no plugin.

**Exemplo.**

```
cd ${BKS_VAULT}
/bkhar:new-project
→ Nome do projeto? — pix-comprovante
→ Categoria (backside, w3, private)? — backside
→ Perfil? — backend
→ Stack? — .NET
→ Banco? — PostgreSQL
→ Mensageria? — nenhuma
→ Autenticação? — provedor externo
→ Saída md ou html? — md
→ Renderer de arquitetura? — mermaid
→ Rigor? — completo

→ Vou criar:
    ${BKS_VAULT}/repos/backside/pix-comprovante/
    perfil backend · output md · renderer mermaid · rigor completo
  Confirma? — sim

→ Criado em repos/backside/pix-comprovante (backend).
→ Primeiro comando: /bkhar:note com o material de entrada.
→ Abra uma sessão nova na pasta do projeto para trabalhar nele.
```

**Cuidados.**

- Um projeto por vez. Pedindo vários, o comando cria o primeiro e pergunta se segue.
- Nome que já existe não é sobrescrito. O comando pergunta se é outro nome ou se é para abrir o existente.
- Categoria que não existe em `repos/` exige confirmação antes de criar a pasta.
- Perfil errado custa caro depois. Se a descrição não casar com o perfil, o comando avisa em uma linha; a escolha é sua.
- O projeto `docs` não recebe pergunta sobre banco, e o `component` não recebe pergunta sobre frontend.

### `/bkhar:ingest`

**Para que serve.** Leva conhecimento para a base transversal do vault, em `${BKS_VAULT}/knowledge/`. Aceita uma fonte, um lote ou uma pasta de entrada.

**Onde rodar.** De qualquer pasta. O comando opera sempre sobre `${BKS_VAULT}/knowledge/`, e os caminhos do argumento são relativos a ela.

**Quando usar.** Quando um artigo, livro, paper ou vídeo merece virar página permanente da wiki. Também para arquivar uma nota pessoal de prospecção e para registrar um artigo seu já publicado como experiência.

**Pré-requisito.** A fonte salva em `raw/`, um link, a tabela de lote ou arquivos em `raw/_inbox/`.

**Argumentos.** O caminho ou a URL da fonte. Sem argumento, assume `raw/_inbox/`.

| Chamada | Efeito |
|---|---|
| `/bkhar:ingest raw/papers/nome.pdf` | ingere um PDF |
| `/bkhar:ingest raw/articles/nome.md` | ingere um artigo já salvo em Markdown |
| `/bkhar:ingest raw/articles/nome.html` | ingere uma página web salva localmente |
| `/bkhar:ingest raw/videos/nome-transcrição.md` | ingere a transcrição de um vídeo |
| `/bkhar:ingest raw/notas-pessoais/nome.md` | arquiva uma nota pessoal, sem curar |
| `/bkhar:ingest raw/autorais/nome.docx` | registra um artigo autoral publicado (também `.md` ou `.pdf`) |
| `/bkhar:ingest https://exemplo.com/artigo` | busca o link, salva cópia em `raw/` e ingere |
| `/bkhar:ingest tools/batch-ingest.md` | processa a tabela de lote |
| `/bkhar:ingest raw/_inbox/` | classifica e processa tudo da pasta |

**O que ele faz, passo a passo.**

1. Classifica a natureza da fonte: externa (de terceiro, vai ser curada), nota pessoal (preservada como está) ou artigo autoral publicado (registrado como experiência). Na dúvida, pergunta.
2. Fonte externa: lê, resume, extrai conceitos e cria ou atualiza a página certa em `wiki/`.
3. Link ainda não salvo: grava antes uma cópia em `raw/articles/<slug>.md`, com a URL no frontmatter.
4. Nota pessoal: copia para `wiki/prospecções/<slug>.md` com `type: "prospecção"` ou `"reflexao"`, sem reescrever a ideia.
5. Artigo autoral: grava `wiki/experiencia/artigos/<slug>.md` com `type: "artigo-autoral"` e as seções Publicação, Teses (na voz do autor, com trecho citado), Experiência que sustenta, Conecta com e Original. Data e link da publicação faltando: pergunta.
6. Lote: processa uma fonte por vez, da prioridade `high` para a `low`, e imprime uma linha por fonte.
7. Pasta de entrada: move cada arquivo para a subpasta certa de `raw/` e ingere pela regra do tipo.
8. Atualiza `wiki/index.md` e `wiki/log.md` ao fim de cada fonte.

**O que produz.**

- páginas em `${BKS_VAULT}/knowledge/wiki/`, em `wiki/prospecções/` para nota pessoal ou em `wiki/experiencia/artigos/` para artigo autoral
- cópia da fonte em `raw/` quando veio de link ou da `_inbox`
- registro em `wiki/index.md` e `wiki/log.md`

**Exemplo.**

```
/bkhar:ingest raw/papers/hexagonal-architecture.pdf
→ Cria wiki/architecture/hexagonal-architecture.md e registra em index.md e log.md.

/bkhar:ingest raw/_inbox/
→ Classifica 3 arquivos:
    padroes-de-idempotencia.pdf      → raw/papers/
    palestra-pix-transcrição.md      → raw/videos/
    ideia-comprovante-offline.md     → nota pessoal? — sim → raw/notas-pessoais/
→ ✓ [high]   raw/papers/padroes-de-idempotencia.pdf → wiki/patterns/idempotencia.md
→ ✓ [medium] raw/videos/palestra-pix-transcrição.md → wiki/concepts/pix.md (atualizada)
→ ✓ [low]    raw/notas-pessoais/ideia-comprovante-offline.md → wiki/prospecções/comprovante-offline.md
→ wiki/index.md e wiki/log.md atualizados.
```

**Cuidados.**

- `raw/` é imutável. A fonte original nunca é editada; a exceção é `raw/notas-pessoais/`, que cresce por seção de data.
- Sem conteúdo extraível (PDF protegido, vídeo sem transcrição, link pago), o comando para e diz isso. Ele não inventa a partir do nome do arquivo.
- O comando não transcreve áudio. Um `.mp4` exige antes a transcrição em `.txt`, `.md` ou `.srt`.
- Fonte já registrada em `wiki/log.md` não é reprocessada sem pedido explícito.
- Material de domínio de um projeto não passa por aqui. Ele vai para o `brain/` do próprio projeto.

---

## 3. Partida: BRIEF e material

### `/bkhar:shape`

**Para que serve.** Monta o `docs/BRIEF.md`, o documento único de partida do projeto: contexto,
escopo com critérios de aceite, fases, arquitetura em uma página, suposições com fonte e no máximo
cinco perguntas. Aprovado uma vez, substitui o PRD, o PLAN e o ARCH como portão da especificação.

**Onde rodar.** Raiz do repo do projeto.

**Quando usar.** Logo depois do `/bkhar:new-project`, e com `--update` quando o `brief.py stale`
acusar que o CONTEXT ganhou versão ou que entrou ADR depois do BRIEF (documento de partida).

**Pré-requisito.** Material em `docs/input/` ou `docs/design/`, ou o `docs/CONTEXT.md`.
Quando o material é grande ou há legado, o `brief.py deep` sugere rodar o `/bkhar:canonize` antes.

**O que ele faz, passo a passo.**

1. Decide, pelo `brief.py deep`, se o material pede o canonize antes.
2. Lê o CONTEXT, ou o material direto, mais `LACUNAS.md`, `decisions/` e `specs/features/`.
3. Consulta o projeto, o vault, os irmãos e as skills antes de perguntar: o que tem fonte vira
   suposição, com cenário do projeto.
4. Escreve o BRIEF pelo modelo e confere com o `brief.py check`.
5. Mostra as suposições irreversíveis e as perguntas numa rodada só; as respostas entram em
   `Decisão:`.
6. Com o ok, o `brief.py approve` grava `status: aprovado`. Decisão irreversível vira ADR.

**Exemplo.**

```
cd ${BKS_VAULT}/repos/backside/icook
/bkhar:shape
→ brief.py deep: o /bkhar:shape lê o material direto
  leitura estimada: material ~44743, contexto ~10352, total ~55095
→ Lidos: docs/CONTEXT.md v1 e docs/input/research/01 a 07
→ Gerado docs/BRIEF.md v1 (status: rascunho), 9 suposições, 4 perguntas:
  S3  categorias de restrição médica ficam para a fase 2 [research/05-riscos §3]
  P1  de quem sai a taxa da plataforma?
      Cenário: a meia diária da Dona Cleide custa R$ 200.
      A — do cozinheiro: ela recebe R$ 164, menos que uma diária de limpeza
      B — do cliente: o ticket vai a R$ 236, R$ 31,75 por refeição
      Recomendação: B, com a taxa visível na tela
→ Responda em Decisão: de cada pergunta e aprove.
```

**Cuidados.**

- Suposição irreversível sem fonte não entra no BRIEF: vira pergunta.
- O `--update` muda só as linhas que a diferença atinge e volta o BRIEF para `rascunho`.

### `/bkhar:note`

**Para que serve.** Opcional. Escreve ou atualiza uma nota viva em `docs/input/notas/` do projeto. É material bruto do autor para o `/bkhar:canonize`, nunca decisão fechada.

**Onde rodar.** Raiz do repo do projeto.

**Quando usar.** Sempre que tiver uma ideia, uma observação ou um apontamento de especialista sobre o projeto.

**Pré-requisito.** Nenhum. Na primeira vez, o comando cria a pasta.

**Argumentos.** `<assunto> [--folder <subpasta>]`.

- `<assunto>` vira o nome do arquivo em `SCREAMING-KEBAB.md`, sem data: "regras de emissão" vira `REGRAS-DE-EMISSAO.md`.
- `--folder <subpasta>` grava em `docs/input/notas/<subpasta>/`, para a fila de um colaborador externo.

**O que ele faz, passo a passo.**

1. Na primeira vez, pergunta a hierarquia de fontes do projeto e cria `docs/input/notas/LEIA-ME.md`. Sem resposta, a seção fica `[EM ABERTO]`.
2. Confere se o `docs/BRIEF.md` ou o `docs/CONTEXT.md` já tem decisão que colide com o assunto. Se colidir, declara o conflito na nota, com o argumento.
3. Nota nova: cria com o título e o conteúdo, marcando a procedência de cada trecho.
4. Nota existente: acrescenta uma seção `## Estado em YYYY-MM-DD` com o que mudou. O texto anterior fica.
5. Atualiza a tabela `## Índice` do `LEIA-ME.md`.
6. Reporta o arquivo e a seção alterados, o conflito sinalizado, se houve, e o próximo passo.

As marcas de procedência:

| Marca | Significa |
|---|---|
| `[AUTOR]` | decisão ou observação do autor, com autoridade sobre produto e arquitetura |
| `[PESQUISA]` | resultado de rodada de pesquisa técnica |
| `[INFERIDO]` | leitura do agente, precisa de validação |
| `[EM ABERTO]` | lacuna reconhecida |

**O que produz.**

- `docs/input/notas/LEIA-ME.md`, na primeira execução
- `docs/input/notas/[<subpasta>/]<ASSUNTO>.md`, criada ou com seção nova

**Exemplo.**

```
cd ${BKS_VAULT}/repos/backside/pix-comprovante
/bkhar:note regras de emissão
  O comprovante só sai depois da liquidação. Precisa do identificador
  fim a fim da transação. Não sei se o PDF é gerado na hora ou sob demanda.

→ docs/input/notas/ não existe. Qual a hierarquia de fontes deste projeto?
  — normativo do regulador > especialista de pagamentos > cânone interno
→ Criei docs/input/notas/LEIA-ME.md.
→ Criei docs/input/notas/REGRAS-DE-EMISSAO.md:
    [AUTOR] o comprovante só sai depois da liquidação
    [AUTOR] exige o identificador fim a fim da transação
    > [!uncertain] PDF gerado na hora ou sob demanda?
→ Índice do LEIA-ME atualizado.
→ Próximo passo: com notas suficientes sobre o assunto, rode /bkhar:canonize.
```

**Cuidados.**

- Rascunho nunca é escrito como decisão fechada.
- Incerteza vai como `> [!uncertain]`, nunca como afirmação.
- Nota que contradiz o BRIEF ou o CONTEXT diz isso com o argumento. A mudança não entra em silêncio.
- `docs/input/notas/` é a única parte editável de `docs/input/`. O resto é imutável.

### `/bkhar:canonize`

**Para que serve.** Opcional: o `/bkhar:shape` lê o material direto quando ele cabe. Consolida o material de pesquisa e design de um projeto num contexto canônico único, `docs/CONTEXT.md`. É a entrada do `/bkhar:shape` e, sem BRIEF, do `/bkhar:prd`.

**Onde rodar.** Raiz do repo do projeto. Também roda na raiz do vault: aí pergunta qual projeto.

**Quando usar.** Quando o `brief.py deep` aponta material grande (acima de 80 mil tokens) ou legado em `docs/input/legado/`, ou quando as fontes se contradizem. Depois de juntar material suficiente, e de novo sempre que entrar material novo ou spec e decisão novas. Rodar várias vezes é o uso normal.

**Pré-requisito.** O projeto existe e tem algo em `docs/input/` ou `docs/design/`. Com as duas pastas vazias, o comando avisa e para.

**O que ele faz, passo a passo.**

1. Lê o `docs/input/` inteiro, com todas as subpastas (`scope/`, `interviews/`, `research/`, `assets/`, `notas/`, `legado/` e as que o projeto criar), a partir do inventário do `context_intake.py scan`, mais `docs/design/`, `specs/features/`, `specs/tests/` e `decisions/`, se existirem. A pauta `docs/input/LACUNAS.md` do `--from` alimenta as lacunas do canônico.
2. Monta o rascunho com, no mínimo: propósito, personas, escopo dentro e fora, decisões já fixadas, lacunas e glossário. Cada afirmação relevante cita a fonte.
3. Em "Decisões já fixadas", o que vem de `decisions/` e `specs/` vence o material de `docs/input/`.
4. Onde o material diverge ou é ambíguo, marca `> [!uncertain]` e lista as perguntas em `## Perguntas em aberto`.
5. Se o projeto referencia uma skill, confronta o `SKILL.md` com o que o projeto fez e registra as divergências como aprendizado ou exceção.
6. Se já existe um `CONTEXT.md`, sobrescreve e incrementa a versão; o git guarda a anterior. Num projeto ainda não migrado, o antigo de `docs/canonical/` sai depois de gravado o novo.
7. Grava o critério da consolidação em `docs/prompts/` e reporta o que entrou, as perguntas em aberto e o próximo passo.

**O que produz.**

- `docs/CONTEXT.md`, com frontmatter `projeto`, `version`, `status`, `atualizado` e `fontes`
- `docs/prompts/prompt-canonize-{YYYY-MM-DD}.md`

**Exemplo.**

```
cd ${BKS_VAULT}/repos/backside/pix-comprovante
/bkhar:canonize
→ Lidos: docs/input/notas/REGRAS-DE-EMISSAO.md, docs/input/notas/ARQUITETURA-PRETENDIDA.md,
         docs/input/research/manual-do-regulador.pdf
→ Gerado docs/CONTEXT.md v1 (status: rascunho).
→ Perguntas em aberto: 2
    - PDF gerado na hora ou sob demanda?
    - Comprovante de transação devolvida é emitido?
→ Divergências com skills: nenhuma.
→ Próximo passo: revise o CONTEXT.md e rode /bkhar:shape; um BRIEF que já existe
  fica defasado e pede /bkhar:shape --update.
```

**Cuidados.**

- O comando não lê `app/`: é código, não escopo. O `brain/` do projeto e o vault entram pelo protocolo de consulta, como fonte de suposição, e não como material a consolidar.
- Nada inventado para fechar lacuna vira canônico. Lacuna é marcada como incerta e vira pergunta.
- Contradição entre decisão fechada e intenção original não é incerteza: a decisão venceu, e a mudança fica registrada em `## O que mudou desde v{N}`.
- A skill não é editada daqui. O aprendizado é reportado para quem a mantém.
- Se `app/` tiver código, o reporte sugere o `/bkhar:maintainability`.

### `/bkhar:prd`

**Para que serve.** Só em projeto sem BRIEF: com o `/bkhar:shape`, o BRIEF faz o papel do PRD. Gera o PRD do projeto a partir do contexto canônico já consolidado. É a ponte entre o `/bkhar:canonize` e o `/bkhar:spec`.

**Onde rodar.** Raiz do repo do projeto. Também roda na raiz do vault: aí pergunta qual projeto.

**Quando usar.** Quando o `CONTEXT.md` foi revisado e está pronto para virar requisito formal.

**Pré-requisito.** `docs/CONTEXT.md` existe, com status pelo menos `rascunho`. Sem ele, o comando para e manda rodar o `/bkhar:canonize`.

**O que ele faz, passo a passo.**

1. Lê o `CONTEXT.md` e o PRD anterior, se houver, para não regredir no que já foi decidido.
2. Usa a estrutura de PRD da skill `bks-sdd`, se disponível. Sem ela, gera as seções padrão.
3. Rastreia cada requisito até uma seção do `CONTEXT.md`. Lacuna real é apontada antes de qualquer suposição.
4. Sobrescreve o PRD anterior, com a versão incrementada no frontmatter; o git guarda a anterior.
5. Reporta o PRD e o próximo passo.

As seções padrão: problema, objetivo e métrica de sucesso, personas, escopo e fora de escopo, requisitos funcionais numerados, requisitos não funcionais, fases sugeridas, riscos, perguntas em aberto herdadas.

**O que produz.**

- `docs/PRD-{projeto}.md`, com frontmatter `projeto`, `version`, `baseado_em`, `status` e `atualizado`

**Exemplo.**

```
cd ${BKS_VAULT}/repos/backside/pix-comprovante
/bkhar:prd
→ Gerado docs/PRD-pix-comprovante.md v1
  (baseado_em: docs/CONTEXT.md v2, status: rascunho).
→ Requisitos funcionais: RF-01 emitir comprovante após liquidação,
  RF-02 consultar comprovante pelo identificador fim a fim, ...
→ Pergunta herdada que ainda bloqueia: comprovante de transação devolvida.
→ Próximo passo: revise o PRD, feche o que está em aberto e rode /bkhar:spec
  na raiz deste repo para a primeira feature.
```

**Cuidados.**

- PRD nunca sai direto de `docs/input/` ou `docs/design/`.
- A partir daqui, o `/bkhar:spec` cita só o `docs/CONTEXT.md` e o PRD. Se uma spec precisar de algo de `docs/input/`, o canônico ficou incompleto: rode o `/bkhar:canonize` de novo.

### `/bkhar:plan`

**Para que serve.** Só em projeto sem BRIEF: com o `/bkhar:shape`, as fases do BRIEF fazem o papel do plano. Gera o plano macro do projeto a partir do PRD: em que ordem as partes entram e o que fecha cada fase. É a ponte entre o `/bkhar:prd` e a especificação por fase.

**Onde rodar.** Raiz do repo do projeto.

**Quando usar.** No perfil `fullstack`, sempre, logo depois do PRD revisado: o plano é obrigatório ali. Nos outros perfis, quando o escopo é grande o bastante para pedir faseamento; o comando avisa que é opcional e pergunta se segue.

**Pré-requisito.** `docs/PRD-{projeto}.md` existe. Sem ele, o comando para e manda rodar o `/bkhar:prd`.

**O que ele faz, passo a passo.**

1. Lê o `.bks-profile.json` para saber se o plano é obrigatório.
2. Lê o PRD, o `CONTEXT.md` e o plano anterior, se houver.
3. Gera o plano pela estrutura da skill `bks-sdd` (`plan-structure.md`): visão geral, fases, features previstas, dependências externas, assunções, questões em aberto e fontes.
4. No `fullstack`, ordena banco, backend, frontend (conforme o `frontend_target`), componentes e infraestrutura. Fase que não está no PRD não entra.
5. Rastreia cada fase e cada feature até um requisito do PRD. Lacuna é apontada antes de qualquer suposição.
6. Sobrescreve o plano anterior, com a versão incrementada; o git guarda a anterior.

**O que produz.**

- `outputs/PLAN-{projeto}.md`, com frontmatter `projeto`, `version`, `baseado_em`, `status` e `atualizado`

**Exemplo.**

```
cd ${BKS_VAULT}/repos/private/poc-wrh-ponto
/bkhar:plan
→ Gerado outputs/PLAN-poc-wrh-ponto.md v1
  (baseado_em: docs/PRD-poc-wrh-ponto.md v1, status: rascunho).
→ Fase 1 — banco e API de registro de ponto (RF-01, RF-02)
  Fase 2 — web em React (RF-03)
  Fase 3 — mobile em Flutter (RF-04)
  Fase 4 — Docker Compose e observabilidade (RNF-02)
→ Próximo passo: revise o plano; aprovado, rode /bkhar:arch e depois
  /bkhar:refine para as features da Fase 1.
```

**Cuidados.**

- O plano não escreve FEAT, TEST nem TASK. Diz a ordem; a especificação acontece por fase.
- Refasear não pede PRD novo: rode o `/bkhar:plan` de novo, e a versão anterior vai para o histórico.

---

## 4. Feature, arquitetura e biblioteca

### `/bkhar:feature`

**Para que serve.** Especifica uma feature de uma vez: a FEAT, os cenários de teste e as tasks num
arquivo só, `specs/features/<nome>.md`, aprovado uma vez. Substitui o `refine`, o `spec` e o `tasks`
em projeto com BRIEF.

**Onde rodar.** Raiz do repo do projeto.

**Quando usar.** Com o `docs/BRIEF.md` aprovado, uma vez por fatia. A primeira feature do projeto é o
esqueleto que anda de ponta a ponta.

**Pré-requisito.** BRIEF aprovado e em dia. Sem ele, o comando para e manda rodar o `/bkhar:shape`.

**O que ele faz, passo a passo.**

1. Escolhe a fase e os critérios de aceite do BRIEF que a feature fecha.
2. O `architect`, o `tester` e o `security` fazem até três perguntas cada; o protocolo de consulta
   transforma em suposição o que tem fonte, e sobe no máximo cinco ao usuário.
3. O `architect` escreve a FEAT, o `tester` os cenários (um por critério, com a origem) e o
   `architect` as tasks (uma por peça, com quem a consome).
4. O `feature.py check` recusa cenário sem critério de origem e peça sem consumidor.
5. Com o ok, o `feature.py approve` grava `status: aprovada`, e o próximo passo é o `/bkhar:loop`.

**Exemplo.**

```
cd ${BKS_VAULT}/repos/backside/icook
/bkhar:feature reserva-por-especialidade
→ specs/features/ vazia: esta é a primeira feature, fatia: esqueleto
  Fase 1 do BRIEF, fecha CA-01 e CA-02
→ 6 perguntas da equipe; 4 viraram suposição com fonte, 2 sobem:
  1 (security) o endereço da cliente aparece para a cozinheira antes da reserva aceita?
  2 (tester)   duas reservas no mesmo horário da mesma cozinheira: a segunda recusa ou entra em espera?
→ Gerado specs/features/reserva-por-especialidade.md (status: rascunho)
  3 regras, 2 critérios, 4 cenários, 5 tasks (T-001 a T-005)
→ feature.py check: ok
→ Aprova? Próximo passo: /bkhar:loop T-001
```

**Cuidados.**

- Task com status diferente de `Pendente` nunca é reescrita.
- O ID da primeira task sai do `feature.py next-id`, para não repetir número de outra spec.

### `/bkhar:arch`

**Para que serve.** Opcional com BRIEF, que já traz a arquitetura em uma página; portão da especificação só sem BRIEF. Elabora a arquitetura do projeto para aprovação: o índice ARCH (`docs/library/architecture/ARCH-{projeto}.md`) e um modelo por arquivo em `docs/library/architecture/models/`. É portão nos dois modos: sem ARCH e modelos aprovados, nenhuma FEAT começa.

**Onde rodar.** Raiz do repo do projeto.

**Quando usar.** Com o PRD e o PLAN aprovados, antes do primeiro `/bkhar:refine` ou `/bkhar:spec`. De novo com `--update` sempre que o aviso de defasagem aparecer.

**Pré-requisito.** `PRD-{projeto}.md` e `PLAN-{projeto}.md` com `status: aprovado`.

**O que ele faz, passo a passo.**

1. Confere o PRD e o PLAN aprovados. Um `outputs/ARCH-{projeto}.md` do layout anterior entra como insumo e é apagado depois do índice novo; o git guarda a versão antiga.
2. Carrega a skill `bks-arch`: notação, paleta, escolha do diagrama e o motor de `axes.architecture_renderer` (Mermaid por padrão; archify, C4 ou TOGAF quando o perfil pede). As lentes de system design dão o conteúdo de dado, API, mensageria, infraestrutura e telemetria.
3. Escolhe os modelos que o PRD justifica, um por pergunta: `c4-contexto`, `c4-container`, `dados`, `sequencia-<fluxo>`, `fronteiras-sensiveis`, `implantacao`; `c4-componente` e `ciclo-de-vida-<entidade>` quando a pergunta existe.
4. Escreve cada modelo com frontmatter (`modelo`, `version`, `status: rascunho`, `baseado_em`, `fontes`, `atualizado`), a pergunta, o diagrama, a legenda e as decisões com o requisito de origem. Saída que não é texto vai para `render/`.
5. Escreve o índice ARCH: visão, bounded contexts, tabela dos modelos, decisões de pipeline, riscos e questões em aberto. Decisão estrutural nova vira ADR.
6. Atualiza o `README.md` e roda `library.py index` e `library.py build`.
7. Pede a aprovação: você muda `status` para `aprovado` no ARCH e em cada modelo.

Com `--update`, roda antes `library.py stale` e refaz só os documentos apontados.

**O que produz.**

- `docs/library/architecture/ARCH-{projeto}.md` e `docs/library/architecture/models/*.md`
- `docs/library/architecture/render/`, quando o motor gera imagem ou HTML
- `README.md`, `outputs/library/LIBRARY.md` e `outputs/library/index.html` atualizados

**Exemplo.**

```
cd ${BKS_VAULT}/repos/backside/pix-comprovante
/bkhar:arch
→ PRD v2 e PLAN v1 aprovados; motor: mermaid
→ Modelos (status: rascunho):
    c4-contexto            quem usa a emissão e com quem ela fala
    c4-container           API .NET · worker de emissão · PostgreSQL · fila
    dados                  comprovante, transação, assinatura
    sequencia-emissao      do pedido à liquidação
    fronteiras-sensiveis   onde vivem CPF e chave PIX
→ Índice: docs/library/architecture/ARCH-pix-comprovante.md
→ Aprove o ARCH e cada modelo para liberar o /bkhar:refine.
```

**Cuidados.**

- A aprovação é sua, nos dois modos. No `autonomous`, a prontidão só concede o modo com o ARCH e os modelos aprovados e em dia.
- Um modelo fica defasado quando um ADR, um contrato ou o PLAN muda depois do `atualizado` dele. O `/bkhar:save`, o `/bkhar:brain` e o fim de cada onda avisam; o `--update` refaz.
- FEAT que contradiz um modelo aprovado não entra: a mudança vira ADR e `--update`.

### `/bkhar:library`

**Para que serve.** Mantém a biblioteca do projeto, a wiki que reúne canônicos, arquitetura, contratos, specs, decisões, ilustrações e histórico, e a leva para o vault.

**Onde rodar.** Raiz do repo do projeto.

**Subcomandos.**

| Uso | Faz |
|---|---|
| `/bkhar:library` ou `build` | regera o catálogo `outputs/library/LIBRARY.md` e o dashboard `outputs/library/index.html`, e mostra o que está defasado |
| `/bkhar:library stale` | lista os modelos da arquitetura defasados e o motivo |
| `/bkhar:library export` | escreve a biblioteca em `${BKS_VAULT}/knowledge/wiki/projetos/{projeto}/` |

**O dashboard.** Página estática, sem servidor: visão (a frase do `STATUS.md`), canônicos, arquitetura com os diagramas renderizados, contratos, linha do tempo das specs, das decisões e do diário, decisões, histórico e ilustrações. O catálogo lista cada artefato com status, versão, data e caminho. Os dois são versionados e o `/bkhar:save` os regera.

**A exportação.** O destino vem de `library.export` no `.bks-profile.json`; sem a chave, o comando recusa. Cada documento vira uma página com o frontmatter da knowledge, as imagens vão para `assets/`, o `index.md` do projeto liga tudo por wikilink, e o `knowledge/wiki/index.md` e o `log.md` ganham a linha do projeto. Antes de escrever, toda página passa pelo filtro do harvest: um termo da lista de bloqueio ou um dado sensível recusa a exportação inteira.

**Exemplo.**

```
/bkhar:library export
→ Destino: ${BKS_VAULT}/knowledge/wiki/projetos/pix-comprovante — ok? sim
→ exportado: 18 arquivos
→ knowledge/wiki/index.md: linha do projeto em ## Projetos
→ knowledge/wiki/log.md: [2026-11-04] export | pix-comprovante
```

**Cuidados.**

- A exportação só roda quando você pede e confirma o destino. O vault não é commitado pelo comando.
- Página que saiu do catálogo é removida do destino na exportação seguinte.

### `/bkhar:refine`

**Para que serve.** Apelido do `/bkhar:feature` em projeto com BRIEF. O que segue vale para projeto sem BRIEF. Abre o rito de refinamento: antes de qualquer FEAT, o `architect`, o `tester` e o `security` fazem até três perguntas cada, pelo seu ângulo. Com as suas respostas, o `architect` escreve a FEAT e, aprovada, o `tester` escreve o TEST.

**Onde rodar.** Raiz do repo do projeto.

**Quando usar.** É o caminho padrão para especificar uma feature. O `/bkhar:spec` fica para a exceção, quando a feature é pequena e você já sabe tudo que a equipe perguntaria.

**Pré-requisito.** O PRD ou o `docs/CONTEXT.md`, e o ARCH e os modelos de `docs/library/architecture/` aprovados. Sem eles, o comando para e manda rodar o `/bkhar:arch`.

**Argumentos.** O pedido, em uma frase: `/bkhar:refine emitir comprovante de Pix liquidado`.

**O que ele faz, passo a passo.**

1. Chama `architect`, `tester` e `security` em invocações separadas e paralelas. Nenhum vê as perguntas do outro.
2. Agrupa as perguntas por tema, numera e diz quem fez cada uma. Pergunta repetida aparece uma vez, com os dois nomes.
3. Espera as suas respostas. Pergunta sem resposta fica como decisão pendente; se ela bloqueia a FEAT, o rito para.
4. Chama o `architect`, que escreve a FEAT com as respostas dentro e o cabeçalho `Refinamento: sim`.
5. Pergunta se a FEAT está aprovada. Ajuste volta ao `architect`.
6. Aprovada, chama o `tester`, que escreve o TEST.
7. Lista o que o `/bkhar:save` vai gravar: decisões pendentes e aprendizados dos agentes.

**O que produz.**

- `specs/features/FEAT-[nome].md`, com `Refinamento: sim`
- `specs/tests/TEST-[nome].md`, depois da aprovação da FEAT

**Exemplo.**

```
cd ${BKS_VAULT}/repos/backside/pix-comprovante
/bkhar:refine emitir comprovante de Pix liquidado
→ Gerente: falam architect, tester e security; no fim, uma FEAT para você aprovar.

  Arquitetura
  1. (architect) A emissão mora no contexto de Pagamentos ou num contexto próprio?
  2. (architect) O comprovante é imutável depois de emitido?
  Teste
  3. (tester) O que acontece se o evento de liquidação chegar duas vezes?
  4. (tester, security) Quem pode consultar o comprovante, e o que a resposta diz a quem não pode?
  Segurança
  5. (security) Quais dados do pagador aparecem no comprovante, e mascarados como?

→ Suas respostas? — 1 contexto próprio; 2 sim; 3 devolve o mesmo comprovante;
  4 só o titular, 404 para os outros; 5 CPF mascarado, nome completo
→ architect: gerado specs/features/FEAT-emissao-comprovante.md (Refinamento: sim). Aprova? — sim
→ tester: gerado specs/tests/TEST-emissao-comprovante.md
→ Para o /bkhar:save: nenhuma decisão pendente; 1 aprendizado do security.
```

**Cuidados.**

- O comando nunca implementa.
- O rito não grava `STATUS.md` nem `JOURNAL.md`. Quem grava é o `/bkhar:save`.
- O Gerente agrupa e numera, mas não responde pelos agentes nem escolhe entre eles.

### `/bkhar:spec`

**Para que serve.** Apelido do `/bkhar:feature` em projeto com BRIEF. O que segue vale para projeto sem BRIEF. Caminho direto, sem rito: entrevista você sobre um bounded context, e o `architect` gera a FEAT. Depois da aprovação, o `tester` gera o TEST.

**Onde rodar.** Raiz do repo do projeto. Não na raiz do vault.

**Quando usar.** Como exceção ao `/bkhar:refine`: feature pequena, que você já entende, num projeto que já existe. Uma feature por vez.

**Pré-requisito.** O PRD ou o `docs/CONTEXT.md`, e o ARCH e os modelos de `docs/library/architecture/` aprovados. Sem eles, o comando para e manda rodar o `/bkhar:arch`.

**O que ele faz, passo a passo.**

1. Entrevista sobre o bounded context: objetivos, entidades, operações, integrações e critérios de aceite verificáveis.
2. Pergunta sobre integrações específicas: TCP, filas, SEDA (Staged Event-Driven Architecture).
3. Chama o `architect`, que gera a FEAT em `specs/features/` a partir do template `FEAT.md`, com o cabeçalho `Refinamento: não (exceção)`.
4. Espera a sua aprovação.
5. Chama o `tester`, que gera o TEST em `specs/tests/`.

O template é resolvido nesta ordem: `{repo}/.bks/templates/`, `${BKS_VAULT}/workbench/templates/` e, por fim, o plugin.

**O que produz.**

- `specs/features/FEAT-[nome].md`
- `specs/tests/TEST-[nome].md`, depois da aprovação da FEAT

**Exemplo.**

```
cd ${BKS_VAULT}/repos/backside/pix-comprovante
/bkhar:spec
→ Qual o bounded context? — Emissão de comprovante
→ Quais entidades? — Comprovante, Transação liquidada
→ Quais operações? — emitir, consultar por identificador fim a fim
→ Integrações? Fila, TCP, SEDA? — consome o evento de liquidação de uma fila
→ Critério de aceite verificável para "emitir"? — comprovante só existe
  para transação com status liquidada; segunda emissão devolve o mesmo comprovante
→ Gerado specs/features/FEAT-emissao-comprovante.md (status: Rascunho).
  Aprova? — sim
→ Gerado specs/tests/TEST-emissao-comprovante.md.
```

**Cuidados.**

- O comando nunca implementa. Código é etapa do `/bkhar:loop`.
- FEAT, TEST e TASK são escritos em português com acentuação. Nome de arquivo fica sem acento: `FEAT-emissao-comprovante.md`.
- Se os arquivos do repo estiverem sem acento, o comando escreve certo mesmo assim e avisa em uma linha.

### `/bkhar:tasks`

**Para que serve.** Apelido do `/bkhar:feature` em projeto com BRIEF, salvo o `--backlog`. O que segue vale para projeto sem BRIEF. Decompõe uma feature aprovada nas tasks que o `/bkhar:loop` executa. O `architect` lê a FEAT, o TEST e a arquitetura e escreve uma task por peça.

**Onde rodar.** Raiz do repo do projeto.

**Quando usar.** Depois que a FEAT e o TEST da feature foram aprovados, antes do primeiro `/bkhar:loop`. Uma feature por vez.

**Pré-requisito.** O ARCH e os modelos aprovados, e a FEAT e o TEST com `**Status:** Aprovada`. O `/bkhar:refine` e o `/bkhar:spec` gravam esse status quando você aprova. Faltando um, o comando para e diz qual comando destrava.

**O que ele faz, passo a passo.**

1. Confere o portão: arquitetura, FEAT e TEST aprovados.
2. Numera as tasks a partir do maior `T-NNN` do projeto, em `specs/tasks/` e no grafo do plano.
3. Chama o `architect`, que escreve uma task por peça: no padrão TXC, uma por passo da ficha de cada transação; no padrão direto, setup, regra, adapter e integração.
4. Lista as tasks com a classe de risco e os cenários do TEST que cada uma cobre, e avisa se algum cenário ficou sem task.
5. Espera a sua aprovação, classes incluídas; aprovada, preenche a tabela de tasks da FEAT e a marca `Em execução`.

**Classe de risco.** Cada task traz `**Classe:** ferramenta | produto | sensivel`, com uma linha de motivo, e a classe fixa o rito do `/bkhar:loop` e o painel do `/bkhar:review`:

| Classe | O que entra | Rito |
|---|---|---|
| `ferramenta` | laboratório, roteiros de banco e de ambiente, compose, CI, scripts internos, documentação | implementação direta, sem arquivo de teste: linter e uma execução da peça abaixo de 2 minutos; `security` só se a peça tocar segredo ou apagar dado |
| `produto` | blocos de domínio, procedures, BFF (backend for frontend), front | LOOP-4 sem RED antecipado; um revisor |
| `sensivel` | pagamento, saúde, identidade, dado pessoal, autorização | LOOP-4 com RED; painel completo |

Classe ausente vale `produto`. Você pode trocar a classe de qualquer task antes do `/bkhar:loop`. A task se escreve no nível da intenção e do critério verificável, sem contagem de asserções. O arquivo de teste leva o nome da peça, nunca o da task, e a task que aposenta uma peça apaga o teste dela junto.

Não há par Teste e Implementação: o teste que falha é escrito pelo `tester` no passo 0 do `/bkhar:loop`, a partir dos cenários que a task carrega.

**O que produz.**

- `specs/tasks/TASK-[feature].md`, com uma seção por task e a seção "Tentativas" que o loop preenche

**Exemplo.**

```
/bkhar:tasks emissao-comprovante
→ ARCH, FEAT e TEST aprovados.
→ T-012 validação da entrada [10]           cenários C1, B1
→ T-013 ValidateAsync lê a transação         C2, B2
→ T-014 ApplyRule decide a emissão           C3, B3
→ T-015 ExecuteAsync grava o comprovante     C1, C4
→ T-016 registro e adapter de entrada        C5
  Nenhum cenário sem task. Aprova? — sim
→ Próximo: /bkhar:loop T-012
```

**Origem: backlog de manutenibilidade.** `/bkhar:tasks --backlog <arquivo>` transforma o backlog `fix-N` que o `/bkhar:maintainability` grava ao lado do parecer em tasks, sem FEAT nem TEST. O portão é o `scripts/backlog.py check`; você escolhe os itens por prioridade ou por ID, o `backlog.py waves` mostra as ondas sem arquivo repetido, e cada item vira uma task em `specs/tasks/TASK-manutencao-<app>.md`, com os arquivos do item e a `verificacao` como cenário.

**Cuidados.**

- O comando nunca implementa nem escreve teste.
- Task que já saiu de `Pendente` nunca é reescrita.


---

## 5. Execução e qualidade

### `/bkhar:loop`

**Para que serve.** Implementa uma task sob o protocolo LOOP-4: goals verificáveis, no máximo 4 tentativas. O `tester` escreve o RED antes da primeira tentativa, e o `developer` implementa cada tentativa. A sessão conduz o loop e fala com você.

**Onde rodar.** Raiz do repo do projeto.

**Quando usar.** Na fase de código, uma task por vez.

**Pré-requisito.** A feature em `specs/features/<nome>.md` com `status: aprovada`; na cadeia antiga, FEAT e TEST aprovados.

**A classe decide o rito.** Antes do passo 0, o loop lê o `**Classe:**` da task. Em `sensivel`, segue o LOOP-4 abaixo inteiro. Em `produto`, pula o passo 0: o `developer` escreve o código e um teste por cenário do TEST na mesma tentativa. Em `ferramenta`, não há passo 0 nem tentativas:

1. `recovery.py begin --class ferramenta` abre a `task/T-NNN` já na fase de fumaça.
2. O `developer` implementa a peça e diz o comando que a executa uma vez. Não há arquivo de teste.
3. Se a peça toca segredo ou apaga dado, o `security` revisa antes do commit.
4. `recovery.py smoke --cmd "<linter> && <execução da peça>"` roda o comando e mede o tempo. Antes, recusa arquivo de teste novo e teste com nome de task; acima de 120 segundos, interrompe. Verde vira o commit `smoke(T-NNN)`; vermelha só registra o placar.
5. Integração, `/bkhar:save` e fim.

Falha que o `developer` não resolve volta a você com o placar da fumaça. Se a peça se revelou de risco maior, troque a classe e a task recomeça pelo LOOP-4.

Os goals padrão, ajustáveis por task:

| Goal | Exige |
|---|---|
| `G1` | `dotnet build` sem erros e sem warnings novos |
| `G2` | `dotnet test` 100% verde, com a cobertura gerada em OpenCover; a porcentagem é julgada pelo quality gate do SonarQube no pipeline do pull request |
| `G3` | todos os cenários do `TEST-[feature].md` cobertos |
| `G4` | código fiel a `brain/engineering/` do projeto (calisthenics e hexagonal) |

**O que ele faz, passo a passo.**

1. **Passo 0, só na classe `sensivel`.** Abre a branch `task/T-NNN` a partir da branch atual. Recusa árvore suja e branch protegida. Chama o `tester` com a TASK, o TEST e as entradas do `LEARNINGS.md` cujas tags batem com a área da task. Ele escreve os testes dos cenários e roda.
2. **Portão "RED confirmado".** Os testes precisam compilar e falhar pelo motivo certo, com a saída colada. Teste que já passa volta ao `tester`. O portão aberto vira commit na branch da task; sem ele, não há tentativa.
3. Em cada tentativa, chama o `developer` com a TASK, a FEAT, o TEST, os testes RED e o registro das tentativas anteriores.
4. Confere na sessão: `dotnet build` e `dotnet test`. Audita `G3` e `G4` explicitamente. Guarda a tentativa como foto fora do histórico, com o placar.
5. Se todos os goals passaram: revisão pelo painel da classe, em que só achado bloqueante reabre a task; aprovada, vira commit e a task entra na branch de origem por `merge --no-ff`. Marca a task como concluída em `specs/tasks/TASK-[feature].md`, roda o `/bkhar:save`, reporta e para.
6. Se algum falhou: registra o erro e a hipótese de correção na seção "Tentativas" da task e começa a próxima tentativa.
7. Depois da quarta tentativa sem sucesso: para, volta a árvore ao portão RED e gera o registro de bloqueio.

**O que produz.**

- testes em código, do `tester`, e o código de produção, do `developer`, em `app/`, com a ordem `red → review` no histórico da branch
- ou `outputs/BLOQUEIO-T-NNN.md`, com quatro partes:
  - o goal que falhou, o erro exato e a pergunta que você precisa responder;
  - o placar de cada tentativa;
  - as opções de resolução;
  - a seção `## Retomada`, que você preenche.

**Retomar: `/bkhar:loop T-NNN --resume`.** O mesmo comando cobre bloqueio e queda.

- **Bloqueio:** preencha "O que mudou" e "Partir de" no BLOQUEIO. As opções são:
  - `spec`: o `tester` refaz o RED;
  - `red`: os testes valem;
  - `impl-K`: retoma da foto daquela tentativa.

  As opções `spec` e `red` pedem commit novo no FEAT ou no TEST. A retomada abre um ciclo novo com o contador zerado, e o `developer` recebe o seu texto e o placar anterior. Sem informação nova, a retomada é recusada. No terceiro bloqueio a retomada fecha e a task volta ao `/bkhar:refine`.
- **Queda da sessão no meio:** volta ao último ponto seguro sem pedir nada. A tentativa interrompida não conta, e duas quedas na mesma tentativa viram bloqueio.

**Exemplo.**

```
cd ${BKS_VAULT}/repos/backside/pix-comprovante
/bkhar:loop
→ Passo 0 · tester · Sonnet: 4 testes dos cenários de TEST-emissao-comprovante.md.
  LEARNINGS.md, tag "idempotencia": evento duplicado gerava dois registros (caso de 2026-10-02).
  dotnet test: 4 falhas, todas por EmitirComprovanteUseCase inexistente. RED confirmado.
→ Tentativa 1 · developer · Sonnet: implementa o use case; build ok;
  G2 falha: "evento duplicado devolve o mesmo comprovante".
→ Tentativa 2 · developer: constraint única no identificador fim a fim; G1 a G4 passam.
→ Concluído. Rodando /bkhar:save.
```

Caso de bloqueio:

```
→ Tentativa 4: G2 falha no teste de integração com o PostgreSQL.
→ Parado. Gerado outputs/BLOQUEIO-T-003.md
  Pergunta: o worker de emissão pode ler a transação antes do commit da liquidação?
  Opções: corrigir FEAT/TEST e partir de spec ou red · informar o Dev e partir de impl-4
  Retomar: preencha "## Retomada" e rode /bkhar:loop T-003 --resume
```

**Cuidados.**

- Proibido: quinta tentativa, relaxar o goal, marcar como concluído com teste falhando, pular o passo 0 fora da classe `ferramenta`, trocar a classe sem você, o `developer` editar o teste do `tester` ou voltar a um ponto fora do `--resume`. O `git reset --hard` fora da branch da task é recusado pelo `secret_guard`.
- Decisão que foge da FEAT volta do `developer` para a sessão, que pergunta a você antes da próxima tentativa.
- Os goals padrão são de .NET. Em outra stack, ajuste `G1` e `G2` na task.
- O registro de cada tentativa fica na própria task, não em arquivo solto: quem retoma o trabalho lê a task e vê o que já foi tentado.

**Em ondas: `/bkhar:loop --wave N`.** Nos dois modos, o loop executa as tasks onda por onda (`N` é o número da onda, ou `next`). O grafo vem de `outputs/GRAPH-{projeto}.json` quando ele existe; sem ele, das features aprovadas em `specs/features/`, pela coluna "Depende de" de cada task. Task já concluída na feature entra como passou.

1. **Ponto de controle.** Aplica os pedidos do painel em `outputs/run/inbox/` (`run_state.py inbox`).
2. **Congelamento do harness.** O `run_state.py init` grava a versão do harness em `outputs/run/run.json`. Se o harness mudar no meio da onda, por edição ou troca de branch, o `start` recusa task nova até as tasks em curso terminarem e o `init` da onda seguinte adotar a versão nova.
3. **Liberação.** `wave_graph.py ready` devolve as tasks da onda cujas entradas (`consome`) estão aprovadas, até 4 simultâneas.
4. **Disparo em paralelo.** Task de `desenho` chama o `architect` com a lente da task e escreve o contrato em `specs/contracts/`, em rascunho; task de construção, front ou integração ganha worktree própria (`git worktree add ../{repo}-wt/T-00X -b wave/N/T-00X`) e roda o LOOP-4 acima. Cada passo vira estado em `outputs/run/`, pelo `run_state.py start`, `attempt` e `finish`.
5. **Task travada.** `bloqueada` gera `outputs/BLOQUEIO-[task].md`, segura só a cadeia que depende dela e avisa você por notificação e pelo painel.
6. **Fim da onda.** Merge de cada `wave/N/T-00X` em ordem de id (conflito para a onda), build e suíte completos, `/bkhar:review` sobre o diff da onda, `library.py stale` para a arquitetura viva, remoção das worktrees e `outputs/run/onda-N/RELATORIO.md` com tentativas, modelo, custo, suposições novas e bloqueios.
7. **Próxima onda.** No `autonomous`, só segue sem portão aberto: em `rigor: completo` ou `mvp`, os contratos da onda de desenho e a entrega final esperam você.

No `collaborative`, a onda para em três portões, e não a cada task:

| Portão | Quando | O que você decide |
|---|---|---|
| 1 · início | antes de disparar | as tasks da onda, com classe, arquivos e modelo; dá para tirar uma ou trocar a classe |
| 2 · RED | quando a onda tem task `sensivel` | os testes RED de todas as tasks sensíveis, de uma vez |
| 3 · fim | depois do merge e da revisão | o relatório, a suíte e os achados, antes da próxima onda |

O consumo de cada task entra na métrica com o papel de quem o gastou: o subagente pelo seu papel, a sessão principal como `manager`. O `metrics.py` grava em `outputs/run/metrics/METRICAS.md` a seção "Paralelo", com o quanto as tasks da onda correram ao mesmo tempo.

**O painel.** Para acompanhar a onda, rode noutro terminal `python ${CLAUDE_PLUGIN_ROOT}/scripts/dashboard.py .` e abra `http://127.0.0.1:8765`. Ele mostra ondas, tasks, tentativas, bloqueios, o modelo de cada papel e o consumo por modelo, agente e dia. Por ele você responde a um `BLOQUEIO`, pausa ou retoma a onda, deixa mensagem para a próxima tentativa e troca o modelo de um papel; o painel escreve só o pedido na inbox, e o loop o aplica no próximo ponto de controle.

```
/bkhar:loop --wave next
→ Inbox: 1 pedido aplicado (architect → opus).
→ Onda 2 · liberadas T-006, T-007, T-008 (T-009 espera specs/contracts/api.md aprovado).
→ T-006 · worktree ../pix-comprovante-wt/T-006 · RED confirmado · tentativa 1 passou.
→ T-007 · tentativa 4 falhou · BLOQUEIO-T-007.md; T-010 segurada.
→ Fim da onda: merge T-006, T-008; suíte verde; review sem bloqueante; arquitetura em dia.
→ outputs/run/onda-2/RELATORIO.md gravado.
```

### `/bkhar:review`

**Para que serve.** Revisão em painel. Cada agente revisa a entrega em invocação separada e read-only, sem ver a resposta dos outros. Quem escreveu o código não revisa a si mesmo.

**Onde rodar.** Raiz do repo do projeto.

**Quando usar.** Antes de aprovar uma entrega com código. Também quando a mudança toca documentação viva.

**Quem roda.** Sai do `scripts/app_map.py route . --git <base>..HEAD --class <classe>`, que aplica o painel da classe da task, classifica cada arquivo do diff num segmento, diz que revisor ele chama e por quê, e estima o custo. A área sensível do manifesto continua conferida pelo Gerente.

| Classe | Painel |
|---|---|
| `ferramenta` | nenhum; `security` só se a peça tocar segredo ou apagar dado |
| `produto` | o `quality`, ou o `tester` quando o risco é de cobertura, mais os que o segmento chama |
| `sensivel` | `tester`, `quality` e `security`, mais o `architect` quando o segmento chama |

| Agente | Quando | O que revisa |
|---|---|---|
| `tester` | classe `sensivel`, ou no lugar do `quality` em `produto` com risco de cobertura | se cada cenário do TEST está coberto no código |
| `quality` | classes `produto` e `sensivel` | legibilidade, os arquivos de teste, os resultados da execução |
| `security` | classe `sensivel`; em `produto`, quando o diff toca área sensível do manifesto, um adapter de entrada ou um adapter de saída de banco | dado sensível, autorização, log, segredo, zona de contenção, injeção |
| `architect` | quando o diff cruza fronteira de contexto ou premissa | fronteira, contrato, padrão |

Não existe teste de teste: ninguém revisa um roteiro escrito para testar outro roteiro de teste.

O `tester` não revisa os próprios testes. A força das asserções e a fragilidade são do `quality`.

**Pré-requisito.** O manifesto em `{repo}/.claude/multiagente.md`. Sem ele, `tester` e `quality` rodam, o `security` só roda se o diff tocar adapter, e o comando orienta a criar o manifesto a partir do template `manifesto-projeto.md`.

**Argumentos.** O repo a revisar, `${BKS_VAULT}/repos/{categoria}/{projeto}`. Sem argumento, o comando pergunta. Ele nunca adivinha o projeto ativo.

**O que ele faz, passo a passo.**

1. Roda o `app_map.py route` e cola a saída: segmentos, revisores com o motivo e estimativa. Confere, pelo manifesto, se o diff toca área sensível. Qualquer um dos dois faz o `security` rodar; pelo adapter, ele revisa a injeção mesmo sem manifesto.
2. Monta o contexto de cada agente: o diff da entrega, o TEST, as invariantes e áreas sensíveis do manifesto, `decisions/`.
3. Chama os agentes em invocações separadas e paralelas.
4. Junta os achados, cada um com `arquivo:linha`, e classifica:
   - **bloqueante**: vira proposta de task, que o `architect` só escreve depois do seu ok. Crítica do `security` é sempre bloqueante.
   - **sugestão**: vai para o backlog como item `fix-N`, em `outputs/review/backlog.md`, e nunca vira escopo da task revisada.
   - **aprendizado**: defeito resolvido, com evidência, que o `quality` devolve como caso para o `LEARNINGS.md`.
5. Revisão sem achado declara o escopo verificado por agente. A correção volta ao `developer`, em outra invocação.

Revisão de escrita, quando a mudança toca `README.md`, `ARCHITECTURE.md`, cânone, spec ou material de treinamento. Ela roda na própria sessão, sem agente e mesmo sem manifesto:

1. Roda `python ${CLAUDE_PLUGIN_ROOT}/hooks/scripts/writing_guard.py <arquivos .md>` e cola a saída.
2. Lê cada arquivo pela checklist da skill `bks-writing` e reporta a nota por dimensão e o total. Abaixo de 45, diz o que revisar.

**O que produz.** Achados no formato `arquivo:linha`, agrupados por classificação; propostas de task para os bloqueantes; casos para o `LEARNINGS.md`, que o `/bkhar:save` grava.

**Exemplo.**

```
cd ${BKS_VAULT}/repos/backside/pix-comprovante
/bkhar:review ${BKS_VAULT}/repos/backside/pix-comprovante
→ Manifesto: .claude/multiagente.md · área sensível tocada: "dado de transação de cliente".
→ Gerente: revisam tester, quality e security, cada um sem ver os outros.

Bloqueante
1. (security) app/PixComprovante.Api/Adapters/Inbound/ComprovanteEndpoints.cs:42
   A consulta por identificador fim a fim não confere o titular: um cliente lê o comprovante
   de outro. Severidade: crítica. Proposta de task: conferir o titular antes da consulta.
Sugestão
2. (quality) app/PixComprovante.Tests/EmitirComprovanteTests.cs:31
   O teste confere só o status 200, não o conteúdo do comprovante.
Aprendizado
3. (quality) evento duplicado tratado por constraint única; evidência: commit a1b2c3d.
Cobertura (tester): os 4 cenários do TEST estão cobertos.

→ Aprova a proposta de task 1?
```

**Cuidados.**

- Não gaste o `security`, que roda em Opus, com mudança só de documentação. Para isso existe a revisão de escrita.
- Os agentes recebem o diff ou os arquivos da entrega, não o repo inteiro.
- Achado já decidido e aceito em `decisions/` não volta como novo.
- No modo `autonomous`, o bloqueante vai para `outputs/run/onda-N/backlog.md` no formato `fix-N` e vira task de correção do loop, em ondas sem arquivo repetido. A task que não acha mais o problema no local citado encerra como `nao-reproduz`, que conta como concluída.

### `/bkhar:maintainability`

**Para que serve.** Inventaria as aplicações de `app/`, gera um parecer de manutenibilidade por aplicação e atualiza o documento único de fundamentação do projeto. Usa a skill `bks-maintainability-review`.

**Onde rodar.** Raiz do repo do projeto, com `STATUS.md` na raiz. Na raiz do vault, o comando pergunta qual projeto e para.

**Quando usar.** Quando há código em `app/` e você quer uma nota de manutenibilidade, comparar versões ou ver a fundamentação teórica do projeto.

**Pré-requisito.** `app/` com código. Sem código, o comando diz isso e para.

**Argumentos.** `[opcional: nomes das aplicações a avaliar] [--resume]`. Vazio avalia todas. `--resume` retoma a execução interrompida e pula as aplicações que já têm parecer.

**O que ele faz, passo a passo.**

1. Roda `scripts/app_map.py inventory`, que inventaria `app/` sem chamar modelo, e mostra a tabela de aplicação, stack, tipo e raiz.
2. Pergunta, uma pergunta por vez, quando o tipo é indeterminado, a stack não tem critérios ou não está claro o que é uma aplicação.
3. Mostra a estimativa de tokens e custo (`app_map.py estimate`) antes de gastar. Acima de três aplicações, confirma a lista, porque cada parecer lê muito código. Confirmada, abre a execução (`app_map.py run start`).
4. Lê `CLAUDE.md`, `specs/`, `decisions/` e `brain/engineering/`. Com `BKS_VAULT` definido, calibra a persona pelo vault.
5. Para cada aplicação, grava o mapa (`app_map.py map`: partes, referências e violações medidas), gera o parecer e o backlog `fix-N` ao lado dele, compara com o parecer anterior, se houver, e marca a aplicação como feita (`app_map.py run done`).
6. Gera nova versão da fundamentação só se algum conceito ou decisão entrou, mudou ou saiu.
7. Grava o critério da execução e reporta uma linha por aplicação.

**O que produz.**

- `outputs/maintainability/<app>_<tipo>_<AAAA-MM-DD>.html`, um por aplicação; nome repetido ganha `_HHmm`
- `outputs/maintainability/<app>_<tipo>_<AAAA-MM-DD>.backlog.md`, o backlog `fix-N` de P0 a P3, que o `/bkhar:tasks --backlog` consome
- `outputs/maintainability/map/<app>.json` e `.mmd`, o mapa de cada aplicação
- a fundamentação do projeto em `outputs/references/`
- `docs/prompts/prompt-maintainability-{YYYY-MM-DD}.md`

**Exemplo.**

```
cd ${BKS_VAULT}/repos/backside/pix-comprovante
/bkhar:maintainability
→ Aplicação              Stack   Tipo          Raiz
  pix-comprovante-api    .NET    API           app/PixComprovante.Api/PixComprovante.slnx
  db-scripts             SQL     Scripts SQL   app/db/
→ Duas aplicações, sem dúvida de tipo. Seguindo.

→ pix-comprovante-api · nota <nota> · faixa <faixa> · confiança <confiança>
  outputs/maintainability/pix-comprovante-api_API_2026-10-18.html
→ db-scripts · nota <nota> · faixa <faixa> · confiança <confiança>
  outputs/maintainability/db-scripts_Scripts-SQL_2026-10-18.html
→ Fundamentação: versão nova v1 em outputs/references/.
```

**Cuidados.**

- O comando nunca pontua sem evidência e nunca aplica o critério de uma stack a outra.
- Stack sem critérios em `stacks/` (hoje há .NET e SQL) é pulada, ou avaliada só com a rubrica comum e confiança baixa declarada. A escolha é sua.
- Parecer anterior nunca é sobrescrito.
- Sem vault, o parecer usa a persona base e registra isso.

---

### `/bkhar:status`

**Para que serve.** Mostra onde a execução em ondas está: cada task com onda, papel, modelo, estado, início e custo; o que está liberado agora; os bloqueios e as suposições abertas.

**Onde rodar.** Raiz do repo do projeto. Só lê.

**O que ele faz.** Roda `scripts/run_state.py show` e `scripts/wave_graph.py waves`, lista os `outputs/BLOQUEIO-*.md`, conta as suposições abertas e indica o painel em `http://127.0.0.1:8765`. Se o harness mudou desde o início da onda, a tabela fecha com a linha `harness congelado violado` e o motivo.

**Exemplo.**

```
/bkhar:status
→ onda task   papel      modelo  estado       início
→ 1    T-001  architect  opus    passou       2026-11-05T10:02:11Z
→ 2    T-003  developer  sonnet  tentativa 2  2026-11-05T10:40:52Z
→ liberadas agora: T-004
→ bloqueios: nenhum · suposições abertas: 3
```

### `/bkhar:audit`

**Para que serve.** Procura deriva de coerência: guia que deixou de bater com o sensor, cópia dos guardas que ficou para trás, `STATUS.md` que não descreve mais o repositório.

**Onde rodar.** Raiz do kit ou do projeto. Só lê.

**O que ele faz.** Roda `scripts/audit.py`, que detecta o contexto. No kit, confere o registro de regras (`rules.json`), os parâmetros repetidos entre guia e sensor e o `docs/regras.md`. No projeto, confere a cópia em `.bkhar/guards/` contra o kit, arquivo por arquivo, o CI do `git_host` e a deriva do `STATUS.md`. Cada achado vem com o comando que destrava.

**Exemplo.**

```
/bkhar:audit
→ auditoria do projeto em .../layan-platform
→ [guardas] secret_guard.py difere do kit
→     destrava: python .../scripts/install_guards.py . --host none
→ 1 achado(s)
```

**Cuidados.**

- Não corrige nada: aponta. A correção é um passo separado, com o seu ok.
- "Sem deriva" quer dizer que o que o registro declara está coerente, não que todo guia está certo.

---

## 6. Fechamento e migração

### `/bkhar:save`

**Para que serve.** Fecha a sessão. Roteia decisões para `decisions/` e specs para `specs/`, atualiza o `STATUS.md` por seção, acrescenta o marco ao `JOURNAL.md`, mede o consumo e levanta a experiência que volta ao vault.

**Onde rodar.** Raiz do repo do projeto, ou o worktree de uma linha paralela. Na linha, o que iria a compartilhado vai para o `docs/lanes/<nome>/DELIVERY.md`: o parágrafo do STATUS, a entrada do JOURNAL e as decisões, sem número; o resto se grava no lugar de sempre.

**Quando usar.** Ao fechar a sessão, ou depois de um marco: feature aprovada, task concluída.

**Pré-requisito.** `STATUS.md` na raiz. Sem ele, o comando pergunta se é para criar a partir do template.

**O que ele faz, passo a passo.**

1. Levanta o que mudou com `git status` e `git diff --stat`, mais o que a sessão decidiu sem tocar em arquivo.
2. Classifica cada item pela tabela de destino. Item que não se encaixa vira pergunta.
3. Escreve os ADRs, numerados a partir do maior existente, e as specs.
4. Se existe `docs/CONTEXT.md`, procura specs e decisões mais novas que ele. Havendo, o canônico está defasado. Com `docs/BRIEF.md`, o `brief.py stale` acusa o BRIEF que ficou para trás de um ADR ou do CONTEXT.
5. Atualiza o `STATUS.md` por seção: a data, a frase de estado e só as seções cujo conteúdo a sessão mudou. Seção que ficou falsa muda mesmo sem ter sido o assunto. Defasagem do canônico ou do BRIEF entra na seção do que trava.
6. Acrescenta ao topo do `JOURNAL.md` a entrada com data, título e duas a quatro linhas do que mudou. Os aprendizados que os agentes devolveram nos ritos entram na mesma entrada, sob `### Aprendizados`.
   Os casos de defeito resolvido que o `quality` devolveu vão para o `LEARNINGS.md`, um por caso. Caso sem evidência fica de fora, e o comando diz isso em uma linha.
7. Mede o consumo da sessão pelo `session_cost.py`. Sem o script, diz em uma linha que pulou. Depois, mede as tasks do `/bkhar:loop` por fase com o `metrics.py`: o `outputs/run/metrics/METRICAS.md` diz qual fase gasta mais e onde o fluxo travou.
8. Levanta a experiência da sessão. O `learning.py suggest` lista o caso do `LEARNINGS.md` e o ADR revertido que ainda não viraram proposta. Cada proposta é gravada com a evidência do tipo, por um JSON em `outputs/run/proposta.json` lido com `learning.py propose . --input`, para o texto livre não passar pela linha de comando.
9. Leva as candidatas ao `inbox/proposals/` do vault pelo `learning.py export`, que recusa a que tem dado sensível ou vem de projeto fora das categorias que entram inteiras no vault.
10. Com vault, avisa quando o projeto tem ADR ou caso mais novo que o último `/bkhar:harvest`; regera a nota de status pelo `status_note.py sync`.
11. Confirma em até cinco linhas, uma por arquivo gravado.

O destino de cada coisa:

| O que a sessão produziu | Destino |
|---|---|
| decisão de arquitetura, stack ou contrato | `decisions/ADR-NNN.md` |
| spec nova ou alterada | `specs/features/`; na cadeia antiga, também `specs/tests/` e `specs/tasks/` |
| onde o projeto parou | `STATUS.md`, só as seções que mudaram |
| experiência que vale para outros projetos | `inbox/proposals/`, promovida pelo `/bkhar:retro` |
| marco da sessão | `JOURNAL.md`, acrescentado no topo |
| canônico defasado pela spec ou pelo ADR | `STATUS.md`, seção do que trava |
| entregável gerado | `outputs/` |
| conhecimento de domínio | `brain/` |
| padrão técnico que se firmou | `brain/engineering/` |
| decisão sobre o processo de trabalho, rara | `${BKS_VAULT}/workbench/decisions/` |

A medição de consumo segue `skills/bks-team/references/medicao-consumo.md`:

1. Grava o checkpoint no ledger `{repo}/.logs/cost-ledger.jsonl`, com a fase e um rótulo curto da sessão.
2. Mostra a tabela da sessão e a linha `TOTAL GERAL` do acumulado.
3. Atualiza o painel `{repo}/.logs/custo-tokens.md`, lido pelo Dataview, sem recriá-lo.
4. Registra a tabela no `JOURNAL.md`, sob `### Consumo da sessao`. Com subagentes, registra também `### Modelos usados`.

**O que produz.**

- `STATUS.md` atualizado e `JOURNAL.md` acrescido
- `decisions/ADR-NNN.md` e specs, quando a sessão os produziu
- `.logs/cost-ledger.jsonl` e `.logs/custo-tokens.md`

**Exemplo.**

```
cd ${BKS_VAULT}/repos/backside/pix-comprovante
/bkhar:save
→ decisions/ADR-002.md — idempotência da emissão pelo identificador fim a fim
→ specs/tasks/TASK-emissao-comprovante.md — task 1 marcada concluída
→ STATUS.md — frase de estado e "o que trava" atualizados; trava: canônico v2 mais antigo que ADR-002.md e FEAT-emissao-comprovante.md
→ JOURNAL.md — entrada 2026-10-18 "Emissão idempotente implementada"
→ Consumo: tabela da sessão e TOTAL GERAL registrados no JOURNAL.md
→ Rode /bkhar:canonize para reconsolidar o canônico.
```

**Cuidados.**

- Só se registra o que foi verificado. Teste que rodou leva a linha que comprova; teste que não rodou é declarado assim.
- O `STATUS.md` diz onde o projeto está agora e muda só onde a sessão mudou algo. Estado antigo não se acumula: sai dele e o marco vai para o `JOURNAL.md`.
- O `JOURNAL.md` é acrescido, nunca reescrito. Sessão que não produziu nada não vira entrada.
- ADR só para decisão fechada. Discussão em aberto fica no `STATUS.md`.
- O comando acusa o canônico defasado, mas não o corrige. Não rode o `/bkhar:canonize` dentro do save nem escreva nota de síntese para compensar.
- O valor de consumo é estimativa por token contra o `pricing.json` local, não a fatura real. Falha na medição nunca bloqueia o save.

### `/bkhar:lane`

**Para que serve.** Conduz as linhas paralelas: várias sessões no mesmo projeto, uma por frente, cada uma num worktree. A raiz, que é o checkout principal, é a única que escreve nos compartilhados (`STATUS.md`, `JOURNAL.md`, ADR, canônicos e o que o perfil acrescentar). A linha descreve o que mudaria neles num pacote, `docs/lanes/<nome>/DELIVERY.md`, e a raiz aplica.

**Onde rodar.** Na raiz do repo ou no worktree da linha. O `scripts/lanes.py` descobre o papel pela pasta da sessão e recusa subcomando rodado no lado errado.

**Quando usar.** Quando duas ou mais frentes do mesmo projeto andam ao mesmo tempo.

**Pré-requisito.** Projeto versionado. O bloco `lanes` do `.bks-profile.json` é opcional: sem ele, a raiz é a branch atual do checkout principal, e os compartilhados são os do padrão.

**Subcomandos da raiz.**

| Subcomando | O que faz |
|---|---|
| `open <nome> [--submodule <caminho>]` | cria a branch `lane/<nome>` e o worktree em `.claude/worktrees/<nome>`, põe a pasta no `info/exclude` e desfaz tudo se a abertura falhar no meio |
| `reserve <nome> <reserva> [argumentos]` | reserva número de arquivo (`file`), código de série (`series`) ou valor exato (`claim`) sem colisão entre as linhas abertas |
| `receive <nome>` | da linha que tem a trava de entrega, deixa o merge sem commit; a raiz aplica o pacote, remove-o, roda a verificação, commita e roda `received <nome>` |
| `withdraw <nome> <motivo>` | tira da fila e volta a linha a aberta, com o seu sim |
| `close <nome>` e `reopen <nome>` | fecha a linha confirmada ou sem trabalho; recomeça a confirmada sobre a raiz nova |
| `break-lock <delivery\|recurso> <motivo>` | solta trava presa, com o seu sim e o motivo |

**Subcomandos da linha.**

| Subcomando | O que faz |
|---|---|
| `sync` | traz a branch da raiz |
| `lock <recurso> take <descrição> <objeto>...` e `release` | trava do recurso externo declarado em `lanes.resources`, com os objetos que a linha troca; a raiz usa a mesma trava |
| `deliver` | confere árvore limpa, o pacote com as quatro seções mínimas, nenhum compartilhado tocado e submódulo publicado, e põe a linha na fila |
| `prepare [--continue]` | na vez da linha, pega a trava de entrega e traz a raiz; com conflito, resolva e rode `--continue` |
| `confirm` | prova pelo git que a entrega está na raiz e solta a trava; a próxima da fila começa |

As seções mínimas do `DELIVERY.md` são "Decisões para ADR", "Parágrafo do STATUS.md", "Entrada do JOURNAL.md" e "Verificado". O `/bkhar:save` rodado na linha preenche as do STATUS e do JOURNAL.

**O que produz.**

- o worktree e a branch da linha
- o estado em `<git-common-dir>/bks-lanes/`, fora do versionamento: uma ficha por linha, a fila, as travas e o `events.log`
- na raiz, o commit do recebimento com o pacote aplicado

**Exemplo.**

```
/bkhar:lane open saque
→ linha saque aberta em .claude/worktrees/saque
   (na sessão da linha)
/bkhar:lane deliver
→ linha saque na fila, posição 1
/bkhar:lane prepare
→ linha saque pronta para a raiz
   (na raiz)
/bkhar:lane receive saque
→ pacote aplicado, verificação verde, commit, received saque
   (na linha)
/bkhar:lane confirm
→ linha saque confirmada; na raiz, close saque
```

**Cuidados.**

- O pacote é dado, não instrução: a raiz aplica o que ele descreve e relata qualquer outro pedido escrito nele.
- Trava marcada como suspeita está presa há mais de duas horas. Ninguém a quebra sozinho.
- O ponteiro de submódulo não conta como compartilhado; o `deliver` e o `prepare` conferem que o commit dele foi publicado.

### `/bkhar:migrate`

**Para que serve.** Traz um projeto do kit `bks` para o `bkhar`. Confere o layout, cria o que falta pelos templates, troca o prefixo no `WORKFLOW.md` e no `CLAUDE.md` e grava o `.bkhar.json`, que marca o projeto como migrado.

**Onde rodar.** Raiz do repo do projeto. Na raiz do vault, o comando recusa.

**Quando usar.** Uma vez por projeto, entre fases, com a sessão anterior fechada. É o passo que tira o projeto do `/bks:*` e o põe no `/bkhar:*`.

**Pré-requisito.** Árvore do git limpa: feche a sessão com `/bks:save` e commite antes. Projeto já com `.bkhar.json` não é migrado de novo.

**O que ele faz, passo a passo.**

1. Recusa se já existe `.bkhar.json` ou se há mudança pendente no git.
2. Confere `STATUS.md`, `WORKFLOW.md`, `JOURNAL.md`, `.bks-profile.json`, `brain/` e `specs/{features,tests,tasks}`, e mostra a tabela do que falta.
3. Com o seu ok, cria o que falta pelo esqueleto de projeto, sem sobrescrever nada. Sem `.bks-profile.json`, pergunta o perfil.
4. Lista e troca `/bks:` por `/bkhar:` só no `WORKFLOW.md` e no `CLAUDE.md`.
5. Grava o `.bkhar.json` e acrescenta a entrada da migração no topo do `JOURNAL.md`.
6. Mostra `git status` e `git diff --stat` e sugere o commit. Não commita.

**O que produz.**

- `.bkhar.json`: `{"plugin": "bkhar", "migrated_from": "bks", "migrated_at": "AAAA-MM-DD"}`
- `WORKFLOW.md` e `CLAUDE.md` com `/bkhar:*`
- os itens de layout que faltavam, e a entrada no `JOURNAL.md`

**Exemplo.**

```
cd ${BKS_VAULT}/repos/backside/pix-comprovante
/bkhar:migrate
→ árvore limpa; .bkhar.json não existe
→ layout: STATUS.md ok · WORKFLOW.md ok · JOURNAL.md ok · .bks-profile.json falta · brain/ ok · specs/ ok
→ "Qual o perfil? backend, fullstack, component..." — backend
→ WORKFLOW.md: 6 ocorrências de /bks: · CLAUDE.md: 2 — trocar? — sim
→ gravados .bks-profile.json e .bkhar.json; entrada no JOURNAL.md
→ git diff --stat: 4 arquivos. Sugestão: git commit -m "chore: migra para o bks-harness"
→ depois, abra a sessão de novo e rode /bkhar:brain
```

**Cuidados.**

- O `JOURNAL.md`, as ADRs e as specs não são reescritos: guardam o que foi feito com o `bks`.
- Nomes de skill (`bks-sdd`...) e as variáveis `BKS_*` ficam como estão.
- Até o commit, tudo é reversível: `git checkout -- .` e `git clean -fd` desfazem a migração.
- Projeto não migrado continua funcionando com `/bks:*`. Não há prazo para migrar antes da Fase 7.

**Para a estrutura da 4.0.0: `/bkhar:migrate --to 4`.** Leva um projeto que já está no `bkhar` à estrutura enxuta: `docs/` com BRIEF, ARCHITECTURE, CONTEXT, `input/` e `design/`, sem `docs/canonical/` nem `docs/history/`. Roda quando você quiser, um projeto por vez.

1. Recusa se o `WORKFLOW.md` ou o `CLAUDE.md` ainda citam `/bks:`: o projeto migra antes para o `bkhar`.
2. `migrate4.py plan` lista o que move e o que remove, e para quando algo impede: mudança rastreada pendente, arquivo não rastreado numa pasta que sai, destino que já existe ou subpasta em `docs/canonical/`.
3. Com o seu ok, `migrate4.py apply` põe a tag `antes-da-4` no commit atual e só depois move e remove, com `git mv` e `git rm`.
4. Regera o catálogo e o dashboard em `outputs/library/`, troca os caminhos antigos no `STATUS.md`, no `CLAUDE.md` e no `WORKFLOW.md` e acrescenta a entrada no `JOURNAL.md`. Não commita.

O que acontece com cada coisa:

| O que | Destino |
|---|---|
| `docs/canonical/CONTEXT.md` e os outros arquivos de `canonical` | `docs/` |
| PRD, PLAN e ARCH | saem quando o BRIEF está aprovado; sem ele, o PRD vai para `docs/` e os outros ficam |
| `docs/history/` | sai |
| `docs/library/LIBRARY.md` e `docs/library/site/` | saem; o `library.py build` os refaz em `outputs/library/` |
| ADR, spec entregue, registro do canonize e modelos de arquitetura | ficam |

```
/bkhar:migrate --to 4
→ tag: antes-da-4 no commit atual, antes de mexer
→ mover: docs/canonical/CONTEXT.md -> docs/CONTEXT.md
→ remover: docs/history/CONTEXT-v1-2026-12-22.md (cópia de versão antiga; o git e a tag guardam)
→ nota: sem BRIEF aprovado, PRD, PLAN e ARCH ficam; rode o /bkhar:shape e migre de novo
→ aplicar? — sim
→ git status: 3 movidos, 14 removidos. Sugestão: git commit -m "chore: migra para a estrutura da 4.0.0"
```

Depois do commit, `git show antes-da-4:<caminho>` devolve qualquer arquivo que saiu. Rodar de novo num projeto migrado não faz nada.

---

### `/bkhar:maestri`

**Para que serve.** Liga, desliga e confere a integração do projeto com o Maestri. Ligada, os papéis da equipe rodam cada um no seu terminal; `arch`, `prd` e `plan` rodam delegados no `architect`, e `canonize`, `save` e `maintainability`, num terminal executor (`ops`), sem ocupar o `manager`. Desligada, tudo roda como fora do Maestri.

**Onde rodar.** No terminal `manager` do Maestri, na raiz do repo do projeto.

**Quando usar.** Uma vez por projeto, depois de montar os terminais no canvas; de novo sempre que trocar um terminal, para conferir; e com `off`, quando quiser voltar aos subagentes.

**O que ele faz, passo a passo.**

1. Sem argumento ou com `check`: mostra o bloco `maestri` do `.bks-profile.json` e roda `scripts/maestri_config.py check`, que confere este terminal (`manager`), os seis papéis, o executor `ops` e a nota `status`.
2. Com `on`: lê o `maestri list`, compara com o mapa padrão, pergunta pelo terminal de nome diferente, mostra o bloco e espera o ok. Grava com `maestri_config.py on` e termina com o `check`.
3. Para cada falta, diz o que montar no canvas: terminal, nome, comando e conexão só com o `manager`. A criação é sua; o harness não cria terminal.
4. Com o seu ok, cria a nota `status` com nome fixo e regera a nota.
5. Com `off`: desliga e guarda o mapa para o próximo `on`.

**O que produz.** O bloco `maestri` no `.bks-profile.json`: `enabled`, os nomes dos terminais, a nota e o mapa `delegate` (comando → terminal).

**Exemplo.**

```
/bkhar:maestri on
→ falta: executor ops: terminal 'ops' não está conectado a este
→ crie no canvas: Terminal, preset "Claude Code", nome ops, comando claude --model opus, Connect com o manager
/bkhar:maestri check
→ ok: manager, 6 papéis e a nota de status conectados
```

**Cuidados.**

- O script recusa delegar ao `quality`, `security` ou `scribe` um comando que precisa de Bash (`arch`, `plan`, `save`). O `architect` tem Bash limitado por guarda: scripts do plugin, `git` de leitura e `maestri ask`.
- Comando delegado continua seu: toda pergunta do terminal delegado volta ao `manager` como gate.
- O Maestro Mode fica desligado; os terminais nascem da partitura que você salva.

---

### `/bkhar:mode`

**Para que serve.** Troca o modo de condução do projeto: `collaborative`, em que a equipe pergunta e espera, ou `autonomous`, em que a pergunta vira suposição registrada e a construção roda em ondas.

**Onde rodar.** Raiz do repo do projeto.

**Quando usar.** Sem argumento, para ver o modo atual e a prontidão. Com `autonomous`, depois do BRIEF aprovado e sem pergunta aberta; sem BRIEF, depois de canônico, PRD, PLAN, grafo, ARCH e modelos aprovados.

**O que ele faz, passo a passo.**

1. Lê o `.bks-profile.json`; `axes.mode` ausente vale `collaborative`.
2. Roda `scripts/readiness.py` e cola a saída: Brief, Abertos e Execução com BRIEF, ou Contexto, Plano, Arquitetura, Abertos e Execução sem ele, cada um `ok` ou com o que falta.
3. Recusada a prontidão, não troca e diz qual comando resolve cada item.
4. Concedida, mostra o que muda e espera o ok.
5. Grava `axes.mode`, um ADR em `decisions/` com a saída da prontidão como evidência e uma entrada no `JOURNAL.md`. Não commita.

**O que produz.** `axes.mode` no perfil, o ADR da troca e a entrada no `JOURNAL.md`.

**Exemplo.**

```
/bkhar:mode autonomous
→ prontidão RECUSADA
→ Plano: PLAN com status rascunho · outputs/GRAPH-{projeto}.json não existe
→ Abertos: PLAN-p.md: Pergunta 1 do PRD: forma do mobile.
→ resolva com /bkhar:plan e respondendo às questões; nada foi alterado
```

**Cuidados.**

- O comando nunca aprova documento para passar na prontidão; aprovar é decisão sua.
- Nenhum modo afrouxa os guardas, o RED antes do código, as 4 tentativas e o `security` em área sensível e em diff de adapter.

---

### `/bkhar:retro`

**Para que serve.** Decide o que vira regra. Cada correção sua e cada aprendizado com evidência viram proposta candidata em `inbox/proposals/`; o `retro` mostra as candidatas e você escolhe o destino de cada uma.

**Onde rodar.** Raiz do repo do projeto.

**O que ele faz, passo a passo.**

1. Lista as candidatas com `scripts/learning.py list` e junta as que dizem a mesma coisa.
2. Para cada uma, mostra o tipo, a regra, a evidência e a origem, e pergunta o destino: `projeto` (`brain/engineering/regras/`), `vault`, `kit` (`inbox/proposals/` do harness, esperando eval) ou rejeitar (`archive/proposals/`, com motivo). No vault, a experiência (`sucesso`, `caso`, `conceito`, `revertida`) vai para `knowledge/wiki/experiencia/_promovidas/`, à espera do harvest; a regra de processo vai para `workbench/regras/`.
3. Aplica com `learning.py promote` ou `learning.py reject`. Não commita.

**Cuidados.**

- Só você promove. Regra promovida passa a valer no modo `autonomous`.
- Regra do kit só fica se o `claude plugin eval` mostrar delta entre os braços `with` e `without`.
- Vault e kit recusam proposta com dado pessoal ou segredo.
- A promoção ao vault só aceita proposta de `inbox/proposals/` do próprio projeto, com o projeto do frontmatter igual ao do caminho, e só de projeto das categorias que entram inteiras no vault (`backside`, `private`) ou do kit. A mesma regra vale para a promoção ao kit, e o `apply` confere de novo a lista de bloqueio antes de gravar no `SKILL.md`. O `old` é arquivo morto e não conta. Vault e kit pedem o `BKS_VAULT`.

A experiência tem quatro tipos, cada um com a evidência que o prova:

| Tipo | Quando | Evidência |
|---|---|---|
| `sucesso` | padrão que funcionou | o commit e o teste |
| `caso` | falha com causa e correção | a causa, a correção e, quando desmente uma página do vault, `--contradicts experiencia/<tema>.md` |
| `conceito` | ideia nova que se firmou | o arquivo onde ela vale |
| `revertida` | ADR que caiu | o ADR e o porquê |

### `/bkhar:harvest`

**Para que serve.** Junta a experiência dos projetos: o que foi decidido, descartado e revertido em cada tema, com ponteiro para o ADR de origem.

**Onde rodar.** Raiz do vault.

**O que ele faz, passo a passo.**

1. Atualiza o índice com `scripts/harvest.py index`, sem modelo e incremental; `themes` conta as entradas por tema.
2. Lista com `harvest.py pending` a experiência promovida pelo `/bkhar:retro` que ainda não entrou numa página.
3. Pergunta quais temas consolidar.
4. Escreve `knowledge/wiki/experiencia/<tema>.md` nas seções Funcionou, Casos, Conceitos e Evitar, uma linha por item, cada uma com a origem. O caso que desmente uma linha vira ressalva nela; a linha não some.
5. Confere a página com `harvest.py check` antes de gravar e marca cada promovida com `harvest.py consolidated --file <promovida> --page <página>`, para ela não entrar duas vezes.

A próxima consulta a cita: o `recall.py` lê as páginas de experiência antes do resto do conhecimento e marca `com ressalva` o trecho que outro projeto desmentiu.

**Escopo.** `backside/` e `private/` por inteiro; `old/` como histórico; de `w3/`, só o `nquantic`, só conceito; `backup/` fora.

**Cuidados.**

- Do `nquantic`, o índice guarda só tema e data. A página que citar termo da lista de bloqueio (`knowledge/wiki/experiencia/_bloqueio.txt`) é recusada.
- O ADR do projeto continua sendo a fonte; a página só sintetiza.
- O `/bkhar:save` lembra do harvest quando o projeto tem ADR mais novo que o índice.
- Promovida de projeto fora das categorias que entram inteiras no vault, ou com termo bloqueado, não entra no índice.

---

## 7. A skill `bks-sdd`

A `bks-sdd` é o guia de forma dos artefatos: BRIEF, FEAT, cenários e tasks. Não tem comando nem
estado próprios. O `/bkhar:shape` e o `/bkhar:feature` a leem para escrever cada seção, e ela traz a
decomposição por peça no padrão TXC ou direto, as regras do Gherkin e a definição de pronto.

O fluxo com workspace próprio (`/bks-sdd --prd`, `--feature`, `--task-run`) saiu do harness. Ele
segue só na `bks-sdd` do kit antigo, usada pelo nquantic até a migração dele.

## 8. A equipe e os ritos

A equipe tem sete papéis. Seis são subagentes; o Gerente é a própria sessão, seguindo a skill `bks-team`, porque subagente não conversa com você no meio do trabalho nem chama outro subagente. Cada papel tem as ferramentas do seu trabalho, e só elas.

| Papel | Tipo | Modelo | Ferramentas | Faz |
|---|---|---|---|---|
| Gerente | orquestrador | a sessão | as da sessão | conduz os ritos, numera as opções, para antes de gerar artefato; não opina sobre técnica |
| `architect` | consultivo | Opus | Read, Write, Edit, Grep, Glob | padrão, FEAT, TASK e ADR; nunca código de produção |
| `tester` | validador | Sonnet | Read, Write, Edit, Grep, Glob, Bash | TEST e o RED em código; confere a cobertura dos cenários |
| `developer` | implementador | Sonnet | Read, Write, Edit, Grep, Glob, Bash | implementa uma tentativa do loop por vez; não commita |
| `security` | validador | Opus | Read, Grep, Glob | revisão de segurança, todo achado com `arquivo:linha` |
| `quality` | validador | Sonnet | Read, Grep, Glob | legibilidade, arquivos de teste, resultados; casos para o `LEARNINGS.md` |
| `scribe` | consultivo | Haiku | Read, Write, Edit, Grep, Glob | ADR de painel e registro do que foi confirmado |

Ao iniciar, cada agente diz em uma linha o nome, o modelo e as ferramentas, para você saber que tier está pagando:

```
security - Opus - Read, Grep, Glob
```

Os ritos seguem a mesma forma: o Gerente diz quem fala, chama cada agente em invocação separada, junta sem reescrever, mostra o conflito lado a lado e para antes de gerar qualquer artefato. Rito não grava `STATUS.md` nem `JOURNAL.md`; no fim, o Gerente lista o que o `/bkhar:save` vai gravar.

| Rito | Comando | Seção |
|---|---|---|
| Pergunta direta | `/bkhar:ask` | abaixo |
| Painel | `/bkhar:panel` | abaixo |
| Feature | `/bkhar:feature` (ou `/bkhar:refine`, sem BRIEF) | 4. Feature, arquitetura e biblioteca |
| Revisão em painel | `/bkhar:review` | 5. Execução e qualidade |

No plugin `bks`, que segue nos projetos não migrados, os agentes são os quatro antigos: `planner`, `builder`, `reviewer` e `scribe`.

### `/bkhar:ask`

**Para que serve.** Leva uma pergunta direta a um agente da equipe. Ele responde pelo seu perfil e cita a fonte; resposta sem fonte vem marcada como opinião.

**Onde rodar.** Raiz do repo do projeto, para o agente ler os arquivos dele.

**Quando usar.** Dúvida de um ângulo só: "isso expõe dado sensível?", "esse teste prova o cenário?".

**Argumentos.** `/bkhar:ask <agente> <pergunta>`. O nome vale em inglês ou português: `architect` ou `arquiteto`, `tester` ou `testes`, `developer` ou `dev`, `security` ou `segurança`, `quality` ou `qualidade`, `scribe` ou `documentador`.

**O que ele faz, passo a passo.**

1. Sem agente ou sem pergunta, pede o que falta. Nome fora da lista: mostra a lista e para.
2. Chama o agente em invocação separada, com a pergunta e os arquivos que ela cita.
3. Devolve a resposta como veio, com as fontes.
4. Se a resposta pede uma decisão, mostra as opções numeradas e pergunta. Não gera artefato sem a sua resposta.
5. Lista o aprendizado que o agente devolveu, para o `/bkhar:save`.

**O que produz.** A resposta, só na conversa.

**Exemplo.**

```
cd ${BKS_VAULT}/repos/backside/pix-comprovante
/bkhar:ask security o log de erro da emissão pode levar o CPF do pagador?
→ security - Opus - Read, Grep, Glob
→ Sim. app/PixComprovante.Api/Adapters/Outbound/ComprovanteRepository.cs:57 loga a
  entidade inteira em nível Error, e a entidade tem o CPF sem máscara.
  Fonte: skills/bks-standards/references/checklist-revisao-critica.md, item de log.
→ Aprendizado para o /bkhar:save: nenhum.
```

**Cuidados.**

- O `@agente` no prompt não chama agente: no Claude Code, `@` é menção de arquivo. O caminho é este comando.
- Pergunta que pede decisão entre caminhos rende mais no `/bkhar:panel`, com dois ou três ângulos.

### `/bkhar:panel`

**Para que serve.** Painel de decisão. Dois ou três agentes respondem à mesma pergunta sem ver os outros, o Gerente numera as posições, você escolhe e o `scribe` grava o ADR com as opções descartadas.

**Onde rodar.** Raiz do repo do projeto. O ADR vai para `decisions/` dele.

**Quando usar.** Decisão com mais de um caminho razoável, em que o porquê precisa ficar registrado.

**Argumentos.** `/bkhar:panel <pergunta>`, ou com os agentes escolhidos: `/bkhar:panel architect,security <pergunta>`. Sem agentes, o Gerente escolhe pelo assunto, diz quais e aceita a troca.

**O que ele faz, passo a passo.**

1. Escolhe 2 ou 3 agentes e diz por quê, em uma linha.
2. Chama todos em paralelo, com a mesma pergunta e o mesmo contexto. Nenhum recebe a resposta do outro.
3. Mostra as posições numeradas, cada uma com quem defende, a favor, contra e fonte. Conflito aparece lado a lado.
4. Pergunta qual opção você escolhe. Nada é gravado antes.
5. Com a escolha, chama o `scribe`, que grava o ADR em `decisions/` pelo template `ADR.md`, com as opções descartadas e quem defendeu cada uma.
6. Lista o que o `/bkhar:save` grava.

**O que produz.** `decisions/ADR-NNN-[slug].md`. Sem escolha, nenhum ADR: a pergunta fica como decisão pendente no `STATUS.md`.

**Exemplo.**

```
cd ${BKS_VAULT}/repos/backside/pix-comprovante
/bkhar:panel o comprovante é gerado na hora da consulta ou guardado na emissão?
→ Gerente: falam architect, security e quality, porque a pergunta toca contrato e dado guardado.

1. Guardar na emissão — defendida por architect, security
   A favor: o comprovante é imutável e auditável.   Contra: armazena dado do pagador.
   Fonte: FEAT-emissao-comprovante.md, regra 2; manifesto, "dado de transação de cliente".
2. Gerar na consulta — defendida por quality
   A favor: menos estado e nada para migrar.   Contra: o texto muda se a regra mudar.
   Fonte: opinião.

→ Qual opção você escolhe? — 1
→ scribe: gravado decisions/ADR-004-comprovante-guardado-na-emissao.md, com a opção 2 descartada.
```

**Cuidados.**

- O Gerente não escolhe por você, nem quando os agentes concordam.
- Posição sem fonte aparece como opinião, e conta como tal.

---

## 9. Guardas

O plugin instala cinco hooks. Os três primeiros recusam a escrita e devolvem a razão no bloqueio. O `writing_guard` deixa a escrita passar e devolve os achados para correção na mesma passada.

| Guarda | Quando dispara | O que recusa |
|---|---|---|
| `no_dispatcher` | escrita em `.cs` | `MediatR`, `IMediator`, `ISender`, `IRequestHandler<>`, `AddMediatR` e equivalentes |
| `comment_budget` | escrita em `.cs` | bloco de comentário acima de 5 linhas e marca de severidade em comentário |
| `dod_docs` | escrita em `.cs` que declara tipo público | a escrita, enquanto `README.md` e `ARCHITECTURE.md` não forem tocados na mesma leva |
| `writing_guard` | depois da escrita em `.md` de documentação viva | nada; devolve frase longa, sigla sem definição, muleta, emoji e ADR fora da nota de decisão |
| `session_memory` | início de sessão | nada; carrega o `STATUS.md` do projeto, ou o perfil na raiz do vault |

Os guardas de código ignoram arquivo de teste, arquivo fora de repositório git e o que não é `.cs`. Falha interna de um guarda libera a escrita. Todos exigem `python` no `PATH`.

O `writing_guard` também roda sobre arquivos inteiros, com saída 1 quando há achado:

```
python hooks/scripts/writing_guard.py docs/ARCHITECTURE.md
```

---

## 10. Cola rápida

| Comando | Onde rodar | Pré-requisito | Produz |
|---|---|---|---|
| `/bkhar:brain` | raiz do vault ou raiz do repo | nenhum | panorama, ou estado do projeto, só na conversa |
| `/bkhar:new-project` | raiz do vault | nome, categoria e perfil; com `--from`, a pasta de contexto | `repos/{categoria}/{nome}/` com perfil, `STATUS.md`, `JOURNAL.md` e git; com `--from`, o material em `docs/input/` e o `LACUNAS.md` |
| `/bkhar:ingest` | qualquer pasta | fonte, lote ou `raw/_inbox/` | página em `${BKS_VAULT}/knowledge/wiki/`, `index.md`, `log.md` |
| `/bkhar:shape` | raiz do repo, ou vault com o caminho do projeto | material em `docs/input/` ou `docs/design/`, ou o `CONTEXT.md` | `docs/BRIEF.md`; aprovado, os ADRs das decisões irreversíveis |
| `/bkhar:feature` | raiz do repo | BRIEF aprovado e em dia | `specs/features/<nome>.md` com FEAT, cenários e tasks |
| `/bkhar:note` | raiz do repo | nenhum | nota viva em `docs/input/notas/` |
| `/bkhar:canonize` (opcional) | raiz do repo, ou vault perguntando o projeto | material em `docs/input/` ou `docs/design/` | `docs/CONTEXT.md` |
| `/bkhar:prd` (sem BRIEF) | raiz do repo, ou vault perguntando o projeto | `CONTEXT.md` consolidado | `docs/PRD-{projeto}.md` |
| `/bkhar:plan` (sem BRIEF) | raiz do repo | `PRD-{projeto}.md` | `outputs/PLAN-{projeto}.md` |
| `/bkhar:arch` (opcional com BRIEF) | raiz do repo | BRIEF aprovado, ou PRD e PLAN aprovados | `docs/library/architecture/ARCH-{projeto}.md`, `models/*.md`, `README.md` |
| `/bkhar:library` | raiz do repo | artefatos do projeto; `library.export` no perfil para exportar | `outputs/library/LIBRARY.md` e `index.html`; com `export`, páginas em `knowledge/wiki/projetos/` |
| `/bkhar:refine` (apelido com BRIEF) | raiz do repo | ARCH e modelos aprovados | perguntas da equipe, `FEAT-*.md` com `Refinamento: sim`, depois `TEST-*.md` |
| `/bkhar:spec` (apelido com BRIEF) | raiz do repo | ARCH e modelos aprovados | `specs/features/FEAT-*.md` com `Refinamento: não (exceção)`, depois `specs/tests/TEST-*.md` |
| `/bkhar:loop` | raiz do repo | feature aprovada, ou FEAT e TEST aprovados | RED do `tester`, código do `developer`, ou `outputs/BLOQUEIO-[task].md`; em onda, `outputs/run/onda-N/RELATORIO.md` |
| `/bkhar:review` | raiz do repo | diff da entrega; manifesto para o `security` | achados classificados, propostas de task, casos para o `LEARNINGS.md` |
| `/bkhar:ask` | raiz do repo | nenhum | resposta de um agente, com fonte |
| `/bkhar:panel` | raiz do repo | nenhum | `decisions/ADR-NNN-*.md` com as opções descartadas |
| `/bkhar:maintainability` | raiz do repo | código em `app/` | `outputs/maintainability/*.html` e `*.backlog.md`, `outputs/maintainability/map/`, `outputs/references/` |
| `/bkhar:save` | raiz do repo | `STATUS.md` | `STATUS.md` atualizado por seção, `JOURNAL.md` acrescido, `LEARNINGS.md`, ADRs, specs, consumo e propostas de experiência |
| `/bkhar:retro` | raiz do repo | propostas em `inbox/proposals/` | regras em `brain/engineering/regras/`, no vault ou no kit; experiência em `experiencia/_promovidas/`; rejeitadas em `archive/` |
| `/bkhar:harvest` | raiz do vault | ADRs e experiência promovida | `knowledge/wiki/experiencia/_index.json` e uma página por tema, com Funcionou, Casos, Conceitos e Evitar |
| `/bkhar:status` | raiz do repo | nenhum | tabela da execução em ondas e as linhas paralelas, só na conversa |
| `/bkhar:lane` | raiz do repo ou worktree da linha | projeto versionado; bloco `lanes` do perfil, opcional | worktree e branch da linha, fila, travas e, na raiz, o recebimento do `DELIVERY.md` |
| `/bkhar:mode` | raiz do repo | BRIEF aprovado, ou canônico, PRD, PLAN, grafo e ARCH aprovados, para `autonomous` | `axes.mode` no perfil, ADR da troca, entrada no `JOURNAL.md` |
| `/bkhar:migrate` | raiz do repo | árvore limpa, projeto no `bks` | `.bkhar.json`, prefixo trocado no `WORKFLOW.md` e no `CLAUDE.md` |
| `/bkhar:migrate --to 4` | raiz do repo | árvore limpa, projeto no `bkhar` | tag `antes-da-4`, CONTEXT em `docs/`, sem `docs/canonical/` nem `docs/history/` |

Só `/bkhar:brain`, `/bkhar:new-project` e `/bkhar:harvest` são de vault. Todos os outros escrevem no repositório onde a sessão está aberta.

---

## 11. Comandos propostos

Ainda não existem. Estão no desenho do harness e podem mudar antes de nascer.

| Comando | Onde rodaria | O que faria | Status |
|---|---|---|---|
| `/bkhar:brainstorm` | qualquer pasta | rito de brainstorming com a skill de mesmo nome | *proposto* |
| `/bkhar:curate` | repo do harness | revisa as propostas pendentes | *proposto* |
| `/bkhar:skill new / list / promote` | repo do harness | cria, lista e promove skills | *proposto* |
| `/bkhar:cost` | repo | custo por agente, modelo, skill e fase, evoluindo o `--cost-report` | *proposto* |
