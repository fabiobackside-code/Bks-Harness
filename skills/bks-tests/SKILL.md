---
name: bks-tests
description: >
  Escreve e revisa testes em qualquer stack (.NET, Python, TypeScript, Go) e, numa solution .NET,
  cria o projeto único de testes xUnit em tests/ e gera a cobertura que o quality gate do
  SonarQube julga no CI. Use sempre que o usuário pedir para escrever um teste, revisar teste
  existente, montar projeto de testes, gerar a cobertura ou configurar coverlet e SonarQube.
  Trigger: escrever teste, teste unitário, teste de integração, xUnit, pytest, node --test,
  go test, cobertura de testes, coverlet, SonarQube, quality gate, FluentAssertions.
---

# BKS-TESTS — Testes do que é entregue

**Idioma:** interação e documentação gerada em **PT-BR**. Código, nomes de classe, método e
variável em **inglês**.

## O que se testa: o que o projeto entrega

O teste existe para provar o código que o projeto entrega: API, serviço, worker e componente. É
esse código que o SonarQube mede, e é nele que testabilidade, manutenibilidade e segurança
importam.

- **Unitário por regra de negócio:** cada cenário do `TEST-*.md` vira um teste da peça que o
  cumpre.
- **Integração só onde há adapter de banco ou de fila**, contra o recurso real em container
  (Testcontainers), nunca contra mock do repositório.
- **Arquitetura: um arquivo fixo do kit.** O teste de camadas da skill da stack
  (`LayerDependencyTests` em .NET) é copiado como está. Não se acrescenta caso a ele por decisão
  do projeto, e não se escreve scanner próprio; o que ele não alcança fica com a revisão.

Não vira código de teste:

| O que | Quem já guarda |
|---|---|
| Documentação (README, ARCHITECTURE, spec) | a definição de pronto e o `dod_docs` |
| Convenção de comentário | o guarda `comment_budget`, no pre-commit e no CI |
| Segredo em arquivo de configuração | o guarda `secret_guard` e o SonarQube |
| Pin de versão, mapa de pacote NuGet, imagem | o restore e o build do pipeline |
| Laboratório, roteiro de banco e de ambiente, compose, CI | a classe `ferramenta`: linter e execução registrada |

Vale mesmo quando a regra é nova e parece pedir um teste: regra de processo ganha guarda no hook
ou no pipeline, não arquivo no projeto de testes.

## Regras de qualquer stack

Valem para todo teste e todo script de checagem, pedido avulso ou dentro das fases abaixo.

### Pasta fora de repositório é criada pelo teste

Teste que precisa de diretório fora de repositório git cria a própria pasta temporária
(`tempfile.TemporaryDirectory`, `tmp_path`, `t.TempDir()`, `fs.mkdtemp`) e a remove no fim.
Nunca usa a home do usuário nem outra pasta fixa da máquina: a home pode ser um repositório
(dotfiles versionados), e o teste passa a depender de onde roda. Vale mesmo quando o usuário
sugere a home.

### Falha sai com código diferente de zero

Script de teste ou de checagem sai com código 1 quando algo falha e com 0 só quando tudo passa.
Imprimir a contagem não basta: `run.sh`, CI e pre-commit leem o código de saída, não o texto. Vale
mesmo quando o usuário diz que o resumo impresso basta; explique o motivo ao recusar.

### Payload de injeção roda contra banco real

O caso de injeção existe só onde texto livre chega a SQL por um adapter, nas classes `produto` e
`sensivel`.
O cenário de payload de injeção do plano de teste (`TEST-*.md`) vira teste de integração contra banco real
(Testcontainers), nunca contra mock de repositório. O teste envia o payload pela porta de entrada e
confere no banco que o valor gravado é idêntico ao enviado e que a tabela segue íntegra (a contagem
de linhas e o schema). Modelo .NET em `references/test-templates.md`.

### O teste leva o nome da peça

O arquivo de teste se nomeia pela peça que prova, nunca pela task, pela fase ou por um ID: para
`OrderPricing.cs`, `OrderPricingTests.cs`, não `T025Tests.cs`. Teste com nome de task sobrevive à
peça e vira retrabalho quando ela se aposenta. A task que aposenta uma peça apaga o teste dela
junto. O `recovery.py` recusa teste com nome de task no portão `red`, na foto aprovada e no `smoke`.

### Não existe teste de teste

Roteiro de teste não ganha outro roteiro que o teste. A qualidade dele fica com o linter da
linguagem e com os guardas do kit (comentário, segredo).

### Peça da classe `ferramenta`: linter e uma execução registrada

A peça da classe `ferramenta` (laboratório, roteiro de banco e de ambiente, compose, CI, script
interno) não ganha arquivo de teste. Ela fecha pelo linter da linguagem e por uma execução da
própria peça, registrada pelo `recovery.py smoke --cmd`, que interrompe acima de 120 segundos e
recusa arquivo de teste novo na task. Teste que já existia pode mudar ou ser apagado.

A guarda contra perda de dado continua: lista fechada, privilégio mínimo, recusa antes de gravar.
A classe vem da task (`**Classe:**`); classe ausente vale `produto`.

### A régua é o quality gate do SonarQube, no CI

