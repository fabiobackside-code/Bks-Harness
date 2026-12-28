---
name: bks-sdd
description: >
  BKS Spec-Driven Development — guia de forma dos artefatos do bkhar: BRIEF, FEAT, cenários de
  teste e tasks, com a decomposição por peça no padrão TXC ou direto e a definição de pronto.
  Não tem fluxo próprio: quem conduz é o /bkhar:new-project → /bkhar:shape → /bkhar:feature →
  /bkhar:loop. Use ao escrever ou revisar a forma de um PRD, BRIEF, FEAT, cenário Gherkin, task ou
  plano. Trigger: PRD, spec, bks-sdd, spec-driven, FEAT, TEST, TASK, cenário de teste, critério de
  aceite, decompor em tasks.
---

# BKS-SDD — guia de forma dos artefatos

**Idioma:** todo artefato desta skill é escrito em português do Brasil, com acentuação, qualquer
que seja o idioma do pedido.

**Siglas**

- SDD — Spec-Driven Development (SDD)
- BRIEF — documento de partida do projeto, gerado pelo `/bkhar:shape` (BRIEF)
- PRD — documento de requisitos do produto (PRD)
- PLAN — plano macro do projeto (PLAN)
- FEAT — especificação da feature (FEAT)
- TEST — cenários de teste da feature (TEST)
- TASK — instrução de implementação de uma peça (TASK)
- TXC — Transaction Context, o padrão de transação do kit (TXC)
- DDD — Domain-Driven Design (DDD)
- BKS — Backside, o padrão de engenharia do kit (BKS)

## O fluxo é dos comandos, não desta skill

Esta skill não cria workspace, não guarda estado e não tem comando próprio. O caminho de um projeto
é este, e cada comando lê daqui a forma do que escreve:

| Passo | Comando | Escreve | Forma |
|---|---|---|---|
| 1 | `/bkhar:new-project --from <pasta>` | o repositório e o material em `docs/input/` | — |
| 2 | `/bkhar:shape` | `docs/BRIEF.md` | `templates/BRIEF.md`; escopo pelo `prd-structure.md`, fases pelo `plan-structure.md` |
| 3 | `/bkhar:feature <nome>` | `specs/features/<nome>.md` | `templates/FEATURE.md`; FEAT, cenários e tasks pelas três estruturas abaixo |
| 4 | `/bkhar:loop T-NNN` | código e testes | a definição de pronto desta skill |

Aprofundamento opcional: `/bkhar:canonize` (material grande, contraditório ou legado), `/bkhar:prd`,
`/bkhar:plan` e `/bkhar:arch`. Projeto sem BRIEF segue a cadeia antiga com os mesmos comandos.

## Conduta

**Entregue o que foi pedido, nada além.** O escopo da resposta é o escopo do pedido. Um pedido de
correção pontual não vira reescrita de seção; um comando pedido não vira guia com variantes.

> **Não confundir com os artefatos.** BRIEF, FEAT, TEST e TASK têm o conteúdo que a estrutura exige
> — a regra é contra **inflar além do pedido**, não contra preencher a peça.

**Lacuna se pergunta; não se preenche com suposição sem fonte.** Antes de perguntar, siga o
protocolo de consulta da skill `bks-team` (`recall-antes-de-perguntar`): o que o projeto, o vault
ou um irmão responder vira suposição com a fonte. Só o irreversível sem fonte vira pergunta, no
máximo cinco por rodada. **Pergunta *ou/ou* respondida com "sim" não decidiu nada:** pergunte de
novo nomeando as opções.

## Estruturas de referência

Ler a referência quando o artefato pedir, não antes.

| Artefato | Referência |
|---|---|
| escopo e requisitos (seções do BRIEF, ou PRD sem BRIEF) | `references/prd-structure.md` |
| fases (seção do BRIEF, ou PLAN sem BRIEF) | `references/plan-structure.md` |
| FEAT | `references/feature-spec-structure.md` |
| cenários de teste | `references/test-spec-structure.md` |
| tasks | `references/task-spec-structure.md` |
| arquitetura | `references/ddd-bounded-contexts-guidelines.md`, `references/ddd-tactic-guidelines.md`, `references/hexagonal-arch-guidelines.md`, `references/txc-guidelines.md` |

