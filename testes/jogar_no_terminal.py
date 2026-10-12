import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src import config, corrida


rng = random.Random(42)
estado = corrida.criar_estado(config.ROBOS, 0)

while not estado["terminou"]:
    resultado = corrida.processar_rodada(estado, rng)
    posicoes = []
    for robo in resultado["robos"]:
        posicoes.append(robo["nome"] + ": " + str(robo["posicao_atual"]))
    print("Rodada " + str(resultado["rodada"]) + " - " + ", ".join(posicoes))

if len(estado["vencedores"]) == 1:
    print("Vencedor: " + estado["vencedores"][0])
else:
    print("Empate: " + ", ".join(estado["vencedores"]))
