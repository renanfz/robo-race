from src import config, corrida


def comprar_beneficio(estado, nome):
    if nome == "Turbo":
        custo = config.CUSTO_TURBO
    elif nome == "Escudo":
        custo = config.CUSTO_ESCUDO
    else:
        return False, "Benefício desconhecido. Escolha Turbo ou Escudo."

    if estado["beneficio_equipado"] is not None:
        return False, "Já há um benefício equipado para esta rodada."

    corrida.preparar_contabilidade_rodada(estado)
    if estado["creditos"] < custo:
        return False, "Saldo insuficiente para comprar o benefício."

    estado["creditos"] -= custo
    estado["creditos_gastos_rodada"] += custo
    estado["beneficio_equipado"] = nome
    return (
        True,
        str(custo)
        + " créditos descontados e destinados à compra do "
        + nome
        + ", válido para a próxima rodada.",
    )
