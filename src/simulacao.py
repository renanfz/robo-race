"""Estrutura planejada para simulações da corrida."""
"""Simulações automáticas: corridas sem perguntas e sem benefícios.

Uso:  python simulacao.py [--semente 2026] [--saida docs/resultados_simulacoes.txt]
"""
import argparse
import random
from collections import Counter

from regras import LINHA_DE_CHEGADA, ROBOS, jogada_basica

SEMENTE_PADRAO = 2026


def simular(quantidade, semente):
    rng = random.Random(semente)
    vitorias = dict.fromkeys(ROBOS, 0)
    empates = total_rodadas = 0
    eventos = Counter()
    rodadas_por_corrida = []
    for _ in range(quantidade):
        posicoes = dict.fromkeys(ROBOS, 0)
        rodada = 0
        chegaram = []
        while not chegaram:
            rodada += 1
            for nome in ROBOS:
                evento, _, posicoes[nome] = jogada_basica(rng, posicoes[nome])
                eventos[evento] += 1
            chegaram = [n for n, p in posicoes.items() if p >= LINHA_DE_CHEGADA]
        total_rodadas += rodada
        rodadas_por_corrida.append(rodada)
        if len(chegaram) > 1:
            empates += 1
        else:
            vitorias[chegaram[0]] += 1
    return {"quantidade": quantidade, "semente": semente, "vitorias": vitorias,
            "empates": empates, "media_rodadas": total_rodadas / quantidade,
            "minimo_rodadas": min(rodadas_por_corrida), "maximo_rodadas": max(rodadas_por_corrida),
            "eventos": eventos}


def qui_quadrado(vitorias):
    """Estatística qui-quadrado contra vitórias igualmente distribuídas (gl = robôs - 1)."""
    esperado = sum(vitorias.values()) / len(vitorias)
    return sum((v - esperado) ** 2 / esperado for v in vitorias.values())


def formatar(resultado):
    q = resultado["quantidade"]
    linhas = [f"{q} corridas — semente {resultado['semente']}"]
    for nome, v in resultado["vitorias"].items():
        linhas.append(f"  Vitórias exclusivas de {nome}: {v} ({100 * v / q:.1f}%)")
    linhas.append(f"  Empates: {resultado['empates']} ({100 * resultado['empates'] / q:.1f}%)")
    linhas.append(f"  Média de rodadas: {resultado['media_rodadas']:.2f} "
                  f"(mínimo {resultado['minimo_rodadas']}, máximo {resultado['maximo_rodadas']})")
    total = sum(resultado["eventos"].values())
    linhas.append("  Frequência dos eventos: " + ", ".join(
        f"{nome} {100 * n / total:.1f}%" for nome, n in resultado["eventos"].most_common()))
    linhas.append(f"  Qui-quadrado das vitórias (gl=2; acima de 5,99 sugere diferença real): "
                  f"{qui_quadrado(resultado['vitorias']):.2f}")
    return "\n".join(linhas)


def main():
    analisador = argparse.ArgumentParser(description=__doc__)
    analisador.add_argument("--semente", type=int, default=SEMENTE_PADRAO)
    analisador.add_argument("--saida", help="arquivo de texto para gravar o resultado")
    args = analisador.parse_args()
    texto = "\n\n".join(formatar(simular(q, args.semente)) for q in (100, 1000))
    print(texto)
    if args.saida:
        with open(args.saida, "w", encoding="utf-8") as arquivo:
            arquivo.write(texto + "\n")


if __name__ == "__main__":
    main()
