## Fase 4: rodar os testes e gerar a cobertura

A task fecha com três coisas: build limpo, testes verdes e o arquivo de cobertura gerado. A
porcentagem não é conferida aqui; o quality gate do SonarQube a julga no pipeline do pull request
(`references/sonarqube-conformance.md`).

### Rodar com cobertura em OpenCover

O SonarScanner for .NET lê o relatório do coverlet pelo formato OpenCover
(`sonar.cs.opencover.reportsPaths`).

```bash
dotnet test tests/[SolutionName].Tests/[SolutionName].Tests.csproj \
  /p:CollectCoverage=true \
  /p:CoverletOutputFormat=opencover \
  /p:CoverletOutput=./TestResults/coverage.opencover.xml
```

Sem `/p:Threshold`: o limiar é do gate no servidor, e um segundo limiar no projeto só diverge dele.

Filtros úteis no dia a dia, sem cobertura:

```bash
dotnet test --filter "FullyQualifiedName~.Unit."
dotnet test --filter "FullyQualifiedName~.Integration."
```

### Relatório local, quando o usuário quiser ver

O HTML é para leitura local e não entra no pipeline. Pede a ferramenta global
`dotnet-reportgenerator-globaltool`; instale só com o ok do usuário.

```bash
reportgenerator \
  -reports:"tests/[SolutionName].Tests/TestResults/coverage.opencover.xml" \
  -targetdir:"tests/[SolutionName].Tests/TestResults/CoverageReport" \
  -reporttypes:"Html;TextSummary"
```

### O que devolver

- A linha final do `dotnet test` (aprovados, falhos, ignorados).
- O caminho do `coverage.opencover.xml` gerado.
- Cenário do `TEST-*.md` sem teste, se houver, nomeado: essa é a lacuna que importa, não a
  porcentagem da classe.

`TestResults/` vai para o `.gitignore`.
