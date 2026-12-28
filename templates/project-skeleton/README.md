# {{PROJETO}} — esqueleto de exemplo

Esta pasta existe só para mostrar a **estrutura canônica** de um projeto. Está vazia de
propósito — sem escopo real, sem stack definida, sem specs preenchidas.

## Estrutura

```
{{projeto}}/
├── STATUS.md              onde parei, o que trava, próximo passo
├── WORKFLOW.md            o fluxo de comandos deste projeto
├── JOURNAL.md             marcos e sessões, do mais recente ao mais antigo
├── LEARNINGS.md           defeitos resolvidos, com evidência, que o tester lê antes do teste novo
├── README.md              o que e o projeto
├── CLAUDE.md              contexto que o agente carrega
├── .bks-profile.json      perfil, renderer, eixos
│
├── docs/
│   ├── BRIEF.md           a verdade do projeto, pelo /bkhar:shape
│   ├── ARCHITECTURE.md    decisões estruturais
│   ├── CONTEXT.md         só quando o /bkhar:canonize rodar
│   ├── input/             material bruto; subpasta só quando o material pedir
│   └── design/            telas e marca
│
├── decisions/             ADR-NNN deste projeto
├── specs/features/        uma feature por arquivo, com cenários e tasks dentro
├── brain/                 conhecimento do projeto, sem subpasta obrigatória
├── app/                   código
└── outputs/               só o que é gerado: biblioteca, métricas, handoff
```

## Os três arquivos de estado

| Arquivo | Responde | Escrito por | Reescrito? |
|---|---|---|---|
| `STATUS.md` | onde o projeto está **agora** | `/bkhar:save` | por seção, só o que mudou |
| `JOURNAL.md` | como chegou até aqui | `/bkhar:save` | não, só acrescenta |
| `WORKFLOW.md` | como se trabalha aqui | `/bkhar:new-project` | só quando o fluxo muda |

`STATUS.md` é o ponto de entrada. O `/bkhar:brain` lê ele.

## Como usar de verdade

Rode `/bkhar:new-project {{nome}} {{categoria}}` com a sessão aberta na **raiz do vault** para gerar a
sua versão preenchida. Depois traga material para `docs/input/` e siga o ciclo descrito no
`WORKFLOW.md` gerado: `/bkhar:shape` → `/bkhar:feature` → `/bkhar:loop --wave next` → `/bkhar:review` →
`/bkhar:save`. São três aprovações: o BRIEF, cada feature e o fim de cada onda. Versão antiga não
fica na árvore: o git guarda o histórico.

Todos os comandos de projeto rodam com a sessão aberta na raiz do repositório do projeto — não no
vault.
