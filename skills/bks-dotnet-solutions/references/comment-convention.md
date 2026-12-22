# Convenção de comentário — regra e guarda

O código carrega **o quê**. O `ARCHITECTURE.md` carrega **o porquê**.

Quem desenhou o código o entende sem comentário; quem não desenhou lê o `ARCHITECTURE.md`.
Comentário que ensaia arquitetura dentro do arquivo não serve a nenhum dos dois — e envelhece sem
ninguém notar, se nada o barra.

---

## As três categorias

| Categoria | No código? | Formato |
|---|---|---|
| **A · Contrato** | sim | `/// <summary>` de 1 linha em membro público — o **quê**, nunca o **como** |
| **B · Guarda contra regressão** | sim, até 2 linhas | só quando editar aquela linha desfaz uma decisão. O que quebra, sem ponteiro |
| **C · Decisão, trade-off, histórico** | **não** | vive no `ARCHITECTURE.md` |

### Por que B existe

A guarda precisa ser lida **no ponto da edição**. Quem for "modernizar" um tipo para `record` não
vai abrir outro arquivo antes de fazê-lo. Mover a guarda inteira para o `ARCHITECTURE.md` destrói a
função dela. A guarda diz o que quebra; o porquê completo fica no `ARCHITECTURE.md`, que diz na
abertura para que serve, e o comentário não aponta para ele.

```csharp
// B correto — o que quebra, 2 linhas
/// <summary>Configuração da capacidade de segredos.</summary>
/// <remarks>Não é record — ToString() gerado exporia a ApiKey.</remarks>
public sealed class SecretOptions

// errado: C — o raciocínio inteiro dentro do arquivo
/// <remarks>
/// <b>Não é record.</b> record gera ToString() automático com todas as propriedades, e Value é
/// string — escalar, portanto impressa por inteiro. O segredo vazaria em qualquer log de
/// diagnóstico. Probe de 28/08 mostrou que o ToString() de record não despeja o conteúdo de
/// coleções — imprime o nome do tipo. Aqui o risco é real porque o valor é escalar; em tipos que
/// guardam só coleções o argumento seria outro (construtor público e with).
/// </remarks>
```

### Exceção — ausência deliberada de código

Comentário que explica código que **não está ali**. Nenhum leitor infere do código o que não foi
escrito. Teto de 2 linhas.

```csharp
// Não rebusca em kid desconhecido: viraria DoS contra o próprio IdP [E4].
return Reject("kid: chave desconhecida");
```

---

## Proibido

- Bloco de trade-off, comparação com implementação anterior, histórico de decisão
- Comentário que só repete o nome do membro
- **Marca de severidade** (🔴 ⚠️ 🟡 ✅ 📌) — quem escreve 🔴 está argumentando, não descrevendo
- **Bloco acima de 5 linhas**

### O teto é por bloco, não por proporção

Proporção é métrica ruim: um enum bem documentado é quase todo `summary` e **está certo**, enquanto
um arquivo grande esconde um ensaio de 12 linhas dentro de uma razão baixa.

O que a categoria C tem de próprio é o **bloco longo** — ninguém escreve seis linhas seguidas para
dizer *o quê*.

---

## O guarda

A convenção tem guarda no kit, não no projeto de testes: o `comment_budget` recusa bloco acima
de 5 linhas, marca de severidade e ponteiro para documento. O `/bkhar:new-project` o instala em
`.bkhar/guards/`, e ele roda no pre-commit e no job `bkhar-guards` do CI
(`python .bkhar/guards/precommit.py --all`).

Não gere `CommentBudgetTests` nem outro teste xUnit para a convenção: seria a mesma regra em dois
lugares, e o projeto de testes fica para o código que o projeto entrega.

---

## Retrofit em repositório já pronto

Nunca o repo inteiro de uma vez — o diff fica inviável de revisar.

1. **Por pasta**, na ordem da dependência: `Domain` → `Ports` → `Adapters` → `main`
2. Escrever o `ARCHITECTURE.md` **antes** — é o destino do material que sai; sem ele o conteúdo se
   perde em vez de mudar de lugar
3. Rodar `python .bkhar/guards/precommit.py --all` **antes** do retrofit: a lista do guarda é o
   alvo objetivo, em vez de julgar arquivo a arquivo
4. Revisar o diff a cada pasta

> **Um teste de arquitetura pode depender de texto no comentário.** Num SDK de segurança construído com este método, dois testes
> exigiam a marcação `PRESUMIDO`/`RK-E` no código do adaptador HSM — e o retrofit a apagou. Rodar a
> suíte completa a cada pasta, não só no fim.
