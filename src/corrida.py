from src import config


def criar_estado(nomes_robos, indice_jogador):
    if indice_jogador < 0 or indice_jogador >= len(nomes_robos):
        raise ValueError("O índice do robô do jogador é inválido.")

    robos = []
    for nome in nomes_robos:
        robos.append({"nome": nome, "posicao": 0})

    return {
        "robos": robos,
        "indice_jogador": indice_jogador,
        "rodada": 0,
        "creditos": 0,
        "saldo_inicial_rodada": 0,
        "creditos_ganhos_rodada": 0,
        "creditos_gastos_rodada": 0,
        "rodada_contabilizada": 0,
        "acertos": 0,
        "beneficio_equipado": None,
        "perguntas_respondidas": [],
        "historico": [],
        "terminou": False,
        "vencedores": [],
    }


def preparar_contabilidade_rodada(estado):
    proxima_rodada = estado["rodada"] + 1
    if estado["rodada_contabilizada"] != proxima_rodada:
        estado["saldo_inicial_rodada"] = estado["creditos"]
        estado["creditos_ganhos_rodada"] = 0
        estado["creditos_gastos_rodada"] = 0
        estado["rodada_contabilizada"] = proxima_rodada


def sortear_evento(rng):
    sorteio = rng.randint(1, 100)
    limite_acumulado = 0

    for evento in config.EVENTOS:
        limite_acumulado += evento["probabilidade"]
        if sorteio <= limite_acumulado:
            return evento["nome"]

    raise ValueError("As probabilidades dos eventos não cobrem o sorteio.")


def calcular_deslocamento(evento, rng):
    for configuracao_evento in config.EVENTOS:
        if configuracao_evento["nome"] == evento:
            efeito = configuracao_evento["efeito"]
            break
    else:
        raise ValueError("Evento desconhecido: " + str(evento))

    if efeito == "pane":
        return 0

    movimento = rng.randrange(config.MOVIMENTO_MIN, config.MOVIMENTO_MAX + 1)

    if efeito == "normal":
        return movimento
    if efeito == "turbo":
        return movimento + config.BONUS_EVENTO_TURBO
    if efeito == "super_turbo":
        return movimento + config.BONUS_EVENTO_SUPER_TURBO
    if efeito == "oleo":
        return movimento - config.PENALIDADE_OLEO
    if efeito == "buraco":
        return movimento - config.RECUO_BURACO

    raise ValueError("Efeito desconhecido: " + str(efeito))


def mover_robo(robo, evento_efetivo, rng, turbo_comprado):
    posicao_anterior = robo["posicao"]
    deslocamento = calcular_deslocamento(evento_efetivo, rng)
    robo["posicao"] = posicao_anterior + deslocamento
    if robo["posicao"] < 0:
        robo["posicao"] = 0

    if turbo_comprado:
        robo["posicao"] += config.BONUS_BENEFICIO_TURBO

    return {
        "posicao_anterior": posicao_anterior,
        "posicao_atual": robo["posicao"],
        "avanco_recuo": robo["posicao"] - posicao_anterior,
    }


def processar_rodada(estado, rng):
    preparar_contabilidade_rodada(estado)
    estado["rodada"] += 1
    dados_robos = []
    indice_jogador = estado["indice_jogador"]
    beneficio = estado["beneficio_equipado"]

    for indice_robo, robo in enumerate(estado["robos"]):
        evento_sorteado = sortear_evento(rng)
        evento_efetivo = evento_sorteado
        efeito_beneficio = "nenhum"
        eh_jogador = indice_robo == indice_jogador
        turbo_comprado = eh_jogador and beneficio == "Turbo"

        if eh_jogador and beneficio == "Escudo":
            if evento_sorteado in ["Pane", "Óleo", "Buraco"]:
                evento_efetivo = "Normal"
                efeito_beneficio = "escudo_bloqueou_obstaculo"
            else:
                efeito_beneficio = "escudo_consumido_sem_necessidade"

        registro_movimento = mover_robo(
            robo, evento_efetivo, rng, turbo_comprado
        )

        if turbo_comprado:
            efeito_beneficio = "turbo_aplicado"

        dados_robos.append(
            {
                "nome": robo["nome"],
                "evento_sorteado": evento_sorteado,
                "evento_efetivo": evento_efetivo,
                "posicao_anterior": registro_movimento["posicao_anterior"],
                "posicao_atual": registro_movimento["posicao_atual"],
                "avanco_recuo": registro_movimento["avanco_recuo"],
                "efeito_beneficio": efeito_beneficio,
            }
        )

    estado["beneficio_equipado"] = None
    vencedores = verificar_chegada(estado["robos"])
    estado["vencedores"] = vencedores
    estado["terminou"] = len(vencedores) > 0

    dados_rodada = {
        "rodada": estado["rodada"],
        "robos": dados_robos,
        "vencedores": vencedores,
        "terminou": estado["terminou"],
        "saldo_inicial_rodada": estado["saldo_inicial_rodada"],
        "creditos_ganhos_rodada": estado["creditos_ganhos_rodada"],
        "creditos_gastos_rodada": estado["creditos_gastos_rodada"],
        "saldo_restante_rodada": estado["creditos"],
    }
    estado["historico"].append(dados_rodada)
    return dados_rodada


def verificar_chegada(robos):
    vencedores = []
    for robo in robos:
        if robo["posicao"] >= config.CHEGADA:
            vencedores.append(robo["nome"])
    return vencedores
