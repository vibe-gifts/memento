---
name: memento
description: Use quando a tarefa vai continuar em outra conversa e a pessoa disser "salva o estado", "não esquece onde parou", "pra gente dar continuidade", "amanhã a gente continua", "vou parar por hoje", "cria um memento" ou "continua de onde parou". Use também ao retomar uma tarefa que já tem Memento em .mmt/, e quando a pessoa aprovar, reprovar ou voltar atrás em algo dessa tarefa retomada. Cria e mantém o Memento, um arquivo em .mmt/ que leva o estado da tarefa (objetivo, aprovado, reprovado, onde parou) para a próxima conversa. Não use no início de uma tarefa longa (o resumo automático já guarda o estado dentro da mesma conversa), para pedido rápido, para anotar uma pendência solta nem para gravar uma regra nova.
---

# Memento

Uma tarefa que continua em outra conversa começa do zero: a conversa nova não sabe o que a pessoa aprovou, o que reprovou e onde o trabalho parou. O Memento é um arquivo no disco que leva isso de uma conversa para a outra.

Dentro da mesma conversa ele não é preciso. Antes de cada resumo de contexto, o hook PreCompact deste plugin manda o próprio resumo guardar objetivo, aprovado, reprovado, arquivos e onde parou (a doc de hooks do Claude Code diz que a saída do PreCompact vira instrução do resumo). A avaliação de 16/12/2026 mostrou que criar o Memento no início de toda tarefa longa custava uma escrita a cada duas mensagens, e em 18 de 31 conversas ele nunca foi usado.

É a "anotação estruturada" do artigo da Anthropic [Effective context engineering for AI agents](https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents).

## Quando criar

- Quando a tarefa não termina nesta conversa: a pessoa vai parar e continuar depois, ou pediu para salvar o estado. Crie na hora de parar, com o que já foi aprovado na conversa.
- Quando a pessoa pedir.

Não crie no início de uma tarefa, mesmo longa. Se ela acabar nesta conversa, o arquivo só gasta tempo.

Crie e avise em uma linha: "Criei o Memento em `<caminho>`."

## Onde fica

Na pasta `.mmt/` dentro da pasta da entrega (a do vídeo, do funil, do projeto), com o nome `mmt_<aaaa-mm-dd>_<titulo>_<conversa>.md`:

- `<aaaa-mm-dd>`: a data de hoje (rode `date +%F`).
- `<titulo>`: o assunto em minúsculas, com hífen e sem acento (`mapa-da-agencia`).
- `<conversa>`: os 8 primeiros caracteres do id da conversa (rode `echo ${CLAUDE_CODE_SESSION_ID:0:8}`).

Exemplo: `<projeto>/.mmt/mmt_2026-12-10_mapa-da-empresa_a1b2c3d4.md`. Assim a raiz fica limpa e o nome diz de que tarefa e de que conversa ele é. Nunca em `_cache/` nem no scratchpad, que são apagados. Antes de criar, veja se a tarefa já tem um em `.mmt/` (ou um `memento*.md` antigo, que continua valendo).

## Escreva sempre com Write ou Edit

É assim que o hook sabe que aquele Memento é desta conversa. Escrita pelo terminal (python, sed, `>`) não é vista, e depois do resumo nada volta. Só ler o arquivo também não conta, então consultar o Memento de outra tarefa não mistura as duas.

## Modelo

O hook depende de quatro coisas: o título começar com `# MEMENTO`, a linha `Estado: em andamento`, o título `## Diário` e a tabela de etapas com o número na primeira coluna.

```markdown
# MEMENTO · <nome da tarefa>

Estado: em andamento
Pasta: <caminho da pasta da entrega>
Objetivo: <o que precisa sair no final, e quem aprova>
Pode mexer: <onde> · Não pode: <o que>

## O combinado

- **<assunto>** (`<arquivo>`, aprovado em dd/mm/aaaa): <a frase como a pessoa aprovou>

## Etapas

| Etapa | Skill | Arquivo | Situação |
|---|---|---|---|
| 1. <nome> | `<skill>` | `<arquivo>` | aprovada, dd/mm/aaaa |
| 2. <nome> | `<skill>` | `<arquivo>` | não começou |

## Próximo passo

<o que fazer agora, e o que espera o OK da pessoa>

## Regras desta tarefa

- <o que a pessoa reprovou ou proibiu nesta tarefa>
- Ao retomar em conversa nova, anote no diário com Edit antes de trabalhar.

## Diário

- dd/mm/aaaa · <o que aconteceu e por quê, com a frase da pessoa quando for aprovação>
```

Na coluna Situação use: `não começou`, `em andamento`, `aprovada, data`, `feita, data` (etapa que não pede aprovação) ou `reaberta, data`.

## O que entra no topo

Uma pergunta decide: **se eu esquecer isso, vou errar ou perguntar de novo?**

| Entra | Fica de fora |
|---|---|
| o objetivo | a conversa de ida e volta |
| o que a pessoa aprovou, com as palavras da pessoa e a data | rascunhos, buscas e testes |
| o que a pessoa reprovou ou proibiu | o texto inteiro dos arquivos (anote o caminho) |
| onde parou e o próximo passo | regra que já está nas regras gerais ou numa skill |

O topo é tudo acima de `## Diário`. Mantenha em uma página, abaixo de 9.000 caracteres, porque o Claude Code corta o que um hook devolve acima de 10.000. Se crescer, mova o detalhe para o arquivo da etapa e deixe o caminho.

## Quando atualizar

- Numa tarefa retomada: na hora em que a pessoa aprova ou reprova algo, e ao fim de cada etapa (a tabela, o próximo passo e uma linha no diário).
- Ao parar de novo: deixe o próximo passo certo para a conversa seguinte.

**Se a pessoa voltar atrás numa aprovação:** no topo, substitua (a etapa vira `reaberta, data` e o texto antigo sai de "O combinado"). No diário, acrescente uma linha. Assim nunca há duas versões valendo, e o histórico continua lá. Se for só uma dúvida solta ("não sei se esse trailer está bom"), pergunte antes de desmarcar.

O diário só cresce: não reescreva nem apague linha. Ele não volta para a conversa.

## Retomar numa conversa nova

1. Leia o Memento.
2. Antes de trabalhar, acrescente com Edit no diário: `dd/mm/aaaa · Retomado numa conversa nova.` Sem isso, o hook não sabe que o Memento é desta conversa.
3. Abra a skill da etapa e continue do próximo passo.

## Encerrar

Quando a entrega for aprovada, troque para `Estado: concluído`. O hook para de devolver.

## Se não voltou depois do resumo

Veja `memento.log` na pasta de dados do plugin (`~/.claude/plugins/data/`, na pasta do memento): cada resumo grava uma linha dizendo o que foi devolvido ou por quê não. O conserto mais comum é acrescentar uma linha no diário com Edit.
