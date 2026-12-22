## Fase 3: o que testar

O ponto de partida é o `TEST-*.md` da feature, não a porcentagem: cada cenário vira um teste da
peça que o cumpre. Sem `TEST-*.md`, a lista sai das regras que o código entrega, peça por peça.

### Onde cada teste vive

| Peça entregue | O que o teste prova | Onde |
|---|---|---|
| Domain: aggregate, entidade, value object, `{Entidade}Service` | cada regra de negócio, com os valores do cenário e as bordas que a FEAT nomeia | `Unit/Domain/` |
| Application (só com `txc: "base"`): `ApplyRule` do executor, ordem `[10]`/`[20]`, compensação | a decisão e o desvio, com as portas de saída dubladas | `Unit/Application/` |
| Adapter de entrada: endpoint, consumer, worker | a validação do request, o mapeamento do `PipelineResult` para a resposta e a autorização declarada | `Integration/Api/` ou `Unit/Adapters/` |
| Adapter de saída de banco ou de fila | o comando real contra o recurso em container (Testcontainers), e o payload de injeção quando texto livre chega a SQL | `Integration/` |
| Cliente de serviço externo | o caso de dependência parada que o `TEST-*.md` nomeia | `Unit/Adapters/` |
| Arquitetura | o `LayerDependencyTests` do kit, copiado como está | `Architecture/` |

### O que não ganha teste

- DTO e record sem lógica, migration, código gerado, `Program.cs` e o wiring de DI.
- Documentação, convenção de comentário, segredo em configuração e pin de versão: cada um tem o
  seu guarda (`SKILL.md`, seção "O que se testa").
- Projeto de infraestrutura que o usuário marcou para exclusão.

Esses itens saem da cobertura pela exclusão do SonarScanner e do `.csproj`, não por teste
artificial que os execute.

### Organização no projeto único

```
tests/[SolutionName].Tests/
├── Unit/              ← isolados, sem I/O, espelham src/
├── Integration/       ← banco ou fila em container
├── Architecture/      ← LayerDependencyTests do kit
└── Shared/            ← builders, fixtures, helpers
```

### Diretrizes de cada teste

- **AAA:** Arrange, Act, Assert, nessa ordem e separados.
- **Nome:** `[Metodo]_[Cenario]_[Resultado]`, por exemplo
  `CalculateDiscount_WithNegativeValue_ReturnsInvalidAmount`. Erro de negócio sai no
  `PipelineResult`, então o teste confere o erro tipado, não exceção.
- **Um conceito por teste:** vários `Assert` só quando provam a mesma coisa.
- **Independente e determinístico:** nenhuma ordem entre testes; tempo e aleatório entram por
  porta (`TimeProvider`, gerador injetado), nunca `DateTime.Now`.
- **Rápido:** unitário sem I/O; integração reaproveita o container por collection fixture.
- **Os caminhos da regra:** o feliz, a entrada inválida, as bordas e cada ramo de decisão que a
  regra tem. Ramo que nenhum cenário alcança é pergunta para a FEAT, não teste a inventar.
