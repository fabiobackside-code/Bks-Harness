---
feature: specs/features/FEAT-[nome].md
test: specs/tests/TEST-[nome].md
---
# TASK-[nome]

**Padrão:** TXC | direto

| ID | Título | Classe | Peça | Depende de | Cenários | Status |
|---|---|---|---|---|---|---|
| T-NNN | ... | produto | `CODIGO.TRANSACAO` · `ValidateAsync` ou n/a | — | C1, B2 | Pendente |

## T-NNN — [título]

**Status:** Pendente | Em execução | Concluída | Bloqueada
**Classe:** ferramenta | produto | sensivel — [uma linha de motivo]
**Peça TXC alvo:** `CODIGO.TRANSACAO` · `ValidateAsync` | n/a
**Depende de:** T-NNN | nenhuma

### Instrução
Uma ação, com verbo no imperativo, no nível da intenção e do critério verificável: sem contagem de
asserções nem a linha a editar.

### Arquivos
- `caminho/arquivo` — o que muda
- `tests/.../<peça>.test.*` — o teste, com o nome da peça que prova, nunca o da task
- peça aposentada: o arquivo dela e o teste dela, os dois para apagar

### Cenários do TEST
- C1 — [nome do cenário que o teste da task prova]

Na classe `ferramenta`, no lugar dos cenários: o comando que executa a peça uma vez (abaixo de 2
minutos, sem arquivo de teste) e o linter da linguagem.

### Definição de pronto
- [ ] cenários acima verdes, build sem warning novo e cobertura gerada para o SonarQube (na classe
      `ferramenta`: execução e linter verdes no `smoke`)
- [ ] dado entre passos por retorno tipado; TXC e envelope sem mutação (só TXC)
- [ ] README.md e ARCHITECTURE.md atualizados com o que esta task produziu
- [ ] comentários seguem a convenção: contrato e guarda no código; decisão no ARCHITECTURE.md
- [ ] documentação tocada segue a skill bks-writing

### Tentativas
Preenchida pelo `/bkhar:loop`: erro e hipótese de cada tentativa que falhou. Na classe
`ferramenta`, o placar do `smoke`.
