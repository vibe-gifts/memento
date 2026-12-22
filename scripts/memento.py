#!/usr/bin/env python3
"""Memento: depois de um resumo de contexto, devolve à conversa o topo do Memento DELA.

Ligado pelo hooks/hooks.json do plugin memento:
- PostToolUse (Write|Edit): quem escreve num Memento fica dono dele. O caminho é anotado
  em <dados>/mementos/<session_id>.txt. Ler o arquivo não anota nada.
- PreCompact: o stdout vira instrução do resumo (doc de hooks, seção PreCompact), então o
  próprio resumo passa a guardar objetivo, aprovado, reprovado e onde parou. Vale para toda conversa.
- SessionStart (compact): devolve o topo dos Mementos anotados que estão em andamento.
  Conversa sem anotação não recebe nada.

<dados> é ${CLAUDE_PLUGIN_DATA} (a pasta de dados do plugin, que sobrevive às atualizações).
Log em <dados>/memento.log. Qualquer defeito sai com 0: o hook nunca trava o trabalho.
"""
import json
import os
import re
import sys
from datetime import datetime
from pathlib import Path

DADOS = Path(os.environ.get("CLAUDE_PLUGIN_DATA") or (Path.home() / ".claude" / "plugins" / "data" / "memento"))
ANOTACOES = DADOS / "mementos"
LOG = DADOS / "memento.log"
NOME = re.compile(r"^(memento(-[\w-]+)?|mmt_[\w-]+)\.md$", re.IGNORECASE)  # novo: .mmt/mmt_<data>_<titulo>_<conversa>.md
LIMITE = 9500  # a documentação de hooks corta o texto devolvido em 10.000 caracteres


def registrar_log(sessao, situacao, detalhe=""):
    try:
        DADOS.mkdir(parents=True, exist_ok=True)
        agora = datetime.now().strftime("%Y-%m-%d %H:%M")
        with LOG.open("a", encoding="utf-8") as f:
            f.write(f"{agora} | sessão {sessao[:8] or '?'} | {situacao} | {detalhe}\n")
    except Exception:
        pass


def arquivo_da_sessao(sessao):
    if not re.fullmatch(r"[\w-]+", sessao):
        return None
    return ANOTACOES / f"{sessao}.txt"


def anotados(sessao):
    arq = arquivo_da_sessao(sessao)
    if not arq or not arq.exists():
        return []
    return [Path(l) for l in arq.read_text(encoding="utf-8").splitlines() if l.strip()]


def anotar(sessao, entrada):
    caminho = Path(str(entrada.get("tool_input", {}).get("file_path", "")))
    if not NOME.match(caminho.name) or not caminho.is_file():
        return
    if not caminho.read_text(encoding="utf-8").lstrip().startswith("# MEMENTO"):
        return
    arq = arquivo_da_sessao(sessao)
    if not arq or caminho in anotados(sessao):
        return
    ANOTACOES.mkdir(parents=True, exist_ok=True)
    with arq.open("a", encoding="utf-8") as f:
        f.write(f"{caminho}\n")
    registrar_log(sessao, "anotado", str(caminho))


def etapa_atual(topo):
    """Primeira linha da tabela de etapas que ainda não foi aprovada, feita ou concluída."""
    for linha in topo.splitlines():
        partes = [p.strip() for p in linha.strip().strip("|").split("|")]
        if len(partes) >= 3 and partes[0][:1].isdigit():
            if not re.match(r"(aprovad|feit|conclu)", partes[-1], re.IGNORECASE):
                return partes[0]
    return ""


def responder(tela, contexto=None):
    saida = {"systemMessage": tela}
    if contexto:
        saida["hookSpecificOutput"] = {
            "hookEventName": "SessionStart",
            "additionalContext": contexto,
        }
    print(json.dumps(saida, ensure_ascii=False))


def devolver(sessao):
    caminhos = anotados(sessao)
    if not caminhos:
        registrar_log(sessao, "sem memento", "nada devolvido")
        return

    blocos, nomes, perdidos = [], [], []
    for caminho in caminhos:
        try:
            texto = caminho.read_text(encoding="utf-8")
        except Exception:
            perdidos.append(str(caminho))
            continue
        topo = re.split(r"^## Diário", texto, maxsplit=1, flags=re.MULTILINE)[0].strip()
        if not re.search(r"^Estado: em andamento", topo, re.MULTILINE):
            continue
        etapa = etapa_atual(topo)
        pasta = caminho.parent.parent.name if caminho.parent.name == ".mmt" else caminho.parent.name
        nomes.append(f"{pasta} ({etapa})" if etapa else pasta)
        blocos.append(f"Arquivo: {caminho}\n\n{topo}")

    if perdidos:
        registrar_log(sessao, "ERRO", "não consegui ler " + ", ".join(perdidos))
    if not blocos:
        if perdidos:
            responder("Memento FALHOU: não consegui ler " + ", ".join(perdidos))
        else:
            registrar_log(sessao, "nada em andamento", "tarefa concluída")
        return

    contexto = (
        "MEMENTO desta conversa (ela foi resumida; isto é o que vale para continuar. "
        "Para atualizar o arquivo, use Write ou Edit):\n\n" + "\n\n---\n\n".join(blocos)
    )
    lista = ", ".join(nomes)
    if len(contexto) > LIMITE:
        registrar_log(sessao, "GRANDE DEMAIS", f"{lista} · {len(contexto)} caracteres")
        responder(f"Memento devolvido, mas grande demais: {lista}. Encurte o topo.", contexto)
        return
    registrar_log(sessao, "devolvido", f"{lista} · {len(contexto)} caracteres")
    responder(f"Memento devolvido: {lista}.", contexto)


INSTRUCAO_RESUMO = """Comece o resumo com uma seção chamada ESTADO DA TAREFA, com estes itens:
- Objetivo: o que precisa sair no final e quem aprova.
- Aprovado: cada coisa que a pessoa aprovou, copiando as palavras dela, com a data.
- Reprovado ou proibido: o que ela recusou, corrigiu ou proibiu, copiando as palavras dela.
- Arquivos: o caminho de cada arquivo da entrega (o caminho, não o conteúdo).
- Onde parou: a última coisa feita e o que ainda falta conferir.
- Próximo passo: o que fazer agora e o que está esperando o OK da pessoa.
Copie as frases de aprovação e de reprovação, não reescreva. Deixe de fora rascunhos, buscas e testes que não deram em nada."""


def instruir_resumo(sessao, entrada):
    print(INSTRUCAO_RESUMO)
    registrar_log(sessao, "resumo instruído", str(entrada.get("trigger", "?")))


def main():
    entrada = json.load(sys.stdin)
    sessao = str(entrada.get("session_id", ""))
    evento = entrada.get("hook_event_name")
    try:
        if evento == "PreCompact":
            instruir_resumo(sessao, entrada)
        elif evento == "PostToolUse":
            anotar(sessao, entrada)
        elif evento == "SessionStart" and entrada.get("source") == "compact":
            devolver(sessao)
    except Exception as erro:
        registrar_log(sessao, "ERRO", f"{type(erro).__name__}: {erro}")


try:
    main()
except Exception as erro:
    registrar_log("", "ERRO", f"entrada ilegível: {type(erro).__name__}")
sys.exit(0)