**Com `txc` no `.bks-profile.json`, em qualquer stack, `txc-guidelines.md` é obrigatório** antes da
arquitetura e da FEAT. A porta de entrada é a sessão (em Go, o `txc.Op` de cada transação). O
contrato é o catálogo de códigos de transação por contexto delimitado, nunca `I{Entidade}Handler`
nem `ICreateXxxUseCase`. As portas de saída são por agregado, não um repositório genérico.

## Padrão de implementação

Obrigatório em .NET, TypeScript e Go. O padrão é do projeto, não da feature; TXC e padrão direto não
se misturam. Pelo campo `txc` do `.bks-profile.json`:

| `txc` | Padrão | O que cada operação vira |
|---|---|---|
| `"base"` | TXC | uma transação por código: escrita → executor transacional; leitura → executor de consulta (`txc-guidelines.md`, Seção 3) |
| `"motor"` | TXC com o motor | uma transação por código, escrita ou leitura, sempre com o executor transacional; o catálogo declara log, idempotência e onde mora a regra (`bks-dotnet-solutions`, modo `motor`) |
| ausente | padrão direto | serviço da aplicação com contrato Input/Output, sem sessão nem executores |

Sem `.bks-profile.json`, pergunte antes.

## Cenários de teste

Um cenário por critério de aceite de negócio, cada um dizendo o critério que prova. Borda só a que
a regra nomeia, um caso de resiliência por dependência externa e o de injeção onde texto livre
chega a SQL. Critério de documentação não vira cenário: é da definição de pronto.

Gherkin: `Given` é o estado antes, nunca a ação; `When` é uma ação só; `Then` é o estado depois,
não o processo; sem `if` nem `or` — separe em cenários; sem `But`.

## Tasks: uma por peça

Uma task por peça, nunca por asserção nem em par Teste e Implementação: o teste nasce dentro do
`/bkhar:loop`, e a task carrega os cenários que ele prova. Toda peça tem consumidor: outra task da
mesma feature ou de uma anterior, ou o cenário que a prova de ponta a ponta.

**Padrão TXC**, uma task por peça da ficha de cada transação, nesta ordem:

- `[10]` validação da entrada, sem I/O (se a ficha tiver);
- `ValidateAsync` — leitura pelas portas de saída, devolve `TValidation`;
- `ApplyRule` — a regra de negócio, devolve `TDecision`;
- `ExecuteAsync` — gravação pela porta, e `CancelAsync` se a ficha declara compensação;
- `[50]`, se a ficha tiver;
- registro do código e adapter de entrada chamando a sessão, com o replay da `[20]` coberto.

Em Go, os passos do `txc.Steps`: `Check` (`[10]`), `Validate`, `ApplyRule`, `Execute` e `Cancel`; o
registro é o construtor do `txc.Op`. Executor de consulta tem só o `ExecuteAsync` e o registro.
Sinal de alerta: `ValidateAsync` que não lê nada e `ApplyRule` que só repassa → é consulta.

**Padrão direto:** setup, regra, adapter e integração, uma ação por task.

## Definição de pronto — entra em toda task

Regra que não entra na definição de pronto não é executada; por isso ela nasce na geração da task.

- Padrão TXC: `[ ] Dado entre passos por retorno tipado; TXC e envelope sem mutação`
- Toda task que cria ou altera tipo público, função pública ou decisão estrutural:
  - `[ ] README.md e ARCHITECTURE.md atualizados com o que esta task produziu`
  - `[ ] Comentários seguem a convenção: contrato e guarda no código; decisão no ARCHITECTURE.md`
  - `[ ] Documentação tocada segue a skill bks-writing — writing_guard.py sem achado nos arquivos`

**Task sem `README.md` e `ARCHITECTURE.md` atualizados não está concluída** — mesmo peso do build
e dos testes. `README.md`: o que é, como rodar, estrutura de um nível, stack, links.
`ARCHITECTURE.md`: índice, camadas, decisões curtas (com link para `decisions/`) e o dicionário
dos tipos criados ou alterados.

Convenção de comentário no código produzido:
- **fica:** resumo de 1 linha em membro público e guarda contra regressão de até 2 linhas;
  como exceção, até 2 linhas, gotcha não óbvio e ausência deliberada de código
- **sai:** decisão, trade-off, histórico — vivem no `ARCHITECTURE.md`
- **proibido:** marca de severidade em comentário; **bloco acima de 5 linhas**

Regra sem guarda executável é intenção: a regra de processo ganha guarda no hook ou no pipeline
(o `comment_budget` do kit, no pre-commit e no CI), não teste no projeto.
