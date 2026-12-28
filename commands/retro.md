---
description: "Retrospectiva do aprendizado — o usuário promove cada proposta candidata a regra do projeto, do vault ou do kit, ou a rejeita com motivo. Só o usuário promove."
---

Revisa as propostas candidatas do projeto atual e decide, uma a uma, o que vira regra. Rode na
raiz do repo do projeto.

## Passo 1 — o que está pendente

```
python ${CLAUDE_PLUGIN_ROOT}/scripts/learning.py list .
```

Sem candidata, diga isso e pare. Para cada uma, mostre o tipo, a regra, a evidência e a origem, numeradas. O caso que desmente uma
experiência do vault mostra também a página que ele contradiz.
Junte as que dizem a mesma coisa e diga quais duplicam regra já em `brain/engineering/regras/`.

## Passo 2 — o usuário decide

Para cada proposta, pergunte o destino e espere a resposta:

| Destino | Quando | Onde vai |
|---|---|---|
| `projeto` | vale só para este repositório | `brain/engineering/regras/`, `status: promovida` |
| `vault` | vale para todo projeto da mesma stack | `${BKS_VAULT}/workbench/regras/`; experiência (`sucesso`, `caso`, `conceito`, `revertida`) vai para `${BKS_VAULT}/knowledge/wiki/experiencia/_promovidas/`, à espera do `/bkhar:harvest` |
| `kit` | muda como o harness trabalha | `inbox/proposals/` do harness, `status: para-eval` |
| rejeitar | errada, duplicada ou suspeita | `archive/proposals/` do projeto, com o motivo |

O Gerente não escolhe o destino. Proposta sem resposta continua candidata.

## Passo 3 — aplicar

```
python ${CLAUDE_PLUGIN_ROOT}/scripts/learning.py promote . --file <proposta> --scope project|vault|kit
python ${CLAUDE_PLUGIN_ROOT}/scripts/learning.py reject . --file <proposta> --reason "<motivo>"
```

O script recusa levar ao vault ou ao kit proposta com dado pessoal ou segredo, com termo da lista
de bloqueio do harvest, ou de projeto fora das categorias inteiras (`backside`, `private`): o que
nasce em `w3` ou em `old` não sai do projeto. Vault e kit pedem o `BKS_VAULT`, para a política se
conferir.

Rodando no próprio kit, as propostas com `status: para-eval` em `inbox/proposals/` esperam a última
decisão: a qual skill a regra vai. Pergunte, e com a resposta:

```
python ${CLAUDE_PLUGIN_ROOT}/scripts/learning.py apply --file <proposta> --skill <nome>
```

O `apply` só aceita proposta de `inbox/proposals/` do kit com a `categoria_origem` que a promoção
gravou (`kit`, `backside` ou `private`) e que o vault confirma pelo projeto, e confere de novo a lista de bloqueio antes de gravar no
`SKILL.md`, que é publicado.

Ele acrescenta a regra à seção `## Histórico de regras` do `SKILL.md`, com a proposta de origem e a
evidência, e arquiva a proposta como `aplicada`, com `eval: pendente`. Escrever a regra no ponto
certo do guia, além do histórico, é edição de skill: mostre o trecho e espere o ok.

## Regras

- **Só o usuário promove.** Regra promovida passa a valer no modo `autonomous` e é lida pelos agentes.
- **Regra do kit só fica com medida.** Ela espera o `claude plugin eval` mostrar delta entre o braço
  `with` e o `without`; sem delta, sai do guia e do histórico. A proposta aplicada guarda
  `eval: pendente` até a medida.
- Regra promovida no projeto libera o aviso de "Aprendizado" do `readiness.py`.
- Não commite. Mostre `git status --short` e uma linha por destino.

Responda em português do Brasil.
