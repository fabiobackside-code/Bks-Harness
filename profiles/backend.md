# Perfil `backend`

Servidor e dados. API, domínio, persistência — sem interface.

## Gera

- API e contratos
- domínio, sob arquitetura hexagonal, no padrão direto ou no TXC quando o perfil declara `txc: "base"`
- modelo de dados e scripts SQL
- testes unitários e de integração
- README e ARCHITECTURE

## Não gera

Interface, design, mock de tela. Consumidor da API é outro projeto ou outro perfil.

## Fases

| Fase | Produz |
|---|---|
| entrada | `docs/input/` |
| consolidação | `docs/CONTEXT.md` — opcional, só com material grande, contraditório ou legado |
| partida | `docs/BRIEF.md` — escopo, fases, arquitetura e modelo de dados, pelo `/bkhar:shape` |
| arquitetura | `docs/library/architecture/` — opcional, modelos que não cabem no BRIEF |
| especificação | `specs/features/<nome>.md` — FEAT, cenários e tasks, pelo `/bkhar:feature`; a primeira é o esqueleto |
| implementação | `app/` — domínio, portas, adapters e DDL em `app/db/`, pelo `/bkhar:loop --wave next` |
| revisão | independente |
| fechamento | `STATUS.md`, `JOURNAL.md` |

## Eixos

| Eixo | Vale | Padrão |
|---|---|---|
| `output` | sim | `md` |
| `architecture_renderer` | sim | `mermaid` |
| `frontend_target` | não | — |
| `rigor` | sim | `completo` |

## Skills

`bks-sdd` · `bks-standards` · `bks-dotnet-solutions`, `bks-typescript-solutions` ou
`bks-go-solutions` · `bks-tests` · `bks-arch` · `api-design` · `security-audit`

## O que perguntar na criação

1. Qual a stack — .NET, TypeScript, Go, outra?
2. Qual o banco — SQL Server, PostgreSQL, outro?
3. Há mensageria — Kafka, RabbitMQ, nenhuma?
4. Como se autentica — JWT próprio, provedor externo, nenhuma?
