---
tipo: brief
projeto: {{projeto}}
versao: 1
status: rascunho
fonte_contexto: nenhum
adr_ate: 0
atualizado: {{data}}
---

# BRIEF — {{projeto}}

> Documento único de partida do projeto, gerado pelo `/bkhar:shape` e aprovado uma vez. Cada linha
> se lê sozinha: quem lê não precisa abrir outro arquivo para entender a afirmação nem a decisão.

## Contexto

O problema, quem sofre com ele hoje e o que existe no lugar. Cada afirmação com a fonte entre
colchetes, como `[docs/input/scope/visao.md]`.

## Escopo e critérios de aceite

| Entra | Fica de fora |
|---|---|
| ... | ... |

Critérios de aceite de negócio, por fase. Cada um é verificável e vira goal do `/bkhar:loop`.

- [ ] CA-01 — ...

Em projeto que já andou, o CA entregue vem marcado, com a fonte da entrega:
`- [x] CA-NN — o que foi aceito. Entregue pela F01, merge abc1234.`

## Fases

| Fase | Entrega | Critérios |
|---|---|---|
| 1 | Fatia vertical: o caminho mais curto que anda de ponta a ponta | CA-01 |

Fase já entregue começa por `Entregue em AAAA-MM-DD:` e cita a FEAT ou o merge. A primeira fase
ainda por construir é a fatia vertical.

## Arquitetura

Blocos, fronteiras e integrações em uma página, com o diagrama no motor do
`axes.architecture_renderer` do `.bks-profile.json`, com as classes de cor da skill `bks-arch`.

```mermaid
flowchart LR
  classDef acesso  fill:#9E4B4B,stroke:#733535,color:#FFFFFF,stroke-width:2px
  classDef backend fill:#336698,stroke:#1F4266,color:#FFFFFF,stroke-width:2px
  classDef storage fill:#4A7C63,stroke:#2E5140,color:#FFFFFF,stroke-width:2px
  cliente([cliente]):::acesso --> api[api]:::backend --> banco[(banco)]:::storage
```

## Suposições

Uma linha por suposição, com a fonte (`caminho:linha`, `[autor, AAAA-MM-DD]` ou `sem fonte`), se
é reversível e, abaixo, o cenário do projeto que a ilustra. Suposição irreversível sem fonte não fica aqui: vira pergunta.

| # | Suposição | Fonte | Reversível? |
|---|---|---|---|
| S1 | ... | ... | sim |
|    | Cenário: ... | | |

## Perguntas

Só o que não tem fonte e é irreversível, ou o que tem fontes em conflito. No máximo cinco. Cada
pergunta traz o cenário, as opções mostradas nele e a recomendação. A resposta do usuário entra em
`Decisão:` antes da aprovação.

### P1 — ...

Cenário: ...

- **Opção A — ...** ...
- **Opção B — ...** ...

Recomendação: ...

Decisão: ...
