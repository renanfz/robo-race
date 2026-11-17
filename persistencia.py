"""Preferências e estatísticas salvas entre uma sessão e outra (um JSON simples).

O arquivo fica em ~/.roborace/config.json; a variável de ambiente ROBORACE_CONFIG troca o caminho.
Qualquer problema de leitura ou escrita é ignorado: o jogo nunca deixa de abrir por causa disso.
"""
import json
import os
from pathlib import Path


def caminho_padrao():
    texto = os.environ.get("ROBORACE_CONFIG")
    return Path(texto) if texto else Path.home() / ".roborace" / "config.json"


def carregar(caminho=None):
    """Devolve o dicionário salvo, ou {} se o arquivo não existe, está corrompido ou não é um objeto."""
    try:
        with open(caminho or caminho_padrao(), encoding="utf-8") as arquivo:
            dados = json.load(arquivo)
    except (OSError, ValueError):
        return {}
    return dados if isinstance(dados, dict) else {}


def salvar(dados, caminho=None):
    """Grava de forma atômica (arquivo temporário + troca). Devolve False se não conseguiu."""
    destino = Path(caminho or caminho_padrao())
    try:
        destino.parent.mkdir(parents=True, exist_ok=True)
        temporario = destino.with_suffix(".tmp")
        with open(temporario, "w", encoding="utf-8") as arquivo:
            json.dump(dados, arquivo, ensure_ascii=False, indent=2)
        os.replace(temporario, destino)
    except OSError:
        return False
    return True
