# Backlog de correção — formato `fix-N`

O parecer em HTML é para o arquiteto ler. O backlog é a mesma lista de achados em formato de
máquina: o `/bkhar:tasks --backlog` o transforma em tasks, e o `/bkhar:review` no modo
`autonomous` grava os bloqueantes nele. O `scripts/backlog.py check` valida o arquivo antes de
qualquer um dos dois consumir.

## Onde fica

Ao lado do parecer, com o mesmo nome e a extensão `.backlog.md`:

```
outputs/maintainability/<app>_<tipo>_<AAAA-MM-DD>.html
outputs/maintainability/<app>_<tipo>_<AAAA-MM-DD>.backlog.md
```

Na revisão do modo `autonomous`, em `outputs/run/onda-N/backlog.md`.

## O bloco

Cada achado é um bloco cercado cuja linguagem é o próprio ID. Texto fora dos blocos é livre e o
script ignora.

````
```fix-3
resumo: CriarPedido mistura validação, regra e persistência num método de 64 linhas
severidade: P1
eixo: A3
arquivos: app/Pedidos/Pedidos.Application/CriarPedido.cs
local: app/Pedidos/Pedidos.Application/CriarPedido.cs:41
descricao: |
  O método valida o pedido, calcula o frete e grava no banco.
  Para mudar a regra de frete, o mantenedor lê as três responsabilidades.
correcao: extrair a regra de frete para um método do domínio com nome do negócio
verificacao: o teste de frete por região passa sem tocar no adapter de banco
```
````

| Chave | Obrigatória | Conteúdo |
|---|---|---|
| `resumo` | sim | uma linha, o problema e onde |
| `severidade` | sim | `P0`, `P1`, `P2` ou `P3` (régua abaixo) |
| `eixo` | não | eixo da rubrica (`A1`–`A12`) ou premissa (`P01`–`P18`) |
| `arquivos` | sim | arquivos que a correção altera, separados por vírgula, relativos à raiz do projeto |
| `local` | sim | `arquivo:linha` onde o achado aparece |
| `descricao` | não | o que está errado e por que custa caro |
| `correcao` | sim | a mudança concreta |
| `verificacao` | sim | como saber que ficou certo; vira o cenário da task |

O ID segue `fix-N`, sem zero à esquerda, único no arquivo. Valor de várias linhas usa `chave: |`
e as linhas seguintes recuadas. Com `--repo`, todo arquivo citado em `arquivos` e em `local` tem
de existir.

## Régua P0–P3

A prioridade sai da severidade do achado no parecer e do que ele fere:

| Prioridade | Quando | Exemplo |
|---|---|---|
| **P0** crítico | severidade alta que fere premissa inegociável: domínio com infraestrutura, dependência invertida, dispatcher, segredo no código | violação que o `app_map.py map` mediu |
| **P1** alto | severidade alta nos demais casos | método que mistura três responsabilidades no caminho de um cenário de mudança |
| **P2** médio | severidade média | nome que não diz o negócio, teste que cobre só o caminho feliz |
| **P3** cosmético | severidade baixa | formatação, comentário redundante |

## As ondas

`backlog.py waves` ordena por prioridade e ID e põe cada item na primeira onda em que nenhum
arquivo se repete e que ainda tem menos de quatro itens, o teto de tasks simultâneas do loop.
`--only P0,P1` e `--ids fix-1,fix-3` filtram antes de montar as ondas.

## Desfecho "não reproduz"

A task de correção começa conferindo se o achado existe no `local` citado. Se o código já mudou e
o achado não aparece, a task encerra como `nao-reproduz`: conta como concluída e libera quem
depende dela. Não é falha do backlog; é o código andando entre o parecer e a correção.
