## 📋 FASE 6: DOCUMENTAÇÃO

**Criar arquivo:** `README_TESTES.md`

```markdown
# 📊 Guia de Testes - [SolutionName]

## 📁 Estrutura do Projeto

```
src/
├── [ProjectName1]/              ← Código de produção
├── [ProjectName2]/              ← Código de produção
tests/
└── [SolutionName].Tests/        ← PROJETO DE TESTES
    ├── Unit/                    ← Testes unitários
    ├── Integration/             ← Testes de integração
    ├── Architecture/            ← LayerDependencyTests do kit
    └── Shared/                  ← Recursos compartilhados
```

## 🎯 Quem aprova a cobertura

O quality gate do SonarQube, no pipeline do pull request: cobertura do código novo, duplicação,
manutenibilidade e nenhuma vulnerabilidade ou hotspot aberto. O projeto não fixa porcentagem.

## 🚀 Como Executar os Testes

### Via dotnet
```bash
# Todos, com a cobertura em OpenCover
dotnet test tests/[SolutionName].Tests/[SolutionName].Tests.csproj \
  /p:CollectCoverage=true /p:CoverletOutputFormat=opencover \
  /p:CoverletOutput=./TestResults/coverage.opencover.xml

# Unitários
dotnet test --filter "FullyQualifiedName~.Unit."

# Integração
dotnet test --filter "FullyQualifiedName~.Integration."
```

## 📊 Relatório de Cobertura local

O relatório oficial é o do SonarQube. Para ver no disco, gere o HTML com o ReportGenerator a
partir do `coverage.opencover.xml` (`TestResults/CoverageReport/index.html`).

## 🏗️ Organização dos Testes

### Unit/ (Testes Unitários)
- Testes isolados
- Sem dependências externas
- Rápidos (< 100ms cada)
- Usa mocks para dependências

### Integration/ (Testes de Integração)
- Testa fluxos completos
- Usa a tecnologia real em container (Testcontainers); nunca banco em memória
- Usa WebApplicationFactory
- Mais lentos (< 5s cada)

### Shared/ (Recursos Compartilhados)
- **Builders/**: Criação de dados de teste (Bogus)
- **Fixtures/**: Configurações xUnit
- **Helpers/**: Métodos auxiliares
- **Mocks/**: Factories de mocks

## 📝 Padrões de Teste

### Nomenclatura
```
[MetodoTestado]_[Cenário]_[ResultadoEsperado]
```

Exemplo:
```csharp
CalculateDiscount_WithNegativeValue_ThrowsException
```

### Estrutura (AAA Pattern)
```csharp
[Fact]
public async Task Exemplo()
{
    // Arrange - Preparar
    var input = Builder.CreateValid();
    
    // Act - Executar
    var result = await _sut.Metodo(input);
    
    // Assert - Verificar
    Assert.True(result);
}
```

## 🔧 Adicionar Novos Testes

### 1. Para Testes Unitários
```bash
# Criar em tests/[SolutionName].Tests/Unit/[Camada]/
touch tests/[SolutionName].Tests/Unit/Domain/MinhaClasseTests.cs
```

### 2. Para Testes de Integração
```bash
# Criar em tests/[SolutionName].Tests/Integration/
touch tests/[SolutionName].Tests/Integration/API/MeuEndpointTests.cs
```

### 3. Usar Builders do Shared/
```csharp
using [SolutionName].Tests.Shared.Builders;

var entidade = MinhaEntidadeBuilder.CreateValid();
```

## 🐛 Troubleshooting

### Testes não encontrados
```bash
# Limpar e rebuild
dotnet clean
dotnet build
dotnet test
```

### Quality gate reprovado no pipeline
- Abrir a análise do pull request no SonarQube e ver qual condição falhou
- Cobertura do código novo baixa: falta teste de cenário, não teste de linha

### Testes de integração falhando
- Verificar se o Docker está de pé e o container subiu (Testcontainers)
- Verificar seed de dados
- Verificar configurações no CustomWebApplicationFactory

## 📚 Recursos

- [Documentação xUnit](https://xunit.net/)
- [Moq](https://github.com/moq/moq)
- [Bogus](https://github.com/bchavez/Bogus)

---

**Localização do Projeto de Testes:** `tests/[SolutionName].Tests/`  
**Cobertura:** julgada pelo quality gate do SonarQube
```

---

