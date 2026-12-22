# memento

Plugin do Claude Code que leva o estado de uma tarefa de uma conversa para a outra.

- Antes de cada resumo de contexto, pede que o resumo guarde objetivo, aprovado, reprovado, arquivos e onde parou.
- Quando a tarefa vai continuar em outra conversa, a skill `memento` cria um arquivo em `.mmt/` com esse estado.
- Depois de um resumo, devolve à conversa o topo do Memento que ela mesma escreveu.

## Instalar

```
/plugin marketplace add vibe-gifts/memento
/plugin install memento@memento
```

Precisa de `python3` no computador.

## Licença

MIT
