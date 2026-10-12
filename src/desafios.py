import json

from src import corrida


def carregar_banco(caminho):
    with open(caminho, "r", encoding="utf-8") as arquivo:
        banco = json.load(arquivo)

    if not isinstance(banco, list):
        raise ValueError("O banco de perguntas deve ser uma lista.")

    identificadores = []
    for pergunta in banco:
        if not isinstance(pergunta, dict):
            raise ValueError("Cada pergunta deve ser um dicionário.")
        if "id" not in pergunta or "pergunta" not in pergunta:
            raise ValueError("Cada pergunta precisa de id e enunciado.")
        if "alternativas" not in pergunta or "resposta" not in pergunta:
            raise ValueError("Cada pergunta precisa de alternativas e resposta.")
        if "explicacao" not in pergunta:
            raise ValueError("Cada pergunta precisa de explicação.")
        if not isinstance(pergunta["alternativas"], dict):
            raise ValueError("As alternativas devem ser um dicionário.")
        if pergunta["resposta"] not in pergunta["alternativas"]:
            raise ValueError("A resposta precisa corresponder a uma alternativa.")
        if pergunta["id"] in identificadores:
            raise ValueError("Os identificadores das perguntas devem ser únicos.")
        identificadores.append(pergunta["id"])

    return banco


def sortear_pergunta(estado, banco, rng):
    if len(banco) == 0:
        raise ValueError("O banco de perguntas está vazio.")

    if "perguntas_sorteadas" not in estado:
        estado["perguntas_sorteadas"] = []
    sorteadas = estado["perguntas_sorteadas"]
    disponiveis = []
    for pergunta in banco:
        if pergunta["id"] not in sorteadas:
            disponiveis.append(pergunta)

    if len(disponiveis) == 0:
        estado["perguntas_sorteadas"] = []
        sorteadas = estado["perguntas_sorteadas"]
        for pergunta in banco:
            disponiveis.append(pergunta)

    indice = rng.randrange(len(disponiveis))
    pergunta_sorteada = disponiveis[indice]
    sorteadas.append(pergunta_sorteada["id"])
    return pergunta_sorteada


def responder_desafio(estado, pergunta, alternativa):
    rodada_atual = estado["rodada"] + 1
    if rodada_atual in estado["perguntas_respondidas"]:
        return {
            "resultado": "bloqueada",
            "acertou": None,
            "explicacao": pergunta["explicacao"],
            "mensagem": "Uma resposta já foi registrada nesta rodada.",
        }

    estado["perguntas_respondidas"].append(rodada_atual)
    corrida.preparar_contabilidade_rodada(estado)
    acertou = str(alternativa).strip().upper() == str(
        pergunta["resposta"]
    ).strip().upper()

    if acertou:
        estado["creditos"] += 1
        estado["creditos_ganhos_rodada"] += 1
        estado["acertos"] += 1
        resultado = "acerto"
        mensagem = "Resposta correta: 1 crédito foi adicionado."
    else:
        resultado = "erro"
        mensagem = "Resposta incorreta: não houve perda de créditos."

    return {
        "resultado": resultado,
        "acertou": acertou,
        "explicacao": pergunta["explicacao"],
        "mensagem": mensagem,
    }
