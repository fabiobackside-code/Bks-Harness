---
tipo: feature
nome: {{nome}}
fase: 1
fatia: esqueleto
status: rascunho
relacionada: []
atualizado: {{data}}
---

# {{nome}}

> Arquivo único da feature, gerado pelo `/bkhar:feature` e aprovado uma vez: a FEAT, os cenários de
> teste e as tasks que o `/bkhar:loop` executa. `fase` é a fase do `docs/BRIEF.md` que esta feature
> fecha. `fatia` é `esqueleto` na primeira feature do projeto, a que anda de ponta a ponta, e
> `incremento` nas demais.

## Objetivo

O que muda para quem usa, em duas ou três frases, com o caso do projeto que mostra a mudança.

## Regras de negócio

- R1 — ...

## Critérios de aceite

Os critérios do BRIEF que esta feature fecha, com o mesmo número. Detalhe de um critério ganha
sufixo: `CA-08.1` detalha o `CA-08`.

- [ ] CA-01 — ...

## Fora de escopo

- ...

## Cenários

Um cenário por critério de aceite de negócio. Cada um diz o critério que prova.

### C1 — ...

```gherkin
Given ...
When  ...
Then  ...
```

**Critério:** CA-01

### Bordas

Só as que as regras nomeiam, um caso de resiliência por dependência externa e o de injeção onde
texto livre chega a SQL. A origem é a regra (`R1`), o critério (`CA-01`) ou a dependência.

| # | Situação | Resultado esperado | Tipo | Origem |
|---|---|---|---|---|
| B1 | ... | ... | Validação | R1 |

## Tasks

Uma task por peça. A peça tem consumidor: outra task desta feature ou de uma anterior, ou o cenário
que a prova de ponta a ponta.

| ID | Título | Classe | Peça | Depende de | Consumida por | Cenários | Status |
|---|---|---|---|---|---|---|---|
| T-NNN | ... | produto | `Peca` | — | C1 | C1, B1 | Pendente |

### T-NNN — ...

**Status:** Pendente
**Classe:** produto — uma linha de motivo
**Peça:** `Peca`
**Depende de:** nenhuma
**Consumida por:** C1
**Cenários:** C1, B1

Instrução: uma ação no imperativo, no nível da intenção e do critério verificável.

Arquivos:
- `caminho/arquivo` — o que muda
- `tests/.../<peça>.test.*` — o teste, com o nome da peça, nunca o da task

Definição de pronto:
- [ ] cenários acima verdes, build sem warning novo e cobertura gerada (na classe `ferramenta`:
      execução e linter verdes no `smoke`)
- [ ] README.md e ARCHITECTURE.md atualizados com o que a task produziu
- [ ] comentários seguem a convenção: contrato e guarda no código; decisão no ARCHITECTURE.md

Tentativas: preenchida pelo `/bkhar:loop`.