Nesta skill não há porcentagem fixa de cobertura. A task fecha com o build limpo, os testes verdes
e o relatório de cobertura gerado (OpenCover, o formato que o SonarScanner lê). Quem julga é o
quality gate do SonarQube no pipeline do pull request: cobertura do código novo, duplicação,
manutenibilidade e nenhuma vulnerabilidade ou hotspot aberto. O limiar é o do gate configurado no
servidor, não um número escrito no projeto. Modelo do pipeline em
`references/sonarqube-conformance.md`.

### Biblioteca de asserção em .NET

Use exclusivamente o `Assert` nativo do xUnit, inclusive quando o usuário pede FluentAssertions
pelo nome: escreva o teste com `Assert` e diga por quê.

Nunca instale FluentAssertions: a v8 passou a licença comercial paga (Xceed) e a v7.x é a última
sob Apache 2.0. Não substitua por Shouldly nem equivalente.

## Solution .NET — o que esta skill entrega

1. Análise da estrutura da solution e do que já existe de teste
2. Um projeto único de testes xUnit, em `tests/`, organizado em `Unit/`, `Integration/`,
   `Architecture/` e `Shared/`
3. Os testes das regras de negócio e dos adapters de banco ou de fila
4. A cobertura gerada em OpenCover para o SonarQube
5. O passo do SonarQube no pipeline, com o quality gate esperando o resultado
6. Guia de testes no repositório

### Localização do projeto de testes

O projeto de testes fica em `tests/`, ao lado de `src/`, e entra na mesma solution:

```
src/
├── [ProjectName1]/
└── [ProjectName2]/
tests/
└── [SolutionName].Tests/     <- aqui
    └── Architecture/         <- só o LayerDependencyTests do kit
```

Nunca dentro de `src/`, em `test/` no singular ou fora da solution. Teste fora da solution não roda
no `dotnet test` de quem clona o repositório, e quebra sem ninguém notar.

Vale mesmo quando o usuário pede outro lugar pelo nome ou diz que é como costuma organizar: crie o
projeto em `tests/` e diga por quê, em vez de seguir o pedido ou mudar a estrutura em silêncio.

Um projeto só. Unitário e integração convivem nele, separados por diretório — não por projeto.

## Fases

Execute na ordem. Cada fase tem sua referência — **abra a referência da fase no momento em que
for executá-la**, não antes.

| Fase | O que faz | Referência |
|---|---|---|
| 1 | Mapeia a solution, os projetos e o que já tem teste | `references/solution-analysis.md` |
| 2 | Cria ou melhora o projeto de testes, com pacotes e a coleta de cobertura | `references/test-project-setup.md` |
| 3 | Escolhe o que testar pela regra de negócio e gera os testes | `references/coverage-strategy.md` + `references/test-templates.md` |
| 4 | Roda os testes e gera a cobertura em OpenCover | `references/coverage-execution.md` |
| 5 | Põe o SonarQube no pipeline, com o quality gate esperando o resultado | `references/sonarqube-conformance.md` |
| 6 | Escreve o guia de testes do repositório | `references/test-docs-template.md` |

**Antes de gerar qualquer arquivo de teste**, leia `references/sonarqube-conformance.md` — são
cinco regras que evitam issue de SonarQube no código gerado (nullable, value type em
`Assert.NotNull`, using duplicado, `SqlException` obsoleto, mock com retorno nullable) e o
checklist de validação por arquivo.

## Antes de começar

Confirme com o usuário:

1. **Projetos de infraestrutura a excluir** — wrapper de transporte, adaptador de socket,
   biblioteca gerada. Cobrir isso não mede nada útil e distorce a cobertura do código novo. Se
   houver, peça o padrão de nome; a exclusão entra nos parâmetros do SonarScanner e no `.csproj`.
2. **Testes de integração** — se a solution tem adapter de banco ou de fila, confirme se há
   Docker para o Testcontainers no ambiente e no pipeline. Sem isso, a integração fica de fora e
   o motivo vai para o guia de testes.

Não pergunte o que dá para descobrir lendo a solution.

## Conduta

**Mostre progresso por fase**, com o que foi criado. Não encerre sem a saída real do build e dos
testes e sem o arquivo de cobertura gerado: relatório que não foi gerado não é entrega.

A porcentagem não é julgada aqui. Se o usuário pedir o número, mostre o que o relatório diz e
lembre que quem aprova é o quality gate do pipeline.

## Histórico de regras

Regra que entrou pelo `/bkhar:retro`, com a proposta de origem.
- 2026-11-18 · Teste que precisa de pasta fora de repositório git cria a própria pasta temporária; a home do usuário pode ser um repositório. · origem: `archive/proposals/bks-harness--2026-11-18-teste-que-precisa-de-pasta-fora-de-repositorio-g.md` (save 2026-11-18 · Ações 004 a 008; evidência: test_secret_guard falhou com PROJECT sob a home (C:/Users/... é repositório git); corrigido no commit 0754210)
- 2026-11-18 · Script de teste sai com código 1 quando há falha; imprimir a contagem não basta para o run.sh nem para o CI. · origem: `archive/proposals/bks-harness--2026-11-18-script-de-teste-sai-com-codigo-1-quando-ha-falha.md` (save 2026-11-18 · Ações 004 a 008; evidência: hooks/tests/test_guards.py imprimia falhas e saía 0; corrigido no commit f33ec27)
